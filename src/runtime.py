"""知械造境 Agent Runtime. Local CLI, stdio MCP and portable project deployment."""
import argparse,sys,sqlite3,tempfile,json,os,runpy,hashlib
from pathlib import Path
from tc import compact,run,load,need,plan_items,name_ok
from storage import VERSION,data,export,bundled,dump_new

def initialize(folder,template):
    from demo import prepare
    destination=Path(folder).resolve()
    if template:
        plan=load(template);plan_items(plan)
        destination.mkdir(parents=True,exist_ok=False)
        (destination/"work").mkdir()
        path=destination/"plan.json"
        dump_new(path,plan)
    else:
        path=prepare(destination)
    return dict(plan=str(path),sample=not template,work=str(destination/"work"),
                next="仅放必要输入，核对卡和权限，再执行 task <plan> init")

def summary(path):
    plan=load(path)
    cards=plan_items(plan)
    view=run(path,"status")
    if "frozen" in view:return view
    ids=view["next"]
    active=[]
    for i in view["running"]+view["review"]:
        s=view["states"][i]
        active.append({"id":i,"step":s["state"],"run":s["run"],"owner":s["worker"],
                       "digest":s.get("digest"),"review":cards[i]["review"]})
    return dict(project=plan["project"],done=len(view["done"]),total=len(cards),
                next=[dict(id=i,mode=cards[i]["mode"],goal=cards[i]["goal"][:100]) for i in ids],
                active=active,held=dict(list(view["held"].items())[:8]),held_count=len(view["held"]),
                budget=view.get("budget"))

def config(path,role,actor):
    from server import Endpoint
    ep=Endpoint(path,role,actor)
    args=["-B","-X","utf8",str(Path(sys.argv[0]).resolve()),"serve",str(ep.path),"--role",role,"--actor",actor]
    return {"mcpServers":{"taskcards-"+role:{"command":sys.executable,"args":args}}}

def main(argv):
    if argv and argv[0]=="board":
        import board
        return board.main(argv[1:])
    if argv and argv[0] in ("task","focus","meter"):
        module={"task":"tc","focus":"focus","meter":"meter"}[argv[0]]
        sys.argv=[sys.argv[0]+" "+argv[0]]+argv[1:]
        runpy.run_module(module,run_name="__main__")
        return 0
    parser=argparse.ArgumentParser(description=__doc__,prog="AgentRuntime")
    parser.add_argument("--version",action="version",version=VERSION)
    cmd=parser.add_subparsers(dest="cmd")
    for option,help in (("board","项目总表与本地网页看板"),("doctor","环境与内核自检"),("demo","全程离线演示"),("bench","日志筛选基准"),("schema","输出计划 JSON Schema"),
                        ("task","PLAN ACTION [ID/RUN] [--actor NAME]，用 task --help"),
                        ("focus","按需提取日志或检查旧卡，用 focus --help"),
                        ("meter","核对用量和配对指标，用 meter --help")):
        cmd.add_parser(option,help=help)
    new=cmd.add_parser("new",help="创建新工作副本，默认放入演示计划")
    new.add_argument("folder");new.add_argument("--template")
    for option,help in (("serve","MCP stdio 固定身份服务"),("config","生成独立 MCP 客户端配置片段")):
        p=cmd.add_parser(option,help=help)
        p.add_argument("plan");p.add_argument("--role",choices=("viewer","worker","lead"),default="viewer")
        p.add_argument("--actor",required=True)
    p=cmd.add_parser("brief",help="最小交接摘要");p.add_argument("plan")
    if bundled():
        for option,help in (("install","向指定项目部署独立 Skill，不改全局配置"),("unpack","导出完整项目到新目录")):
            p=cmd.add_parser(option,help=help);p.add_argument("folder")
    opts=parser.parse_args(argv)
    if opts.cmd is None:
        parser.print_help()
        return 0
    if opts.cmd=="demo":
        from demo import play,prepare
        with tempfile.TemporaryDirectory() as t:
            out=play(prepare(Path(t)/"sample"))
    elif opts.cmd=="doctor":
        from accelerate import kernel
        from server import VERSIONS
        sample=json.loads(data("examples/plan.json"))
        out=dict(version=VERSION,python=sys.version.split()[0],sqlite=sqlite3.sqlite_version,
                 ready=sys.version_info>=(3,11),sample_cards=len(plan_items(sample)),
                 filter="rust+python" if kernel() else "python",mcp_stdio=VERSIONS,
                 distribution="pyz" if bundled() else "source",offline=True)
    elif opts.cmd=="new":out=initialize(opts.folder,opts.template)
    elif opts.cmd=="schema":out=json.loads(data("plan.schema.json"))
    elif opts.cmd=="bench":
        from benchmark import measure
        out=measure()
    elif opts.cmd=="brief":out=summary(opts.plan)
    elif opts.cmd=="config":out=config(opts.plan,opts.role,opts.actor)
    elif opts.cmd=="serve":
        from server import serve
        serve(opts.plan,opts.role,opts.actor)
        return 0
    elif opts.cmd in ("install","unpack"):out=export(opts.folder,opts.cmd=="install")
    else:
        parser.error("未识别的操作")
    print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))
    return 3 if isinstance(out,dict) and "frozen" in out else 0

def entry():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        need(sys.version_info>=(3,11),"需要 Python 3.11 或以上")
        raise SystemExit(main(sys.argv[1:]))
    except (ValueError,TypeError,KeyError,sqlite3.Error,OSError,RecursionError,OverflowError) as ex:
        print(compact({"error":str(ex)[:420]}),file=sys.stderr)
        raise SystemExit(2)

if __name__=="__main__":
    entry()
