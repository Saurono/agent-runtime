# Agent Runtime 维护手册

## 改动入口

| 模块 | 首选修改位置 | 必查回归 |
|---|---|---|
| 计划和调度 | src/tc.py 与 src/plan.schema.json | 依赖环、过期回执、重复领卡、未授权写入 |
| MCP 与命令行 | src/server.py、runtime.py、storage.py | 角色隔离、错误帧、中文路径、旧客户端 |
| 用量 | src/meter.py 和 MEASURE.md | 缺测、缓存、重连、失败成本 |
| 检索 | src/focus.py、accelerate.py、native/lines.rs | 中文、换行、截断和两种实现输出一致 |
| 交给 Agent 的规则 | .agents/skills/run-taskcards 下的 SKILL.md 和 references | 独立角色复验、停止条件、反例、权限 |

## 每次变更

从 main 建短分支。先补可复现失败的测试，再修复。src 是程序主副本。把变动的对应文件同步到 .agents/skills/run-taskcards/scripts，入口 __main__.py 除外。build.py 会拒绝两份内容漂移。不要提交实际任务、账号资料、绝对路径配置或历史事件。

```powershell
$env:PYTHONPATH = (Resolve-Path .\src).Path
python -B -m unittest discover -s tests -v
python -B build.py --out candidate.pyz
python -B candidate.pyz demo
python -B candidate.pyz unpack staging-new
python -B staging-new/src/runtime.py bench
git diff --check
git status --short
```

每次使用未占用的候选文件和目录。任何失败都应先定位再继续。新增功能时更新对应测试、使用说明和版本记录。模板会在推送和 PR 上测试 Windows 与 Linux 的 Python 3.11、3.12。合并前看远端实际结果。对 Rust 修改在 Windows x64 上从独立 PowerShell 进程执行 native/compile.ps1。审查源码和新 DLL 后，核对 src/accelerate.py 的 DIGEST 与脚本副本，更新项目 Skill 的 native/ar_lines.dll，并确认 doctor 实际启用了 Rust。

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
