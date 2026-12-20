"""Install the reviewed zipapp for all Windows users. Run with python -I."""
import argparse, ctypes, hashlib, json, os, subprocess, sys
import ntpath
from pathlib import Path

VERSION = "1.2.0"
APP = "AgentRuntime-" + VERSION + ".pyz"


def edit_path(value, folder, remove=False):
    parts = value.split(";") if value else []
    # PATH entries belong to Windows even when tests run on a POSIX host.
    norm = lambda s: ntpath.normcase(ntpath.normpath(s.strip().strip('"')))
    matches = [norm(p) == norm(folder) for p in parts]
    if remove:
        return ";".join(p for p, hit in zip(parts, matches) if not hit)
    if any(matches):
        return value
    # Prefer the newer entry only over previously installed runtime versions.
    import re
    for i, part in enumerate(parts):
        if (ntpath.dirname(norm(part)) == ntpath.dirname(norm(folder)) and
                re.fullmatch(r"agentruntime-\d+\.\d+\.\d+", ntpath.basename(norm(part)), re.I)):
            parts.insert(i, folder)
            return ";".join(parts)
    return ";".join(parts + [folder])


def check(app):
    for action in ("doctor", "demo"):
        raw = subprocess.check_output([sys.executable, "-I", "-B", str(app), action],
                                      timeout=120, cwd=app.parent)
        result = json.loads(raw)
        if action == "doctor" and (not result["ready"] or result["version"] != VERSION):
            raise RuntimeError("Unexpected version or failed doctor")
        if action == "demo" and not result.get("summary"):
            raise RuntimeError("Missing demo summary")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sha256")
    parser.add_argument("--uninstall", action="store_true")
    args = parser.parse_args()
    if sys.platform != "win32" or not sys.flags.isolated or sys.version_info < (3, 11):
        parser.error("Use Windows Python 3.11+ with -I")
    import winreg
    if not ctypes.windll.shell32.IsUserAnAdmin():
        parser.error("Administrator required")
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                        r"SOFTWARE\Microsoft\Windows\CurrentVersion",
                        0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
        root = Path(winreg.QueryValueEx(key, "ProgramFilesDir")[0]).resolve()
    folder = root / ("AgentRuntime-" + VERSION)
    python = Path(sys.executable).resolve()
    if not python.is_relative_to(root) or sys.prefix != sys.base_prefix:
        parser.error("Use a machine Python installed under Program Files")
    if not str(python).isascii() or "%" in str(python):
        parser.error("Unsupported Python path for cmd launcher")
    app = folder / APP
    cmd = folder / "agent-runtime.cmd"
    launcher = ('@echo off\r\n"' + str(python) + '" -I -B "%~dp0' + APP + '" %*\r\n').encode("ascii")
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                        r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment",
                        0, winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as key:
        old, kind = winreg.QueryValueEx(key, "Path")
        if kind not in (winreg.REG_SZ, winreg.REG_EXPAND_SZ):
            raise RuntimeError("Unsupported machine Path")
        new = edit_path(old, str(folder), args.uninstall)
        if args.uninstall:
            if folder.resolve() != folder or cmd.read_bytes() != launcher or set(folder.iterdir()) != {app, cmd}:
                raise RuntimeError("Unexpected installation contents; inspect manually")
            winreg.SetValueEx(key, "Path", 0, kind, new)
            cmd.unlink()
            app.unlink()
            folder.rmdir()
        else:
            payload = Path(__file__).with_name(APP).read_bytes()
            if hashlib.sha256(payload).hexdigest() != (args.sha256 or "").lower():
                parser.error("Missing or incorrect --sha256")
            if new == old or len(new) >= 32767:
                raise RuntimeError("Conflicting or oversized machine Path")
            folder.mkdir()
            try:
                with app.open("xb") as f:
                    f.write(payload)
                check(app)
                with cmd.open("xb") as f:
                    f.write(launcher)
                if winreg.QueryValueEx(key, "Path") != (old, kind):
                    raise RuntimeError("Machine Path changed; retry")
                winreg.SetValueEx(key, "Path", 0, kind, new)
            except BaseException:
                cmd.unlink(missing_ok=True)
                app.unlink(missing_ok=True)
                folder.rmdir()
                raise
    print("Removed" if args.uninstall else "Installed", folder, "- sign out and back in to refresh PATH")


if __name__ == "__main__":
    main()
