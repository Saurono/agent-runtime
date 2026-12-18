import json, tempfile, unittest, copy
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from tc import compact, load, run, Refused, plan_items, pointer, validate, walk
from demo import prepare, play
from focus import scan, extract
from meter import examine

def put(p,v):
    p.write_text(compact(v),encoding="utf-8")

class Trial(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.folder=Path(t.name)
        self.path=prepare(self.folder/"p")
        self.root=self.path.parent/"work"
        self.plan=load(self.path)
        self.card=self.plan["cards"][1]
        self.sample={"saved":49,"remaining":4,"release":False}

    def do(self,*args,**kw):
        return run(self.path,*args,**kw)

    def start(self):
        self.do("init")
        result=self.do("auto","A1","bot")
        self.do("verify",result["run"],"lead")
        return self.do("claim","A2","worker")["run"]

    def twin(self,share=False):
        self.card["need"]=[]
        self.card["review"]=[]
        peer=copy.deepcopy(self.card)
        peer.update(id="B",write=["other.json"],locks=["summary" if share else "other"])
        for a in peer["checks"]: a["file"]="other.json"
        self.plan.update(parallel=2,cards=[self.card,peer])
        put(self.path,self.plan)
        self.do("init")

    def test_demo(self):
        self.assertIn("A3",play(self.path)["queue"]["held"])

    def test_missing_dependency(self):
        self.card["need"]=["missing"]
        self.assertRaises(Refused,plan_items,self.plan)

    def test_cycle(self):
        self.plan["cards"][0]["need"]=["A2"]
        self.assertRaises(Refused,plan_items,self.plan)

    def test_implicit_dependency(self):
        self.plan["cards"][2]["need"]=[]
        self.assertRaises(Refused,plan_items,self.plan)

    def test_traversal_and_alias(self):
        for v in ("../x","C:/x","a//b","./x","x.","CON","secret:meta","a\\b","/tmp/x",".git/config","READBACK.JSON"):
            self.card["read"]=[v]
            self.assertRaises(Refused,plan_items,self.plan)

    def test_bad_criteria(self):
        self.card["checks"].append({"file":"summary.json","ptr":"/saved","eq":53})
        self.assertRaises(Refused,plan_items,self.plan)

    def test_duplicate_keys(self):
        self.path.write_text('{"cards":[],"cards":[]}',encoding="utf-8")
        self.assertRaises(Refused,load,self.path)

    def test_wrong_type(self):
        key=self.start()
        self.sample["release"]=0
        put(self.root/"summary.json",self.sample)
        self.assertEqual(self.do("submit",key,"worker")["state"],"blocked")

    def test_pointer(self):
        self.assertEqual(pointer({"a/b":[{"~":0}]},"/a~1b/0/~0"),0)
        self.assertRaises(Refused,pointer,["ok"],"/-1")

    def test_initialization_and_queue(self):
        self.do("init")
        self.assertRaises(Refused,self.do,"init")
        self.assertEqual(self.do("next")["next"],["A1"])
        self.assertRaises(Refused,self.do,"claim","A2","worker")
        self.assertRaises(Refused,self.do,"claim","A3","worker")

    def test_interrupted(self):
        key=self.start()
        self.assertIn("A2",self.do("next")["running"])
        self.do("stop",key,"lead",reason="interrupted",note="确认进程已停，保存了第一页")
        self.assertRaises(Refused,self.do,"retry","A2","lead")
        self.assertRaises(Refused,self.do,"retry","A2","worker",delta="改用小批次")
        self.do("retry","A2","lead",delta="改用小批次")
        new=self.do("claim","A2","worker")
        self.assertIn("第一页",new["resume"]["last_stop"]["note"])
        self.assertRaises(Refused,self.do,"submit",key,"worker")
        self.assertEqual("halted",self.do("submit",new["run"],"worker")["state"])
        self.assertRaises(Refused,self.do,"retry","A2","lead",delta="再次尝试")

    def test_freeze_quota(self):
        key=self.start()
        self.do("stop",key,"lead",reason="quota",note="guard frozen")
        self.assertIn("frozen",self.do("next"))

    def test_unknown_file(self):
        key=self.start()
        (self.root/"test.py").write_text("pass")
        self.assertIn("frozen",self.do("submit",key,"worker"))
        self.assertIn("frozen",self.do("status"))

    def test_changed_input(self):
        key=self.start()
        put(self.root/"readback.json",[])
        self.assertIn("frozen",self.do("submit",key,"worker"))

    def test_existing_not_a_delivery(self):
        put(self.root/"summary.json",self.sample)
        key=self.start()
        self.assertEqual(self.do("submit",key,"worker")["state"],"blocked")

    def test_stale_after_submit(self):
        key=self.start()
        put(self.root/"summary.json",self.sample)
        self.do("submit",key,"worker")
        put(self.root/"summary.json",{})
        self.assertIn("frozen",self.do("verify",key,"lead"))

    def test_identity_and_missing_proof(self):
        key=self.start()
        put(self.root/"summary.json",self.sample)
        self.assertRaises(Refused,self.do,"submit",key,"peer")
        self.do("submit",key,"worker")
        self.assertRaises(Refused,self.do,"verify",key,"worker")
        self.assertRaises(Refused,self.do,"verify",key,"lead")
        p=self.folder/"proof.json"
        put(p,dict(run=key,reviewer="lead",digest="wrong",results={}))
        self.assertRaises(Refused,self.do,"verify",key,"lead",proof=p)
        self.assertEqual("blocked",self.do("reject",key,"lead",reason="quality",note="复算无依据")["state"])

    def test_plan_changed(self):
        self.do("init")
        self.card["checks"][0]["eq"]=0
        put(self.path,self.plan)
        self.assertRaises(Refused,self.do,"next")

    def test_lock(self):
        self.twin(True)
        self.assertEqual(self.do("next")["held"]["B"]["conflict"],["summary"])
        self.do("claim","A2","alice")
        self.assertRaises(Refused,self.do,"claim","B","bob")

    def test_double_claim(self):
        self.twin()
        def claim(actor):
            try: self.do("claim","A2",actor);return 1
            except Refused: return 0
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(claim,["alice","bob"])),1)

    def test_parallel(self):
        self.twin()
        a=self.do("claim","A2","alice")["run"]
        self.assertRaises(Refused,self.do,"claim","B","alice")
        b=self.do("claim","B","bob")["run"]
        put(self.root/"summary.json",self.sample)
        put(self.root/"other.json",self.sample)
        self.do("submit",a,"alice")
        self.assertRaises(Refused,self.do,"verify",a,"lead")
        self.do("submit",b,"bob")
        for key in (a,b): self.do("verify",key,"lead")
        self.assertEqual(len(self.do("next")["done"]),2)

    def test_digest_and_text(self):
        f=walk(self.root)
        p="readback.json"
        for a in [{"file":p,"sha256":f[p]},{"file":p,"text":(self.root/p).read_text(encoding="utf-8")}]:
            self.assertFalse(validate(self.root,dict(checks=[a]),f))

    def test_legacy_missing_header(self):
        (self.folder/"D63-usb.md").write_text("plain",encoding="utf-8")
        self.assertEqual(scan(self.folder,"capture")["flagged"],1)

    def test_projection(self):
        out=extract(("x"*500+"match\nmatch\nmatch").encode(),"match",limit=2,width=48)
        self.assertEqual([out[k] for k in ("next","clipped","matches")],[2,1,3])

    def test_recovered_transport(self):
        p=self.folder/"trace.jsonl"
        events=[{"type":"thread.started","thread_id":"a"},
                {"type":"item.completed","item":{"type":"error","message":"Model metadata for X not found"}},
                {"type":"turn.started"},{"type":"error","message":"Reconnecting... 1/5"},
                {"type":"turn.completed","usage":{"input_tokens":11,"output_tokens":5}}]
        p.write_text("\n".join(map(compact,events)),encoding="utf-8")
        self.assertEqual(examine(p)["total"],16)
        p.write_text("\n".join(map(compact,events[:-1])),encoding="utf-8")
        self.assertEqual(examine(p)["status"],"unknown")

if __name__=="__main__":
    unittest.main()
