# vision 开发规则

## 原则

- 视觉必须按需触发。
- 图片上传前必须限制尺寸和大小。
- 摄像头访问要可 mock。
- provider 调用要可替换。
- 真实 VLM backend 使用 `chat_completions` 命名，表示协议，不表示模型厂商；旧 `openai_compatible` 只能作为兼容别名保留。
- VLM API key 只从环境变量读取，env var 名称来自 `configs/vision.yaml`。
- `vision` 模块不负责加载 `.env`；脚本或主入口必须在创建 VLM client 前加载。
- 失败时降级为文本回答。

## 禁止

- 不要实现常开视频上传。
- 不要默认保存大量图片。
- 不要在主循环里直接写摄像头细节。
- 不要让单元测试依赖真实摄像头。
- 不要在 VLM 异常、日志或测试输出里打印真实 API key。

## 验收

视觉改动后应验证：

- 本地 sample image 单元测试。
- 摄像头 smoke test。
- VLM fake response 测试。
- 图片大小和格式测试。
- 无视觉请求时不抓帧。
