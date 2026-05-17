# 视觉链路设计

视觉链路的目标是让 MOSS 在用户需要时“看一眼”，而不是把摄像头变成常开视频上传设备。当前视觉模块已经实现第一版框架：fake/opencv 单帧抓取、图片预处理、VLM provider 封装和关键词触发；真实摄像头和真实 VLM 调用仍需验收。

## 目标能力

MOSS 应支持以下视觉场景：

- 用户说“看看这个”“这是什么”“前面有什么”。
- Agent 判断当前任务需要视觉补充。
- 工具调用需要拍照描述。
- 短时观察一个物体或场景变化。

默认不持续上传视频。普通聊天、解释、工具调用不应自动打开摄像头。

## 目标流程

```text
用户语音
  -> STT 文本
  -> vision_trigger 判断是否需要视觉
  -> camera 抓帧
  -> image_preprocess 压缩/缩放
  -> frame_selector 选择单帧或短 burst
  -> VLM provider
  -> 文本描述
  -> LLM 融合回答
  -> TTS 播放
```

## 文件职责

| 文件 | 目标职责 | 当前状态 |
| --- | --- | --- |
| `moss/vision/camera.py` | fake/opencv 单帧抓取 | 已实现 |
| `moss/vision/frame_selector.py` | 单帧选择，控制上传数量 | 已实现 |
| `moss/vision/image_preprocess.py` | copy/pillow 图像处理和大小限制 | 已实现 |
| `moss/vision/vlm.py` | fake/chat_completions VLM provider 封装 | 已实现 |
| `moss/vision/vision_trigger.py` | 判断文本是否需要视觉 | 已实现 |
| `scripts/check_camera.py` | 摄像头自检脚本 | 已实现 |

## 触发策略

第一版建议用简单规则，不要一开始引入复杂 Agent：

- 包含“看”“看看”“这是什么”“前面”“摄像头”“拍一下”等关键词。
- 用户明确要求视觉时触发。
- 非明确请求时默认不触发。

第二版再交给 Agent planner 判断是否需要视觉。

## 图像上传策略

| 模式 | 行为 | 场景 |
| --- | --- | --- |
| 看一眼 | 上传 1 张图 | 用户问“这是什么”。 |
| 短时观察 | 上传 4-8 帧 | 用户问“看一下它有没有变化”。 |
| 不上传 | 只文本回答 | 普通聊天和无需视觉的任务。 |

图像必须先压缩或缩放，避免成本和延迟失控。
真实摄像头抓到的原始 PNG 可能很大，建议配置 `image_preprocess.backend: "pillow"`，输出 JPEG 后再交给 VLM。

## 隐私和成本原则

- 不常开上传。
- 不保存无必要图片。
- 缓存图片应放在 `data/cache/image/`。
- 日志中记录是否使用视觉，但不要默认保存图像内容。
- 用户应能通过配置关闭视觉。

## v0.3 实现顺序

1. 在 `configs/vision.yaml` 中把 `camera.backend` 从 `fake` 改成 `opencv`。
2. 运行 `python scripts/check_camera.py` 验证真实摄像头。
3. 把 `vlm.backend` 配置为 `chat_completions` 并设置 API key env。
4. 启用 `configs/agent.yaml` 中的 `agent.enabled`，通过 `camera_describe` 工具接入主链路。

## 验收标准

- 开发机和 Orange Pi 都能抓图。
- 图片大小受控。
- VLM 调用失败不会中断语音主链路。
- “看看这个”类指令能得到和图像相关的回答。
- 没有视觉请求时不会上传图片。

## 测试建议

- 单元测试使用本地 sample image，不依赖真实摄像头。
- 摄像头用 smoke script 验证。
- VLM provider 用 fake response 测试。
- 图像预处理测试尺寸、格式、文件大小。
