"""Local-only MCP stdio endpoint. One project plan and one role per server."""
import sys,json,sqlite3
from pathlib import Path
from storage import VERSION
from tc import compact,unique,name_ok,need,Refused,run,load,sha,plan_items,REASONS

VERSIONS=("2025-11-25","2025-06-18","2025-03-26","2024-11-05")
LIMIT=128*1024
TOOLS={
 "queue": ("查当前可做项、待复核、阻塞和预算。",{}),
 "packet": ("按 ID 读取本批一张卡及其断点，执行者仅限自己的运行。",{"id":"s"}),
 "claim": ("领取可执行的 work 卡，返回角色边界、运行号与上下文。",{"id":"s"}),
 "submit": ("自检已写入工作副本的产物，交独立复核。tokens 缺省表示未知。",{"run":"s","tokens?":"n"}),
 "stop": ("确认执行已停止后保留断点。额度或越界会冻结本批。",{"run":"s","reason":"r","note":"s","tokens?":"n"}),
 "auto": ("本地执行 check 卡的固定断言。",{"id":"s"}),
 "verify": ("独立读取并核验。需要主控证据时传 proof 对象，禁止自行改名复核。",{"run":"s","proof?":"o"}),
 "reject": ("有证据地退回待复核卡。",{"run":"s","reason":"r","note":"s"}),
 "retry": ("有新依据时恢复阻塞卡，保留上次失败记录。",{"id":"s","delta":"s"}),
 "account": ("为一次缺测运行补录用量和来源。",{"run":"s","tokens":"n","note":"s"})
}
ROLES={"viewer":("queue",),"worker":("queue","packet","auto","claim","submit","stop"),
       "lead":("queue","packet","auto","verify","reject","retry","stop","account")}
KINDS={"s":{"type":"string","minLength":1,"maxLength":500},
       "n":{"type":"integer","minimum":0,"maximum":10**12},
       "r":{"type":"string","enum":list(REASONS)},"o":{"type":"object"}}

def tools_for(role):
    result=[]
    for action in ROLES[role]:
        desc,args=TOOLS[action]
        schema=dict(type="object",properties={k.rstrip("?"):KINDS[t] for k,t in args.items()},
                    required=[k for k in args if not k.endswith("?")],additionalProperties=False)
        result.append(dict(name="card_"+action,description=desc,inputSchema=schema))
    return result

def validate_args(action,args):
    need(isinstance(args,dict),"arguments 必须为对象")
    fields=TOOLS[action][1]
    need(set(args)<={x.rstrip("?") for x in fields},"未声明的参数")
    for key,kind in fields.items():
        name=key.rstrip("?")
        if name not in args and key.endswith("?"): continue
        val=args.get(name)
        if kind=="n": ok=type(val) is int and 0<=val<=10**12
        elif kind=="o": ok=isinstance(val,dict)
        elif kind=="r": ok=val in REASONS
        else: ok=isinstance(val,str) and val.strip() and len(val)<=500
        need(ok,"参数错误 "+name)

class Endpoint:
    def __init__(self,path,role,actor):
        need(role in ROLES and name_ok(actor),"角色或身份无效")
        self.path=Path(path).resolve(strict=True)
        self.actor,self.role=actor,role
        self.plan=load(self.path)
        self.cards=plan_items(self.plan)
        self.digest=sha(self.plan)
        self.state="new"
        need((self.path.parent/"state.sqlite3").is_file(),"先初始化本批次")

    def invoke(self,name,args):
        need(isinstance(name,str) and name.startswith("card_") and name[5:] in ROLES[self.role],
             "当前进程未授权该工具")
        action=name[5:]
        validate_args(action,args)
        need(self.digest==sha(load(self.path)),"计划已变化，请复核版本")
        params=dict(args)
        key=params.pop("id",None) or params.pop("run","")
        if action in ("queue","packet") or (action=="stop" and self.role=="worker"):
            state=run(self.path,"status")
            if "frozen" in state: return state
            states=state["states"]
            if action=="queue":
                todo=[{"id":i,"mode":self.cards[i]["mode"],"goal":self.cards[i]["goal"][:100]} for i in state["next"]]
                current=[{"id":i,**{k:s.get(k) for k in ("state","worker","run","digest","attempt")}}
                         for i,s in states.items() if s["state"] in ("running","review") and
                         (self.role=="lead" or s["worker"]==self.actor)]
                return dict(project=self.plan["project"],next=todo,active=current[:8],done=len(state["done"]),
                            running=len(state["running"]),review=len(state["review"]),
                            held_count=len(state["held"]),held=dict(list(state["held"].items())[:8]),
                            budget=state.get("budget"))
            if action=="packet":
                need(key in states,"没有该卡")
                s=states[key]
                need(self.role=="lead" or (s.get("worker")==self.actor and s["state"]=="running"),
                     "只能查看已领的在跑卡")
                return dict(root=str(self.path.parent/"work"),rules=self.plan["rules"],card=self.cards[key],state=s)
            need(any(s.get("run")==key and s.get("worker")==self.actor and s["state"]=="running"
                     for s in states.values()),"不允许停止他人运行")
        return run(self.path,action,key,self.actor,**params)

    def message(self,msg):
        def error(code,desc):
            return {"jsonrpc":"2.0","id":ident,"error":{"code":code,"message":desc}}
        ident=None
        if not isinstance(msg,dict): return error(-32600,"Invalid request")
        ident=msg.get("id")
        if type(ident) not in (str,int,type(None)):
            ident=None
            return error(-32600,"Invalid id")
        op=msg.get("method")
        if msg.get("jsonrpc")!="2.0" or not isinstance(op,str):
            return error(-32600,"Invalid request")
        params=msg.get("params",{})
        if "id" not in msg:
            if op=="notifications/initialized" and self.state=="starting":
                self.state="ready"
            return None
        if ident is None or not isinstance(params,dict): return error(-32602,"Invalid params")
        if op=="initialize":
            if self.state!="new": return error(-32600,"Already initialized")
            ver=params.get("protocolVersion")
            if not isinstance(ver,str): return error(-32602,"Missing protocolVersion")
            result=dict(protocolVersion=ver if ver in VERSIONS else VERSIONS[0],
                        capabilities={"tools":{"listChanged":False}},
                        serverInfo={"name":"agent-runtime","version":VERSION})
            self.state="starting"
        elif op=="ping": result={}
        elif self.state!="ready": return error(-32002,"Not initialized")
        elif op=="tools/list": result={"tools":tools_for(self.role)}
        elif op=="tools/call":
            try:
                payload=self.invoke(params.get("name"),params.get("arguments",{}))
                bad="frozen" in payload or payload.get("state") in ("blocked","halted")
            except (ValueError,TypeError,KeyError,OSError,sqlite3.Error,OverflowError,RecursionError) as ex:
                payload={"error":str(ex)[:420]}; bad=True
            result={"content":[{"type":"text","text":compact(payload)}],"isError":bad}
        else: return error(-32601,"Method not found")
        return {"jsonrpc":"2.0","id":ident,"result":result}

def serve(path,role,actor):
    api=Endpoint(path,role,actor)
    while True:
        line=sys.stdin.buffer.readline(LIMIT+1)
        if not line: break
        try:
            if len(line)>LIMIT:
                while line and not line.endswith(b"\n"): line=sys.stdin.buffer.readline(LIMIT+1)
                raise ValueError("oversized")
            msg=json.loads(line.decode("utf-8"),object_pairs_hook=unique,parse_constant=invalid)
            compact(msg).encode("utf-8")
            response=api.message(msg)
        except (ValueError,RecursionError,OverflowError):
            response={"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Parse error"}}
        if response is not None:
            sys.stdout.buffer.write((compact(response)+"\n").encode("utf-8"))
            sys.stdout.buffer.flush()

def invalid(_):
    raise ValueError("invalid number")
