"""Build a reproducible Python zipapp from an explicit file list. No network."""
import argparse,hashlib,sys,zipfile
from pathlib import Path
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/"src"))
from storage import VERSION
from accelerate import DIGEST

def build(skill,out):
    base=Path(skill).resolve()
    entries={}
    for n in ("__main__.py","runtime.py","accelerate.py","benchmark.py","demo.py","focus.py",
              "board.py","dashboard.py","board_ui.py","meter.py","server.py","storage.py","tc.py","plan.schema.json","pairs.demo.jsonl",
              "examples/plan.json","examples/work/readback.json"):
        entries[n]=(BASE/"src"/n).read_bytes()
        if n!="__main__.py" and entries[n]!=(base/"scripts"/n).read_bytes():
            raise ValueError(f"Skill source drift: {n}")
    for n in ("SKILL.md","agents/openai.yaml","references/operations.md"):
        entries["skill/"+n]=(base/n).read_bytes()
    for n in ("tests/test_dashboard.py","tests/board_smoke.py","tests/board_smoke.cjs","BOARD.md","LICENSE","MAINTENANCE.md","CHANGELOG.md","tests/test_board.py","windows_install.py","DEPLOYMENT.md","tests/test_windows_install.py","build.py","README.md","MEASURE.md","PROJECT-STATE.md","native/compile.ps1","native/lines.rs",
              "native/ar_lines.dll","tests/test_meter.py","tests/test_tc.py","tests/test_runtime.py",
              "reports/benchmark.json","reports/acceptance.md"):
        entries[n]=(BASE/n).read_bytes()
    if hashlib.sha256(entries["native/ar_lines.dll"]).hexdigest()!=DIGEST:
        raise ValueError("DLL digest mismatch")
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for path,raw in sorted(entries.items()):
            info=zipfile.ZipInfo(path,(2026,12,18,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            info.external_attr=0o100644<<16
            z.writestr(info,raw)
    with zipfile.ZipFile(out) as z:
        if z.testzip() or any(z.read(n)!=b for n,b in entries.items()):
            raise ValueError("bundle verification failed")
    print(hashlib.sha256(out.read_bytes()).hexdigest(),len(entries),out)

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--skill",type=Path,default=BASE/".agents"/"skills"/"run-taskcards")
    ap.add_argument("--out",type=Path,default=BASE/f"AgentRuntime-{VERSION}.pyz")
    opts=ap.parse_args()
    build(opts.skill,opts.out)
