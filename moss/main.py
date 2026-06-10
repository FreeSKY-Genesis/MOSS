from __future__ import annotations

from pathlib import Path

from moss.audio.interrupt import CombinedStopEvent, KeyboardInterruptMonitor
from moss.audio.player import AudioPlayer
from moss.audio.recorder import AudioRecorder
from moss.audio.stt import STTClient
from moss.audio.tts import TTSClient
from moss.audio.vad import EnergyVAD, SpeechInterruptMonitor
from moss.audio.wakeword import WakeSession, WakeWordGate
from moss.agent.controller import AgentController
from moss.core.context import ConversationContext
from moss.core.fsm import MOSSState, StateMachine
from moss.core.session import SessionManager
from moss.llm.router import LLMRouter
from moss.memory.summarizer import LLMSessionSummarizer, load_session_summary_config
from moss.utils.config import ensure_parent_dir, load_project_config, resolve_project_path
from moss.utils.env import load_env_file


def run_dev(
    project_root: Path,
    config_dir: Path,
    env_path: Path,
) -> None:
    """
    开发主流程：

    Wake Gate / 语音说出 moss 触发
      -> VAD 自动录音
      -> faster-whisper STT
      -> LLM
      -> TTS 生成文件
      -> 可语音或手动打断播放
    """

    load_env_file(env_path)

    config = load_project_config(config_dir)

    dev_cfg = config["dev"]
    audio_cfg = config["audio"]
    models_cfg = config["models"]

    input_wav = resolve_project_path(project_root, dev_cfg["paths"]["input_wav"])
    wake_wav = resolve_project_path(
        project_root,
        dev_cfg["paths"].get("wake_wav", "data/cache/audio/wake.wav"),
    )
    tts_wav = resolve_project_path(project_root, dev_cfg["paths"]["tts_wav"])

    ensure_parent_dir(input_wav)
    ensure_parent_dir(wake_wav)
    ensure_parent_dir(tts_wav)

    runtime_cfg = dev_cfg.get("runtime", {})
    listen_mode = runtime_cfg.get("listen_mode", "vad")
    interrupt_enabled = bool(runtime_cfg.get("interrupt_enabled", True))
    max_turns = int(runtime_cfg.get("max_turns", 8))
    agent_enabled = bool(config.get("agent", {}).get("agent", {}).get("enabled", False))
    summary_cfg = load_session_summary_config(runtime_cfg)

    fsm = StateMachine()
    session = SessionManager()
    context = ConversationContext(
        max_turns=max_turns,
        summary_enabled=summary_cfg["enabled"] and not agent_enabled,
        summary_trigger_turns=summary_cfg["trigger_turns"],
        summary_trigger_chars=summary_cfg["trigger_chars"],
        summary_keep_recent_turns=summary_cfg["keep_recent_turns"],
        summary_max_chars=summary_cfg["max_chars"],
    )

    recorder_cfg = audio_cfg["recorder"]

    recorder = AudioRecorder(
        sample_rate=int(recorder_cfg["sample_rate"]),
        channels=int(recorder_cfg["channels"]),
        dtype=str(recorder_cfg["dtype"]),
    )

    player = AudioPlayer()

    vad = EnergyVAD.from_config(audio_cfg["vad"])
    wake_vad = EnergyVAD.from_config(audio_cfg.get("wakeword_vad", audio_cfg["vad"]))
    interrupt_vad = EnergyVAD.from_config(audio_cfg["interrupt_vad"])

    stt = STTClient(config=audio_cfg["stt"])
    wake_session = WakeSession.from_config(audio_cfg.get("wakeword", {}))
    wake_gate = WakeWordGate(
        audio_cfg.get("wakeword", {}),
        recorder=recorder,
        stt=stt,
        vad=wake_vad,
        audio_path=wake_wav,
    )
    tts = TTSClient(config=audio_cfg["tts"])
    llm = LLMRouter(models_config=models_cfg)
    summarizer = (
        LLMSessionSummarizer(
            llm=llm,
            temperature=summary_cfg["temperature"],
            max_tokens=summary_cfg["max_tokens"],
        )
        if summary_cfg["enabled"] and not agent_enabled
        else None
    )
    agent = (
        AgentController(
            project_root=project_root,
            config=config,
            llm=llm,
        )
        if agent_enabled
        else None
    )

    fixed_seconds = int(recorder_cfg.get("fixed_seconds", 5))
    playback_chunk_ms = int(audio_cfg.get("player", {}).get("playback_chunk_ms", 80))

    print("=" * 72)
    print("MOSS DEV MODE - Stage 2")
    print("能力：语音唤醒 + VAD 自动录音 + 自动 STT + 状态机 + 可打断播放")
    print("退出：Ctrl+C")
    print("=" * 72)

    fsm.set_state(MOSSState.IDLE)

    while True:
        turn = session.next_turn()

        print(f"\n[Turn {turn.turn_id}]")

        try:
            if wake_session.should_wait_for_wake():
                print("请说唤醒词 moss 开始监听。")
                fsm.set_state(MOSSState.WAITING_WAKE_WORD)
                should_continue = wake_gate.wait()
                if should_continue:
                    wake_session.mark_woken()
            else:
                print(
                    "[WakeWord] 已保持唤醒，"
                    f"{wake_session.idle_timeout_seconds} 秒内可直接说话。"
                )
                should_continue = True
        except KeyboardInterrupt:
            print("\n收到 KeyboardInterrupt，MOSS 退出。")
            break
        except Exception as exc:
            fsm.set_state(MOSSState.ERROR)
            print(f"[ERROR] 语音唤醒失败：{type(exc).__name__}: {exc}")
            print("进入下一轮。")
            fsm.set_state(MOSSState.IDLE)
            continue

        if not should_continue:
            print("MOSS 已退出。")
            break

        try:
            fsm.set_state(MOSSState.LISTENING)

            if listen_mode == "fixed":
                print(f"[Main] 固定录音 {fixed_seconds} 秒...")
                recorder.record_to_file(
                    output_path=input_wav,
                    seconds=fixed_seconds,
                )

            elif listen_mode == "vad":
                print("[Main] VAD 自动录音中...")
                recording = recorder.record_until_silence_with_result(
                    output_path=input_wav,
                    vad=vad,
                    max_wait_seconds=wake_session.listen_wait_seconds(
                        vad.max_wait_seconds
                    ),
                )
                if not recording.detected_speech:
                    wake_session.mark_idle()
                    print(
                        "[WakeWord] 长时间没有检测到用户说话，"
                        "下次需要重新唤醒。"
                    )
                    fsm.set_state(MOSSState.IDLE)
                    continue

            else:
                raise ValueError(f"不支持的 listen_mode: {listen_mode}")

            print(f"[Main] 录音完成：{input_wav}")

            fsm.set_state(MOSSState.TRANSCRIBING)
            user_text = stt.transcribe(input_wav)

            if not user_text.strip():
                print("[Main] 没有识别到有效文本，进入下一轮。")
                fsm.set_state(MOSSState.IDLE)
                continue

            print(f"\n你：{user_text}")

            fsm.set_state(MOSSState.THINKING)
            print("\nMOSS 思考中...")

            if agent is not None:
                agent_result = agent.handle_turn(
                    user_text=user_text,
                    session_id=turn.session_id,
                    turn_id=turn.turn_id,
                )
                reply = agent_result.reply
            else:
                reply = llm.chat(
                    user_text=user_text,
                    history=context.history_messages(),
                )

            print(f"\nMOSS：{reply}")

            if agent is None:
                context.record_turn(user_text, reply)
                _summarize_context_if_needed(
                    context=context,
                    summarizer=summarizer,
                    fail_open=summary_cfg["fail_open"],
                )

            fsm.set_state(MOSSState.SPEAKING)
            print("\n正在执行 TTS...")

            tts_result = tts.synthesize_to_file(
                text=reply,
                output_path=tts_wav,
            )

            if tts_result is not None:
                if interrupt_enabled:
                    print("[Main] 开始播放，可说话打断；也可按回车停止播报。")

                    with SpeechInterruptMonitor(
                        vad=interrupt_vad,
                        sample_rate=int(recorder_cfg["sample_rate"]),
                        channels=int(recorder_cfg["channels"]),
                        dtype=str(recorder_cfg["dtype"]),
                    ) as speech_monitor, KeyboardInterruptMonitor(
                        prompt="播放中，按回车停止播报：",
                    ) as key_monitor:
                        interrupted = player.play_file_interruptible(
                            path=tts_result,
                            stop_event=CombinedStopEvent(
                                speech_monitor.stop_event,
                                key_monitor.stop_event,
                            ),
                            chunk_ms=playback_chunk_ms,
                        )

                    if interrupted:
                        fsm.set_state(MOSSState.INTERRUPTED)
                        print("[Main] 检测到用户打断，已停止播放。")
                    else:
                        print("[Main] 播放完成。")

                else:
                    print("[Main] 开始播放。")
                    player.play_file(tts_result)

            else:
                print("[Main] 当前 TTS 后端已直接朗读，或没有生成音频文件。")

            fsm.set_state(MOSSState.IDLE)

        except KeyboardInterrupt:
            print("\n收到 KeyboardInterrupt，MOSS 退出。")
            break

        except Exception as exc:
            fsm.set_state(MOSSState.ERROR)
            print(f"[ERROR] {type(exc).__name__}: {exc}")
            print("进入下一轮。")
            fsm.set_state(MOSSState.IDLE)


def _summarize_context_if_needed(
    context: ConversationContext,
    summarizer: LLMSessionSummarizer | None,
    fail_open: bool,
) -> None:
    if summarizer is None or not context.should_summarize():
        return

    try:
        if context.summarize_if_needed(summarizer.summarize_messages):
            print("[Memory] 已更新当前会话滚动摘要。")
    except Exception as exc:
        if not fail_open:
            raise

        context.trim_to_recent_window()
        print(
            "[WARN] 会话摘要失败，已仅保留最近上下文："
            f"{type(exc).__name__}: {exc}"
        )
