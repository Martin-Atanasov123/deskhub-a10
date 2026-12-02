"""DeskHub's own icons: one on the Desktop and one in the Start menu, each a plain Windows shortcut that
starts the app (or, when it is already running, brings up its control panel).

The "Start with Windows" shortcut is separate (install_startup.py).
"""
import ctypes
import os
import pathlib
import subprocess
import sys

COMPANION_DIR = pathlib.Path(__file__).resolve().parents[1]
LINK_NAME = "DeskHub.lnk"
CSIDL = {"desktop": 0x10, "startmenu": 0x02}   # CSIDL_DESKTOPDIRECTORY, CSIDL_PROGRAMS (Start menu > Programs)


def _dir(where: str) -> pathlib.Path:
    """The user's Desktop or Start menu folder (wherever Windows keeps it, OneDrive included)."""
    buf = ctypes.create_unicode_buffer(520)
    if ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL[where], None, 0, buf) != 0:
        raise OSError(f"Windows would not name the {where} folder")
    return pathlib.Path(buf.value)


def link_path(where: str) -> pathlib.Path:
    return _dir(where) / LINK_NAME


def installed(where: str) -> bool:
    try:
        return link_path(where).is_file()
    except OSError:
        return False


def _target() -> tuple[pathlib.Path, str, pathlib.Path, str]:
    """(program, arguments, working folder, icon) the shortcut runs."""
    if getattr(sys, "frozen", False):   # the downloaded DeskHub.exe carries its own icon
        exe = pathlib.Path(sys.executable)
        return exe, "", exe.parent, f"{exe},0"
    pyw = pathlib.Path(sys.executable).with_name("pythonw.exe")
    ico = COMPANION_DIR.parent / "packaging" / "deskhub.ico"
    return (pyw if pyw.is_file() else pathlib.Path(sys.executable), "-m deskhub.app", COMPANION_DIR,
            str(ico) if ico.is_file() else "")


def install(where: str) -> pathlib.Path:
    """Create (or refresh) the shortcut; returns its path."""
    link = link_path(where)
    link.parent.mkdir(parents=True, exist_ok=True)
    exe, args, workdir, icon = _target()
    env = {**os.environ, "DH_LINK": str(link), "DH_EXE": str(exe), "DH_ARGS": args, "DH_DIR": str(workdir), "DH_ICON": icon}
    script = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:DH_LINK); "
              "$s.TargetPath = $env:DH_EXE; $s.Arguments = $env:DH_ARGS; $s.WorkingDirectory = $env:DH_DIR; "
              "$s.Description = 'DeskHub: show your PC on your phone'; "
              "if ($env:DH_ICON) { $s.IconLocation = $env:DH_ICON }; $s.Save()")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                   env=env, check=True, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return link


def remove(where: str) -> bool:
    """Delete the shortcut; returns whether there was one."""
    link = link_path(where)
    if link.is_file():
        link.unlink()
        return True
    return False
