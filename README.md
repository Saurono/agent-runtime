# 知械造境 · Agent Runtime 1.1.0
[部署与验收](DEPLOYMENT.md) · [维护与回滚](MAINTENANCE.md) · [变更记录](CHANGELOG.md)

先在源码根目录运行 python -B build.py，再在该目录试运行。旧 release 目录中的 v1.0.0 不会自动升级。Windows 全用户安装见部署指南。

任务卡 v3 的本地运行工具。给 Agent 一个目标，先核对现状、分解成可独立验收的卡，把固定检查交给程序。运行记录保存在本机 SQLite。你可以只用命令行，也可以让支持 Skill 或 MCP 的客户端接入。Python 3.11 或以上，无须安装第三方 Python 包、Rust 或模型密钥。

## 先试运行

在发布文件所在目录打开 PowerShell。以下命令使用临时工作副本，不操作真实设备，不调用任何模型。

```powershell
$AR = (Resolve-Path .\AgentRuntime-1.1.0.pyz).Path
python -B $AR doctor
python -B $AR demo
```

预期读回 49、差额 4、release 为 false。A1 核对和 A2 报告完成，A3 留给人工。演示用一个脚本模拟了两个角色。请勿把这次模拟当成独立验收或工程放行。

## 给 Agent 使用

在已安装的项目里直接说下面这段话。不会识别 Skill 的客户端，也可以读取安装目录下的 SKILL.md，或使用后面的 MCP 接入方式。

```text
用 $run-taskcards 推进本项目。先读取当前状态和有效约束，核对已验成果，
只处理剩余差额。能本地核验就直接核验。正式写入或外部动作按原审批权限执行。
每次给我合格交付、证据、剩余卡点和实际消耗。无独立复核时保持待复验。
```

**给另一个项目安装**。先将 PowerShell 的当前目录切到目标项目，保留前面设置的绝对路径变量 $AR。以下命令只新建该项目里的 .agents/skills/run-taskcards，若目录存在就拒绝覆盖。不会改用户全局设置或自动联网。已经安装的项目不用重复执行。

```powershell
python -B $AR install .
```

客户端是否自动发现项目 Skill 取决于它的加载机制。支持直接指定路径时可引用该项目下的 .agents/skills/run-taskcards/SKILL.md。迁移或卸载前先备份各批次。只移走当前项目安装的 run-taskcards 目录即可停用该项目副本，不涉及数据库。

## 从新批次开始

可在空闲目录完成下列练习。new 默认使用只读示例，不复用旧工程。trial 已存在就换一个新目录名。

```powershell
python -B $AR new trial
$P = (Resolve-Path .\trial\plan.json).Path
python -B $AR task $P lint
python -B $AR task $P init
python -B $AR brief $P
```

操作真实任务时，先让主控按示例编制独立的 JSON 计划。使用 `python -B $AR new batch-01 --template .\my-plan.json` 创建目录，把必要输入的副本放在 work 中，然后 lint 和 init。不要直接把正式仓库作为 work。初始化后，计划或源材料改变应开新批次并保留旧库，不能用重建数据库擦除失败历史。

| 文件 | 用途 |
|---|---|
| plan.json | 确定本批目标、版本、权限、依赖、验收口径与预算 |
| work/ | 仅放本批所需的输入和产物。使用相对文件路径，不放链接、凭据、缓存或整个仓库 |
| state.sqlite3 | 每批一个。当前状态、输出摘要、运行号与事件记录。主控保管 |
| proof.json | 有人工判断项时由复核者写在 work 外。记录独立判断和证据路径 |

### 计划怎么写

导出源码后参照 src/examples/plan.json 和 src/plan.schema.json。命令 `python -B $AR schema` 也能直接输出结构。lint 还会查环、缺依赖、多写者、重复断言和越界路径。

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
python -B $AR task $P auto A1 --actor checker
# 主控独立读回并确认后，用实际运行号替换 RUN_A1
python -B $AR task $P verify RUN_A1 --actor lead
# 下一张执行卡
python -B $AR task $P claim A2 --actor worker
```

执行者按返回卡片中的约束修改 work 下的指定文件，完成后运行 `python -B $AR task $P submit RUN_A2 --actor worker`。如有可信计量，可以附加 --tokens 加本次实际值。收到 review 后等待主控。主控重新检查版本、文件、测试和反例。如有 review 条目，按本次实际数据创建 proof.json，不能直接使用以下示意值。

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

使用 `python -B $AR task $P verify RUN_A2 --actor lead --proof .\trial\proof.json`。复核中发现异常，用 reject 记录原因和证据。审批与验收分离，外部操作没有自动放行入口。

| 需要做什么 | 接在 python -B $AR task $P 后的命令 |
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
python -B $AR config $P --role worker --actor worker1
python -B $AR config $P --role lead --actor lead
python -B $AR config $P --role viewer --actor observer
```

- viewer 只查看队列。worker 可自动核对、领卡、取本卡、提交或停止自身执行。lead 可检查、复验、退回、补录、停止或批准重试。
- 服务只在标准输入输出上传输 JSON-RPC。使用 initialize、notifications/initialized、tools/list 和 tools/call。实际操作文件需客户端另有受限的工作副本权限。服务不运行卡内 shell 命令，也不会启动额外模型。
- 角色是宿主声明，不能代替身份鉴权。需要强隔离时，主控独占计划、数据库和客户端配置，执行者仅得到白名单文件权限。快照核验能发现前后内容差异，无法防止宿主范围外的写入或识别已恢复的瞬时越界。
- 协议依据见 [MCP 生命周期](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)、[工具](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) 与 [传输](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)。

## 减少输入与核算成本

```powershell
python -B $AR focus .\trial\plan.json --match release --limit 4
python -B $AR focus .\旧卡目录 --scan capture
python -B $AR meter usage .\本次执行.events.jsonl
python -B $AR meter deepseek .\单次用量.json
python -B $AR meter compare .\配对实验.jsonl
```

旧卡扫描方式有 capture、zhixie、dispatch，只提示结构缺口，不自动迁移权限。命中行包含行号、起始列、原始长度和摘录。clipped 或 next 表示仍有信息需要定位。计量细则见 MEASURE.md。缓存输入已计入总输入。缺测标未知，不能用父会话累计值填补。启用 token 上限时，未计量的执行会暂停新卡，已完成产物仍能复核。工具不代替模型服务的配额守卫，也不主动终止运行中的任务。

## 导出源码与复测

```powershell
python -B $AR unpack RuntimeSource
Set-Location -LiteralPath .\RuntimeSource
python -B src/runtime.py doctor
python -B src/runtime.py bench
$env:PYTHONPATH = (Resolve-Path .\src).Path
python -B -m unittest discover -s tests -v
```

单文件独立运行时默认用 Python。导出完整版和项目 Skill 随附 Windows x64 Rust 筛选模块。仅在平台、文件摘要、编码和行密度合适时启用。中文和超长行回退到 Python。可设置 AR_PURE_PYTHON=1 禁用。重新编译用 native/compile.ps1。若新构建摘要改变，审核后同步更新 accelerate.py 的预期摘要。使用 build.py 可重新打包，源文件与项目 Skill 副本不一致时拒绝构建。

验收记录见 reports/acceptance.md 与 reports/benchmark.json。所有性能数字只对相应测试用例有效。
