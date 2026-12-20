"""Local and zipapp resource helpers."""
import os, sys, zipfile, json, shutil
from pathlib import Path

HERE=Path(__file__).resolve().parent
VERSION="1.2.0"

def bundled():
    return not HERE.is_dir() and zipfile.is_zipfile(sys.argv[0])

def data(name):
    if bundled():
        with zipfile.ZipFile(sys.argv[0]) as z:
            return z.read(name)
    return (HERE/name).read_bytes()

def dump_new(p,value):
    with Path(p).open("x", encoding="utf-8",newline="\n") as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write("\n")

def export(dest,skill=False):
    """Export a new installation tree. Do not execute or merge existing files."""
    if not bundled():
        raise ValueError("导出请直接调用发布版 .pyz")
    given=Path(dest)
    if given.is_symlink() or (given.exists() and getattr(given.lstat(),"st_file_attributes",0)&1024):
        raise ValueError("目标不可为链接或重解析点")
    target=given.resolve()
    if skill:
        if not target.is_dir(): raise ValueError("项目根目录不存在")
        for part in (".agents","skills","run-taskcards"):
            target=target/part
            if target.is_symlink() or (target.exists() and getattr(target.lstat(),"st_file_attributes",0)&1024):
                raise ValueError("安装路径不允许链接")
    if target.exists():
        raise ValueError("目标已存在，未覆盖")
    with zipfile.ZipFile(sys.argv[0]) as z:
        listing={}
        for src in z.namelist():
            if src.startswith("native/") and src.endswith("ar_lines.dll") and skill:
                listing["native/ar_lines.dll"]=src
                continue
            if skill and src=="LICENSE":
                listing["LICENSE"]=src
                continue
            if src.startswith("skill/"):
                dst=src[6:] if skill else ".agents/skills/run-taskcards/"+src[6:]
            elif skill:
                if not (src.endswith(".py") or src.startswith("examples/") or src in ("plan.schema.json","pairs.demo.jsonl")): continue
                if src=="windows_install.py" or src.startswith(("tests/","native/","reports/")) or src in ("__main__.py","build.py"): continue
                dst="scripts/"+src
            else:
                dst=src if src.startswith(("native/","tests/","reports/")) or src in ("BOARD.md","LICENSE","MAINTENANCE.md","CHANGELOG.md","windows_install.py","DEPLOYMENT.md","README.md","MEASURE.md","build.py","PROJECT-STATE.md") else "src/"+src
            if not skill and src=="native/ar_lines.dll":
                listing[".agents/skills/run-taskcards/native/ar_lines.dll"]=src
            if not skill and dst.startswith("src/") and src!="__main__.py":
                listing[".agents/skills/run-taskcards/scripts/"+src]=src
            listing[dst]=src
        for dst in listing:
            if "\\" in dst or ":" in dst or dst.startswith("/") or set(dst.split("/"))&{"",".",".."}:
                raise ValueError("发布文件路径无效")
        target.mkdir(parents=True,exist_ok=False)
        for destname,source in listing.items():
            f=target/destname
            f.parent.mkdir(exist_ok=True,parents=True)
            with f.open("xb") as out: out.write(z.read(source))
    return {"installed":str(target),"files":len(listing),"scope":"project" if skill else "standalone"}
