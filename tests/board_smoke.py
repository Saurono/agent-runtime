"""Invoke with Python, passing the pyz path. Requires Node 18+ for the JS test."""
import subprocess, sys
from pathlib import Path
p=subprocess.Popen([sys.executable,"-I","-B",sys.argv[1],"board","serve","--demo","--no-browser","--port","0"],stdout=subprocess.PIPE,text=True)
try:
    url=p.stdout.readline().strip()
    if not url.startswith("http://127.0.0.1:"):
        raise ValueError(url)
    subprocess.run(["node",str(Path(__file__).with_suffix(".cjs")),url],check=True,timeout=20)
finally:
    p.terminate()
    p.wait(timeout=10)
