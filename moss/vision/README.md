# vision 视觉模块

`moss/vision/` 是按需视觉能力模块。当前已经实现 fake 可复现路径、OpenCV 摄像头 backend、图片预处理、VLM provider 封装和关键词触发；真实摄像头/VLM 仍需要在目标机器上验收。

## 目标能力

- 打开 USB UVC 摄像头。
- 按需抓取单帧或短时多帧。
- 对图片缩放、压缩、格式转换。
- 调用 VLM provider。
- 根据用户文本判断是否需要视觉。

## 文件说明

| 文件 | 目标职责 | 当前状态 |
| --- | --- | --- |
| `camera.py` | fake / opencv 单帧抓取 | 可用 |
| `frame_selector.py` | 单帧选择 | 可用 |
| `image_preprocess.py` | copy / pillow 图片处理 | 可用 |
| `vlm.py` | fake / chat_completions VLM provider | 可用 |
| `vision_trigger.py` | 关键词视觉触发 | 可用 |

## 设计原则

- 默认不常开视频。
- 默认不上传图片。
- 只有明确视觉需求才抓帧。
- 图片缓存放在 `data/cache/image/`。
- 真实摄像头建议使用 `image_preprocess.backend: "pillow"`，避免原始 PNG 过大。
- VLM 失败不能破坏主语音链路。

## 近期任务

1. 在开发机和 Orange Pi 上用 `scripts/check_camera.py` 验证 opencv backend。
2. 配置真实 VLM provider 并验证失败降级。
3. 根据真实口语补充触发关键词。
