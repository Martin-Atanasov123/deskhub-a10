"""The Desktop / Start menu shortcut: made, pointing at the right program with an icon, and removed again.

    uv run python tests/test_winlinks.py
"""
import pathlib
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from deskhub import winlinks  # noqa: E402

problems = []


def check(cond, msg):
    if not cond:
        problems.append(msg)


if sys.platform == "win32":
    with tempfile.TemporaryDirectory() as d:
        winlinks._dir = lambda where: pathlib.Path(d) / where   # never touch the real Desktop
        check(not winlinks.installed("desktop"), "no icon at first")
        link = winlinks.install("desktop")
        check(link.is_file() and winlinks.installed("desktop") and not winlinks.installed("startmenu"), "icon made")
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:DH_LINK); "
                              "Write-Output $s.TargetPath; Write-Output $s.Arguments; Write-Output $s.IconLocation",
                              ], capture_output=True, text=True, env={**__import__("os").environ, "DH_LINK": str(link)}).stdout.splitlines()
        exe, args, icon = (out + ["", "", ""])[:3]
        check(pathlib.Path(exe).is_file() and exe.lower().endswith(("pythonw.exe", "python.exe", "deskhub.exe")), f"target: {exe}")
        check("deskhub.app" in args, f"arguments: {args!r}")
        check(icon.lower().endswith((".ico", ",0")) or ".ico" in icon.lower(), f"icon: {icon!r}")
        winlinks.install("desktop")   # again: refreshed, no error
        check(winlinks.remove("desktop") and not winlinks.installed("desktop"), "icon removed")
        check(not winlinks.remove("desktop"), "removing a missing icon says so")

print("PROBLEMS:" if problems else "OK", *problems, sep="\n" if problems else " ")
sys.exit(1 if problems else 0)
