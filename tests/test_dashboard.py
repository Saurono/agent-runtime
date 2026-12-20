import datetime
import http.client
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest

import board
import dashboard
from demo import prepare, play
from tc import run


class Dash(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.path=prepare(self.root/"demo")
        self.index=self.root/"index.sqlite3"
        self.db=board.connect(self.index)
        self.addCleanup(self.db.close)
        board.register(self.db,self.path)
    def request(self):
        play(self.path)
        c=board.snapshot(self.db)["cards"][-1]
        return dict(batch=c["batch"],id=c["id"],revision=c["revision"],choice="approve",note="现场人工复查")
    def test_decision(self):
        req=self.request()
        dashboard.decide(self.db,req)
        with self.assertRaises(ValueError):
            dashboard.decide(self.db,req)
        snap=board.snapshot(self.db)
        self.assertEqual(snap["cards"][-1]["status"],"approved")
        self.assertEqual(snap["done"],2)
        self.assertFalse(run(self.path,"next")["next"])
        self.assertEqual(run(self.path,"history")[-1]["action"],"decision")
    def test_reject(self):
        req=self.request()
        dashboard.decide(self.db,dict(req,choice="reject"))
        self.assertEqual(board.snapshot(self.db)["cards"][-1]["status"],"rejected")
    def test_stale(self):
        req=self.request()
        for change in (dict(revision="old"),dict(note=" "),dict(id="A1"),dict(choice="execute")):
            with self.assertRaises(ValueError):
                dashboard.decide(self.db,dict(req,**change))
        self.assertEqual(board.snapshot(self.db)["cards"][-1]["status"],"approval")
    def test_process(self):
        run(self.path,"init")
        r=run(self.path,"auto","A1","check")
        run(self.path,"verify",r["run"],"lead")
        j=run(self.path,"claim","A2","worker")
        dashboard.track(self.db,1,j["run"],os.getpid(),"sample.py")
        rows=board.snapshot(self.db)["cards"]
        self.assertEqual(dashboard.scripts(self.db,rows)[0]["state"],"运行中")
        with self.assertRaises(ValueError):
            dashboard.track(self.db,1,"stale",os.getpid(),"sample.py")
        self.db.execute("UPDATE scripts SET birth='old'")
        self.assertEqual(dashboard.scripts(self.db,rows)[0]["state"],"已退出")
    def test_usage(self):
        run(self.path,"init")
        r=run(self.path,"auto","A1","check")
        run(self.path,"verify",r["run"],"lead")
        j=run(self.path,"claim","A2","worker")
        run(self.path,"stop",j["run"],"worker","interrupted","暂停",tokens=431)
        self.assertEqual(sum(v for _,v in board.snapshot(self.db)["usage"][0]["points"]),431)
    def test_limits(self):
        now=1797749000
        day=datetime.datetime.fromtimestamp(now,datetime.timezone.utc)
        d=self.root/"sessions"/day.strftime("%Y/%m/%d")
        d.mkdir(parents=True)
        record=dict(timestamp=day.isoformat(),type="event_msg",payload=dict(type="token_count",
            rate_limits=dict(primary=dict(window_minutes=300,used_percent=31,resets_at=now+100),
                             secondary=dict(window_minutes=10080,used_percent=29,resets_at=now+600))))
        (d/"rollout-test.jsonl").write_text(json.dumps(record),encoding="utf-8")
        self.assertEqual(dashboard.limits(self.root,now)["windows"]["300"]["percent"],31)
        self.assertNotIn("300",dashboard.limits(self.root,now+101)["windows"])
        self.assertIsNone(dashboard.limits(self.root,now+601))
    def test_api(self):
        req=self.request()
        with board.serve(self.index,0) as srv:
            t=threading.Thread(target=srv.serve_forever,daemon=True)
            t.start()
            try:
                def post(key,origin):
                    c=http.client.HTTPConnection(*srv.server_address,timeout=5)
                    c.request("POST","/api/decision",json.dumps(req),{"X-Board-Key":key,
                        "Origin":origin,"Content-Type":"application/json"})
                    r=c.getresponse()
                    r.read()
                    c.close()
                    return r.status
                origin="http://"+srv.authority
                self.assertEqual(post("wrong",origin),403)
                self.assertEqual(post(srv.key,"https://invalid"),403)
                self.assertEqual(post(srv.key,origin),200)
                self.assertEqual(post(srv.key,origin),409)
            finally:
                srv.shutdown()
                t.join()
