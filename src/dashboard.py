"""Local-only dashboard telemetry. No command execution or external requests."""
from pathlib import Path
import contextlib
import datetime
import json
import os
import time
import sqlite3

from tc import need, run, string


def limits(home=None, now=None):
    """Use only the last quota snapshot, never aggregate account quotas as task tokens."""
    now = time.time() if now is None else now
    root = Path(home or os.environ.get("CODEX_HOME") or Path.home()/".codex")/"sessions"
    logs = []
    for offset in range(3):
        day = datetime.datetime.fromtimestamp(now,datetime.timezone.utc)-datetime.timedelta(days=offset)
        folder=root/day.strftime("%Y/%m/%d")
        try:
            logs.extend((f.stat().st_mtime,f) for f in folder.glob("rollout-*.jsonl") if not f.is_symlink())
        except OSError:
            continue
    best = None
    for _,f in sorted(logs,reverse=True)[:6]:
        try:
            with f.open("rb") as stream:
                stream.seek(max(0,stream.seek(0,2)-1024*1024))
                lines=stream.read(1024*1024).splitlines()
        except OSError:
            continue
        for line in reversed(lines):
            if b'"token_count"' not in line or b'"rate_limits"' not in line:
                continue
            try:
                event=json.loads(line)
                payload=event["payload"]
                if event.get("type")!="event_msg" or payload["type"]!="token_count":
                    continue
                q=payload["rate_limits"]
                if q.get("limit_id") not in (None,"codex"):
                    continue
                ts=datetime.datetime.fromisoformat(event["timestamp"]).timestamp()
                if ts>now+60 or (best and ts<=best["at"]):
                    continue
                windows={}
                for name in ("primary","secondary"):
                    part=q.get(name) or {}
                    mins=part.get("window_minutes")
                    if mins not in (300,10080):
                        continue
                    value=float(part["used_percent"])
                    reset=int(part["resets_at"])
                    if 0<=value<=100 and reset>now and reset<now+8*86400:
                        windows[str(mins)]=dict(percent=value,reset=reset)
                if windows:
                    best=dict(at=ts,windows=windows)
                    break
            except (TypeError,KeyError,AttributeError,ValueError,OverflowError,RecursionError):
                continue
    return best


def timeline(con):
    points=[]
    for entry, in con.execute("SELECT entry FROM events ORDER BY seq"):
        e=json.loads(entry)
        if e["action"] in ("auto","submit","stop","account"):
            value=e["result"].get("tokens")
            if type(value) is int:
                points.append([e["time_ns"]//1000000000,value])
    return points


def process_identity(pid):
    """Return a creation marker to distinguish PID reuse. Never inspect arguments."""
    need(type(pid) is int and 0<pid<2**31,"进程号无效")
    if os.name=="nt":
        import ctypes as c
        from ctypes import wintypes as w
        k=c.WinDLL("kernel32",use_last_error=True)
        k.OpenProcess.restype=w.HANDLE
        handle=k.OpenProcess(0x1000,False,pid)
        if not handle:
            if c.get_last_error()==87:
                return None
            raise PermissionError("不能读取进程")
        try:
            args=[w.FILETIME() for _ in range(4)]
            if not k.GetProcessTimes(w.HANDLE(handle),*(c.byref(x) for x in args)):
                raise OSError("不能读取启动时间")
            if args[1].dwHighDateTime or args[1].dwLowDateTime:
                return None
            return str(args[0].dwHighDateTime<<32 | args[0].dwLowDateTime)
        finally:
            k.CloseHandle(w.HANDLE(handle))
    try:
        fields=Path("/proc",str(pid),"stat").read_bytes().rsplit(b") ",1)[1].split()
        return None if fields[0]==b"Z" else fields[19].decode()
    except FileNotFoundError:
        return None


def track(db, batch, run_id, pid, name):
    need(string(name,100),"请提供简短脚本名")
    row=db.execute("SELECT path,fingerprint FROM batches WHERE id=?",(batch,)).fetchone()
    need(row,"批次未登记")
    view=run(row[0],"inspect",expected=row[1])
    need(any(s["state"]=="running" and s.get("run")==run_id for s in view.get("states",{}).values()),"需要执行中卡的运行号")
    marker=process_identity(pid)
    need(marker,"脚本进程已退出")
    with db:
        db.execute("INSERT OR REPLACE INTO scripts VALUES(?,?,?,?,?,?)",(batch,run_id,pid,marker,name,int(time.time())))
    return dict(batch=batch,run=run_id,pid=pid,name=name)


def scripts(db, rows):
    items=[]
    for batch,run_id,pid,birth,name,at in db.execute("SELECT * FROM scripts ORDER BY started DESC"):
        card=next((x for x in rows if x["batch"]==batch and x["run"]==run_id),None)
        if not card:
            continue
        try:
            state="运行中" if process_identity(pid)==birth else "已退出"
        except OSError:
            state="无法读取"
        items.append(dict(batch=batch,id=card["id"],name=name,pid=pid,at=at,state=state))
    return items


def decide(db, request):
    need(isinstance(request,dict) and type(request.get("batch")) is int,"请求无效")
    batch=request["batch"]
    card=request["id"]
    choice=request["choice"]
    note=request.get("note","")
    need(choice in ("approve","reject") and string(note,300),"请填写审批意见")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT path,fingerprint FROM batches WHERE id=?",(batch,)).fetchone()
        need(row,"批次已移除")
        result=run(row[0],"decision",card,"local-operator",choice,note,
                   expected=(row[1],request["revision"]))
        need("frozen" not in result,"批次冻结，未批准")
        return result


def enrich(db, data, demo, codex):
    now=int(time.time())
    data.update(codex=demo or codex,scripts=scripts(db,data["cards"]),demo=demo,quota=None)
    if demo:
        data["quota"]=dict(at=now,windows={"300":dict(percent=62,reset=now+7200),"10080":dict(percent=37,reset=now+259200)})
        for n,b in enumerate(data["usage"]):
            b["points"]=[[now-i*3600,((i*37+n*84)%109+18)*13] for i in range(24)]
        for n,c in enumerate(x for x in data["cards"] if x["status"]=="running"):
            data["scripts"].append(dict(batch=c["batch"],id=c["id"],name=["readback_check.py","compare_runs.py"][n%2],
                pid=8320+n,at=now-185-37*n,state="运行中"))
    elif codex:
        data["quota"]=limits()
    return data
