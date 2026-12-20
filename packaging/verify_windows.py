"""Run from a fresh non-elevated terminal after signing back in."""
import ctypes, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

def require(ok, message):
    if not ok:
        raise SystemExit(message)

require(sys.platform == "win32", "Windows required")
require(not ctypes.windll.shell32.IsUserAnAdmin(), "Use a standard shell")
folder = Path(os.environ.get("ProgramW6432", os.environ["ProgramFiles"])) / "AgentRuntime-1.2.0"
cmd = folder / "agent-runtime.cmd"
found = shutil.which("agent-runtime")
require(found and Path(found).resolve() == cmd.resolve(), "Missing or shadowed command: " + str(found))
app = folder / "AgentRuntime-1.2.0.pyz"
require(hashlib.sha256(app.read_bytes()).hexdigest() == "@APP@", "Unexpected package")
def run(action):
    return subprocess.check_output([str(cmd), action], cwd=folder, timeout=120).decode("utf-8").strip()
require(run("--version") == "1.2.0", "Wrong version")
require(json.loads(run("doctor"))["ready"] is True, "Doctor failed")
summary = json.loads(run("demo"))["summary"]
require(summary == dict(saved=49, remaining=4, release=False), "Demo mismatch")
print("PASS", cmd, summary)
