"""Run from the source root, using a fresh output directory."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def archive(path, files):
    with zipfile.ZipFile(path, "x", zipfile.ZIP_DEFLATED) as z:
        for f, name in files:
            z.write(f,name)
    with zipfile.ZipFile(path) as z:
        if z.testzip():
            raise ValueError("zip verification failed")

def package(out):
    folder=out/"Windows"
    folder.mkdir(parents=True,exist_ok=False)
    app=folder/"AgentRuntime-1.2.0.pyz"
    subprocess.run([sys.executable,"-B","build.py","--out",str(app)],check=True)
    for name in ("windows_install.py","LICENSE","BOARD.md","README.md","DEPLOYMENT.md","MAINTENANCE.md","PROJECT-STATE.md","CHANGELOG.md","MEASURE.md"):
        shutil.copyfile(name,folder/name)
    for f in Path("packaging").glob("*.cmd"):
        shutil.copyfile(f,folder/f.name)
    for name in ("verify_windows.py","setup120.py"):
        text=(Path("packaging")/name).read_text(encoding="utf-8").replace("@APP@",digest(app))
        if name=="setup120.py":
            text=text.replace("@INSTALL@",digest(folder/"windows_install.py")).replace("@VERIFY@",digest(folder/"verify_windows.py"))
        compile(text,name,"exec")
        (folder/name).write_text(text,encoding="utf-8",newline="\n")
    src=out/"AgentRuntime-1.2.0-Source.zip"
    files=[(Path(n),n) for n in ("build.py","package_windows.py","windows_install.py","LICENSE","BOARD.md","README.md","DEPLOYMENT.md","MAINTENANCE.md","PROJECT-STATE.md","CHANGELOG.md","MEASURE.md")]
    for directory in ("src","tests","reports","native","packaging",".agents/skills/run-taskcards"):
        files.extend((f,f.as_posix()) for f in Path(directory).rglob("*") if f.is_file() and "__pycache__" not in f.parts)
    archive(src,files)
    shutil.copyfile(src,folder/src.name)
    setup=out/"AgentRuntime-1.2.0-Setup.zip"
    archive(setup,[(f,f.name) for f in folder.iterdir()])
    (out/"SHA256SUMS").write_text("".join(digest(f)+"  "+f.name+"\n" for f in (setup,src,app)),encoding="ascii",newline="\n")

if __name__=="__main__":
    package(Path(sys.argv[1]))
