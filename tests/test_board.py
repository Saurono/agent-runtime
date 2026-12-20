import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest

import board
from demo import prepare, play
from tc import run, load


class Dashboard(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.index = self.root / "view.sqlite3"
        self.db = board.connect(self.index)
        self.addCleanup(self.db.close)
        self.p = prepare(self.root / "批次 甲")
        run(self.p, "init")

    def test_group_and_resume(self):
        a = board.register(self.db, self.p, "研发", "检查")
        b = board.register(self.db, self.p, "验收", "交付", ["A2","A3"])
        self.assertEqual(a["batch"],b["batch"])
        board.register(self.db,self.p)
        snap = board.snapshot(self.db)
        self.assertEqual([x["stage"] for x in snap["cards"]], ["研发","验收","验收"])
        self.assertEqual(snap["cards"][1]["reason"]["depends"], ["A1"])
        receipt = run(self.p,"auto","A1","checker")
        self.assertEqual(board.snapshot(self.db)["cards"][0]["status"],"review")
        run(self.p,"verify",receipt["run"],"lead")
        self.assertEqual(board.snapshot(self.db)["done"],1)
        self.assertEqual(board.snapshot(self.db)["cards"][1]["status"],"ready")

    def test_projects(self):
        board.register(self.db,self.p)
        for project in ("EEV-REPLAY","DEV"):
            p=prepare(self.root/project)
            plan=load(p)
            plan["project"]=project
            p.write_text(json.dumps(plan),encoding="utf-8")
            play(p)
            board.register(self.db,p)
        snap=board.snapshot(self.db)
        self.assertEqual((len(snap["projects"]),snap["total"],snap["done"]),(2,9,4))
        self.assertEqual(board.snapshot(self.db,"EEV-REPLAY")["total"],6)
        self.assertEqual(board.snapshot(self.db,"DEV")["cards"][2]["status"],"approval")

    def test_read_only(self):
        board.register(self.db,self.p)
        db=self.p.parent/"state.sqlite3"
        before=db.read_bytes()
        (self.p.parent/"work"/"changed.txt").write_text("x")
        self.assertTrue(board.snapshot(self.db)["issues"])
        self.assertEqual(before,db.read_bytes())

    def test_bad_card(self):
        with self.assertRaises(ValueError):
            board.register(self.db,self.p,subset=["missing"])
        self.assertFalse(board.snapshot(self.db)["cards"])

    def test_missing_and_changed(self):
        board.register(self.db,self.p)
        q=prepare(self.root/"未初始化")
        board.register(self.db,q)
        self.assertEqual(len(board.snapshot(self.db)["issues"]),1)
        self.assertFalse((q.parent/"state.sqlite3").exists())
        self.p.write_text("{}",encoding="utf-8")
        self.assertEqual(len(board.snapshot(self.db)["issues"]),2)

    def test_http(self):
        board.register(self.db,self.p)
        with board.serve(self.index,0) as server:
            self.assertEqual(server.server_address[0],"127.0.0.1")
            t=threading.Thread(target=server.serve_forever,daemon=True)
            t.start()
            try:
                def fetch(path,method="GET",headers=None):
                    c=http.client.HTTPConnection(*server.server_address,timeout=4)
                    try:
                        c.request(method,path,headers={"X-Board-Key":server.key,**(headers or {})})
                        r=c.getresponse()
                        return r.status,r.read()
                    finally:
                        c.close()
                self.assertIn("任务总表",fetch("/")[1].decode())
                self.assertEqual(json.loads(fetch("/api/board")[1])["total"],3)
                self.assertEqual(fetch("/api/board",headers={"Host":"invalid"})[0],403)
                self.assertEqual(fetch("/api/board",headers={"Sec-Fetch-Site":"cross-site"})[0],403)
                self.assertEqual(fetch("/api/board","POST")[0],501)
                self.assertEqual(fetch("/plan.json")[0],404)
            finally:
                server.shutdown()
                t.join()
