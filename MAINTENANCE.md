# Agent Runtime 项目更新维护手册

## 接手检查

先读 [项目状态](PROJECT-STATE.md)、[使用说明](README.md)、[部署指南](DEPLOYMENT.md) 和 [变更记录](CHANGELOG.md)。新模型接手时以仓库、发行附件与实测为准。遇到冲突先确认维护的是哪一份副本。

```powershell
git rev-parse --show-toplevel
git status --short --branch
git log -1 --oneline
git remote
Get-Command agent-runtime -All
agent-runtime --version
agent-runtime doctor
```

确认根目录与目标仓库一致，避免在包含多个项目的上级目录提交。无 Git 元数据的导出副本只能用于复测。保留他人未提交的改动，显式暂存本次文件，检查 `git diff --cached`。故障复现记录应包含版本、最小输入、预期、实际结果与退出码。

## 必须保持的行为

- 全局命令跨项目复用，客户端按已加载规则自动决定是否用卡。用“解释报错”和“恢复上次批量验收”分别测试不建卡与接续路径。用户级 Skill 安装一次，项目级副本仅按需创建。
- 每批计划、工作副本、数据库和证据隔离。不得用降级验收、改名复核或清空数据库来消除阻塞。涉及正式文件和外部动作时检查本次授权，既往发布授权不自动延续。
- 维护 Windows 与 Linux。Windows 测系统安装、中文路径和普通用户权限；Linux 测单文件与源码。无需维护 macOS。

## 改动入口

| 模块 | 首选修改位置 | 必查回归 |
|---|---|---|
| 计划和调度 | src/tc.py 与 src/plan.schema.json | 依赖环、过期回执、重复领卡、未授权写入 |
| MCP 与命令行 | src/server.py、runtime.py、storage.py | 角色隔离、错误帧、中文路径、旧客户端 |
| 用量 | src/meter.py 和 MEASURE.md | 缺测、缓存、重连、失败成本 |
| 检索 | src/focus.py、accelerate.py、native/lines.rs | 中文、换行、截断和两种实现输出一致 |
| 交给 Agent 的规则 | .agents/skills/run-taskcards 下的 SKILL.md 和 references | 独立角色复验、停止条件、反例、权限 |
| Windows 安装 | windows_install.py、tests/test_windows_install.py | 安装前检查、处理 PATH、重装保护、卸载保留数据 |
| 打包与导出 | build.py、src/storage.py | 文件清单、导出路径、Skill 副本、解包重建 |

## 每次变更

从 main 建短分支。先补可复现失败的测试，再修复。src 是程序主副本。把变动的对应文件同步到 .agents/skills/run-taskcards/scripts，入口 __main__.py 除外。build.py 会拒绝两份内容漂移。不要提交实际任务、账号资料、绝对路径配置或历史事件。

```powershell
$env:PYTHONPATH = (Resolve-Path .\src).Path
python -B -m unittest discover -s tests -v
python -B build.py --out candidate.pyz
python -B candidate.pyz --version
python -B candidate.pyz doctor
python -B candidate.pyz demo
python -B candidate.pyz unpack staging-new
python -B staging-new/src/runtime.py bench
git diff --check
git status --short
```

逐行执行，非零退出先停查。使用明确的解释器，避免命中工程软件自带 Python。每次使用未占用的候选文件和目录。任何失败都应先定位再继续。新增功能时更新对应测试、使用说明和版本记录。模板会在推送和 PR 上测试 Windows 与 Linux 的 Python 3.11、3.12。合并前看远端实际结果。对 Rust 修改在 Windows x64 上从独立 PowerShell 进程执行 native/compile.ps1。审查源码和新 DLL 后，核对 src/accelerate.py 的 DIGEST 与脚本副本，更新项目 Skill 的 native/ar_lines.dll，并确认 doctor 实际启用了 Rust。

## 数据保护与故障定位

升级前、关键交付后做完整备份。暂停调度并关闭所有写入者，复制整个批次目录到受限位置。保存程序版本、目录原路径、计划和输出摘要。备份包含工作文件和事件，避免外发。恢复演练用临时副本。先对备份库运行只读完整性检查。

```powershell
# Run from the backup directory containing state.sqlite3
python -c "import sqlite3,sys,pathlib; c=sqlite3.connect(pathlib.Path(sys.argv[1]).resolve().as_uri()+'?mode=ro',uri=True); print(c.execute('pragma integrity_check').fetchall())" './state.sqlite3'
```

结果应只含 ok。数据库绑定工作副本绝对路径，正式恢复时先保留故障现场，再还原到原位置。用 brief 核对运行号、审批与阻塞，复验后才恢复派工。跨机迁移改用新批次，保留旧库供查证。

| 现象 | 处理 |
|---|---|
| 锁库或运行卡悬挂 | 核对持有进程，等退出后再 stop 并记录断点，不直接删除锁文件 |
| scope 冻结 | 比较原始快照与当前文件，保全差异，确认原因与授权后开新批次 |
| token 缺测 | 查独立运行记录，用 account 补一次并注明来源，不用父会话累计值 |
| MCP 无响应 | 检查解释器与计划绝对路径、初始化顺序、标准输出是否混入日志 |
| 安装拒绝覆盖 | 先核对项目身份，备份旧目录，避免误覆盖其他项目 |

## 版本与发布

补丁修复递增末位，向后兼容的功能递增次位，破坏性变更递增主版本并附迁移与回滚测试。运行时版本在 src/storage.py，任务卡协议号单独管理。发布前更新说明与 CHANGELOG，审查源码、锁定发布提交，检查自动化结果。仅对已验证的提交打新标签，构建一次并为实际发行文件生成 SHA-256。不要覆盖同名旧包或移动旧标签。若需撤回，说明影响范围并发布新补丁。不同平台的 ZIP 元数据和压缩实现可能不同，逐项核对内部载荷，不得把另一份包的摘要当作本次摘要。


## 升级与发版清单

1. **范围**。文档勘误只改 main 文档，保留原 Release。程序升级时同步 src/storage.py、Skill 的 scripts/storage.py、windows_install.py、tests/test_windows_install.py、README、DEPLOYMENT、CHANGELOG 与 PROJECT-STATE。检索旧版本号，保留历史记录。新增模块还要检查 build.py 的收录清单和 storage.export 的分发路径。
2. **兼容性**。用脱敏旧计划和新样本验证 lint、init、brief、认领、提交、独立验收、拒绝及断点恢复。检查旧客户端是否能连接。若修改 SQLite 结构或协议，记录旧版读取能力，先在完整副本验证迁移和恢复。无法无损降级时保留同一时点的数据备份。
3. **构建**。在干净的目标提交构建一次 pyz，核对版本后冻结该文件。Windows 安装包另需 Install.cmd、setup110.py、verify_windows.py、windows_install.py、README.txt 和同一份 pyz。v1.1.0 的包装脚本可从 [已发布 Setup.zip](https://github.com/Saurono/agent-runtime/releases/download/v1.1.0/AgentRuntime-1.1.0-Setup.zip) 找回，先与同页 SHA256SUMS 核对。build.py 单独运行只生成 pyz。下版将包装源码纳入审查，更新文件名、解释器路径、安装目录和校验值。先固定 pyz 和安装、验证脚本，再更新包装脚本中的摘要，最后生成 ZIP 与 SHA256SUMS。排除个人路径、凭据和工作数据。
4. **实机验收**。用普通账户验证机器 PATH、命令实际来源、解释器版本、已安装 pyz 摘要及 doctor。demo 预期 saved=49、remaining=4、release=false，A3 等人工。核对重复安装不覆盖、退出后可恢复、旧 MCP 路径和卸载流程。卸载演练在隔离测试机进行。记录通过、失败、未测和复现命令，分别注明 CI 与人工结果。
5. **发布**。经授权后将目标提交推送到目标仓库，核对远端提交和标签。先查已有 Release。已发布且标签和附件摘要吻合就结束；有差异则停止核对。新建草稿时指定已验证的提交，上传安装包、pyz 和 SHA256SUMS，读回比对后再正式发布。确认非草稿、非预发布、标签指向正确，记录链接与摘要。不要把本机发布助手或凭据打包。
6. **回滚**。暂停派工和 MCP，保全现场。按 [部署指南](DEPLOYMENT.md) 卸载问题版本，使用已验旧包、旧解释器和对应配置，必要时将完整备份还原到原路径。核对 doctor、brief、在途卡与待审批项后才恢复工作。

## 交接记录模板

每次升级后更新 PROJECT-STATE.md，保留旧版里程碑于 CHANGELOG.md。项目状态只写可复核的事实。

```text
版本 / 协议 / 分支 / 已验提交 / Release 链接
目标和不改动的边界
变动文件及原因 / 兼容性和数据迁移
环境 / 命令 / 预期 / 实测 / 证据位置
附件摘要 / 备份与回滚验证
已知限制 / 阻塞项 / 人工审批 / 下一步或结项
```


## 授权与分发检查

项目仅采用 `GPL-3.0-only`。根目录 LICENSE 保存 GPL v3 全文。更新时保留仅限第 3 版的授权范围。

- 接收外部代码前，确认贡献者有权按 GPL-3.0-only 贡献。检查依赖、二进制和复用材料的授权与归属，保留必要声明。
- 下次发布前检查 build.py 的收录清单、src/storage.py 的导出路径、Skill 副本及 Windows 打包脚本。随发行物附带 LICENSE 和版权声明，并按 GPL v3 提供相应版本的完整对应源码，验证解包结果以及第三方通知。
- v1.1.0 的原始标签和附件早于本次许可文件提交。不得假设旧包已内置新文件，也不要静默替换已验附件。


## v1.2.0 看板维护

src/board.py 管理本地索引、汇总和 HTTP，src/board_ui.py 内置页面。同步到 Skill scripts 后构建。tc.run 的 inspect 只读路径须维持 mode=ro 和计划摘要核对，不调用会写入冻结记录的 status。src/dashboard.py 管理脚本存活、用量与额度快照。保持审批版本检测和人工执行边界，禁止记录完整链接。测试 tests/test_dashboard.py、tests/test_board.py、tests/test_windows_install.py，并用 Python tests/board_smoke.py 候选.pyz 测本地 HTTP 和前端脚本（测试机需 Node 18+，使用最小 DOM，不能代替浏览器目视验收）。安装前核对升级后命令优先级，保留用户数据和原 Skill。新包装脚本见 packaging/。
