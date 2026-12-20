import os,sys,hashlib,subprocess,json,sqlite3
from pathlib import Path
base=Path(__file__).resolve().parent
app='AgentRuntime-1.2.0.pyz'
digest='@APP@'
def check(path,expected):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
        raise SystemExit('Hash mismatch: '+str(path))
check(base/app,digest)
check(base/'windows_install.py','@INSTALL@')
check(base/'verify_windows.py','@VERIFY@')
def validate(path):
    def run(action):
        return json.loads(subprocess.check_output([sys.executable,'-I','-B',str(path),action],timeout=120))
    d=run('doctor')
    if not d['ready'] or d['version']!='1.2.0' or run('demo')['summary']!=dict(saved=49,remaining=4,release=False):
        raise SystemExit('Runtime check failed')
    print('PASS doctor + demo',d['version'],'Python',sys.version.split()[0],'SQLite',sqlite3.sqlite_version,flush=True)
validate(base/app)
if sys.platform!='win32':
    sys.exit('Windows required for installation')
import ctypes,winreg
if ctypes.windll.shell32.IsUserAnAdmin():
    sys.exit('Start Install.cmd as a normal user. Approve only the installer UAC prompt.')
folder=Path(os.environ['ProgramFiles'])/'AgentRuntime-1.2.0'
if not folder.exists():
    ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    script="""$ErrorActionPreference='Stop'
$p=Start-Process -FilePath $env:AR_PY -ArgumentList ('-I -B "' + $env:AR_SETUP + '" --sha256 ' + $env:AR_HASH) -WorkingDirectory $env:SystemRoot -Verb RunAs -WindowStyle Hidden -PassThru -Wait
exit $p.ExitCode"""
    subprocess.run([str(ps),'-NoProfile','-NonInteractive','-Command',script],check=True,
        env=dict(os.environ,AR_PY=sys.executable,AR_SETUP=str(base/'windows_install.py'),AR_HASH=digest))
check(folder/app,digest)
with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment') as key:
    machine=winreg.QueryValueEx(key,'Path')[0]
if str(folder).lower() not in machine.lower().split(';'):
    sys.exit('Machine PATH registration missing')
os.environ['PATH']=os.path.expandvars(machine)+';'+os.environ['PATH']
subprocess.run([sys.executable,'-I','-B',str(base/'verify_windows.py')],check=True,cwd=folder.parent)
print('PASS system install and standard user verification. Sign out and back in to refresh PATH.')
