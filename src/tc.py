"""TaskCard v3. Offline, project-local coordination. Never executes card text."""
import argparse, contextlib, hashlib, json, re, secrets, sqlite3, stat, sys, time
from pathlib import Path, PureWindowsPath

class Refused(ValueError):
    pass

def need(ok, msg):
    if not ok:
        raise Refused(msg)

def compact(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)

def unique(items):
    d = {}
    for k, v in items:
        need(k not in d, f"重复键 {k}")
        d[k] = v
    return d

def load(p):
    def invalid(x):
        raise Refused(f"非法数值 {x}")
    return json.loads(Path(p).read_text(encoding="utf-8-sig"), object_pairs_hook=unique, parse_constant=invalid)

def sha(v):
    return hashlib.sha256(compact(v).encode()).hexdigest()

def string(v, n=500):
    return isinstance(v, str) and 0 < len(v.strip()) <= len(v) <= n

def strings(v, n=180):
    return isinstance(v, list) and all(string(x,n) for x in v) and len(set(v)) == len(v)

def name_ok(s):
    return string(s,48) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*",s)

def reserved(part):
    import ntpath
    if hasattr(ntpath, "isreserved"):
        return ntpath.isreserved(part)
    return PureWindowsPath(part).is_reserved()


def safe(s):
    need(string(s,220) and not re.search(r'[\\:*?"<>|\x00-\x1f]',s), f"路径非法 {s}")
    for part in s.split("/"):
        need(part and part[-1] not in " ." and not reserved(part)
             and part.casefold() not in {".git",".svn",".hg"},f"只允许普通相对文件 {s}")
    return s

def walk(root):
    # Fail closed on links, aliases and unreadable subtrees. Stage small inputs only.
    digests, names = {}, set()
    def visit(p):
        st = p.lstat()
        need(not stat.S_ISLNK(st.st_mode) and not getattr(st,"st_file_attributes",0)&1024,
             f"工作区拒绝链接或重解析点 {p.name}")
        if p!=root:
            rel = safe(p.relative_to(root).as_posix())
            need(rel.casefold() not in names,"路径大小写冲突")
            names.add(rel.casefold())
        if stat.S_ISDIR(st.st_mode):
            for entry in p.iterdir():
                visit(entry)
        else:
            need(stat.S_ISREG(st.st_mode) and st.st_nlink==1, "拒绝非普通文件或硬链接")
            with p.open("rb") as f:
                digests[rel] = hashlib.file_digest(f,"sha256").hexdigest()
    need(root.is_dir(),f"缺少工作副本 {root}")
    visit(root)
    return digests

def intersect(a,b):
    return (set(a["write"]) & set(b["read"]+b["write"]) |
            set(b["write"]) & set(a["read"]) | set(a["locks"]) & set(b["locks"]))

def plan_items(plan):
    need(isinstance(plan,dict) and set(plan)-{"budget"}=={"version","project","parallel","rules","cards"}
         and type(plan["version"]) is int and plan["version"]==3 and name_ok(plan["project"]),"计划头或版本不合法")
    if "budget" in plan:
        b=plan["budget"]
        need(isinstance(b,dict) and b and set(b)<={"tokens","seconds"} and
             all(type(n) is int and 0<n<=10**12 for n in b.values()),"预算必须为正整数")
    need(type(plan["parallel"]) is int and plan["parallel"] in (1,2,3),"并行数应为 1～3")
    need(strings(plan["rules"]) and plan["rules"] and isinstance(plan["cards"],list) and plan["cards"],"缺规则或卡")
    cards, paths, owner = {}, {}, {}
    for c in plan["cards"]:
        need(isinstance(c,dict) and set(c)=={"id","goal","need","read","write","locks","checks","review","mode","tries"},"卡字段错误")
        i=c["id"]
        need(name_ok(i) and i.casefold() not in {k.casefold() for k in cards} and string(c["goal"],900), "卡号重复或目标缺失")
        need(c["mode"] in ("check","work","external") and type(c["tries"]) is int and 1<=c["tries"]<=3,
             f"{i} 模式或重试上限错误")
        for k in ("need","read","write","locks","review"):
            need(strings(c[k],220), f"{i}.{k} 需要唯一的短字符串数组")
        need(all(name_ok(x) and x==x.lower() for x in c["locks"]),f"{i} 资源锁使用小写标识符")
        need(c["write"] if c["mode"]=="work" else not c["write"], f"{i} 仅 work 能写入，且必须指定交付文件")
        need(not set(c["read"])&set(c["write"]), f"{i} 读写交叠，待编辑文件只列 write")
        for p in c["read"]+c["write"]:
            need(paths.setdefault(safe(p).casefold(),p)==p, f"路径别名 {p}")
        for p in c["write"]:
            need(p not in owner, f"{p} 多个写者，应版本化输出")
            owner[p]=i
        need(isinstance(c["checks"],list) and c["checks"],f"{i} 缺验收条件")
        checked=set()
        for a in c["checks"]:
            need(isinstance(a,dict) and set(a) in ({"file","sha256"},{"file","ptr","eq"},{"file","text"},{"file","min_bytes"}),
                 "验收支持文件哈希、JSON Pointer 等值、全文等值或最小字节数配独立复核")
            p=a["file"]
            need(p in c["write"]+c["read"],f"{i} 验收路径不在卡内")
            if "sha256" in a:
                need(isinstance(a["sha256"],str) and re.fullmatch("[a-f0-9]{64}",a["sha256"]), "摘要不合法")
            if "ptr" in a:
                q=a["ptr"]
                need(isinstance(q,str) and (q=="" or q.startswith("/")) and not re.search("~(?![01])",q),"JSON 指针不合法")
            if "text" in a:
                need(string(a["text"],1800),"全文验收为空或过长")
            if "min_bytes" in a:
                need(type(a["min_bytes"]) is int and a["min_bytes"]>0 and c["review"],
                     "开放产物须有正整数 min_bytes 与独立复核项")
            key=(p,a.get("ptr"),tuple(sorted(a.keys())))
            need(key not in checked, f"{i} 重复或矛盾的断言 {p}")
            checked.add(key)
        need(set(c["write"])<={a["file"] for a in c["checks"]},f"{i} 未覆盖全部交付文件")
        need(len(compact(c))+len(compact(plan["rules"]))<=3800, f"{i} 卡过大，请把资料放到输入文件")
        cards[i]=c
    ordered=sorted(paths)
    need(not any(any("/".join(s.split("/")[:k]) in paths for k in range(1,len(s.split("/")))) for s in ordered),"文件和父目录同名")
    done=set()
    while len(done)<len(cards):
        ready={i for i,c in cards.items() if set(c["need"])<=done}-done
        need(ready,"依赖缺失或有环")
        done.update(ready)
    for i,c in cards.items():
        for p in c["read"]:
            need(p not in owner or owner[p] in c["need"], f"{i} 缺少 {p} 的直接生产者依赖")
    return cards

def pointer(obj, target):
    if target:
        for part in target.split("/")[1:]:
            part=part.replace("~1","/").replace("~0","~")
            if isinstance(obj,list):
                need(re.fullmatch(r"0|[1-9][0-9]*",part), "数组下标错误")
                obj=obj[int(part)]
            else:
                need(isinstance(obj,dict),"指针未指向对象")
                obj=obj[part]
    return obj

def validate(root,card,files):
    failed=[]
    cache={}
    for idx, a in enumerate(card["checks"],1):
        p=a["file"]
        try:
            if "ptr" in a:
                if p not in cache:
                    cache[p]=load(root/p)
                ok=compact(pointer(cache[p],a["ptr"]))==compact(a["eq"])
            elif "min_bytes" in a:
                ok=p in files and (root/p).stat().st_size>=a["min_bytes"]
            elif "text" in a:
                ok=(root/p).read_text(encoding="utf-8-sig")==a["text"]
            else:
                ok=files.get(p)==a["sha256"]
            if not ok:
                failed.append(idx)
        except (ValueError,TypeError,KeyError,IndexError,OSError):
            failed.append(idx)
    return failed

REASONS=("contract","environment","quota","mismatch","scope","quality","interrupted","approval")

def selection(cards,states,limit):
    running=[i for i,s in states.items() if s["state"]=="running"]
    waiting=[i for i,s in states.items() if s["state"]=="review"]
    ready=[]; held={}
    for i,c in cards.items():
        s=states[i]
        if s["state"]!="todo":
            if s["state"] in ("blocked","halted"):
                held[i]=s["stop"]
            continue
        deps=[j for j in c["need"] if states[j]["state"]!="done"]
        clashes=sorted({x for j in running+ready for x in intersect(c,cards[j])})
        if deps: held[i]={"depends":deps}
        elif c["mode"]=="external":
            held[i]={"decision":s["decision"]} if s.get("decision") else {"approval":"只转人工，程序不执行外部动作"}
        elif waiting: held[i]={"review_first":waiting}
        elif clashes: held[i]={"conflict":clashes}
        elif len(running+ready)>=limit: held[i]={"capacity":limit}
        else: ready.append(i)
    return dict(next=ready,held=held,running=running,review=waiting,
                done=[i for i,s in states.items() if s["state"]=="done"])

def signature(c,files):
    return sha({p:files.get(p) for p in c["write"]+c["read"]})

def run(path, action, key="", actor="", reason="", note="", proof="", delta="", tokens=None, *, expected=None):
    path=Path(path).resolve(strict=True)
    root=path.parent/"work"
    plan=load(path)
    cards=plan_items(plan)
    if action=="lint":
        return {"valid":list(cards),"plan_sha256":sha(plan)}
    db=path.parent/"state.sqlite3"
    need(not db.is_symlink() and (not db.exists() or db.lstat().st_nlink==1),"状态库链接异常")
    need(action=="init" or db.is_file(),"先执行 init")
    inspect_only = action == "inspect"
    if inspect_only:
        need(expected == sha(plan), "登记计划已变化")
        connection = sqlite3.connect(db.as_uri()+"?mode=ro", uri=True, timeout=1)
    else:
        connection = sqlite3.connect(db,timeout=10)
    with contextlib.closing(connection) as con, con:
        con.execute("BEGIN" if inspect_only else "BEGIN IMMEDIATE")
        if not inspect_only: con.execute("CREATE TABLE IF NOT EXISTS snapshot(id INTEGER PRIMARY KEY,data TEXT NOT NULL)")
        if not inspect_only: con.execute("CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, entry TEXT NOT NULL)")
        last=con.execute("SELECT data FROM snapshot WHERE id=1").fetchone()
        if action=="history":
            return [json.loads(row[0]) for row in con.execute("SELECT entry FROM events ORDER BY seq")]
        files=walk(root)
        def save(result,**more):
            event=dict(time_ns=time.time_ns(),action=action,actor=actor,ref=key,
                       result=result,**more)
            con.execute("INSERT INTO events(entry) VALUES(?)",(compact(event),))
            con.execute("INSERT OR REPLACE INTO snapshot VALUES(1,?)",(compact(ctx),))
            return result
        if action=="init":
            need(not last,"本批次已初始化，不能覆盖历史")
            writes={p for c in cards.values() for p in c["write"]}
            missing={p for c in cards.values() for p in c["read"]}-writes-files.keys()
            need(not missing,f"缺输入 {sorted(missing)}")
            for p in writes:
                need(all(q==p or q.casefold()!=p.casefold() for q in files),"已有同名异大小写文件")
                need(not (root/p).is_dir(),"交付物不能是目录")
                need(not any(a.is_file() for a in (root/p).parents),"输出的父路径是文件")
            ctx=dict(plan=sha(plan),root=str(root),base=files.copy(),current=files.copy(),start=time.time(),usage={},
                     states={i:dict(state="todo",attempt=0) for i in cards})
            return save(dict(project=plan["project"],cards=len(cards),input_digest=sha(files),plan=ctx["plan"]))
        need(last,"未初始化")
        ctx=json.loads(last[0])
        need(ctx["plan"]==sha(plan) and ctx["root"]==str(root),"计划或根目录变动，另建批次并重新验收")
        states=ctx["states"]
        live={p for i,s in states.items() if s["state"]=="running" for p in cards[i]["write"]}
        drift=[p for p in set(files)|set(ctx["current"]) if p not in live and files.get(p)!=ctx["current"].get(p)]
        if drift and not ctx.get("freeze"):
            ctx["freeze"]=dict(reason="scope",paths=sorted(drift)[:8],total=len(drift))
            if inspect_only: return dict(frozen=ctx["freeze"])
            return save(dict(frozen=ctx["freeze"]))
        if ctx.get("freeze"):
            return {"frozen":ctx["freeze"]}
        view=selection(cards,states,plan["parallel"])
        usage=ctx.setdefault("usage",{})
        budget=plan.get("budget",{})
        consumed=sum(t for t in usage.values() if t is not None)
        elapsed=int(time.time()-ctx.get("start",time.time()))
        unknown=sum(t is None for t in usage.values())
        gate=[]
        if "tokens" in budget:
            if unknown: gate.append("有未计量运行")
            if consumed>=budget["tokens"]: gate.append("已达 token 上限")
        if "seconds" in budget and (elapsed>=budget["seconds"] or elapsed<0): gate.append("时间预算到期或时钟回拨")
        if budget or usage:
            view["budget"]=dict(limits=budget,known_tokens=consumed,unknown_runs=unknown,elapsed_seconds=elapsed,gate=gate)
        if gate:
            for j in view["next"]: view["held"][j]={"budget":gate}
            view["next"]=[]
        if action=="next": return view
        if action in ("inspect","decision"):
            revision=sha(ctx)
            if action=="decision":
                need(expected==(sha(plan),revision),"状态已变化，请刷新后重新核对")
                need(key in cards and cards[key]["mode"]=="external" and
                     "approval" in view["held"].get(key,{}),"不在待审批队列")
                need(not view["running"] and not view["review"] and not gate,"先完成当前执行与复核并核对预算")
                need(actor=="local-operator" and reason in ("approve","reject") and string(note,300),"审批参数不完整")
                decision=dict(choice=reason,note=note,actor=actor,at=int(time.time()),revision=revision)
                states[key]["decision"]=decision
                return save(dict(id=key,decision=decision))
            from dashboard import timeline
            view.update(revision=revision,points=timeline(con))
        if action in ("status","inspect"): return {"project":plan["project"],"states":states,**view}
        need(name_ok(actor),"请用 --actor 标明实际执行者或验收者")
        if tokens is not None:
            need(action in ("submit","stop","account") and type(tokens) is int and 0<=tokens<=10**12,"计量值无效")
        if action=="account":
            need(key in usage and usage[key] is None and tokens is not None and string(note,300),"仅可为未计量运行补录一次，需来源")
            usage[key]=tokens
            for entry in states.values():
                if entry.get("run")==key: entry["tokens"]=tokens
            return save(dict(recorded=key,tokens=tokens,source=note))
        if action in ("claim","auto","retry"):
            need(key in cards,"卡号不存在")
            i=key
        else:
            ids=[j for j,t in states.items() if t.get("run")==key and key]
            need(len(ids)==1,"run 不存在或已过期")
            i=ids[0]
        c,s=cards[i],states[i]
        def receipt():
            return dict(id=i,**s)
        def block(why,detail):
            s.update(state="halted" if s["attempt"]>=c["tries"] or why in ("scope","approval","quota") else "blocked",
                     stop=dict(reason=why,note=detail),digest=signature(c,files))
            if why=="scope": ctx["freeze"]=s["stop"]
            if why=="quota": ctx["freeze"]=s["stop"]
            return save(receipt())
        if action=="retry":
            need(s["state"]=="blocked" and s["attempt"]<c["tries"],"当前状态不能重试")
            need(actor.casefold()!=s["worker"].casefold() and string(delta,300) and delta not in s.get("changes",[]),
                 "由主控记录新的纠正措施，拒绝无变化重跑")
            s.setdefault("changes",[]).append(delta)
            s["state"]="todo"
            return save(receipt())
        if action in ("claim","auto"):
            need(i in view["next"],"不在可领队列，查看 next")
            need((action=="auto" and c["mode"]=="check") or (action=="claim" and c["mode"]=="work"),
                 "check 仅用 auto，work 仅用 claim")
            need(not any(states[j]["worker"].casefold()==actor.casefold() for j in view["running"]),"一个执行者同时只领一张卡")
            s.update(state="running",worker=actor,run=secrets.token_hex(10),attempt=s["attempt"]+1)
            resume={"last_stop":s.pop("stop",None),"change":s.get("changes",[None])[-1]}
            if action=="claim":
                return save(dict(rules=plan["rules"],root=str(root),card=c,run=s["run"],
                                 attempt=s["attempt"],baseline=signature(c,files),resume=resume))
        if action in ("submit","stop","auto"):
            need(s["state"]=="running" and (actor==s["worker"] or action=="stop"),"运行号、状态或执行者不符")
            usage[s["run"]]=0 if action=="auto" else tokens
            s["tokens"]=usage[s["run"]]
            for p in c["write"]:
                if p in files: ctx["current"][p]=files[p]
                elif p in ctx["current"]: return block("scope",f"交付文件被删除 {p}")
            if action=="stop":
                need(reason in REASONS and string(note),"需要停机分类与具体断点")
                return block(reason,note)
            unchanged=[p for p in c["write"] if files.get(p)==ctx["base"].get(p)]
            failed=validate(root,c,files)
            if unchanged or failed:
                return block("quality",f"未产生变化 {unchanged[:5]}，未通过断言 {failed}")
            s.update(state="review",digest=signature(c,files),checks=len(c["checks"]))
            return save(receipt(),manifest={p:files[p] for p in c["write"]})
        need(action in ("verify","reject") and s["state"]=="review","不在待验收状态")
        need(not view["running"],"整批执行者退出后再串行复核")
        need(actor.casefold()!=s["worker"].casefold(),"执行者不得自验")
        if action=="reject":
            need(reason in REASONS and string(note),"需要退回原因和证据")
            return block(reason,note)
        need(signature(c,files)==s["digest"] and not validate(root,c,files),"独立复验不一致")
        evidence={}
        if c["review"]:
            need(proof,"需主控独立复验记录 --proof，未验证不放行")
            record=proof if isinstance(proof,dict) else load(proof)
            need(isinstance(record,dict) and set(record)=={"run","digest","reviewer","results"} and
                 record["run"]==key and record["digest"]==s["digest"] and record["reviewer"]==actor,
                 "验收记录未绑定运行号、摘要和复核者")
            evidence=record["results"]
            need(isinstance(evidence,dict) and set(evidence)==set(c["review"]),"验收项不全")
            for line in evidence.values():
                need(isinstance(line,dict) and set(line)=={"pass","evidence"} and line["pass"] is True
                     and string(line["evidence"],700),"需逐项提供通过证据")
            s["proof_hash"]=sha(record)
        s.update(state="done",reviewer=actor)
        return save(receipt(),evidence=evidence)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan")
    parser.add_argument("action",choices="lint init next claim auto submit stop retry verify reject status history account".split())
    parser.add_argument("--tokens",type=int)
    parser.add_argument("key",nargs="?",default="")
    for k in ("actor","reason","note","proof","delta"):
        parser.add_argument("--"+k,default="")
    args=vars(parser.parse_args())
    try:
        r=run(args.pop("plan"),**args)
        print(compact(r))
        if isinstance(r,dict) and ("frozen" in r or r.get("state") in ("blocked","halted")):
            return 3
    except (ValueError,TypeError,OSError,sqlite3.Error,RecursionError,OverflowError) as ex:
        print(compact({"error":str(ex)[:450]}))
        return 2
    return 0

if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
