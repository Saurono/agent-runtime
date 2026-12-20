# 知械造境 · Agent Runtime 1.2.0
[部署与验收](DEPLOYMENT.md) · [项目更新维护手册](MAINTENANCE.md) · [项目状态与交接](PROJECT-STATE.md) · [变更记录](CHANGELOG.md)

[开源许可](LICENSE) · `GPL-3.0-only`

## 本地网页看板

双击 Board.cmd 或运行 `agent-runtime board serve --codex` 打开三栏看板。支持并行任务、脚本状态、Token 曲线、Codex 额度快照和人工审批。请保密完整链接。按项目、阶段、任务逐级查看执行卡。首次使用可先运行 `agent-runtime board serve --demo`。见 [登记与接续示例](BOARD.md)。

## 项目介绍

Agent Runtime 是「知械造境」为 AI Agent 开发的本地任务运行工具。它把复杂任务的计划、执行记录和验收证据保存在本机，让不同会话、模型或操作者能接着上一次的进度工作。适用于工程研发、批量核验和需要人工审批的自动化流程。
——————填补了AI不能劳务派遣的空白

例如，工程师安排 Agent 核对 53 条设备记录。第一次处理了 49 条，复核者需要知道哪些结果有证据、还有多少条待核、能否放行。Agent Runtime 用任务卡记录依赖和验收条件，用 SQLite 保存每次执行的状态。换一个 Agent 接手时，先读取批次摘要，再处理剩余工作。涉及外部操作的任务卡会停下等待人工处理。

| 使用场景 | 运行时提供的能力 |
|---|---|
| 中断后继续 | 读取已完成项、待复核项和阻塞原因，避免从头执行 |
| 多个 Agent 协作 | 通过命令行或 MCP 分配角色，区分执行者与复核者 |
| 核对交付质量 | 检查文件与结构化数据，记录证据和退回原因 |
| 评估使用成本 | 根据已有用量记录核算消耗。缺少数据时标为未知 |

运行时不包含模型服务。可直接使用命令行，也可让支持 Skill 或 MCP 的客户端接入。任务卡按需启用，日常问答和简单修改直接完成。

## 全局使用

**Agent Runtime 默认全局使用。** Windows 全用户安装一次后，每个项目都能直接调用 `agent-runtime`。平时直接告诉 Agent 要完成什么，由 Agent 根据任务自动判断是否使用任务卡。无需逐项目安装，也无需每次指定 `$run-taskcards`。

仅显式启动 board 时提供本地网页。运行时不会常驻后台、自动扫描所有项目或主动调用模型。工具版本为 1.2.0，任务卡计划协议仍为 v3。

## 什么时候使用任务卡

| 任务 | 默认处理方式 |
|---|---|
| 解释报错、查一个参数、修改一处文案 | 直接完成，不建卡、不初始化批次 |
| 跨步骤交付、批量核验、多个 Agent 交接、需要断点恢复或独立复验 | 使用任务卡。先查已有批次，能接续就不重复建卡 |
| 用户明确要求按卡推进 | 按要求使用任务卡，遵守项目已有约束 |

例如，同一个项目里，“解释这条测试失败信息”可以直接回答。“接着上次的进度，修复失败项并逐项复验”则先读取批次状态，只处理剩余项。无论是否用卡，关键操作仍按原有权限和审批规则执行。

## Windows 快速开始

1. 已能运行 `agent-runtime` 的用户直接使用。首次安装使用随附的 `AgentRuntime-1.2.0-Setup.zip`，核对校验值后解压。安装包使用全用户 Python 3.13（`C:\Program Files\Python313\python.exe`）。以普通用户运行 `Install.cmd`，按提示确认提权。源码部署和单文件用法见[部署指南](DEPLOYMENT.md)。
2. 注销并重新登录后，在任意目录打开 PowerShell 验证。演示使用临时工作副本，不调用模型或真实设备。

```powershell
agent-runtime --version
agent-runtime doctor
agent-runtime demo
```

预期版本为 1.2.0，`ready` 为 true。演示保存 49 项、剩余 4 项，`release` 为 false，A3 等待人工处理。演示模拟了两个角色，不能作为工程放行依据。

## 让 Agent 跨项目自动判断

自动判断由 Agent 根据已加载的规则完成。系统安装提供全局命令，客户端如何加载规则取决于其配置。已有全局任务卡规则的客户端沿用现有配置即可。

支持用户级 Skill 的客户端可在当前用户下接入一次。以下命令将规则放到 `$HOME\.agents\skills\run-taskcards`，已有目录不会被覆盖。按客户端要求重新加载。

```powershell
agent-runtime install $HOME
```

也可以在客户端的全局指令中写明：

> 简单任务直接完成。需要拆分验收、批量核验、断点接续或跨 Agent 交接时，自动使用 run-taskcards。先核对当前项目和已有进度，保留人工审批边界。

仅在需要随仓库分发独立规则时，才在项目根目录执行 `agent-runtime install .`。该命令只复制项目 Skill。各项目的计划、SQLite 状态与证据分别存放，不放进全局安装目录。

## 日常使用与故障定位

| 场景 | 操作 |
|---|---|
| 换项目或继续旧批次 | 切到对应工作目录，先用 `agent-runtime brief .\trial\plan.json` 核对进度。替换为实际计划路径，避免重复初始化 |
| 找不到命令或版本不对 | 运行 `Get-Command agent-runtime -All`。Windows 全用户安装默认命中 `C:\Program Files\AgentRuntime-1.2.0\agent-runtime.cmd`。刷新登录环境并检查旧入口 |
| 命令可用但 Agent 没有接续任务 | 检查客户端加载的全局规则、项目约束与批次路径。MCP 服务按计划和角色绑定，换批次后更新配置 |
| 只需单文件或使用 Linux | 使用同版本 pyz。用 Python 3.11+ 执行 `python3 -B AgentRuntime-1.2.0.pyz doctor`，其他子命令同理。仓库 `release/` 保留旧版文件 |
| 升级、回滚或卸载 | 先停止写入并备份整个批次，按[部署指南](DEPLOYMENT.md)操作。系统程序、用户 Skill 和各批次数据分开维护 |

## 需要任务卡时再创建批次

可在空闲目录完成下列练习。new 默认使用只读示例，不复用旧工程。trial 已存在就换一个新目录名。

```powershell
agent-runtime new trial
$P = (Resolve-Path .\trial\plan.json).Path
agent-runtime task $P lint
agent-runtime task $P init
agent-runtime brief $P
```

操作真实任务时，先让主控按示例编制独立的 JSON 计划。使用 `agent-runtime new batch-01 --template .\my-plan.json` 创建目录，把必要输入的副本放在 work 中，然后 lint 和 init。不要直接把正式仓库作为 work。初始化后，计划或源材料改变应开新批次并保留旧库，不能用重建数据库擦除失败历史。

| 文件 | 用途 |
|---|---|
| plan.json | 确定本批目标、版本、权限、依赖、验收口径与预算 |
| work/ | 仅放本批所需的输入和产物。使用相对文件路径，不放链接、凭据、缓存或整个仓库 |
| state.sqlite3 | 每批一个。当前状态、输出摘要、运行号与事件记录。主控保管 |
| proof.json | 有人工判断项时由复核者写在 work 外。记录独立判断和证据路径 |

### 计划怎么写

导出源码后参照 src/examples/plan.json 和 src/plan.schema.json。命令 `agent-runtime schema` 也能直接输出结构。lint 还会查环、缺依赖、多写者、重复断言和越界路径。

| 字段 | 约定 |
|---|---|
| version / project | 固定协议版本 3。项目用英文字母或数字开头的短标识 |
| parallel / rules | 1 至 3，建议从 1 开始。rules 写明确的禁止事项和本批约束 |
| budget | 可选。如 {"tokens":120000,"seconds":1800}。数值为示例。按本批累计，仅阻止继续发卡 |
| cards | 至少一张。每张卡填 id、mode、goal、need、read、write、locks、tries、checks、review |
| mode | check 做确定性核对，work 交付文件，external 只等待人工，不会执行 |
| goal / need | 写清交付、可能错的假设、反例、回退办法。need 为依赖卡号列表 |
| read / write | 文件相对 work 的精确路径。已有文件要修改时仅列 write，不接受通配符。不同卡的输出各用单独版本 |
| locks / tries | 用小写标识符列独占设备、窗口、缓存等。最多尝试 1 至 3 次，不能无变化重跑 |
| checks / review | 每个输出至少一个检查。review 列独立验收项。只读检查也要逐条给明确预期 |

文件验收示例可按需选择。min_bytes 仅能证明文件达到字节数，必须搭配非空 review。代码运行、报告真实性、图像质量、物理尺寸等仍须有独立证据。

```json
[
  {"file":"result.json","ptr":"/release","eq":false},
  {"file":"result.txt","text":"PASS\n"},
  {"file":"draft.pdf","min_bytes":1}
]
```

### 领卡和验收

主控用 brief 获取交接摘要。执行者根据 mode 选择 auto 或 claim。下面给出示例 A1 交接。两名真实操作者应分别执行自己那部分。不要用改名方式绕过验收。

```powershell
# 执行者
agent-runtime task $P auto A1 --actor checker
# 主控独立读回并确认后，用实际运行号替换 RUN_A1
agent-runtime task $P verify RUN_A1 --actor lead
# 下一张执行卡
agent-runtime task $P claim A2 --actor worker
```

执行者按返回卡片中的约束修改 work 下的指定文件，完成后运行 `agent-runtime task $P submit RUN_A2 --actor worker`。如有可信计量，可以附加 --tokens 加本次实际值。收到 review 后等待主控。主控重新检查版本、文件、测试和反例。如有 review 条目，按本次实际数据创建 proof.json，不能直接使用以下示意值。

```json
{
  "run": "本次运行号",
  "digest": "本次提交的摘要",
  "reviewer": "lead",
  "results": {
    "用原始三页读回重新求和并核对 53 的差额": {
      "pass": true,
      "evidence": "演示示意。readback.json 三页 20+21+8=49，53-49=4。"
    }
  }
}
```

使用 `agent-runtime task $P verify RUN_A2 --actor lead --proof .\trial\proof.json`。复核中发现异常，用 reject 记录原因和证据。审批与验收分离，外部操作没有自动放行入口。

| 需要做什么 | 接在 agent-runtime task $P 后的命令 |
|---|---|
| 确认旧进程已停后留断点 | stop RUN --actor worker --reason interrupted --note 已保存部分结果 |
| 主控退回 | reject RUN --actor lead --reason quality --note 实际异常 |
| 有新措施后恢复 | retry ID --actor lead --delta 纠正措施 |
| 补记可信消耗 | account RUN --actor lead --tokens 实际数字 --note 来源 |
| 查看状态和记录 | status 或 history |

停机分类包含 contract、environment、quota、mismatch、scope、quality、interrupted、approval。额度和越界冻结整批。先由管理员核对现场，不要自行重发规避冻结。退出码 2 表示调用错误或拒绝，3 表示阻塞、冻结或扫描异常。计量工具缺测返回 1。即使为 0 也要读状态，未交付不算合格。

## MCP 接入

批次初始化后生成单个角色的客户端配置片段。把返回内容交给对应的客户端，不要把主控权限交给执行者。每个实例绑定唯一计划、角色和身份。客户端格式不同时，使用其本地 stdio 配置中的 command 和 args。config 仅输出文本，不修改其他软件的配置。

```powershell
agent-runtime config $P --role worker --actor worker1
agent-runtime config $P --role lead --actor lead
agent-runtime config $P --role viewer --actor observer
```

- viewer 只查看队列。worker 可自动核对、领卡、取本卡、提交或停止自身执行。lead 可检查、复验、退回、补录、停止或批准重试。
- 服务只在标准输入输出上传输 JSON-RPC。使用 initialize、notifications/initialized、tools/list 和 tools/call。实际操作文件需客户端另有受限的工作副本权限。服务不运行卡内 shell 命令，也不会启动额外模型。
- 角色是宿主声明，不能代替身份鉴权。需要强隔离时，主控独占计划、数据库和客户端配置，执行者仅得到白名单文件权限。快照核验能发现前后内容差异，无法防止宿主范围外的写入或识别已恢复的瞬时越界。
- 协议依据见 [MCP 生命周期](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)、[工具](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) 与 [传输](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)。

## 减少输入与核算成本

```powershell
agent-runtime focus .\trial\plan.json --match release --limit 4
agent-runtime focus .\旧卡目录 --scan capture
agent-runtime meter usage .\本次执行.events.jsonl
agent-runtime meter deepseek .\单次用量.json
agent-runtime meter compare .\配对实验.jsonl
```

旧卡扫描方式有 capture、zhixie、dispatch，只提示结构缺口，不自动迁移权限。命中行包含行号、起始列、原始长度和摘录。clipped 或 next 表示仍有信息需要定位。计量细则见 MEASURE.md。缓存输入已计入总输入。缺测标未知，不能用父会话累计值填补。启用 token 上限时，未计量的执行会暂停新卡，已完成产物仍能复核。工具不代替模型服务的配额守卫，也不主动终止运行中的任务。

## 导出源码与复测

```powershell
agent-runtime unpack RuntimeSource
Set-Location -LiteralPath .\RuntimeSource
python -B src/runtime.py doctor
python -B src/runtime.py bench
$env:PYTHONPATH = (Resolve-Path .\src).Path
python -B -m unittest discover -s tests -v
```

单文件独立运行时默认用 Python。导出完整版和项目 Skill 随附 Windows x64 Rust 筛选模块。仅在平台、文件摘要、编码和行密度合适时启用。中文和超长行回退到 Python。可设置 AR_PURE_PYTHON=1 禁用。重新编译用 native/compile.ps1。若新构建摘要改变，审核后同步更新 accelerate.py 的预期摘要。使用 build.py 可重新打包，源文件与项目 Skill 副本不一致时拒绝构建。

## 更新与维护

新维护者从 [项目状态与交接](PROJECT-STATE.md) 开始，再按 [项目更新维护手册](MAINTENANCE.md) 定位模块、同步 Skill、运行回归、构建、发布或回滚。计量口径见 [MEASURE.md](MEASURE.md)。历史报告 [acceptance.md](reports/acceptance.md) 和 [benchmark.json](reports/benchmark.json) 仅代表各自测试时的结果。

已发布的 pyz 内文档随版本固定，解包后可能缺少维护手册。请查阅 [GitHub 主分支维护手册](https://github.com/Saurono/agent-runtime/blob/main/MAINTENANCE.md) 获取最新交接说明。


## 开源许可

Copyright © 2026 Saurono and Agent Runtime contributors.

Agent Runtime 仅按 [GNU 通用公共许可证第 3 版](LICENSE)（`GPL-3.0-only`）授权。允许商业使用。分发受协议覆盖的修改版时，须遵守 GPL v3 的授权和对应源码提供要求。第三方组件保留各自的许可及声明。

本次变更不撤销此前已经授予的权利。历史版本请核对相应提交及发行文件的授权说明。
