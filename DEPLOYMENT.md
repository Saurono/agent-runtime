# Windows 全用户安装 · 1.2.0

已完成全用户安装后，直接在任意目录使用 `agent-runtime`。由 Agent 按任务需要自动判断是否启用任务卡，简单任务直接完成。用户级规则接入和安装包用法见 [README](README.md)。

## 从 1.1.0 升级

先停止使用中的 MCP 和看板，备份批次及本地配置。解压到可信的本机目录。无需提权即可使用 Board.cmd、Demo.cmd 和 Runtime.cmd。需要全用户安装时普通用户运行 Install.cmd，确认系统提权。该入口使用 Program Files 下的 Python313。保留旧版目录，新版入口优先于旧版。重新登录后检查 Get-Command agent-runtime -All 与 agent-runtime --version。旧 MCP 和 Skill 需分别更新。回滚时卸载新版并恢复原客户端配置，不删除任务数据。详见 BOARD.md。

## 从源码构建并安装

使用 Program Files 下安装的全用户 Python 3.11+，解释器路径需为 ASCII。先在普通 PowerShell 的可信源码根目录执行，遇到错误立即停止。

```powershell
$env:PYTHONPATH = (Resolve-Path .\src).Path
python -B -m unittest discover -s tests -v
if ($LASTEXITCODE) { throw 'Tests failed' }
python -B build.py
if ($LASTEXITCODE) { throw 'Build failed' }
Get-FileHash .\AgentRuntime-1.2.0.pyz -Algorithm SHA256
```

记录构建摘要。停止旧 MCP，按维护指南备份批次。将已审查的 windows_install.py 与新 pyz 放到仅管理员可写的暂存目录，在该目录用管理员 PowerShell 执行。下面的解释器路径按实际安装调整。

```powershell
$py = 'C:\Program Files\Python313\python.exe'
& $py -I -B .\windows_install.py --sha256 (Read-Host '输入构建时记录的 SHA256')
```

安装器拒绝覆盖已有目录，在 Program Files 下创建 AgentRuntime-1.2.0，验证 doctor 和 demo 后在旧版入口前注册机器 Path。无常驻服务。注销重登后用普通账户运行 Get-Command agent-runtime、agent-runtime --version、agent-runtime doctor 和 agent-runtime demo，确认命中新版、版本 1.2.0、ready 为 true，演示结果见下文。批次继续放在各用户有写权限的位置。现有客户端需要重新生成配置并重连。

回滚时停止相关进程。使用安装包的用户应进入原解压目录，使用源码的用户应进入安装脚本所在目录。以管理员身份将 `$py` 设为安装时的全用户解释器路径，运行 `& $py -I -B .\windows_install.py --uninstall`，注销重登，恢复旧 MCP 配置。保留原解释器直到卸载完成。卸载不清理任何批次。

## 选择运行方式

在已解压的源码根目录执行下列 PowerShell 命令。Python 3.11 或以上即可。只需跑任务时使用本次构建的同版本单文件，开发时使用 src/runtime.py。Windows x64 的可选 Rust 模块只在相应文件存在、摘要匹配且输入适合时加载。设置环境变量 AR_PURE_PYTHON=1 可禁用。Linux 使用 Python 路径。

```powershell
$AR = (Resolve-Path .\AgentRuntime-1.2.0.pyz).Path
python -B $AR doctor
python -B $AR demo
```

确认 ready 为 true。演示应显示 49 项已保存、4 项待核、release 为 false，A3 等人工处理。演示不访问外部模型。Linux 自行构建后用 python3 运行相同命令。

## 可选：为需要任务卡的批次配置 MCP

1. 运行时全局共用，批次按项目隔离。已有批次先执行 `agent-runtime brief <计划路径>`，不重复初始化。
2. 以下路径为示例。批次目录必须是新目录，放在仓库外。首次练习使用内置样本，真实工作使用 new 加 --template 和经审核的计划路径，在 init 前将最小必要输入复制到 work。
3. 每个 MCP 客户端仅配置一个受托角色。把 config 输出的对应条目合并到该客户端的 stdio 服务器配置，保留其余条目。配置记录本机绝对路径，不要提交到仓库。

```powershell
$B = Join-Path $HOME 'AgentBatches\trial-01'
agent-runtime new $B
$P = Join-Path $B 'plan.json'
agent-runtime task $P lint
agent-runtime task $P init
agent-runtime brief $P
agent-runtime config $P --role worker --actor worker1
agent-runtime config $P --role lead --actor lead1
```

重连后用 card_queue 应看到 A1。worker 执行 card_auto，lead 读回数据后用 card_verify 复核。A2 应随之解锁。需要显式引用用户级规则时，可指定 `$HOME\.agents\skills\run-taskcards\SKILL.md`。程序不提供远程身份鉴权，角色字符串无法替代文件权限。将正式工程与工作副本隔离，限制执行端接触主控配置。

## 升级、回滚与卸载

暂停新卡，等在跑进程退出，停止该批 MCP 实例。按维护指南备份。把新版和旧版放在不同目录，先用新版跑 doctor、demo 和全新试点。升级项目 Skill 前把旧目录移到扫描路径外备存，再安装新版。核对 MCP 命令路径后重连。若行为异常，停掉新版，恢复旧 Skill、命令路径和同一备份时点的完整批次。不要混用不同版本的库文件和产物。仅停用某个项目时移除对应客户端条目及可选的项目 Skill，保留批次、证据和其他项目共用的全局配置。全用户卸载见上文。
