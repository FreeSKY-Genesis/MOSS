import io
import threading

from moss.audio.interrupt import CombinedStopEvent, KeyboardInterruptMonitor


def test_combined_stop_event_is_set_when_any_event_is_set():
    first = threading.Event()
    second = threading.Event()
    combined = CombinedStopEvent(first, second)

    assert not combined.is_set()

    second.set()

    assert combined.is_set()


def test_keyboard_interrupt_monitor_sets_event_on_newline():
    stop_event = threading.Event()
    stream = io.StringIO("\n")

    monitor = KeyboardInterruptMonitor(
        stop_event=stop_event,
        stream=stream,
        prompt="",
        poll_interval_sec=0.001,
    )

    with monitor:
        monitor._thread.join(timeout=1)

    assert stop_event.is_set()
