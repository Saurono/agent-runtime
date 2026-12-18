"""只返回命中行与定位信息。原文留在本地。"""
from pathlib import Path
import argparse, hashlib, sys, json, re
from tc import compact
from accelerate import select

def extract(data, match, offset=0, limit=8, width=220, fast=True):
    if not match or "\n" in match or "\r" in match or not (1<=limit<=30 and 32<=width<=500 and offset>=0):
        raise ValueError("需要查询词，limit 1..30，width 32..500，offset 非负")
    text=data.decode("utf-8-sig")
    native=select(data,text,match,offset,limit,width) if fast else None
    if native is None:
        count,hits,clipped=_slow(text,match,offset,limit,width)
    else:
        count,hits,clipped=native
    return dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),
                matches=count,rows=hits,clipped=clipped,
                next=offset+len(hits) if offset+len(hits)<count else None)

def _slow(text,match,offset,limit,width):
    hits=[]; count=0; clipped=0
    for no,line in enumerate(text.splitlines(),1):
        col=line.find(match)
        if col<0: continue
        count+=1
        if count<=offset or len(hits)>=limit: continue
        start=max(0,col-width//3) if len(line)>width else 0
        cut=line[start:start+width]
        clipped+=int(cut!=line)
        hits.append([no,start+1,len(line),cut])
    return count,hits,clipped

def scan(folder,style):
    # This is intentionally a small reader for three existing card conventions.
    # Any ambiguous syntax must be resolved by the lead. It never grants access.
    if style not in ("capture","dispatch","zhixie"): raise ValueError("指定 capture / dispatch / zhixie")
    entries=[]; ids={}
    for p in sorted(Path(folder).glob("*.md")):
        if p.name.startswith("_"): continue
        if p.is_symlink() or not p.is_file(): raise ValueError("请仅使用普通文件")
        body=p.read_text(encoding="utf-8-sig")
        fm=re.match(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)",body,re.S)
        meta={}; problems=[]
        if fm:
            for k,v in re.findall(r"^([a-zA-Z_]+):[ \t]*(.*)$",fm[1],re.M):
                if k in meta: problems.append("重复字段 "+k)
                meta[k]=v.partition(" #")[0].strip().strip("'\"")
        headings=re.findall(r"^##[ \t]+(.+?)\s*$",body,re.M)
        if style=="dispatch":
            req=["前置","要做","可写","只读","编码纪律","不做","验收","交"]
            key=p.stem
        elif not fm:
            problems.append("无结构化卡头，需主控补录")
            req=[]; key=p.stem.split("-")[0]
        else:
            cap=style=="capture"
            fields=("id title phase depends_on owner status estimate" if cap else
                    "id project lane depends scope_write accept budget state").split()
            req=(["输入","要做的事","输出物","验收标准","风险与回滚","记录"] if cap
                 else ["做什么","不做什么","怎么验","交付物","我可能错在哪"])
            key=meta.get("id") or p.stem
            problems+=["缺字段 "+k for k in fields if k not in meta or
                       (not meta[k] and k not in ("scope_write","accept"))]
            if not (p.stem==key or p.stem.startswith(key+"-")): problems.append("文件名与 ID 不符")
            if cap and meta.get("status") not in ("todo","doing","blocked","review","done"):
                problems.append("状态非法")
            rec=body.partition("## 记录")[2].strip()
            if meta.get("status")=="done" and (not rec or "待填" in rec): problems.append("完成记录缺失")
            if meta.get("status")=="blocked" and "卡在" not in rec: problems.append("缺阻塞位置")
        problems+=["缺章节 "+k for k in req if not any(h.startswith(k) for h in headings)]
        raw=meta.get("depends_on",meta.get("depends","[]"))
        deps=[s.strip().strip("'\"") for s in raw[1:-1].split(",") if s.strip()]
        if not (raw.startswith("[") and raw.endswith("]")):
            problems.append("依赖需人工解析"); deps=[]
        if key in ids: problems.append("ID 重复"); ids[key]["issues"].append("ID 重复")
        item=dict(file=p.name,id=key,state=meta.get("status",meta.get("state","unknown")),need=deps,issues=problems)
        ids[key]=item; entries.append(item)
    if not entries: raise ValueError("未找到卡")
    for item in entries:
        item["issues"]+=["缺上游 "+d for d in item["need"] if d not in ids]
    return dict(style=style,total=len(entries),flagged=sum(bool(x['issues']) for x in entries),entries=entries)

if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("file")
    g=a.add_mutually_exclusive_group(required=True)
    g.add_argument("--match")
    g.add_argument("--scan",choices=["capture","dispatch","zhixie"])
    a.add_argument("--all",action="store_true")
    for k,v in (("limit",8),("width",220),("offset",0)):
        a.add_argument("--"+k,default=v,type=int)
    args=a.parse_args()
    try:
        if args.scan:
            out=scan(args.file,args.scan)
            if not args.all: out["entries"]=[x for x in out["entries"] if x["issues"]]
        else:
            data=sys.stdin.buffer.read() if args.file=="-" else Path(args.file).read_bytes()
            out=extract(data,args.match,args.offset,args.limit,args.width)
        print(compact(out))
        if out.get("flagged"): sys.exit(3)
    except (ValueError,OSError) as exc:
        print(compact({"error":str(exc)}))
        sys.exit(2)
