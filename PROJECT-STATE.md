# Agent Runtime v1.2.0 · 本地候选版

来源 main 7016b1d96af3904e4db1d671557a06a282410121673d298ce69ed6fa0506a7e8。看板操作见 BOARD.md。全局命令、按需建卡、任务卡 v3、审批边界保持不变。应用源码由 v1.1.0 验收包导出，文档与许可从当前 main 更新。正式发布和新版本系统安装须另行确认。以下为历史基线。

# Agent Runtime v1.1.0 · 项目交接

**2026-12-19 已结项。** Windows 系统级部署和普通权限实机验收已完成。[正式发布](https://github.com/Saurono/agent-runtime/releases/tag/v1.1.0) 对应提交 `2955e2384f481326a31a2f9f4fe71bccf6192b49e9dadf7eb632dd96c83603fb`。之后的文档修订保留在 main，未改动原标签或附件。

## 后续模型从这里开始

1. 核对仓库身份 `Saurono/agent-runtime`、分支、提交和未提交改动。阅读 [README](README.md)、[更新维护手册](MAINTENANCE.md)、[变更记录](CHANGELOG.md) 和目标模块测试。不要依赖历史聊天。
2. 运行时跨项目全局使用。Agent 自动判断，简单任务直接完成。已有任务卡先读目标项目自己的批次状态。任务卡 v3、审批边界与独立复核保持不变。
3. Windows 为系统安装与实机验收平台，Linux 验证 Python 路径。后续不安排 macOS 工作。新需求单独立项，未指定时不自动升版或发布。

## 可核查的基线

- Windows Python 3.13.17、SQLite 3.50.4，52 项测试通过。机器 PATH 和普通权限调用已验证。Linux Python 3.12.16、3.13.5 分别通过 52 项。演示为 49 项保存、4 项待核、release=false。
- Release 附件为 Setup.zip、pyz 和 SHA256SUMS。三项已读回核对。pyz SHA-256 为 `95815fcdc9b600a6170d6db8d03c250825dcd0e99cc56ebf22aadf9e5276344b`。
- 已知限制：嵌套 Codex 沙箱曾报错误 87，直接执行正常。Windows 与 Linux ZIP 平台标志不同。当时未取得该提交的 Actions 运行记录，手动测试不代表 CI 状态。Python 3.15 前需处理 src/tc.py 的 is_reserved 弃用提示。
- 下一次发版前核对安装包包装脚本是否已纳入版本控制。不要用真实任务、凭据或个人绝对路径作样本。
