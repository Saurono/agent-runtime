"""Cross-project index. Snapshots are read-only. Explicit decisions are audited."""
import argparse
import contextlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import webbrowser, secrets, hmac
import dashboard
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from tc import load, need, plan_items, run, sha, string
from board_ui import PAGE


def connect(index):
    index.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(index, timeout=3)
    db.execute("""CREATE TABLE IF NOT EXISTS batches(
        id INTEGER PRIMARY KEY AUTOINCREMENT, location TEXT UNIQUE, path TEXT,
        project TEXT, fingerprint TEXT, groups_json TEXT)""")
    db.execute("""CREATE TABLE IF NOT EXISTS scripts(
        batch INTEGER,run TEXT,pid INTEGER,birth TEXT,name TEXT,started INTEGER,
        PRIMARY KEY(batch,run,pid))""")
    return db


def register(db, path, stage=None, task=None, subset=None):
    path = Path(path).resolve(strict=True)
    plan = load(path)
    cards = plan_items(plan)
    project = plan["project"]
    key = os.path.normcase(str(path.parent))
    ids = subset or list(cards)
    need(set(ids) <= cards.keys(), "任务卡不存在")
    for value in (stage, task):
        need(value is None or string(value, 120), "阶段或任务名无效")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT id,fingerprint,groups_json FROM batches WHERE location=?", (key,)).fetchone()
        if row:
            ident, fingerprint, groups = row
            need(sha(plan) == fingerprint, "已登记的计划发生变化，请另开批次")
            groups = json.loads(groups)
        else:
            groups = {i: ["未分阶段", path.parent.name or project] for i in cards}
        for i in ids:
            old = groups[i]
            groups[i] = [stage or old[0], task or old[1]]
        encoded = json.dumps(groups, ensure_ascii=False)
        if row:
            db.execute("UPDATE batches SET groups_json=?,path=? WHERE id=?", (encoded,str(path),ident))
        else:
            ident = db.execute("INSERT INTO batches(location,path,project,fingerprint,groups_json) VALUES(?,?,?,?,?)",
                               (key,str(path),project,sha(plan),encoded)).lastrowid
    return dict(batch=ident, project=project, cards=len(cards), grouped=ids)


def snapshot(db, project=None):
    rows, issues, usage = [], [], []
    for ident, path, name, fingerprint, groups in db.execute(
            "SELECT id,path,project,fingerprint,groups_json FROM batches ORDER BY project,id"):
        if project is not None and name != project:
            continue
        try:
            plan = load(path)
            need(sha(plan) == fingerprint, "计划已改变，暂停汇总")
            cards = plan_items(plan)
            grouping = json.loads(groups)
            view = run(path, "inspect", expected=fingerprint)
            if "frozen" in view:
                issues.append(dict(batch=ident, project=name, reason="冻结或文件变动", detail=view["frozen"]))
                continue
            batch = []
            for cid, card in cards.items():
                state = view["states"][cid]
                reason = view["held"].get(cid)
                stage, task = grouping[cid]
                status = state["state"]
                if reason is not None:
                    status = "approval" if "approval" in reason else "held"
                elif cid in view["next"]:
                    status = "ready"
                if state.get("decision"):
                    status="approved" if state["decision"]["choice"]=="approve" else "rejected"
                batch.append(dict(revision=view["revision"],decision=state.get("decision"),
                                  checks=card["checks"],rules=plan["rules"],locks=card["locks"],
                                  read=card["read"],write=card["write"],tokens=state.get("tokens"),project=name, stage=stage, task=task, batch=ident,
                                  id=cid, goal=card["goal"], mode=card["mode"], need=card["need"],
                                  status=status, raw=state["state"], reason=reason,
                                  owner=state.get("worker"), run=state.get("run"),
                                  attempt=state["attempt"], review=card["review"]))
            usage.append(dict(project=name,batch=ident,points=view["points"],unknown=view.get("budget",{}).get("unknown_runs",0)))
            rows.extend(batch)
        except (ValueError, KeyError, TypeError, OSError, sqlite3.Error, IndexError, AttributeError, RecursionError) as exc:
            issues.append(dict(batch=ident, project=name, reason=str(exc)[:240]))
    projects = {}
    for item in rows + issues:
        p = projects.setdefault(item["project"],dict(total=0,done=0,issues=0))
        if "status" in item:
            p["total"] += 1
            p["done"] += int(item["status"] == "done")
        else:
            p["issues"] += 1
    return dict(projects=projects, total=len(rows), done=sum(p["done"] for p in projects.values()),
                cards=rows, issues=issues,usage=usage)


def review_key(secret, card):
    identity=json.dumps([card["project"],card["batch"],card["id"]]).encode()
    return hmac.digest(secret,identity,"sha256").hex()


def serve(index, port, demo=False, codex=False):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            if self.path!="/api/decision":
                return self.send_error(501)
            if (self.headers.get("Host")!=self.server.authority or
                self.headers.get("Origin")!="http://"+self.server.authority or
                self.headers.get("Content-Type")!="application/json" or
                not secrets.compare_digest(self.headers.get("X-Board-Key","").encode(),self.server.key.encode())):
                return self.send_error(403)
            try:
                self.connection.settimeout(4)
                size=int(self.headers.get("Content-Length",0))
                need(0<size<=8192,"请求过大")
                body=json.loads(self.rfile.read(size))
                with contextlib.closing(connect(index)) as db:
                    result=dashboard.decide(db,body)
                code=200
            except (TypeError,KeyError,AttributeError,OSError,ValueError,sqlite3.Error,RecursionError) as exc:
                result={"error":str(exc)[:180]}
                code=409
            data=json.dumps(result).encode()
            self.send_response(code)
            self.send_header("Content-Type","application/json")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.headers.get("Host") != self.server.authority or self.headers.get("Sec-Fetch-Site") == "cross-site":
                return self.send_error(403)
            if self.path == "/":
                payload, kind = PAGE.encode(), "text/html"
            elif self.path == "/api/board":
                try:
                    with contextlib.closing(connect(index)) as db:
                        key=self.headers.get("X-Board-Key","").encode()
                        full=secrets.compare_digest(key,self.server.key.encode())
                        if not full and key not in self.server.issued:
                            return self.send_error(403)
                        data=snapshot(db)
                        if full:
                            data=dashboard.enrich(db,data,demo,codex)
                            for card in data["cards"]:
                                if card["status"] in ("review","approved","rejected"):
                                    card["view"]=review_key(self.server.review_secret,card)
                                    self.server.issued.add(card["view"].encode())
                        else:
                            card=next((c for c in data["cards"] if secrets.compare_digest(
                                key,review_key(self.server.review_secret,c).encode())),None)
                            if card is None:
                                return self.send_error(403)
                            data={"card":card,"demo":demo}
                        payload = json.dumps(data, ensure_ascii=False).encode()
                except (OSError, sqlite3.Error):
                    return self.send_error(503)
                kind = "application/json"
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Type",kind+"; charset=utf-8")
            self.send_header("Content-Length",str(len(payload)))
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(payload)

    server = ThreadingHTTPServer(("127.0.0.1",port),Handler)
    server.issued=set()
    server.review_secret=secrets.token_bytes(32)
    server.key=secrets.token_urlsafe(32)
    server.authority = "127.0.0.1:"+str(server.server_port)
    return server


def main(args):
    p = argparse.ArgumentParser(prog="agent-runtime board",description="本地网页任务看板与人工审批")
    p.add_argument("--index",type=Path,default=Path(os.environ.get("AR_BOARD_HOME",Path.home()/".agent-runtime"))/"board.sqlite3")
    commands = p.add_subparsers(dest="action")
    add = commands.add_parser("add",help="登记批次或按卡调整阶段和任务")
    add.add_argument("plan")
    add.add_argument("--stage")
    add.add_argument("--task")
    add.add_argument("--cards",nargs="+")
    commands.add_parser("remove",help="仅移除索引").add_argument("batch",type=int)
    commands.add_parser("list",help="查看批次路径")
    commands.add_parser("status",help="实时 JSON 总表").add_argument("--project")
    tr=commands.add_parser("track",help="跟踪执行卡已启动的进程")
    tr.add_argument("batch",type=int)
    tr.add_argument("run")
    tr.add_argument("pid",type=int)
    tr.add_argument("name")
    web = commands.add_parser("serve",help="启动本地网页")
    web.add_argument("--codex",action="store_true",help="仅提取 Codex 额度快照")
    web.add_argument("--demo",action="store_true",help="展示临时示例，不读取真实索引")
    web.add_argument("--port",default=8765,type=int)
    web.add_argument("--no-browser",action="store_true")
    opt = p.parse_args(args)
    with contextlib.ExitStack() as stack:
        index = opt.index.resolve()
        if getattr(opt,"demo",False):
            import tempfile
            from demo import prepare, play
            root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
            index = root/"demo.sqlite3"
            with contextlib.closing(connect(index)) as db:
                for i, project in enumerate(("EEV-REPLAY","EEV-REPLAY","Lab-Test","Lab-Test")):
                    path = prepare(root/str(i))
                    plan = load(path)
                    plan["project"] = project
                    path.write_text(json.dumps(plan,ensure_ascii=False),encoding="utf-8")
                    if i>=2:
                        plan["cards"][1]["goal"]=["核对低负荷运行记录，汇总采样偏差","对比两组试验结果并生成差异报告"][i-2]
                        path.write_text(json.dumps(plan,ensure_ascii=False),encoding="utf-8")
                    if not i:
                        play(path)
                    else:
                        run(path,"init")
                        if i==1:
                            run(path,"auto","A1","checker")
                        else:
                            r=run(path,"auto","A1","checker")
                            run(path,"verify",r["run"],"lead")
                            run(path,"claim","A2","worker"+str(i))
                    stage = ["历史读回","二次复测","数据验证","对照试验"][i]
                    register(db,path,stage,"数据核对")
                    register(db,path,stage,"报告与审批",["A2","A3"])
        return execute(opt,index)


def execute(opt,index):
    with contextlib.closing(connect(index)) as db:
        if opt.action=="add":
            out=register(db,opt.plan,opt.stage,opt.task,opt.cards)
        elif opt.action=="track":
            out=dashboard.track(db,opt.batch,opt.run,opt.pid,opt.name)
        elif opt.action=="remove":
            with db:
                db.execute("DELETE FROM scripts WHERE batch=?",(opt.batch,))
                need(db.execute("DELETE FROM batches WHERE id=?",(opt.batch,)).rowcount,"批次未登记")
            out=dict(removed=opt.batch)
        elif opt.action=="list":
            out=[dict(batch=i,project=n,plan=path) for i,n,path in db.execute("SELECT id,project,path FROM batches ORDER BY id")]
        elif opt.action=="status":
            out=snapshot(db,opt.project)
        else:
            out=None
    if out is not None:
        print(json.dumps(out,ensure_ascii=False,indent=2))
        return 3 if isinstance(out,dict) and out.get("issues") else 0
    with serve(index,getattr(opt,"port",8765),getattr(opt,"demo",False),getattr(opt,"codex",False) or bool(os.getenv("CODEX_THREAD_ID"))) as server:
        url="http://"+server.authority+"/#"+server.key
        print(url,flush=True)
        if not getattr(opt,"no_browser",False):
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0
