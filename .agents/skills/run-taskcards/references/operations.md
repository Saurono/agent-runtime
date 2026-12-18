# 运行说明

以下 AR 指 python -B 加本 Skill 目录下 scripts/runtime.py 的绝对路径。Python 3.11+，路径有空格需引号。先运行 AR doctor 或 AR demo。演示是同一脚本模拟角色，不能当独立复验。

## 计划

使用独立批次目录。以 scripts/examples/plan.json 和 scripts/plan.schema.json 为例。主控先准备计划，再运行 AR new <新目录> --template <计划文件>。只把必要输入复制到新目录的 work。禁止直接用正式仓库作 work。下文 PLAN 代表批次内的 plan.json。

- version 固定 3。project 为 ASCII 短标识，parallel 默认建议 1，取 1–3，rules 是硬边界数组。可选 budget 设置 tokens、seconds 的正整数上限，按整个批次计。初始化后不得修改计划，范围变动新开批次。
- cards 中每张卡都要有 id、mode、goal、need、read、write、locks、tries、checks、review。goal 写上反例和停止条件。need 列上游卡号。read 与 write 使用不交叠的相对文件路径，斜杠分隔，不支持通配。修改原文件时仅将副本列入 write。不同卡输出使用独立版本。locks 是小写英文独占资源标识数组。tries 取 1–3。
- mode 为 check 自动只读、work 执行交付或 external 人工边界。checks 至少一项，每个输出均需覆盖。file 配 ptr 与 eq 做严格 JSON 等值，或配 sha256 验字节，或配 text 验 UTF-8 全文（归一换行）。review 数组列逐条独立复验。开放结果可让模型交结构化索引，把格式断言交程序，语义、引用、附件真实性与完整性列入 review。附件也须有授权路径和验收检查。
- 计划例子见 scripts/examples/plan.json。老卡只先扫描，不应因卡头缺失而忽略任务。AR focus <目录> --scan capture、zhixie 或 dispatch。读取日志用 AR focus <文件> --match <字面量> --limit 8。clipped 或 next 表示仍有信息未显示。
- 对代码、PDF、图像和研究报告等内容需独立判断的文件，可用 {"file":"draft.md","min_bytes":1} 配非空 review。字节数仅查是否落盘。主控仍应逐项查看产物和证据、运行测试、核查反例，未复验不得通过。

## 命令

```text
AR task PLAN lint
AR task PLAN init
AR brief PLAN
AR task PLAN auto ID --actor checker
AR task PLAN claim ID --actor worker
AR task PLAN submit RUN --actor worker
AR task PLAN verify RUN --actor lead --proof PROOF
AR task PLAN reject RUN --actor lead --reason quality --note 实际证据
AR task PLAN stop RUN --actor worker --reason interrupted --note 断点
AR task PLAN retry ID --actor lead --delta 新纠正措施
AR task PLAN account RUN --actor lead --tokens 数字 --note 来源
AR task PLAN history
```

init 仅执行一次。ID 来自队列，RUN 来自实际领取或自动核对。auto、submit 通过只进入 review。所有执行者退出后再串行复验。review 为空时省略 --proof。否则主控将实际证据保存在 work 外的 PROOF 文件，使用本轮 run、digest 和真实复核者，results 键与 review 逐字对应。

```json
{"run":"本轮运行号","digest":"自检摘要","reviewer":"lead","results":{"具体复验项":{"pass":true,"evidence":"证据路径、执行命令、实际观察和退出码"}}}
```

- stop 或 reject 分类为 contract、environment、quota、mismatch、scope、quality、interrupted、approval。额度和越界冻结整批。待人工处理后以新版本恢复，保留旧库，不能绕过冻结。退出 2 表示调用被拒或参数错误，3 表示阻塞、冻结或扫描有异常。即便退出 0 也要看状态。
- submit 和 stop 可附 --tokens 本次输入加输出，缺省为未知。显式 token 预算下有缺测会停发，可信记录可用 account 补一次。本地自动断言计 0 模型 token。预算仅控制下一次发卡，不会终止模型进程。全链路评测另计主控、重试和验收，缓存输入不可重复计算。
- MCP 用 AR config PLAN --role worker --actor worker1 生成单个客户端配置。可选 viewer、worker、lead，各角色独立进程。只使用对应身份权限。主控复验时传 proof 对象。服务只操作已绑定的计划和状态库，工作文件由有权限的宿主编辑。进程身份由客户端配置，不能替代账号鉴权和系统隔离。
