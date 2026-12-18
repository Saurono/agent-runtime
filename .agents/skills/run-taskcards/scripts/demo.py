"""可重复的离线演示。只在临时目录或指定的全新目录里操作。"""
import argparse, json, shutil, sys, tempfile
from pathlib import Path
from tc import compact, run, load, need
from storage import data

def prepare(dst):
    dst=Path(dst)
    dst.mkdir(parents=True,exist_ok=False)
    (dst/"work").mkdir()
    for p in ("plan.json","work/readback.json"):
        (dst/p).write_bytes(data("examples/"+p))
    return dst/"plan.json"

def play(plan):
    run(plan,"init")
    receipt=run(plan,"auto","A1","checker")
    need(receipt["state"]=="review","输入核对失败")
    run(plan,"verify",receipt["run"],"lead")
    job=run(plan,"claim","A2","worker")
    root=Path(job["root"])
    saved=sum(x["Count"] for x in load(root/"readback.json"))
    summary=dict(saved=saved,remaining=53-saved,release=False)
    (root/"summary.json").write_text(compact(summary),encoding="utf-8")
    receipt=run(plan,"submit",job["run"],"worker",tokens=0)
    need(receipt["state"]=="review","执行自检失败")
    # Simulate the lead's distinct readback using an independent check.
    counts={x["Page"]:x["Count"] for x in load(root/"readback.json")}
    result=load(root/"summary.json")
    need(counts=={"P1.esch2":20,"P2.esch2":21,"P3.esch2":8}
         and result["saved"]==20+21+8 and result["remaining"]+result["saved"]==53,
         "模拟主控复算不通过")
    proof=plan.parent/"proof.json"
    proof.write_text(compact(dict(run=job["run"],digest=receipt["digest"],reviewer="lead",
        results={job["card"]["review"][0]:{"pass":True,"evidence":"演示复算 readback.json 三页 20+21+8=49，53-49=4，仅计数。"}})),encoding="utf-8")
    run(plan,"verify",job["run"],"lead",proof=proof)
    view=run(plan,"next")
    need(set(view["done"])=={"A1","A2"} and "A3" in view["held"] and not view["next"],"外部动作未拦截")
    return {"demo":"同一脚本模拟两角色，未调用模型或 EDA", "summary":result,"queue":view}

if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--new",help="仅创建可手动练习的新目录，不运行卡")
    opts=ap.parse_args()
    if opts.new:
        print(prepare(opts.new).resolve())
    else:
        with tempfile.TemporaryDirectory() as d:
            print(json.dumps(play(prepare(Path(d)/"sample")),ensure_ascii=False,indent=2))
