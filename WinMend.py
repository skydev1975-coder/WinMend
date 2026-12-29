# WinMend - fix Windows 11 in a few clicks
# Free and open source. Made by skyDev · Anti Ripple · https://antiripple.github.io
#
# Every button runs Windows' own built-in repair tools (DISM, SFC, chkdsk,
# bcdedit, manage-bde, PowerShell). Nothing is downloaded from strange sites.
# Switch to Advanced (top right) to see the exact command behind each button.
# Every change WinMend makes is written to the Repair log.

import os, sys, json, time, queue, threading, subprocess, ctypes, datetime, re, shutil, locale, webbrowser, urllib.request
# On the Rescue USB, Python is a copy without an installer: show it where Tk's files are
if "--rescue" in sys.argv:
    _tcl = os.path.join(os.path.dirname(sys.executable), "tcl")
    for _n in (os.listdir(_tcl) if os.path.isdir(_tcl) else []):
        if "." in _n and _n.startswith("tcl"):
            os.environ.setdefault("TCL_LIBRARY", os.path.join(_tcl, _n))
        elif "." in _n and _n.startswith("tk"):
            os.environ.setdefault("TK_LIBRARY", os.path.join(_tcl, _n))
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

VERSION = "1.3.2"
APP = "WinMend"

# ---------- Support and links (shown in the app) ----------
SUPPORT_COFFEE = "https://buymeacoffee.com/skydev1975n"
SUPPORT_CARD = "https://square.link/u/V0XEInQx"
SUPPORT_BTC = "3KTYCLkBbWiJEiszsNtQheNNH8Gmxtk2LE"
SITE = "https://antiripple.github.io"
GITHUB_REPO = "skydev1975-coder/WinMend"          # used by "Check for updates"
REPO_URL = "https://github.com/" + GITHUB_REPO
ISSUES_URL = REPO_URL + "/issues"
FEED_URL = SITE + "/winmend/feed.xml"       # plain-words list of Windows update bugs (RSS, read by the app)
BUGS_PAGE = SITE + "/winmend/"                # the same list as a normal web page
AI_CHAT_URL = "https://duck.ai"

IS_WIN = os.name == "nt"
DEMO = (not IS_WIN) or ("--demo" in sys.argv)   # demo: shows the app, runs nothing
RESCUE = "--rescue" in sys.argv                # the WinMend screen on the Rescue USB

# Running as WinMend.exe (made with PyInstaller) or as WinMend.py
FROZEN = bool(getattr(sys, "frozen", False))
HERE = getattr(sys, "_MEIPASS", "") if FROZEN else os.path.dirname(os.path.abspath(__file__))   # WinMend's own files (icon, rescue.cmd)
APP_DIR = os.path.dirname(os.path.abspath(sys.executable)) if FROZEN else HERE                   # the folder WinMend was started from


def documents_dir():
    """The user's real Documents folder (also when Windows moved it, for example to OneDrive)."""
    if IS_WIN:
        try:
            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
                return buf.value
        except Exception:
            pass
    try:
        out = subprocess.run(["xdg-user-dir", "DOCUMENTS"], capture_output=True, text=True, timeout=3).stdout.strip()
        if out and os.path.isdir(out):
            return out
    except Exception:
        pass
    return os.path.join(os.path.expanduser("~"), "Documents")


# Old place (WinMend 1.3.1 and before). The safe box of removed apps stays here: it holds whole app folders.
OLD_DATA = os.path.join(os.environ.get("ProgramData", os.path.expanduser("~")), APP) if IS_WIN else os.path.join(os.path.expanduser("~"), ".winmend")
if RESCUE:
    DATA = OLD_DATA if IS_WIN else os.path.join(os.path.expanduser("~"), ".winmend")
else:
    DATA = os.path.join(documents_dir(), "sky_Apps", APP)     # Documents\sky_Apps\WinMend: easy to find and back up
os.makedirs(DATA, exist_ok=True)


def move_old_data():
    """One time only: copy WinMend's files from the old place to Documents › sky_Apps › WinMend. The old copy is kept."""
    mark = os.path.join(DATA, "moved from ProgramData.txt")
    if RESCUE or DATA == OLD_DATA or os.path.exists(mark) or not os.path.isdir(OLD_DATA):
        return
    try:
        for n in os.listdir(OLD_DATA):
            if n == "Removed apps":
                continue
            src, dst = os.path.join(OLD_DATA, n), os.path.join(DATA, n)
            if os.path.exists(dst):
                continue
            if os.path.isdir(src):
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)
        with open(mark, "w", encoding="utf-8") as fh:
            fh.write(f"WinMend copied its files here from {OLD_DATA} on {datetime.date.today()}. The old copy was kept.\n")
    except Exception:
        pass


move_old_data()
LOG = os.path.join(DATA, "Repair log.txt")
UNDO = os.path.join(DATA, "undo.json")
REMOVED = os.path.join(OLD_DATA, "Removed apps")

# ---------- Colors ----------
BG, SIDE, CARD, CARD2, LINE = "#15181d", "#1b1f25", "#222730", "#2a3039", "#2e3440"
TXT, SUB, DIM = "#eef1f4", "#a9b2bd", "#8d96a1"
ACC, ACC_TXT, GOLD, RED, BLUE = "#3fd0a0", "#06231a", "#f2b84b", "#ff8a7a", "#a8d0ff"
FONT = "Segoe UI" if IS_WIN else "DejaVu Sans"
MONO = "Consolas" if IS_WIN else "DejaVu Sans Mono"


# =====================================================================
# Admin, logging, running commands
# =====================================================================
def is_admin():
    if not IS_WIN:
        return True
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


SHOW_PORT = 47863   # WinMend's own "show yourself" line, on this PC only (127.0.0.1)


def tell_running_winmend():
    """If WinMend is already open (maybe hidden by the clock), ask it to show its window. True = it did."""
    import socket
    try:
        if IS_WIN:
            ctypes.windll.user32.AllowSetForegroundWindow(-1)  # let the open WinMend come to the front
        with socket.create_connection(("127.0.0.1", SHOW_PORT), timeout=0.5) as c:
            c.settimeout(1.5)
            c.sendall(b"show")
            return c.recv(8) == b"ok"
    except OSError:
        return False


def relaunch_as_admin():
    exe = sys.executable
    w = os.path.join(os.path.dirname(exe), "pythonw.exe")
    if not FROZEN and os.path.exists(w):
        exe = w
    args = " ".join('"%s"' % a for a in ([] if FROZEN else [os.path.abspath(__file__)]) + sys.argv[1:])
    r = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, args, HERE, 1)
    return r > 32


def log(line):
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"[{stamp}] {line}\n")
    except Exception:
        pass


ENC = locale.getpreferredencoding(False) or "utf-8"
NOWIN = 0x08000000 if IS_WIN else 0


def run(cmd, ps=False, on_line=None, timeout=None):
    """Run a command. Returns (exit_code, output). cmd is a string.
    ps=True runs it in PowerShell, else in cmd.exe."""
    log(("PS> " if ps else "> ") + cmd)
    if DEMO:
        if on_line:
            on_line("[demo] " + cmd)
        time.sleep(0.4)
        return 0, "demo"
    if ps:
        args = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                "[Console]::OutputEncoding=[Text.Encoding]::UTF8;" + cmd]
        shell = False
    else:
        args, shell = cmd, True
    try:
        p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             shell=shell, creationflags=NOWIN)
    except Exception as e:
        return 1, str(e)
    out, buf, start = [], b"", time.time()
    while True:
        chunk = p.stdout.read1(512) if hasattr(p.stdout, "read1") else p.stdout.read(512)
        if not chunk:
            break
        buf += chunk
        parts = re.split(rb"[\r\n]+", buf)
        buf = parts.pop()
        for raw in parts:
            s = raw.replace(b"\x00", b"").decode("utf-8" if ps else ENC, "replace").strip()
            if s:
                out.append(s)
                if on_line:
                    on_line(s)
        if timeout and time.time() - start > timeout:
            p.kill()
            break
    if buf.strip():
        s = buf.replace(b"\x00", b"").decode("utf-8" if ps else ENC, "replace").strip()
        out.append(s)
        if on_line:
            on_line(s)
    code = p.wait()
    log(f"   exit {code}")
    return code, "\n".join(out)


# Starts the WinMend Rescue menu right away when the PC boots from the Rescue USB
# (replaces Windows Recovery's keyboard/Troubleshoot screens; [W] in the menu still opens them).
USB_BOOT_CMD = r"""@echo off
title WinMend Rescue
color 0A
echo.
echo   Starting WinMend Rescue...
if exist %WINDIR%\System32\wpeinit.exe wpeinit
rem First the WinMend screen (mouse and buttons). It needs the Python copy on the stick.
rem If it can't start, or the user closes it, the text menu below opens. Nothing is lost either way.
set "WMD="
for %%d in (C D E F G H I J K L M N O P Q R S T U V W Y Z) do if not defined WMD if exist "%%d:\rescue.cmd" if exist "%%d:\WinMend\WinMend.exe" set "WMD=%%d:\WinMend"
if defined WMD (
  echo   Opening the WinMend screen...
  "%WMD%\WinMend.exe" --rescue
) else (
  for %%d in (C D E F G H I J K L M N O P Q R S T U V W Y Z) do if not defined WMD if exist "%%d:\rescue.cmd" if exist "%%d:\WinMend\python\python.exe" set "WMD=%%d:\WinMend"
)
if defined WMD if not exist "%WMD%\WinMend.exe" (
  echo   Opening the WinMend screen...
  "%WMD%\python\python.exe" -B "%WMD%\WinMend.py" --rescue
)
rem The menu is inside the stick's startup image (X:), so it starts on any PC, whatever drive letter the stick gets.
rem It runs in its own window process: if anything in it stops, the menu simply opens again. Only option 0 leaves it.
set /a N=0
:again
if exist X:\WinMend.exit del X:\WinMend.exit
cmd /c "%WINDIR%\System32\rescue.cmd"
if exist X:\WinMend.exit goto prompt
set /a N+=1
if %N% GEQ 5 goto prompt
cls
echo.
echo   Something stopped the menu. Opening it again...
ping -n 3 127.0.0.1 >nul 2>&1
goto again
:prompt
echo.
echo   Type  rescue  and press Enter to open the WinMend menu again.
echo   Type  copyhelp  and press Enter to see how to copy files yourself.
echo   Type  exit  and press Enter to restart the PC.
"""
USB_BOOT_INI = "[LaunchApps]\r\n%WINDIR%\\System32\\cmd.exe, /k %WINDIR%\\System32\\WinMendBoot.cmd\r\n"


def ps_json(script, demo=None):
    if DEMO:
        time.sleep(0.3)
        return demo
    code, out = run(script + " | ConvertTo-Json -Depth 5 -Compress", ps=True)
    try:
        start = min([i for i in (out.find("{"), out.find("[")) if i >= 0])
        return json.loads(out[start:])
    except Exception:
        return None


STATE = os.path.join(DATA, "state.json")


def state_get(k, default=None):
    try:
        return json.load(open(STATE, encoding="utf-8")).get(k, default)
    except Exception:
        return default


def state_set(k, v):
    try:
        d = json.load(open(STATE, encoding="utf-8"))
    except Exception:
        d = {}
    if v is None:
        d.pop(k, None)
    else:
        d[k] = v
    json.dump(d, open(STATE, "w", encoding="utf-8"))


def busy_repairs():
    """Windows repair tools still running (for example from an earlier WinMend that was closed)."""
    if DEMO:
        return []
    try:
        out = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True, creationflags=NOWIN, timeout=15).stdout.lower()
    except Exception:
        return []
    names = {"dism.exe": "DISM", "dismhost.exe": "DISM", "sfc.exe": "System file check", "chkdsk.exe": "Disk check"}
    return sorted({v for k, v in names.items() if '"' + k + '"' in out})


def open_url(u):
    webbrowser.open(u)


# =====================================================================
# Registry changes with Undo
# =====================================================================
if IS_WIN:
    import winreg
    HIVES = {"HKLM": winreg.HKEY_LOCAL_MACHINE, "HKCU": winreg.HKEY_CURRENT_USER}
_demo_reg = {}


def _load_undo():
    try:
        return json.load(open(UNDO, encoding="utf-8"))
    except Exception:
        return {}


def _save_undo(d):
    json.dump(d, open(UNDO, "w", encoding="utf-8"), indent=1)


def reg_get(hive, path, name):
    if DEMO:
        return _demo_reg.get((hive, path, name))
    try:
        with winreg.OpenKey(HIVES[hive], path, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            v, t = winreg.QueryValueEx(k, name)
            return (v, t)
    except OSError:
        return None


def app_installed(prefix):
    """True if a Store app (for example "Microsoft.Copilot_") is installed for this user. Reads Windows' own app list, fast."""
    if not IS_WIN or DEMO:
        return False
    places = [(winreg.HKEY_CURRENT_USER, r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\Repository\Packages"),
              (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Appx\AppxAllUserStore\Applications")]
    for hive, key in places:   # this user's apps, then apps installed for every user
        try:
            with winreg.OpenKey(hive, key) as k:
                i = 0
                while True:
                    if winreg.EnumKey(k, i).lower().startswith(prefix.lower()):
                        return True
                    i += 1
        except OSError:
            pass
    return False


def desktop_app_installed(display_name, publisher="Microsoft"):
    """True if a normal (non-Store) app with this exact name is in Installed apps. The new Copilot app is this kind."""
    if not IS_WIN or DEMO:
        return False
    places = [(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
              (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
              (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall")]
    for hive, key in places:
        try:
            with winreg.OpenKey(hive, key) as k:
                i = 0
                while True:
                    sub = winreg.EnumKey(k, i); i += 1
                    try:
                        with winreg.OpenKey(k, sub) as a:
                            name = winreg.QueryValueEx(a, "DisplayName")[0]
                            pub = winreg.QueryValueEx(a, "Publisher")[0]
                        if name == display_name and str(pub).startswith(publisher):
                            return True
                    except OSError:
                        pass
        except OSError:
            pass
    return False


def zero_state(name, regs):
    """Zero AI row status. Copilot also counts its app: settings off but the app still installed is only Partly off."""
    st = lock_state(regs)
    if name == "Copilot" and (app_installed("Microsoft.Copilot_") or desktop_app_installed("Copilot")):
        return ("● Partly off: app still installed", GOLD)
    return st


def lock_state(regs):
    """How many of WinMend's own settings for an item are in place.
    WinMend can only see its own settings: a feature turned off in the Settings app or by another tool can still read "Not locked"."""
    n = sum(1 for h, k, nm, v in regs if (reg_get(h, k, nm) or (None,))[0] == v)
    if n == len(regs):
        return ("● Off", ACC)
    return ("● Partly off", GOLD) if n else ("● Not locked", SUB)


def reg_set(hive, path, name, value, group, kind="dword"):
    """Set a value and remember the old one so Undo can put it back."""
    undo = _load_undo()
    key = f"{hive}\\{path}\\{name}"
    items = undo.setdefault(group, {})
    if key not in items:
        old = reg_get(hive, path, name)
        items[key] = None if old is None else [old[0], old[1]]
        _save_undo(undo)
    log(f"REG {key} = {value}")
    if DEMO:
        _demo_reg[(hive, path, name)] = (value, 4)
        return True
    t = winreg.REG_DWORD if kind == "dword" else winreg.REG_SZ
    try:
        with winreg.CreateKeyEx(HIVES[hive], path, 0, winreg.KEY_WRITE | winreg.KEY_WOW64_64KEY) as k:
            winreg.SetValueEx(k, name, 0, t, value)
        return True
    except OSError as e:
        log(f"   failed: {e}")
        return False


def reg_del(hive, path, name, group):
    undo = _load_undo()
    key = f"{hive}\\{path}\\{name}"
    items = undo.setdefault(group, {})
    old = reg_get(hive, path, name)
    if old is None:
        return True
    if key not in items:
        items[key] = [old[0], old[1]]
        _save_undo(undo)
    log(f"REG delete {key}")
    if DEMO:
        _demo_reg.pop((hive, path, name), None)
        return True
    try:
        with winreg.OpenKey(HIVES[hive], path, 0, winreg.KEY_WRITE | winreg.KEY_WOW64_64KEY) as k:
            winreg.DeleteValue(k, name)
        return True
    except OSError:
        return False


def reg_undo(group):
    undo = _load_undo()
    items = undo.pop(group, {})
    for key, old in items.items():
        hive, rest = key.split("\\", 1)
        path, name = rest.rsplit("\\", 1)
        log(f"UNDO {key} -> {old}")
        if DEMO:
            if old is None:
                _demo_reg.pop((hive, path, name), None)
            continue
        try:
            with winreg.CreateKeyEx(HIVES[hive], path, 0, winreg.KEY_WRITE | winreg.KEY_WOW64_64KEY) as k:
                if old is None:
                    try:
                        winreg.DeleteValue(k, name)
                    except OSError:
                        pass
                else:
                    winreg.SetValueEx(k, name, 0, old[1], old[0])
        except OSError:
            pass
    _save_undo(undo)
    return len(items)


def has_undo(group):
    return bool(_load_undo().get(group))


# =====================================================================
# Repair recipes (the commands behind the buttons)
# =====================================================================
RP_PREP = ("Enable-ComputerRestore -Drive \"$env:SystemDrive\\\" -EA SilentlyContinue; "
           "New-ItemProperty -Path 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\SystemRestore' "
           "-Name SystemRestorePointCreationFrequency -Value 0 -PropertyType DWord -Force | Out-Null; ")
CMD = {
    "restore_point": RP_PREP + "Checkpoint-Computer -Description 'WinMend save point' -RestorePointType MODIFY_SETTINGS",
    "dism_check": "DISM /Online /Cleanup-Image /CheckHealth",
    "dism_repair": "DISM /Online /Cleanup-Image /RestoreHealth",
    "sfc": "sfc /scannow",
    "reset_wu": ("net stop wuauserv /y & net stop bits /y & net stop cryptsvc /y & net stop msiserver /y & "
                 "(if exist %windir%\\SoftwareDistribution.old rd /s /q %windir%\\SoftwareDistribution.old) & "
                 "ren %windir%\\SoftwareDistribution SoftwareDistribution.old & "
                 "(if exist %windir%\\System32\\catroot2.old rd /s /q %windir%\\System32\\catroot2.old) & "
                 "ren %windir%\\System32\\catroot2 catroot2.old & "
                 "net start cryptsvc & net start bits & net start wuauserv"),
    "cleanup": "DISM /Online /Cleanup-Image /StartComponentCleanup",
    "temp": "Remove-Item \"$env:TEMP\\*\",\"$env:windir\\Temp\\*\" -Recurse -Force -EA SilentlyContinue; 'Temp files cleared'",
    "clock": ('net start w32time & w32tm /config /manualpeerlist:"time.windows.com,0x9 time.nist.gov,0x9" '
              '/syncfromflags:manual /reliable:no /update & w32tm /resync /force'),
    "chkdsk": "chkdsk %SystemDrive% /scan",
    "chkdsk_fix": "echo Y | chkdsk %SystemDrive% /f /r",
    "troubleshooter": "msdt.exe /id WindowsUpdateDiagnostic",
    "net_reset": "netsh winsock reset & netsh int ip reset & ipconfig /flushdns",
    "store_reset": "wsreset.exe -i",
    "startmenu": ("Get-AppxPackage -AllUsers Microsoft.Windows.StartMenuExperienceHost, MicrosoftWindows.Client.CBS, "
                  "Microsoft.Windows.ShellExperienceHost | ForEach-Object { Add-AppxPackage -DisableDevelopmentMode "
                  "-Register \"$($_.InstallLocation)\\AppXManifest.xml\" -EA SilentlyContinue }; Stop-Process -Name explorer -Force"),
    "explorer": "Stop-Process -Name explorer -Force; Start-Sleep 2; if(-not (Get-Process explorer -EA SilentlyContinue)){Start-Process explorer}",
    "icon_cache": ("Stop-Process -Name explorer -Force; Remove-Item \"$env:LOCALAPPDATA\\IconCache.db\",\"$env:LOCALAPPDATA\\Microsoft\\Windows\\Explorer\\iconcache*\" "
                   "-Force -EA SilentlyContinue; Start-Process explorer"),
    "recovery_on": "reagentc /enable & reagentc /info",
    "memtest": "mdsched.exe",
    "spooler": ("net stop spooler /y & del /q /f %windir%\\System32\\spool\\PRINTERS\\*.* & net start spooler"),
    "sound": "Restart-Service AudioEndpointBuilder -Force; Restart-Service Audiosrv -Force; 'Sound services restarted'",
    "bluetooth": "Restart-Service bthserv -Force; 'Bluetooth service restarted'",
    "pxhlpa": "sc.exe config PxHlpa64 start= disabled",
    "undo_lcu": ("$p = Get-WindowsPackage -Online | Where-Object { $_.PackageName -like '*RollupFix*' -and $_.PackageState -eq 'Installed' } | "
                 "Sort-Object InstallTime -Descending | Select-Object -First 1; if($p){ 'Removing ' + $p.PackageName; "
                 "Remove-WindowsPackage -Online -PackageName $p.PackageName -NoRestart } else { 'No big update found to remove' }"),
}


def iso_repair_cmd(iso):
    return (f"$iso='{iso}'; $m=Mount-DiskImage -ImagePath $iso -PassThru; $d=($m|Get-Volume).DriveLetter; "
            "$w=\"$($d):\\sources\\install.wim\"; $t='wim'; if(!(Test-Path $w)){$w=\"$($d):\\sources\\install.esd\"; $t='esd'}; "
            "$ed=(Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion').EditionID -replace '^Core$','Home' -replace '^Professional$','Pro'; "
            "$img=Get-WindowsImage -ImagePath $w | Where-Object { $_.ImageName -match \"Windows 11 $ed$\" } | Select-Object -First 1; "
            "if(!$img){$img=Get-WindowsImage -ImagePath $w | Where-Object { $_.ImageName -match $ed } | Select-Object -First 1}; "
            "if(!$img){$img=Get-WindowsImage -ImagePath $w | Select-Object -First 1}; 'Using ' + $img.ImageName; "
            "$iv=(Get-WindowsImage -ImagePath $w -Index $img.ImageIndex).Version; $cv=(Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion'); "
            "$pv='10.0.' + $cv.CurrentBuild + '.' + $cv.UBR; 'ISO version: ' + $iv + '   This PC: ' + $pv; "
            "if([version]$iv -lt [version]$pv){'Note: the ISO is older than this PC. Parts from newer updates may be missing.'}; "
            "DISM /Online /Cleanup-Image /RestoreHealth /Source:\"$($t):$($w):$($img.ImageIndex)\" /LimitAccess; $rc=$LASTEXITCODE; "
            "Dismount-DiskImage -ImagePath $iso | Out-Null; exit $rc")


def pause_updates_cmd(days):
    return ("$s=(Get-Date).ToUniversalTime(); $e=$s.AddDays(%d); $f='yyyy-MM-ddTHH:mm:ssZ'; "
            "$k='HKLM:\\SOFTWARE\\Microsoft\\WindowsUpdate\\UX\\Settings'; "
            "foreach($n in 'PauseFeatureUpdatesStartTime','PauseQualityUpdatesStartTime'){Set-ItemProperty $k $n $s.ToString($f)}; "
            "foreach($n in 'PauseFeatureUpdatesEndTime','PauseQualityUpdatesEndTime','PauseUpdatesExpiryTime'){Set-ItemProperty $k $n $e.ToString($f)}; "
            "'Updates paused until ' + $e.ToLocalTime().ToString('MMMM d')") % days


RESUME_UPDATES = ("$k='HKLM:\\SOFTWARE\\Microsoft\\WindowsUpdate\\UX\\Settings'; "
                  "foreach($n in 'PauseFeatureUpdatesStartTime','PauseQualityUpdatesStartTime','PauseFeatureUpdatesEndTime',"
                  "'PauseQualityUpdatesEndTime','PauseUpdatesExpiryTime'){Remove-ItemProperty $k $n -EA SilentlyContinue}; 'Updates resumed'")

# Restart into ... (special modes go back to normal by themselves after one start)
RUNONCE = "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\RunOnce"
BOOT = {
    "safe": ("Safe Mode", "Starts with only basic drivers. For crashes and bad drivers.",
             f'bcdedit /set {{current}} safeboot minimal & reg add {RUNONCE} /v "*WinMendNormal" /t REG_SZ /d "bcdedit /deletevalue {{current}} safeboot" /f & shutdown /r /t 10'),
    "safenet": ("Safe Mode with internet", "Same, but you can download a driver or a fix.",
                f'bcdedit /set {{current}} safeboot network & reg add {RUNONCE} /v "*WinMendNormal" /t REG_SZ /d "bcdedit /deletevalue {{current}} safeboot" /f & shutdown /r /t 10'),
    "recovery": ("Windows Recovery", "The blue menu with Startup Repair, Uninstall Updates and Command Prompt.", "reagentc /enable & shutdown /r /o /t 10"),
    "bios": ("BIOS / UEFI settings", "Change the boot order, Secure Boot or drive mode. No need to tap keys at startup.", "shutdown /r /fw /t 10"),
    "vga": ("Basic display", "Plain screen driver. Fixes a black screen after a driver update.",
            f'bcdedit /set {{current}} vga on & reg add {RUNONCE} /v "*WinMendVga" /t REG_SZ /d "bcdedit /deletevalue {{current}} vga" /f & shutdown /r /t 10'),
    "menu": ("Startup menu", "Shows a list of choices for 10 seconds on every start. Turn it off again below.",
             "bcdedit /set {bootmgr} displaybootmenu yes & bcdedit /timeout 10 & bcdedit /set {default} bootmenupolicy legacy & shutdown /r /t 10"),
}

# Removes the Copilot app: the Store kind, and the new desktop kind (an MSI).
# If the MSI uninstall breaks because its files are already gone, WinMend clears the leftover
# Installed apps entry, after saving a backup of it in Documents\sky_Apps\WinMend\Backup.
COPILOT_REMOVE_PS = r"""
Get-AppxPackage -AllUsers *Microsoft.Copilot* | Remove-AppxPackage -AllUsers -EA SilentlyContinue
$k='HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*','HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*','HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*'
$find={ Get-ItemProperty $k -EA 0 | ?{$_.DisplayName -eq 'Copilot' -and $_.Publisher -like 'Microsoft*'} }
foreach($a in (& $find)){
  $u=if($a.QuietUninstallString){$a.QuietUninstallString}else{$a.UninstallString}
  if($u -like '*setup.exe*' -and $u -notlike '*force-uninstall*'){$u+=' --force-uninstall'}
  if($u -match 'msiexec'){$u=($u -replace '/I\{','/X{') + ' /qn /norestart'}
  Start-Process cmd.exe -ArgumentList '/c',$u -Wait -WindowStyle Hidden
}
$left=@(& $find)
foreach($a in $left){
  $g=$a.PSChildName
  if($g -notmatch '^\{[0-9A-Fa-f-]{36}\}$'){ continue }
  $loc=$a.InstallLocation
  if($loc -and (Test-Path $loc)){ "Copilot files are still in $loc, so WinMend left them alone."; continue }
  $h=($g.Trim('{}') -replace '-','').ToUpper()
  $pk=(-join $h.Substring(0,8)[7..0])+(-join $h.Substring(8,4)[3..0])+(-join $h.Substring(12,4)[3..0])
  foreach($i in 0..7){ $two=$h.Substring(16+2*$i,2); $pk+="$($two[1])$($two[0])" }
  $keys=@(($a.PSPath -replace '^.*::',''),
    "HKEY_LOCAL_MACHINE\SOFTWARE\Classes\Installer\Products\$pk",
    "HKEY_LOCAL_MACHINE\SOFTWARE\Classes\Installer\Features\$pk",
    "HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows\CurrentVersion\Installer\UserData\S-1-5-18\Products\$pk")
  $bk="%BACKUP%\Copilot leftovers $(Get-Date -f yyyy-MM-dd_HHmm)"
  New-Item -ItemType Directory -Force $bk | Out-Null
  $n=0
  foreach($key in $keys){
    reg query "$key" 2>$null | Out-Null
    if($LASTEXITCODE -ne 0){ continue }
    $n++; reg export "$key" "$bk\$n.reg" /y | Out-Null
    reg delete "$key" /f | Out-Null
  }
  "Copilot's files were already gone, so its uninstaller couldn't run. Cleared the leftover entry. Backup: $bk"
}
if(@(& $find).Count -eq 0){ 'Copilot app removed' } else { 'Copilot app is still listed' }
"""
COPILOT_REMOVE_PS = COPILOT_REMOVE_PS.replace("%BACKUP%", os.path.join(DATA, "Backup"))


# Zero AI: each item is (name, plain words, list of registry changes, extra PowerShell or None)
P = "SOFTWARE\\Policies\\Microsoft\\Windows"
ZERO_AI = [
    ("Copilot", "Turns off Copilot in Windows and removes the Copilot app.",
     [("HKLM", P + "\\WindowsCopilot", "TurnOffWindowsCopilot", 1), ("HKCU", P + "\\WindowsCopilot", "TurnOffWindowsCopilot", 1),
      ("HKCU", "Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced", "ShowCopilotButton", 0)],
     COPILOT_REMOVE_PS),
    ("Recall", "Stops screen snapshots and keeps Recall from turning on.",
     [("HKLM", P + "\\WindowsAI", "DisableAIDataAnalysis", 1), ("HKCU", P + "\\WindowsAI", "DisableAIDataAnalysis", 1),
      ("HKLM", P + "\\WindowsAI", "AllowRecallEnablement", 0)], None),
    ("Click to Do", "Stops AI from reading what's on your screen.",
     [("HKLM", P + "\\WindowsAI", "DisableClickToDo", 1), ("HKCU", P + "\\WindowsAI", "DisableClickToDo", 1)], None),
    ("AI in Settings search", "Turns off the AI agent inside the Settings app.",
     [("HKLM", P + "\\WindowsAI", "DisableSettingsAgent", 1)], None),
    ("AI in Notepad", "Turns off Copilot, rewrite and summarize in Notepad.",
     [("HKLM", "SOFTWARE\\Policies\\WindowsNotepad", "DisableAIFeatures", 1)], None),
    ("AI in Paint", "Turns off Image Creator, Cocreator and generative fill in Paint.",
     [("HKLM", "SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\Paint", "DisableImageCreator", 1),
      ("HKLM", "SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\Paint", "DisableCocreator", 1),
      ("HKLM", "SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\Paint", "DisableGenerativeFill", 1)], None),
    ("Copilot in Edge", "Removes the Copilot button and sidebar in Edge.",
     [("HKLM", "SOFTWARE\\Policies\\Microsoft\\Edge", "HubsSidebarEnabled", 0),
      ("HKLM", "SOFTWARE\\Policies\\Microsoft\\Edge", "CopilotCDPPageContext", 0)], None),
    ("Bing AI in search", "Stops Start search from sending what you type to Bing.",
     [("HKCU", "Software\\Policies\\Microsoft\\Windows\\Explorer", "DisableSearchBoxSuggestions", 1)], None),
]

# Clean up Windows
CDM = "Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager"
CLEANUP = [
    ("Ads in Start, Settings and the lock screen", "Turns off suggested apps, tips and promotions.",
     [("HKCU", CDM, n, 0) for n in ("SubscribedContent-338388Enabled", "SubscribedContent-338389Enabled", "SubscribedContent-353694Enabled",
                                     "SubscribedContent-353696Enabled", "SubscribedContent-310093Enabled", "SystemPaneSuggestionsEnabled",
                                     "SilentInstalledAppsEnabled", "RotatingLockScreenOverlayEnabled", "SoftLandingEnabled")]
     + [("HKCU", "Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced", "Start_IrisRecommendations", 0),
        ("HKLM", P + "\\CloudContent", "DisableWindowsConsumerFeatures", 1)]),
    ("Web results in Start search", "Start search shows only your own apps, files and settings.",
     [("HKCU", "Software\\Policies\\Microsoft\\Windows\\Explorer", "DisableSearchBoxSuggestions", 1),
      ("HKCU", "Software\\Microsoft\\Windows\\CurrentVersion\\Search", "BingSearchEnabled", 0)]),
    ("OneDrive backup nags", "Stops the pop-ups asking to move your folders to the cloud. OneDrive still works.",
     [("HKLM", "SOFTWARE\\Policies\\Microsoft\\OneDrive", "KFMBlockOptIn", 1)]),
    ('"Finish setting up your PC" screen', "Stops the full-screen nag after updates.",
     [("HKCU", "Software\\Microsoft\\Windows\\CurrentVersion\\UserProfileEngagement", "ScoobeSystemSettingEnabled", 0)]),
    ("Tracking and ads ID", "Sends Microsoft the minimum data and turns off ad tracking.",
     [("HKCU", "Software\\Microsoft\\Windows\\CurrentVersion\\AdvertisingInfo", "Enabled", 0),
      ("HKLM", P + "\\DataCollection", "AllowTelemetry", 1),
      ("HKCU", "Software\\Microsoft\\Windows\\CurrentVersion\\Privacy", "TailoredExperiencesWithDiagnosticDataEnabled", 0)]),
]
# Junk files: (key, name, plain description, PowerShell paths, keep files newer than N days, ticked at start)
# Only caches and leftovers that Windows and apps make again by themselves. Never documents, photos or settings.
JUNK_FILES = [
    ("temp", "Temporary files", "Left behind by installers and apps.",
     ["$env:TEMP", "$env:windir\\Temp"], 1, True),
    ("wu", "Windows Update leftovers", "Downloaded update files Windows has already installed.",
     ["$env:windir\\SoftwareDistribution\\Download"], 10, True),
    ("do", "Update sharing cache", "Update pieces Windows keeps to share with other PCs (Delivery Optimization).",
     ["$env:windir\\ServiceProfiles\\NetworkService\\AppData\\Local\\Microsoft\\Windows\\DeliveryOptimization\\Cache"], 0, True),
    ("wer", "Error reports", "Crash reports waiting to be sent to Microsoft.",
     ["$env:ProgramData\\Microsoft\\Windows\\WER\\ReportArchive", "$env:ProgramData\\Microsoft\\Windows\\WER\\ReportQueue",
      "$env:LOCALAPPDATA\\Microsoft\\Windows\\WER", "$env:LOCALAPPDATA\\CrashDumps"], 0, True),
    ("web", "Browser caches", "Saved copies of web pages (Edge, Chrome, Firefox). Logins and history stay. Close your browsers first.",
     ["$env:LOCALAPPDATA\\Microsoft\\Edge\\User Data\\*\\Cache", "$env:LOCALAPPDATA\\Microsoft\\Edge\\User Data\\*\\Code Cache",
      "$env:LOCALAPPDATA\\Google\\Chrome\\User Data\\*\\Cache", "$env:LOCALAPPDATA\\Google\\Chrome\\User Data\\*\\Code Cache",
      "$env:LOCALAPPDATA\\Mozilla\\Firefox\\Profiles\\*\\cache2"], 0, True),
    ("bin", "Recycle Bin", "Files you already deleted. Not ticked: check it first if you're not sure.", [], 0, False),
]


def human_size(b):
    b = float(b or 0)
    if b >= 1024 ** 3:
        return f"{b / 1024 ** 3:.1f} GB"
    if b >= 1024 ** 2:
        return f"{b / 1024 ** 2:.0f} MB"
    return "nothing" if b < 1024 else f"{b / 1024:.0f} KB"


def junk_ps_paths(paths):
    return ",".join(f'"{x}"' for x in paths)


JUNK = ["Clipchamp.Clipchamp", "Microsoft.BingNews", "Microsoft.MicrosoftSolitaireCollection", "Microsoft.GetHelp",
        "Microsoft.Getstarted", "Microsoft.MicrosoftOfficeHub", "Microsoft.People", "Microsoft.PowerAutomateDesktop",
        "Microsoft.Todos", "MicrosoftCorporationII.MicrosoftFamily", "Microsoft.WindowsFeedbackHub", "Microsoft.ZuneMusic",
        "Microsoft.BingSearch", "Microsoft.OutlookForWindows", "MicrosoftCorporationII.QuickAssist", "Microsoft.549981C3F5F10",
        "SpotifyAB.SpotifyMusic", "BytedancePte.Ltd.TikTok", "7EE7776C.LinkedInforWindows", "Disney.37853FC22B2CE", "king.com.CandyCrushSaga"]

NO_SOURCE = {0x800F081F, 0x800F0915, 0x800F0906, 0x800F0907, 0x800F0950}
ERRORS = {0x800F081F: "Couldn't find clean repair files", 0x800F0915: "Couldn't find clean repair files",
          0x800F0906: "Couldn't download repair files", 0x800F0907: "A setting blocks downloading repair files",
          0x800F0950: "Couldn't find clean repair files", 0x800F0922: "Not enough space or a .NET problem",
          0x800F0989: "The update couldn't finish installing", 0x800F0993: "The update couldn't finish installing",
          0x80070005: "Access denied", 0x80070002: "Files missing", 0x8007000D: "Files damaged",
          0x800736B3: "Windows' update files are damaged", 0x800F0831: "Windows' update storage is damaged", 0x800F0991: "The update couldn't finish installing", 0x800704CF: "Can't reach the network", 0x80070306: "Windows hit errors during the update", 0x80073701: "Some system files are missing", 0x800F0984: "Windows' update storage is missing a file", 0x8007025D: "Windows setup files are damaged", 0x80240025: "A setting blocks updates", 0xC1900101: "A driver blocks the update", 0x800F0954: "A setting blocks Windows Update",
          0x40010004: "Stopped before it finished", 0xC000013A: "Stopped before it finished"}
PROGRESS = re.compile(r"^\[[= ]*\d|^\[=*\s*\d+(\.\d+)?%|^Verification \d+% complete|^\d+(\.\d+)?%$|^Stage \d+:.*\d+ percent|^Progress: \d+ of \d+ done", re.I)


# Update-blocking settings, in plain words (shown on Fix updates, so people see exactly what WinMend found)
POL_NAMES = {"DisableWindowsUpdateAccess": "Windows Update is locked by a setting",
             "WUServer": "updates come from a company server (WSUS)",
             "UseWUServer": "updates come from a company server (WSUS)",
             "DoNotConnectToWindowsUpdateInternetLocations": "Microsoft's update sites are blocked",
             "NoAutoUpdate": "automatic updates are turned off"}


def plain_error(code):
    c = code & 0xFFFFFFFF
    text = ERRORS.get(c)
    hx = f"0x{c:08X}" if c > 0xFFFF else str(code)
    return f"{text} ({hx})" if text else f"Didn't work ({hx})"


BUGCHECK = {"0xd1": "A driver used memory the wrong way", "0x133": "A driver froze the PC", "0x7e": "A system file or driver crashed",
            "0x50": "Bad memory access, often a driver or RAM", "0x1a": "Memory problem, test your RAM", "0x3b": "A system service crashed",
            "0x124": "Hardware error: heat, power or overclocking", "0xef": "A key Windows process stopped", "0x9f": "A driver failed during sleep",
            "0x116": "Graphics driver stopped responding", "0x7b": "Windows can't reach its drive", "0xa": "A driver used memory the wrong way",
            "0x139": "A driver or program broke a safety check", "0x1e": "A driver crashed"}


# Screen scale (1.0 at 100%, 1.5 at 150%...). Fonts grow with Windows' scaling by themselves,
# so every fixed pixel size (widths, text wrapping) is multiplied by this too.
SCALE = 1.0


def px(n):
    return int(n * SCALE)


# =====================================================================
# UI helpers
# =====================================================================
class Tip:
    """Small tooltip that appears when the mouse rests on a widget."""
    def __init__(self, w, text):
        self.w, self.text, self.tw, self.job = w, text, None, None
        w.bind("<Enter>", self.enter, add="+")
        w.bind("<Leave>", self.leave, add="+")
        w.bind("<ButtonPress>", self.leave, add="+")

    def enter(self, _=None):
        self.job = self.w.after(450, self.show)

    def show(self):
        if self.tw or not self.text:
            return
        x = self.w.winfo_rootx() + 12
        y = self.w.winfo_rooty() + self.w.winfo_height() + 6
        self.tw = tk.Toplevel(self.w)
        self.tw.wm_overrideredirect(True)
        self.tw.configure(bg=LINE)
        tk.Label(self.tw, text=self.text, bg="#0f1216", fg=TXT, font=(FONT, 9), justify="left", wraplength=px(300),
                 padx=10, pady=7).pack(padx=1, pady=1)
        self.tw.wm_geometry(f"+{x}+{y}")

    def leave(self, _=None):
        if self.job:
            self.w.after_cancel(self.job)
            self.job = None
        if self.tw:
            self.tw.destroy()
            self.tw = None


def btn(parent, text, cmd, kind="normal", tip=None, size=10, padx=14, pady=7, bg=None):
    colors = {"primary": (ACC, ACC_TXT, "#5ee0b5"), "normal": (CARD2, TXT, "#353c47"),
              "gold": ("#2a2213", GOLD, "#3a2e18"), "danger": ("#3a1f1c", RED, "#4a2622"),
              "link": (bg or BG, BLUE, bg or BG)}[kind]
    b = tk.Label(parent, text=text, bg=colors[0], fg=colors[1], font=(FONT, size, "bold" if kind != "link" else "underline"),
                 padx=padx, pady=pady, cursor="hand2")
    b.bind("<Button-1>", lambda e: cmd())
    b.bind("<Enter>", lambda e: b.configure(bg=colors[2]), add="+")
    b.bind("<Leave>", lambda e: b.configure(bg=colors[0]), add="+")
    if tip:
        Tip(b, tip)
    return b


def info(parent, text, bg=CARD):
    l = tk.Label(parent, text=" i ", bg=bg, fg=SUB, font=(FONT, 8, "bold"), cursor="question_arrow",
                 highlightthickness=1, highlightbackground="#4a525e")
    Tip(l, text)
    return l


def card(parent, bg=CARD, border=LINE, padx=16, pady=14):
    outer = tk.Frame(parent, bg=border)
    inner = tk.Frame(outer, bg=bg, padx=padx, pady=pady)
    inner.pack(fill="both", expand=True, padx=1, pady=1)
    return outer, inner


def lbl(parent, text, size=10, color=TXT, bold=False, bg=None, wrap=0, mono=False, **kw):
    bg = bg if bg is not None else parent["bg"]
    return tk.Label(parent, text=text, bg=bg, fg=color, font=(MONO if mono else FONT, size, "bold" if bold else "normal"),
                    justify="left", anchor="w", wraplength=px(wrap) if wrap else 0, **kw)


def plural(n, word, many=None):
    return f"{n} {word if n == 1 else (many or word + 's')}"


def ago(dt):
    s = (datetime.datetime.now() - dt).total_seconds()
    if s < 3600:
        return plural(max(1, int(s // 60)), "minute") + " ago"
    if s < 86400 * 2:
        return plural(int(s // 3600), "hour") + " ago"
    return plural(int(s // 86400), "day") + " ago"


# =====================================================================
# Job: runs steps one by one, shown in the Activity panel beside the main window
# =====================================================================
def recovery_sticks():
    """USB drives made by Windows' Recovery Drive tool: they have sources\\boot.wim and EFI at the top.
    Returns [(root, boot_wim_mtime, label)], newest first."""
    found = []
    if DEMO:
        return found
    for letter in "DEFGHIJKLMNOPQRSTUVWYZ":
        root = letter + ":\\"
        wim = os.path.join(root, "sources", "boot.wim")
        try:
            kind = ctypes.windll.kernel32.GetDriveTypeW(root)       # 2 = removable, 3 = fixed (some fast USB sticks)
            if kind not in (2, 3) or root[0].upper() == (os.environ.get("SystemDrive") or "C:")[0].upper():
                continue
            if not (os.path.exists(wim) and os.path.isdir(os.path.join(root, "EFI"))):
                continue
            buf = ctypes.create_unicode_buffer(64)
            ctypes.windll.kernel32.GetVolumeInformationW(root, buf, 64, None, None, None, None, 0)
            if kind == 3 and buf.value.upper() not in ("RECOVERY", "WINMEND"):
                continue
            found.append((root, os.path.getmtime(wim), buf.value))
        except Exception:
            pass
    return sorted(found, key=lambda x: -x[1])


def recovery_drive_open():
    try:
        out = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True, creationflags=NOWIN, timeout=15).stdout.lower()
        return '"recoverydrive.exe"' in out
    except Exception:
        return False


def copy_winmend_to(root, on_line):
    """Put rescue.cmd and the WinMend folder at the top of the stick, then check they are really there."""
    if DEMO:
        on_line(f"[demo] copy rescue.cmd and WinMend\\ to {root}")
        return True, "Added to " + root
    tgt = os.path.join(root, "WinMend")
    os.makedirs(tgt, exist_ok=True)
    for n in ("WinMend.py", "WinMend.bat", "WinMend.ico", "WinMend.png", "README.md"):
        src = os.path.join(HERE, n)
        if os.path.exists(src):
            shutil.copy(src, tgt)
            on_line("Copied " + os.path.join(tgt, n))
    shutil.copy(os.path.join(HERE, "rescue.cmd"), os.path.join(root, "rescue.cmd"))
    on_line("Copied " + os.path.join(root, "rescue.cmd"))
    if os.path.exists(os.path.join(HERE, "copyhelp.cmd")):
        shutil.copy(os.path.join(HERE, "copyhelp.cmd"), os.path.join(root, "copyhelp.cmd"))
        on_line("Copied " + os.path.join(root, "copyhelp.cmd"))
    if FROZEN:
        # WinMend.exe has Python inside it: copy the .exe itself, no Python needed on this PC
        shutil.copy(sys.executable, os.path.join(tgt, "WinMend.exe"))
        on_line("Copied " + os.path.join(tgt, "WinMend.exe"))
    else:
        copy_python_to(os.path.join(tgt, "python"), on_line)
    ok = os.path.exists(os.path.join(root, "rescue.cmd")) and (os.path.exists(os.path.join(tgt, "WinMend.py")) or os.path.exists(os.path.join(tgt, "WinMend.exe")))
    on_line(f"{root}rescue.cmd and {root}WinMend\\ are on the stick" if ok else f"The files did not appear on {root}")
    return ok, ("Added to " + root) if ok else "Copy failed"


PY_SKIP = {"site-packages", "test", "tests", "idlelib", "ensurepip", "turtledemo", "lib2to3", "pydoc_data", "__pycache__",
           "venv", "unittest", "distutils", "demos", "tzdata"}


def copy_python_to(dst, on_line):
    """Copy this PC's Python onto the stick, so the WinMend screen (mouse and buttons) can open on a PC that won't start.
    No download. Python's own library goes in one zip file (fast on the stick). Never fails the USB: the text menu still works."""
    if DEMO:
        on_line(f"[demo] copy Python to {dst}")
        return True
    import zipfile
    base = sys.base_prefix
    ver = f"{sys.version_info.major}{sys.version_info.minor}"
    if "WindowsApps" in base or not os.path.isdir(os.path.join(base, "DLLs")):
        on_line("This Python can't be copied (Microsoft Store version). The stick will use the text menu.")
        on_line("For the WinMend screen too: install Python from python.org, then make the stick again.")
        return False
    try:
        shutil.rmtree(dst, ignore_errors=True)
        os.makedirs(dst, exist_ok=True)
        on_line("Copying Python for the WinMend screen (about 40 MB)…")
        for n in os.listdir(base):
            f = os.path.join(base, n)
            if os.path.isfile(f) and n.lower().endswith((".exe", ".dll")):
                shutil.copy(f, dst)
        shutil.copytree(os.path.join(base, "DLLs"), os.path.join(dst, "DLLs"),
                        ignore=shutil.ignore_patterns("*.pdb", "_test*", "*_d.pyd"))
        if os.path.isdir(os.path.join(base, "tcl")):
            shutil.copytree(os.path.join(base, "tcl"), os.path.join(dst, "tcl"), ignore=shutil.ignore_patterns(*PY_SKIP))
        lib = os.path.join(base, "Lib")
        with zipfile.ZipFile(os.path.join(dst, f"python{ver}.zip"), "w", zipfile.ZIP_DEFLATED) as z:
            for d, subs, files in os.walk(lib):
                subs[:] = [x for x in subs if x not in PY_SKIP]
                for n in files:
                    if n.endswith(".py"):
                        full = os.path.join(d, n)
                        z.write(full, os.path.relpath(full, lib))
        # Fixed search list: Python looks only at its own copy, never at the broken PC's files
        with open(os.path.join(dst, f"python{ver}._pth"), "w", encoding="ascii") as fh:
            fh.write(f"python{ver}.zip\nDLLs\n.\n")
        ok = os.path.exists(os.path.join(dst, "python.exe"))
        on_line("Python copied: the stick opens the WinMend screen" if ok else "python.exe missing: the stick will use the text menu")
        return ok
    except Exception as e:
        on_line(f"Python not copied ({e}). The stick will use the text menu.")
        return False


def usb_boot_to_winmend(root, on_line):
    """Edit the Rescue USB's startup image (sources\boot.wim) so it opens the WinMend menu by itself."""
    if DEMO:
        on_line("[demo] dism /Mount-Image … add WinMendBoot.cmd + winpeshl.ini … dism /Unmount-Image /Commit")
        time.sleep(0.4)
        return True, "The USB opens WinMend by itself"
    wim = os.path.join(root, "sources", "boot.wim")
    if not os.path.exists(wim):
        return False, "No Windows Recovery on this stick. Click Make Rescue USB first."
    return add_winmend_to_wim(wim, on_line)


def make_rescue_wallpaper(s32, on_line):
    """Replace the plain blue recovery background with WinMend's dark look (backups kept). Needs Pillow; skipped if missing."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return
    try:
        img = Image.new("RGB", (1920, 1080), BG)
        d = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", r"C:\\Windows"), "Fonts", "segoeuib.ttf"), 44)
        except Exception:
            font = ImageFont.load_default()
        d.text((60, 990), "WinMend Rescue", fill=ACC, font=font)
    except Exception as e:
        on_line(f"Background not changed ({e}). The menu works the same.")
        return
    for name in ("winpe.jpg", "winre.jpg"):
        f = os.path.join(s32, name)
        if not os.path.exists(f):
            continue
        try:
            bak = f + ".winmend-backup"
            if not os.path.exists(bak):
                shutil.copy(f, bak)
            try:
                img.save(f, "JPEG", quality=92)
            except PermissionError:
                # Windows protects some files inside the image (owned by TrustedInstaller).
                # Take ownership for the Administrators group, allow full control, then try again.
                run(f'takeown /f "{f}" /a')
                run(f'icacls "{f}" /grant *S-1-5-32-544:F')
                run(f'attrib -r -s -h "{f}"')
                img.save(f, "JPEG", quality=92)
            on_line("Set the WinMend background: " + name)
        except Exception as e:
            on_line(f"Background {name} not changed ({e}). The menu works the same.")


def add_winmend_to_wim(wim, on_line):
    """Put the WinMend menu and its start file inside a Windows Recovery image (boot.wim / winre.wim)."""
    mnt = os.path.join(os.environ.get("TEMP") or HERE, "WinMendMount")
    def quiet(line):
        # Skip DISM's [=====  40%  ] progress bars, keep the real messages
        if not line.startswith("["):
            on_line(line)
    run("dism /Cleanup-Mountpoints")
    if os.path.isdir(mnt):
        run(f'dism /Unmount-Image /MountDir:"{mnt}" /Discard')
        shutil.rmtree(mnt, ignore_errors=True)
    os.makedirs(mnt, exist_ok=True)
    on_line("Opening the startup image. This takes a few minutes…")
    code, _ = run(f'dism /Mount-Image /ImageFile:"{wim}" /Index:1 /MountDir:"{mnt}"', on_line=quiet)
    if code:
        run(f'dism /Unmount-Image /MountDir:"{mnt}" /Discard')
        shutil.rmtree(mnt, ignore_errors=True)
        return False, f"Couldn't open the startup image (error {code & 0xFFFFFFFF:#x})"
    try:
        s32 = os.path.join(mnt, "Windows", "System32")
        ini, bak = os.path.join(s32, "winpeshl.ini"), os.path.join(s32, "winpeshl.winmend-backup.ini")
        if os.path.exists(ini) and not os.path.exists(bak):
            shutil.copy(ini, bak)
        with open(os.path.join(s32, "WinMendBoot.cmd"), "w", encoding="ascii", newline="\r\n") as fh:
            fh.write(USB_BOOT_CMD)
        # The menu itself goes inside the startup image too, so it never has to search for the stick
        shutil.copy(os.path.join(HERE, "rescue.cmd"), os.path.join(s32, "rescue.cmd"))
        # "copyhelp": a short guide to copying files by hand with robocopy
        if os.path.exists(os.path.join(HERE, "copyhelp.cmd")):
            shutil.copy(os.path.join(HERE, "copyhelp.cmd"), os.path.join(s32, "copyhelp.cmd"))
        # WinMend-dark background instead of Windows' blue behind the menu
        make_rescue_wallpaper(s32, on_line)
        with open(ini, "w", encoding="ascii", newline="") as fh:
            fh.write(USB_BOOT_INI)
        on_line("Added the WinMend menu and start file to the startup image.")
    except Exception as e:
        run(f'dism /Unmount-Image /MountDir:"{mnt}" /Discard')
        shutil.rmtree(mnt, ignore_errors=True)
        return False, f"Couldn't change the startup image: {e}"
    on_line("Saving the startup image…")
    code, _ = run(f'dism /Unmount-Image /MountDir:"{mnt}" /Commit', on_line=quiet)
    if code:
        run(f'dism /Unmount-Image /MountDir:"{mnt}" /Discard')
        shutil.rmtree(mnt, ignore_errors=True)
        return False, f"Couldn't save the startup image (error {code & 0xFFFFFFFF:#x})"
    shutil.rmtree(mnt, ignore_errors=True)
    return True, "The USB opens WinMend by itself"


# ---------- Rescue USB built by WinMend itself (no Recovery Drive tool, no backup question) ----------
def usb_disks():
    """USB disks only. Never the disk Windows runs from."""
    return ps_json("@(Get-Disk | ?{$_.BusType -eq 'USB' -and -not $_.IsBoot -and -not $_.IsSystem} | %{@{n=$_.Number;"
                   "name=$_.FriendlyName;gb=[math]::Round($_.Size/1GB,1);letters=@(Get-Partition -DiskNumber $_.Number -EA SilentlyContinue "
                   "| ?{$_.DriveLetter} | %{[string]$_.DriveLetter})}})",
                   demo=[{"n": 2, "name": "SanDisk Ultra", "gb": 14.6, "letters": ["E"]}]) or []


def build_dir():
    return os.path.join(os.environ.get("TEMP") or HERE, "WinMendBuild")


def get_winre(on_line):
    """Copy this PC's Windows Recovery image (winre.wim). If Recovery is on, it is turned off for a moment
    (that moves the file where it can be copied) and turned back on right after."""
    if DEMO:
        on_line("[demo] reagentc /disable · copy Winre.wim · reagentc /enable")
        return True, "Got Windows Recovery (612 MB)"
    d = build_dir()
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d, exist_ok=True)
    local = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "System32", "Recovery", "Winre.wim")
    dst = os.path.join(d, "boot.wim")
    was_on = False
    try:
        if not os.path.exists(local):
            was_on = True
            on_line("Turning Windows Recovery off for a moment so its file can be copied…")
            run("reagentc /disable", on_line=on_line)
        if not os.path.exists(local):
            return False, "Windows Recovery was not found on this PC. Use 'Turn on Windows Recovery' first."
        on_line("Copying Windows Recovery from this PC…")
        shutil.copy(local, dst)
        os.chmod(dst, 0o666)
    finally:
        if was_on:
            on_line("Turning Windows Recovery back on…")
            run("reagentc /enable", on_line=on_line)
    mb = os.path.getsize(dst) // (1024 * 1024)
    return mb > 100, f"Got Windows Recovery ({mb} MB)" if mb > 100 else "The copied file looks wrong"


FILES_MARK = "WinMendFiles.txt"


def format_usb(disk, on_line):
    """Erase the USB disk and make two parts on it:
    WINMEND (2 GB, FAT32): every PC can start from FAT32, whatever the brand.
    WINMEND-FILES (the rest, NTFS): saved files of any size, no 4 GB limit. A USB SSD works too.
    Returns (ok, start drive root, files drive root or None)."""
    if DEMO:
        on_line(f"[demo] Clear-Disk {disk} · FAT32 WINMEND 2 GB · NTFS WINMEND-FILES rest")
        return True, "E:\\", "F:\\"
    script = (f"$n={int(disk)}; Clear-Disk -Number $n -RemoveData -RemoveOEM -Confirm:$false -EA SilentlyContinue; "
              "Initialize-Disk -Number $n -PartitionStyle MBR -EA SilentlyContinue; $d=Get-Disk -Number $n; "
              "if($d.PartitionStyle -ne 'MBR'){Set-Disk -Number $n -PartitionStyle MBR}; "
              "$big=($d.Size -ge 6GB); $s= if($big){2GB}else{[math]::Min($d.Size - 4MB, 31GB)}; "
              "$p=New-Partition -DiskNumber $n -Size $s -IsActive -AssignDriveLetter -EA Stop; "
              "Format-Volume -Partition $p -FileSystem FAT32 -NewFileSystemLabel WINMEND -Confirm:$false -EA Stop | Out-Null; "
              "'LETTER=' + (Get-Partition -DiskNumber $n -PartitionNumber $p.PartitionNumber).DriveLetter; "
              "if($big){ $q=New-Partition -DiskNumber $n -UseMaximumSize -AssignDriveLetter -EA Stop; "
              "Format-Volume -Partition $q -FileSystem NTFS -NewFileSystemLabel WINMEND-FILES -Confirm:$false -EA Stop | Out-Null; "
              "'FILES=' + (Get-Partition -DiskNumber $n -PartitionNumber $q.PartitionNumber).DriveLetter }")
    code, out = run(script, ps=True, on_line=on_line)
    m = re.search(r"LETTER=([A-Z])", out or "")
    if code or not m:
        return False, "Couldn't prepare the stick. Unplug it, plug it in again and retry.", None
    f = re.search(r"FILES=([A-Z])", out or "")
    files = f.group(1) + ":\\" if f else None
    if files:
        try:
            with open(os.path.join(files, FILES_MARK), "w") as fh:
                fh.write("WinMend Rescue saves your files here (option 9 in the Rescue menu).\r\n"
                         "This part of the USB is NTFS, so files of any size fit.\r\n")
        except Exception as e:
            on_line(f"Couldn't write {FILES_MARK} ({e}). Saving files still works on the start part.")
    return True, m.group(1) + ":\\", files


def write_boot_files(root, on_line):
    """Copy the startup image and this PC's own boot files to the stick, and write a boot list that starts it."""
    if DEMO:
        on_line("[demo] copy boot.wim, boot.sdi, bootx64.efi · bcdedit /store … ramdisk")
        return True, "The stick can start a PC"
    win = os.environ.get("WINDIR", r"C:\Windows")
    os.makedirs(os.path.join(root, "sources"), exist_ok=True)
    os.makedirs(os.path.join(root, "boot"), exist_ok=True)
    on_line("Copying the startup image to the stick (1 to 3 minutes)…")
    shutil.copy(os.path.join(build_dir(), "boot.wim"), os.path.join(root, "sources", "boot.wim"))
    sdi = next((x for x in (os.path.join(win, "Boot", "DVD", "EFI", "boot.sdi"), os.path.join(win, "Boot", "DVD", "PCAT", "boot.sdi"),
                            os.path.join(win, "System32", "boot.sdi")) if os.path.exists(x)), None)
    if not sdi:
        return False, "boot.sdi was not found on this PC"
    shutil.copy(sdi, os.path.join(root, "boot", "boot.sdi"))
    mb = os.path.join(root, "EFI", "Microsoft", "Boot")
    shutil.copytree(os.path.join(win, "Boot", "EFI"), mb, dirs_exist_ok=True, ignore=shutil.ignore_patterns("BCD*"))
    if os.path.isdir(os.path.join(win, "Boot", "Fonts")):
        shutil.copytree(os.path.join(win, "Boot", "Fonts"), os.path.join(mb, "Fonts"), dirs_exist_ok=True)
    os.makedirs(os.path.join(root, "EFI", "Boot"), exist_ok=True)
    shutil.copy(os.path.join(win, "Boot", "EFI", "bootmgfw.efi"), os.path.join(root, "EFI", "Boot", "bootx64.efi"))
    on_line("Writing the boot list…")
    bcd = os.path.join(mb, "BCD")
    if os.path.exists(bcd):
        os.remove(bcd)
    st = f'bcdedit /store "{bcd}"'
    for c in (f'bcdedit /createstore "{bcd}"', f"{st} /create {{bootmgr}} /d \"WinMend Rescue\"",
              f"{st} /set {{bootmgr}} device boot", f"{st} /set {{bootmgr}} timeout 0",
              f"{st} /create {{ramdiskoptions}} /d \"WinMend Rescue\"",
              f"{st} /set {{ramdiskoptions}} ramdisksdidevice boot", f"{st} /set {{ramdiskoptions}} ramdisksdipath \\boot\\boot.sdi"):
        code, _ = run(c)
        if code:
            return False, "Couldn't write the boot list: " + c.split(" /", 2)[-1]
    code, out = run(f"{st} /create /d \"WinMend Rescue\" /application osloader")
    g = re.search(r"\{[0-9a-fA-F-]{36}\}", out or "")
    if code or not g:
        return False, "Couldn't write the boot list (loader)"
    g = g.group(0)
    dev = "ramdisk=[boot]\\sources\\boot.wim,{ramdiskoptions}"
    for c in (f"{st} /set {g} device {dev}", f"{st} /set {g} osdevice {dev}", f"{st} /set {g} path \\windows\\system32\\boot\\winload.efi",
              f"{st} /set {g} systemroot \\windows", f"{st} /set {g} winpe yes", f"{st} /set {g} detecthal yes",
              f"{st} /set {g} locale en-US", f"{st} /set {{bootmgr}} default {g}", f"{st} /displayorder {g}"):
        code, _ = run(c)
        if code:
            return False, "Couldn't write the boot list: " + c.split(" /", 2)[-1]
    return True, "The stick can start a PC"


def check_stick(root, on_line):
    need = [("EFI", "Boot", "bootx64.efi"), ("EFI", "Microsoft", "Boot", "BCD"), ("sources", "boot.wim"),
            ("boot", "boot.sdi"), ("rescue.cmd",), ("WinMend", "WinMend.py")]
    if DEMO:
        return True, "All files are on the stick"
    missing = ["\\".join(x) for x in need if not os.path.exists(os.path.join(root, *x))]
    for x in need:
        on_line(("OK      " if "\\".join(x) not in missing else "MISSING ") + root + "\\".join(x))
    shutil.rmtree(build_dir(), ignore_errors=True)
    return (not missing), "All files are on the stick" if not missing else "Missing: " + ", ".join(missing)


class Job:
    """steps: list of (plain name, one-line description, action)
    action is ("ps", cmd) / ("cmd", cmd) / a Python function(on_line) -> (ok, note)."""
    def __init__(self, app, title, steps, done_note=None, on_done=None):
        self.app, self.steps, self.on_done, self.done_note = app, steps, on_done, done_note
        self.title, self.results = title, {}
        self.q = queue.Queue()
        self.stop = False
        self.hints = set()
        self.finished = False
        app.running = self
        app.open_dock()
        area = app.job_area
        for w in area.winfo_children():
            w.destroy()
        self.area = area
        lbl(area, title, 13, bold=True).pack(anchor="w")
        self.sub = lbl(area, "You can keep using your PC while this runs.", 9, SUB, wrap=420)
        self.sub.pack(anchor="w")
        self.bar = ttk.Progressbar(area, maximum=len(steps), mode="determinate", style="WM.Horizontal.TProgressbar")
        self.bar.pack(fill="x", pady=(8, 6))
        box = self.box = tk.Frame(area, bg=CARD)
        box.pack(fill="x")
        self.rows = []
        for i, (name, desc, _a) in enumerate(steps):
            r = tk.Frame(box, bg=CARD, pady=2 if len(steps) > 4 else 3, padx=8)
            r.pack(fill="x")
            mark = lbl(r, "·", 11, DIM, bg=CARD, width=2)
            mark.pack(side="left", anchor="n")
            st = lbl(r, "Waiting", 8, DIM, bg=CARD, wrap=140)
            st.pack(side="right", anchor="n")
            t = tk.Frame(r, bg=CARD)
            t.pack(side="left", fill="x", expand=True)
            nm = lbl(t, f"{i + 1}. {name}", 9, bold=True, bg=CARD)
            nm.pack(anchor="w")
            if desc and len(steps) <= 4:
                lbl(t, desc, 8, SUB, bg=CARD, wrap=250).pack(anchor="w")
            elif desc:
                Tip(nm, desc)  # long fixes: keep rows short so the Repair log stays visible
            self.rows.append((mark, st))
        self.hint_area = tk.Frame(area, bg=SIDE)
        self.hint_area.pack(fill="x")
        bottom = tk.Frame(area, bg=SIDE)
        bottom.pack(fill="x", pady=(8, 0))
        self.thanks = tk.Frame(bottom, bg=SIDE)
        self.close_b = btn(bottom, "Stop after this step", self.ask_stop, "normal", size=9, pady=4,
                           tip="The step that is running finishes first, so nothing is left half done.")
        self.close_b.pack(side="right")
        app.log_line(f"=== {title} ===")
        threading.Thread(target=self.work, daemon=True).start()
        app.root.after(100, self.pump)

    def show_hint(self, kind):
        if kind == "no_source":
            o, c = card(self.hint_area, "#2a2213", "#5a4620", 12, 8)
            o.pack(fill="x", pady=(8, 0))
            lbl(c, "Windows couldn't get clean repair files online.", 9, GOLD, bold=True).pack(anchor="w")
            lbl(c, "This is common right now. A Windows 11 ISO file can be used as the source instead, and WinMend does it for you.", 8, "#f3d9a2", wrap=380).pack(anchor="w")
            btn(c, "Repair using a Windows ISO", self.app.iso_repair, "primary", size=9, pady=4,
                tip="Pick a Windows 11 ISO file. No ISO? WinMend opens Microsoft's free download page.").pack(anchor="w", pady=(6, 0))
        elif kind == "reinstall":
            o, c = card(self.hint_area, "#1a2433", "#2c4466", 12, 8)
            o.pack(fill="x", pady=(8, 0))
            lbl(c, "The last way to fix it: reinstall Windows, keep everything.", 9, BLUE, bold=True).pack(anchor="w")
            lbl(c, "Neither Windows Update nor the ISO has clean copies of the damaged parts. Windows' own repair puts a fresh copy of your "
                   "Windows version on top. Your files, apps and settings stay. About 1 hour.", 8, "#c9d1da", wrap=380).pack(anchor="w")
            btn(c, "Reinstall Windows, keep my files", lambda: (self.app.open_settings("recovery"),
                self.app.toast("In Settings: click 'Reinstall now' next to 'Fix problems using Windows Update'.", 9000)),
                "primary", size=9, pady=4,
                tip="Opens Settings › Recovery. Click 'Reinstall now' next to 'Fix problems using Windows Update'.").pack(anchor="w", pady=(6, 0))
            lbl(c, "Your PC works fine as it is (system files and disk are OK). This mainly helps future updates install.", 8, DIM, wrap=380).pack(anchor="w", pady=(6, 0))

    def ask_stop(self):
        if not self.finished:
            self.stop = True
            self.close_b.configure(text="Stopping after this step…")
        else:
            self.app.clear_job()

    def work(self):
        ok_count = 0
        for i, (name, desc, action) in enumerate(self.steps):
            if self.stop:
                self.q.put(("state", i, "Skipped", DIM, "–"))
                continue
            self.q.put(("state", i, "Working…", BLUE, "◌"))
            self.q.put(("line", f"--- {name} ---"))
            log(f"STEP {name}")
            try:
                if isinstance(action, tuple):
                    self.q.put(("line", ("PS> " if action[0] == "ps" else "> ") + action[1]))
                    code, out = run(action[1], ps=action[0] == "ps", on_line=lambda s: self.q.put(("line", s)))
                    ok = code == 0
                    note = "Done" if ok else plain_error(code)
                    if not ok and (code & 0xFFFFFFFF) in NO_SOURCE:
                        state_set("no_source", datetime.date.today().isoformat())
                        if "/Source:" in action[1]:
                            state_set("iso_failed", datetime.date.today().isoformat())
                            self.q.put(("hint", "reinstall"))
                        else:
                            self.q.put(("hint", "no_source"))
                else:
                    ok, note = action(lambda s: self.q.put(("line", s)))
                    if note.startswith("Needs a Windows ISO"):
                        self.q.put(("hint", "no_source"))
                    elif note.startswith("Needs a Windows reinstall"):
                        self.q.put(("hint", "reinstall"))
            except Exception as e:
                ok, note = False, "Error"
                self.q.put(("line", str(e)))
            ok_count += ok
            self.q.put(("line", f"    {note}"))
            self.q.put(("state", i, note, ACC if ok else RED, "✓" if ok else "!"))
            self.q.put(("bar", i + 1))
        self.q.put(("done", ok_count))

    def pump(self):
        try:
            while True:
                m = self.q.get_nowait()
                if not self.area.winfo_exists():
                    return
                if m[0] == "state":
                    mark, st = self.rows[m[1]]
                    self.results[m[1]] = m[3]
                    st.configure(text=m[2], fg=m[3])
                    mark.configure(text=m[4], fg=m[3])
                elif m[0] == "line":
                    self.app.log_line(m[1])
                elif m[0] == "hint" and m[1] not in self.hints:
                    self.hints.add(m[1])
                    self.show_hint(m[1])
                elif m[0] == "bar":
                    self.bar["value"] = m[1]
                elif m[0] == "done":
                    self.finished = True
                    self.app.running = None
                    n = len(self.steps)
                    msg = f"Finished. {m[1]} of {n} steps worked." + (" " + self.done_note if self.done_note else "")
                    self.sub.configure(text=msg, fg=ACC if m[1] == n else GOLD)
                    self.app.log_line(msg)
                    self.close_b.configure(text="Clear")
                    lbl(self.thanks, "Helped?", 9, SUB).pack(side="left")
                    btn(self.thanks, "☕ Buy me a coffee", lambda: open_url(SUPPORT_COFFEE), "gold", size=8, pady=3).pack(side="left", padx=4)
                    btn(self.thanks, "💳 Donate", lambda: open_url(SUPPORT_CARD), "gold", size=8, pady=3).pack(side="left")
                    self.thanks.pack(side="left")
                    self.app.toast(msg)
                    # Saved so WinMend can show what happened the next time it opens (for example after a restart)
                    state_set("last_fix", {"title": self.title, "when": datetime.datetime.now().strftime("%b %d, %I:%M %p"), "ts": time.time(),
                                           "worked": m[1], "total": n, "restart": bool(self.done_note and "Restart" in self.done_note),
                                           "failed": [self.steps[i][0] for i in range(n) if self.results.get(i) == RED],
                                           "seen": False})
                    if self.on_done:
                        self.on_done(m[1] == n)
                    return
        except queue.Empty:
            pass
        self.app.root.after(120, self.pump)


# =====================================================================
# Main app
# =====================================================================
class WinMend:
    NAV = [("Health check", "home"), ("All tools", "tools"), ("Drive health", "drives"), ("Fix updates", "updates"),
           ("Update news", "news"), ("Zero AI", "zeroai"), ("Remove apps", "apps"), ("BitLocker", "bitlocker"),
           ("Devices", "devices"), ("Junk files", "junk"), ("Clean up Windows", "cleanup"), ("Rescue USB", "rescue"), ("Go back in time", "restore"),
           ("Crash log", "crash"), ("Boot options", "boot"), ("Repair log", "log"), ("Support WinMend", "support")]

    def __init__(self):
        if IS_WIN:
            # Own taskbar identity, so Windows shows the WinMend shield instead of the Python logo
            try:
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("skyDev.WinMend")
            except Exception:
                pass
        self.root = tk.Tk()
        self.root.title(f"{APP} - fix Windows 11 in a few clicks")
        self.root.configure(bg=BG)
        global SCALE
        try:
            self.dpi = max(1.0, min(3.0, self.root.winfo_fpixels("1i") / 96.0))
        except Exception:
            self.dpi = 1.0
        self.base_tk_scaling = float(self.root.tk.call("tk", "scaling"))
        self.zoom = float(state_get("zoom", 1.0) or 1.0)
        self.apply_zoom()
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        # Opens at 1452 x 898 (at 100% Windows scaling), never bigger than the screen
        ww, wh = min(int(1452 * self.dpi), sw - 40), min(int(898 * self.dpi), sh - 80)
        # Centered on the screen (a little higher than the middle, so the taskbar doesn't cover the bottom)
        self.root.geometry(f"{ww}x{wh}+{max(0, (sw - ww) // 2)}+{max(0, (sh - wh) // 2 - 20)}")
        self.root.minsize(min(px(980), sw - 40), min(px(640), sh - 80))
        self.set_icon(self.root)
        self.adv = tk.BooleanVar(value=False)
        self.page = "home"
        self.scan = None
        self.started = time.time()
        self.tray = None
        self.calls = queue.Queue()
        st = ttk.Style()
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        st.configure("WM.Horizontal.TProgressbar", troughcolor=CARD2, background=ACC, bordercolor=CARD2, lightcolor=ACC, darkcolor=ACC)
        st.configure("Vertical.TScrollbar", troughcolor=BG, background=CARD2, bordercolor=BG, arrowcolor=SUB)
        self.seed_state()
        self.build()
        self.show("home")
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(200, self.poll_calls)
        self.start_tray()
        self.root.after(1500, lambda: self.check_updates(quiet=True))
        # No scan by itself: the Health check page shows the Scan now button, the user decides when.

    def seed_state(self):
        if state_get("no_source"):
            return
        try:
            text = open(LOG, encoding="utf-8").read()[-200000:]
        except Exception:
            return
        hits = re.findall(r"\[(\d{4}-\d\d-\d\d) [^\]]+\]\s+exit (?:2148469013|2148468767)", text)
        if hits:
            try:
                if (datetime.date.today() - datetime.date.fromisoformat(hits[-1])).days <= 7:
                    state_set("no_source", hits[-1])
            except Exception:
                pass

    # ----- window chrome -----
    def set_icon(self, w):
        ico = os.path.join(HERE, "WinMend.ico")
        png = os.path.join(HERE, "WinMend.png")
        try:
            if IS_WIN and os.path.exists(ico):
                w.iconbitmap(ico)
            elif os.path.exists(png):
                self._icon_img = tk.PhotoImage(file=png)
                w.iconphoto(True, self._icon_img)
        except Exception:
            pass

    def build(self):
        top = tk.Frame(self.root, bg=SIDE, height=px(50))
        top.pack(fill="x")
        top.pack_propagate(False)
        lbl(top, "  🛡 WinMend", 12, bold=True, bg=SIDE).pack(side="left", padx=(8, 8))
        badge = "Demo mode: nothing runs" if DEMO else ("Running as Administrator" if is_admin() else "Not administrator")
        lbl(top, f" {badge} ", 8, GOLD, bold=True, bg="#2a2213").pack(side="left")
        btn(top, "☕ Support WinMend", lambda: self.show("support"), "gold", size=9, pady=5,
            tip="WinMend is free. If it helped you, a coffee keeps it going.").pack(side="right", padx=10)
        zb = tk.Frame(top, bg="#11161b", padx=2, pady=2)
        zb.pack(side="right", padx=6)
        btn(zb, "A−", lambda: self.set_zoom(-0.1), "normal", size=9, padx=10, pady=3,
            tip="Smaller text (Ctrl and minus)").pack(side="left")
        self.zoom_lbl = tk.Label(zb, text=f"{round(self.zoom * 100)}%", bg="#11161b", fg=SUB, font=(FONT, 9, "bold"), padx=6, cursor="hand2")
        self.zoom_lbl.pack(side="left")
        self.zoom_lbl.bind("<Button-1>", lambda e: self.set_zoom(0))
        Tip(self.zoom_lbl, "Text size. Click to go back to 100% (Ctrl and 0).")
        btn(zb, "A+", lambda: self.set_zoom(0.1), "normal", size=9, padx=10, pady=3,
            tip="Bigger text, for big or far-away screens like a TV (Ctrl and plus)").pack(side="left")
        seg = tk.Frame(top, bg="#11161b", padx=2, pady=2)
        seg.pack(side="right", padx=6)
        self.b_simple = tk.Label(seg, text="Simple", font=(FONT, 9, "bold"), padx=12, pady=4, cursor="hand2")
        self.b_adv = tk.Label(seg, text="Advanced", font=(FONT, 9, "bold"), padx=12, pady=4, cursor="hand2")
        self.b_simple.pack(side="left")
        self.b_adv.pack(side="left")
        self.b_simple.bind("<Button-1>", lambda e: self.set_mode(False))
        self.b_adv.bind("<Button-1>", lambda e: self.set_mode(True))
        Tip(seg, "Simple: plain steps and one-click fixes.\nAdvanced: also shows the real Windows commands behind every button.")
        self.paint_mode()

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True)
        nav = tk.Frame(body, bg=SIDE, width=px(210))
        nav.pack(side="left", fill="y")
        nav.pack_propagate(False)
        self.nav_items = {}
        for name, key in self.NAV[:-1]:
            b = tk.Label(nav, text="  ●  " + name, bg=SIDE, fg="#c9d1da", font=(FONT, 10), anchor="w", padx=8, pady=6, cursor="hand2")
            b.pack(fill="x", padx=8, pady=1)
            b.bind("<Button-1>", lambda e, k=key: self.show(k))
            self.nav_items[key] = b
        # support box, always visible
        sup = tk.Frame(nav, bg="#211c12", padx=10, pady=10, highlightthickness=1, highlightbackground="#5a4620")
        sup.pack(side="bottom", fill="x", padx=10, pady=12)
        lbl(sup, "Support WinMend", 10, GOLD, bold=True).pack(anchor="w")
        lbl(sup, "Free and open source. Helped you?", 8, SUB, wrap=170).pack(anchor="w", pady=(0, 6))
        btn(sup, "☕ Buy me a coffee", lambda: open_url(SUPPORT_COFFEE), "gold", size=9, pady=4,
            tip=SUPPORT_COFFEE).pack(fill="x", pady=2)
        btn(sup, "💳 Donate by card", lambda: open_url(SUPPORT_CARD), "gold", size=9, pady=4,
            tip="Secure payment through Square.\n" + SUPPORT_CARD).pack(fill="x", pady=2)
        btn(sup, "₿ Copy Bitcoin address", self.copy_btc, "gold", size=9, pady=4, tip=SUPPORT_BTC).pack(fill="x", pady=2)
        lbl(sup, f"v{VERSION} · by skyDev", 8, DIM).pack(anchor="w", pady=(6, 0))
        self.nav_items["support"] = None

        right = self.right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="both", expand=True)
        self.build_dock(body)
        # footer, always visible
        foot = tk.Frame(right, bg=SIDE, height=px(34))
        foot.pack(side="bottom", fill="x")
        lbl(foot, "  ● Safe: a restore point is made before every big fix.", 9, SUB, bg=SIDE).pack(side="left")
        for t, c in [("Report a problem", lambda: open_url(ISSUES_URL)), ("Check for updates", lambda: self.show("news")),
                     ("₿ Bitcoin", self.copy_btc), ("💳 Donate", lambda: open_url(SUPPORT_CARD)), ("☕ Buy me a coffee", lambda: open_url(SUPPORT_COFFEE))]:
            btn(foot, t, c, "link", bg=SIDE, size=9, padx=7, pady=6).pack(side="right")
        self.canvas = tk.Canvas(right, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(right, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.content = tk.Frame(self.canvas, bg=BG, padx=30, pady=24)
        self.win_id = self.canvas.create_window(0, 0, window=self.content, anchor="nw")
        self.content.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.win_id, width=e.width))
        for k, d in (("<Control-plus>", 0.1), ("<Control-equal>", 0.1), ("<Control-KP_Add>", 0.1),
                     ("<Control-minus>", -0.1), ("<Control-KP_Subtract>", -0.1), ("<Control-0>", 0)):
            self.root.bind_all(k, lambda e, d=d: self.set_zoom(d))
        self.root.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-e.delta / 120), "units"))
        self.root.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-3, "units"))
        self.root.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll(3, "units"))
        self.toast_lbl = tk.Label(self.root, text="", bg=ACC, fg=ACC_TXT, font=(FONT, 10, "bold"), padx=14, pady=8)

    # ----- Activity panel (fix progress + Repair log), docked on the right -----
    DOCK_W = 460

    def build_dock(self, body):
        self.running = None
        self.grown = 0
        d = self.dock = tk.Frame(body, bg=SIDE, width=px(self.DOCK_W), highlightthickness=1, highlightbackground=LINE)
        d.pack_propagate(False)
        h = tk.Frame(d, bg=SIDE)
        h.pack(fill="x", padx=14, pady=(12, 6))
        lbl(h, "Activity", 12, bold=True).pack(side="left")
        info(h, "What WinMend is doing right now, and the Repair log: every change, with the exact command. Nothing is hidden.", SIDE).pack(side="left", padx=6)
        btn(h, "Hide ›", self.hide_dock, "normal", size=9, pady=3, tip="Hide this panel. Fixes keep running.").pack(side="right")
        self.job_area = tk.Frame(d, bg=SIDE)
        self.job_area.pack(fill="x", padx=14)
        lbl(self.job_area, "No fix running. Pick one on the left.", 9, DIM).pack(anchor="w", pady=4)
        r = tk.Frame(d, bg=SIDE)
        r.pack(fill="x", padx=14, pady=(12, 4))
        lbl(r, "Repair log", 10, bold=True).pack(side="left")
        btn(r, "Undo settings", self.undo_all, "normal", size=8, pady=2,
            tip="Puts back every setting WinMend changed (Zero AI, Clean up, update fixes).").pack(side="right")
        btn(r, "Open folder", lambda: os.startfile(DATA) if IS_WIN else None, "normal", size=8, pady=2,
            tip="Opens Documents\\sky_Apps\\WinMend: the Repair log, Undo data and backups.").pack(side="right", padx=4)
        btn(r, "Import", self.import_data, "normal", size=8, pady=2,
            tip="Loads WinMend data from an Export .zip (for example from your old PC).").pack(side="right")
        btn(r, "Export", self.export_data, "normal", size=8, pady=2,
            tip="Saves WinMend's data (Repair log, Undo data, backups) in one .zip.").pack(side="right", padx=4)
        self.logtxt = tk.Text(d, bg="#0f1216", fg="#c9d1da", font=(MONO, 8), relief="flat", wrap="word", insertbackground=TXT)
        self.logtxt.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        self.logtxt.tag_configure("step", foreground=ACC)
        self.logtxt.tag_configure("bad", foreground=RED)
        self.last_prog = False
        try:
            old = open(LOG, encoding="utf-8").read()[-30000:]
            self.logtxt.insert("end", old)
        except Exception:
            pass
        self.logtxt.see("end")

    def open_dock(self):
        if bool(self.dock.winfo_manager()):
            return
        self.root.update_idletasks()
        w, h = self.root.winfo_width(), self.root.winfo_height()
        room = self.root.winfo_screenwidth() - self.root.winfo_rootx() - 10
        dw = px(self.DOCK_W)
        if self.root.state() != "zoomed" and w + dw <= room:
            self.grown = dw
            self.root.geometry(f"{w + dw}x{h}")
        self.dock.pack(side="right", fill="y", before=self.right)
        self.logtxt.see("end")

    def hide_dock(self):
        if not bool(self.dock.winfo_manager()):
            return
        self.dock.pack_forget()
        if self.grown:
            self.root.update_idletasks()
            self.root.geometry(f"{max(px(980), self.root.winfo_width() - self.grown)}x{self.root.winfo_height()}")
            self.grown = 0

    def clear_job(self):
        for w in self.job_area.winfo_children():
            w.destroy()
        lbl(self.job_area, "No fix running. Pick one on the left.", 9, DIM).pack(anchor="w", pady=4)

    def log_line(self, text):
        t = self.logtxt
        if PROGRESS.search(text):
            if self.last_prog:
                t.delete("end-2l", "end-1l")
            self.last_prog = True
        else:
            self.last_prog = False
        tag = "step" if text.startswith(("---", "===")) else ("bad" if re.search(r"\b(error|failed|0x8[0-9a-f]{7})\b", text, re.I) else None)
        t.insert("end", text + "\n", tag)
        if int(t.index("end-1c").split(".")[0]) > 4000:
            t.delete("1.0", "500.0")
        t.see("end")

    # ----- text size (on top of Windows' own scaling) -----
    def apply_zoom(self):
        global SCALE
        SCALE = self.dpi * self.zoom
        try:
            self.root.tk.call("tk", "scaling", self.base_tk_scaling * self.zoom)
        except tk.TclError:
            pass

    def set_zoom(self, delta):
        if self.running:
            self.toast("Change the text size after the current fix finishes.")
            return
        z = 1.0 if delta == 0 else round(min(2.5, max(0.8, self.zoom + delta)), 2)
        if z == self.zoom:
            return
        self.zoom = z
        state_set("zoom", z)
        self.apply_zoom()
        docked = bool(self.dock.winfo_manager())
        for w in list(self.root.winfo_children()):
            if not isinstance(w, tk.Toplevel):
                w.destroy()
        self.build()
        if docked:
            self.grown = 0
            self.open_dock()
        self.show(self.page)
        self.toast(f"Text size {round(z * 100)}%", 1500)

    def set_mode(self, adv):
        self.adv.set(adv)
        self.paint_mode()
        self.show(self.page)

    def paint_mode(self):
        on, off = dict(bg=ACC, fg=ACC_TXT), dict(bg="#11161b", fg="#c9d1da")
        self.b_simple.configure(**(off if self.adv.get() else on))
        self.b_adv.configure(**(on if self.adv.get() else off))

    def toast(self, text, ms=4000):
        self.toast_lbl.configure(text=text)
        self.toast_lbl.place(relx=0.5, rely=1.0, y=-50, anchor="s")
        self.root.after(ms, lambda l=self.toast_lbl: l.winfo_exists() and l.place_forget())

    def open_settings(self, page):
        self.toast("Opening Windows Settings. It can take a few seconds.")
        threading.Thread(target=lambda: run(f"start ms-settings:{page}"), daemon=True).start()

    def copy_btc(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(SUPPORT_BTC)
        self.toast("Bitcoin address copied. Thank you!")

    def call(self, fn):
        """Run fn on the UI thread (safe to use from worker threads)."""
        self.calls.put(fn)

    def poll_calls(self):
        try:
            while True:
                self.calls.get_nowait()()
        except queue.Empty:
            pass
        self.root.after(150, self.poll_calls)

    def bg(self, work, done):
        """Run work() in a thread, then done(result) on the UI thread."""
        def t():
            try:
                r = work()
            except Exception as e:
                log(f"error: {e}")
                r = None
            self.call(lambda: done(r))
        threading.Thread(target=t, daemon=True).start()

    def show(self, key):
        if key == "log":
            if bool(self.dock.winfo_manager()) and not self.running:
                self.hide_dock()
            else:
                self.open_dock()
            return
        self.page = key
        for k, b in self.nav_items.items():
            if b:
                b.configure(bg="#1f3a33" if k == key else SIDE, fg="#ffffff" if k == key else "#c9d1da",
                            font=(FONT, 10, "bold" if k == key else "normal"))
        for w in self.content.winfo_children():
            w.destroy()
        self.canvas.yview_moveto(0)
        getattr(self, "page_" + key)(self.content)

    # ----- shared bits -----
    def header(self, p, title, sub):
        lbl(p, title, 20, bold=True).pack(anchor="w")
        lbl(p, sub, 11, SUB).pack(anchor="w", pady=(2, 16))

    def cmdline(self, p, text, bg=None, wrap=540):
        if self.adv.get() and text:
            lbl(p, text, 8, "#7fb9a6", mono=True, bg=bg, wrap=wrap).pack(anchor="w", pady=(3, 0))

    def section(self, p, text):
        lbl(p, text, 12, bold=True).pack(anchor="w", pady=(18, 8))

    def confirm(self, title, text):
        return messagebox.askyesno(title, text, parent=self.root)

    def job(self, title, steps, **kw):
        if self.running:
            self.open_dock()
            self.toast("Wait for the current fix to finish, or click 'Stop after this step'.")
            return None
        heavy = any(not isinstance(a, tuple) or re.search(r"dism|sfc|wuauserv", a[1], re.I) for _n, _d, a in steps)
        if heavy:
            busy = busy_repairs()
            if busy:
                messagebox.showwarning(APP, "A repair from earlier is still running in the background (" + ", ".join(busy) + ").\n\n"
                                       "Starting another one now makes both fail. Wait a few minutes for it to finish, "
                                       "or restart your PC to stop it, then try again.", parent=self.root)
                log("Blocked: earlier repair still running: " + ", ".join(busy))
                return None
        return Job(self, title, steps, **kw)

    def run_one(self, title, kind, cmd, desc=""):
        if cmd == CMD["reset_wu"]:
            return self.job(title, [(title, desc, self._reset_wu)])
        self.job(title, [(title, desc, (kind, cmd))])

    def row(self, parent, title, desc, buttons, cmd=None, status=None, bg=CARD):
        r = tk.Frame(parent, bg=bg, pady=8)
        r.pack(fill="x")
        tk.Frame(parent, bg=LINE, height=1).pack(fill="x")
        for b in reversed(buttons):
            b(r).pack(side="right", padx=(6, 0))
        if status:
            lbl(r, status[0], 9, status[1], bold=True, bg=bg).pack(side="right", padx=12)
        left = tk.Frame(r, bg=bg)
        left.pack(side="left", fill="x", expand=True)
        lbl(left, title, 10, bold=True, bg=bg).pack(anchor="w")
        if desc:
            lbl(left, desc, 9, SUB, bg=bg, wrap=540).pack(anchor="w")
        self.cmdline(left, cmd, bg)
        return r

    def big_card(self, p, title, sub, button_text, action, kind="primary", color=ACC, bg="#1f2a26", border="#2f5246", tip=None):
        o, i = card(p, bg, border, 18, 16)
        o.pack(fill="x", pady=(0, 14))
        t = tk.Frame(i, bg=bg)
        t.pack(side="left", fill="x", expand=True)
        lbl(t, title, 14, color, bold=True).pack(anchor="w")
        lbl(t, sub, 10, "#c9d1da", wrap=600).pack(anchor="w", pady=(2, 0))
        if button_text:
            btn(i, button_text, action, kind, size=12, padx=20, pady=10, tip=tip).pack(side="right")
        return i

    # =================================================================
    # Pages
    # =================================================================
    def page_home(self, p):
        self.header(p, "Let's check your PC", "One click. WinMend finds what's broken and fixes it for you.")
        s = self.scan
        if s is None:
            self.big_card(p, "Scan my PC", "Checks updates, system files, drives, startup, BitLocker and crashes. About 1 minute. Changes nothing.",
                          "Scan now", self.do_scan, tip="Only looks. Nothing is changed until you click a fix.")
            self.repair_fail_bar(p)
        elif s == "busy":
            self.big_card(p, "Scanning…", "Checking updates, system files, drives and startup. About 1 minute.", None, None)
        else:
            lf = state_get("last_fix")
            if lf and not lf.get("seen"):
                ok = lf["worked"] == lf["total"]
                sub = f"{lf['when']}: {lf['worked']} of {plural(lf['total'], 'step')} worked."
                if lf.get("failed"):
                    sub += " Didn't work: " + ", ".join(lf["failed"]) + "."
                # What to do next, from the new scan
                left = s["problems"]
                if lf.get("restart") and s["raw"].get("pending"):
                    nxt = "Restart your PC to finish the fix."
                elif "Repair the Windows image" in lf.get("failed", []) and any(k == "image" for _t, k in left):
                    nxt = "Click 4 Reinstall Windows, keep my files below. It repairs what the image repair couldn't."
                elif left:
                    nxt = "Click " + self.fix_button(left)[0] + " below."
                else:
                    nxt = "Nothing. Your PC is fixed."
                sub += "\nNext: " + nxt
                self.big_card(p, "Last fix: " + lf["title"], sub, "Open Repair log", self.open_dock,
                              "normal", ACC if ok else GOLD, CARD, LINE)
                if lf.get("ts", 0) < self.started:
                    # Shown once on the first start after the fix, then it goes away
                    lf["seen"] = True
                    state_set("last_fix", lf)
            probs = s["problems"]
            if probs:
                text, action, tip = self.fix_button(probs)
                self.big_card(p, plural(len(probs), "problem") + " found", " · ".join(x[0] for x in probs),
                              text, action, bg="#2a2213", border="#5a4620", color=GOLD, tip=tip)
                self.repair_fail_bar(p)
            else:
                self.big_card(p, "Your PC looks healthy", "No problems found. Nothing to fix. Scan again any time.", "Scan again", self.do_scan)
            if s.get("pxhlpa"):
                i = self.big_card(p, "Matches a Microsoft known issue", "An old disc-burning driver (PxHlpa64.sys) can make recent updates restart the PC over and over.",
                                  "Turn off old driver", lambda: self.run_one("Turn off old driver", "cmd", CMD["pxhlpa"]),
                                  "normal", RED, "#2a1d1c", "#5a2f2a")
            grid = tk.Frame(p, bg=BG)
            grid.pack(fill="x", pady=(0, 6))
            for i, (name, state, color, line, tip) in enumerate(s["tiles"]):
                o, c = card(grid)
                o.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 10, 0))
                grid.columnconfigure(i, weight=1, uniform="t")
                h = tk.Frame(c, bg=CARD)
                h.pack(fill="x")
                lbl(h, name, 9, SUB).pack(side="left")
                info(h, tip).pack(side="right")
                lbl(c, "● " + state, 13, color, bold=True).pack(anchor="w", pady=(4, 2))
                lbl(c, line, 9, SUB, wrap=190).pack(anchor="w")
        # ladder
        o, c = card(p, SIDE)
        o.pack(fill="x", pady=(8, 14))
        lbl(c, "Still broken? WinMend tries the gentlest fix first, then the next:", 9, SUB).pack(anchor="w")
        lad = tk.Frame(c, bg=SIDE)
        lad.pack(anchor="w", pady=(6, 0))
        for i, (t, k) in enumerate([("1 Repair files", "tools"), ("2 Undo last update", "updates"),
                                    ("3 Go back in time", "restore"), ("4 Reinstall Windows, keep my files", "updates")]):
            btn(lad, t, lambda k=k: self.show(k), "normal", size=9, pady=4, padx=10).pack(side="left", padx=(0, 8))
        lbl(p, "What's wrong? Click it.", 12, bold=True).pack(anchor="w", pady=(4, 8))
        g = tk.Frame(p, bg=BG)
        g.pack(fill="x")
        items = [("Update won't install", "updates", "Finds what blocks updates and fixes it."),
                 ("Undo the last update", "restore", "Puts the PC back before the bad update."),
                 ("Icons or taskbar missing", "tools", "Tries each taskbar fix until the icons come back."),
                 ("Can't uninstall an app", "apps", "Removes it even if Windows blocks the uninstaller."),
                 ("Copilot or AI came back", "zeroai", "Turns every AI feature off again."),
                 ("BitLocker or locked drive", "bitlocker", "Checks that your key is saved, or helps you get back in."),
                 ("Printer, sound or Bluetooth", "devices", "Fixes devices that broke after an update."),
                 ("PC won't start", "rescue", "Makes a Rescue USB on this PC for the broken one.")]
        for n, (t, k, tip) in enumerate(items):
            b = btn(g, t, lambda k=k: self.show(k), "normal", size=10, pady=12, tip=tip)
            b.configure(anchor="w", justify="left", wraplength=px(230))
            b.grid(row=n // 4, column=n % 4, sticky="ew", padx=(0, 8), pady=(0, 8))
            g.columnconfigure(n % 4, weight=1, uniform="g")
        # restore point strip
        o, c = card(p, SIDE)
        o.pack(fill="x", pady=(8, 0))
        btn(c, "Go back to one", lambda: self.show("restore"), "normal",
            tip="Shows your restore points with dates in plain words.").pack(side="right", padx=(8, 0))
        btn(c, "Make one now", self.make_restore_point, "primary",
            tip="One click. Takes about a minute. Works even if Windows already made one today.").pack(side="right")
        t = tk.Frame(c, bg=SIDE)
        t.pack(side="left", fill="x", expand=True)
        h = tk.Frame(t, bg=SIDE)
        h.pack(anchor="w")
        lbl(h, "Restore point", 11, bold=True).pack(side="left")
        info(h, "A save point for Windows, apps and settings. Your own files are not touched. Go back to it if something breaks.", SIDE).pack(side="left", padx=6)
        lbl(t, "Make one before you change anything big.", 9, SUB).pack(anchor="w")
        self.cmdline(t, CMD["restore_point"], SIDE)

    def do_scan(self):
        self.scan = "busy"
        self.show("home")
        script = r"""
$r=@{}
$r.wu=(Get-Service wuauserv).StartType.ToString()
$r.free=[math]::Round((Get-PSDrive C).Free/1GB,1)
$r.pending=(Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending')
$f=@(); try{$s=New-Object -ComObject Microsoft.Update.Session;$h=$s.CreateUpdateSearcher();$n=$h.GetTotalHistoryCount();if($n -gt 0){$h.QueryHistory(0,[math]::Min($n,25))|?{$_.ResultCode -eq 4 -and $_.Date -gt (Get-Date).AddDays(-30)}|%{$f+=$_.Title}}}catch{}
$r.wufails=$f
$d=DISM /Online /Cleanup-Image /CheckHealth | Out-String
$r.image= if($d -match 'repairable'){'damaged'}elseif($d -match 'No component store corruption'){'ok'}else{'unknown'}
$r.disks=@(Get-PhysicalDisk|%{$c=$_|Get-StorageReliabilityCounter -EA SilentlyContinue;@{name=$_.FriendlyName;health=$_.HealthStatus.ToString();media=$_.MediaType.ToString();bus=$_.BusType.ToString();size=[math]::Round($_.Size/1GB);wear=$c.Wear;temp=$c.Temperature;hours=$c.PowerOnHours}})
$r.restore=@(Get-ComputerRestorePoint -EA SilentlyContinue).Count
$r.bl=try{(Get-BitLockerVolume -MountPoint $env:SystemDrive -EA Stop).ProtectionStatus.ToString()}catch{'Unknown'}
$r.crashes=@(Get-WinEvent -FilterHashtable @{LogName='System';Id=1001,41;StartTime=(Get-Date).AddDays(-7)} -EA SilentlyContinue).Count
$r.re=((reagentc /info | Out-String) -match 'Enabled')
$r.pxhlpa=(Test-Path "$env:windir\System32\drivers\PxHlpa64.sys") -and ((Get-Service PxHlpa64 -EA SilentlyContinue).StartType -ne 'Disabled')
$r"""
        demo = {"wu": "Manual", "free": 18.4, "pending": False, "wufails": ["2026-12 Security Update (KB5135566)"], "image": "damaged",
                "disks": [{"name": "Samsung 990 PRO 2TB", "health": "Healthy", "media": "SSD", "bus": "NVMe", "size": 1863, "wear": 7, "temp": 44, "hours": 5120},
                          {"name": "WD Blue 2TB", "health": "Warning", "media": "HDD", "bus": "SATA", "size": 1863, "wear": None, "temp": 41, "hours": 21000}],
                "restore": 0, "bl": "On", "crashes": 2, "re": True, "pxhlpa": True}

        def done(r):
            if not r:
                self.scan = None
                self.toast("The scan couldn't finish. Try again, or use All tools.")
                self.show("home")
                return
            self.scan = self.digest(r)
            self.show("home") if self.page == "home" else None
        self.bg(lambda: ps_json(script, demo), done)

    def digest(self, r):
        probs, tiles = [], []
        fails = r.get("wufails") or []
        if isinstance(fails, str):
            fails = [fails]
        if fails or r.get("wu") == "Disabled":
            probs.append(("Updates are stuck", "wu"))
            tiles.append(("Windows Update", "Stuck", GOLD, plural(len(fails), "update") + " failed this month." if fails else "The update service is turned off.",
                          "Windows Update keeps failing or is turned off. Fix it resets it."))
        else:
            tiles.append(("Windows Update", "OK", ACC, "No failed updates.", "Checks the last 30 days of update history."))
        img = r.get("image")
        if img == "damaged":
            probs.append(("Windows files are damaged", "image"))
            tiles.append(("System files", "Damaged", RED, "Some Windows files are broken.", "DISM found damage it can repair."))
        else:
            tiles.append(("System files", "OK", ACC, "No damage found.", "DISM checked the Windows image."))
        disks = r.get("disks") or []
        if isinstance(disks, dict):
            disks = [disks]
        self.disks = disks
        bad = [d for d in disks if d.get("health") not in ("Healthy", None) or (d.get("wear") or 0) >= 80]
        if bad:
            probs.append(("A drive needs attention", "drive"))
            tiles.append(("Drives", "Watch it", GOLD, bad[0]["name"], "A drive reports a warning or heavy wear. Open Drive health."))
        else:
            tiles.append(("Drives", "Good", ACC, ("All " + plural(len(disks), "drive") + " are healthy." if len(disks) > 1 else "Your drive is healthy."), "Read from each drive's own health sensors."))
        free = r.get("free") or 0
        if free < 20:
            probs.append(("Low space on C:", "space"))
        if r.get("restore", 0) == 0:
            probs.append(("No restore points", "restore"))
        start_ok = r.get("re") and r.get("crashes", 0) == 0
        tiles.append(("Startup", "OK" if start_ok else "Check", ACC if start_ok else GOLD,
                      ("Windows starts normally." if start_ok else
                       (plural(r.get('crashes'), "crash", "crashes") + " this week." if r.get("crashes") else "Windows Recovery is turned off.")),
                      "Checks for recent crashes and makes sure Windows Recovery is on."))
        if not r.get("re"):
            probs.append(("Windows Recovery is off", "recovery"))
        if r.get("pxhlpa"):
            probs.append(("Old driver can cause restart loops", "pxhlpa"))
        return {"problems": probs, "tiles": tiles, "pxhlpa": r.get("pxhlpa"), "raw": r}

    def repair_fail_bar(self, p):
        """Shown only after WinMend saw the image repair fail for lack of clean files (0x800f081f / 0x800f0915)."""
        last = state_get("no_source")
        try:
            if not last or (datetime.date.today() - datetime.date.fromisoformat(last)).days > 30:
                return
        except Exception:
            return
        o, c = card(p, "#2a2213", "#5a4620", 14, 10)
        o.pack(fill="x", pady=(0, 10))
        btn(c, "Use a Windows ISO", self.iso_repair, "normal", size=9, pady=4, padx=10,
            tip="Works only if the ISO is as new as this PC. WinMend shows both versions so you know.").pack(side="right", padx=(8, 0))
        btn(c, "Reinstall Windows, keep my files", self.reinstall_keep_files, "primary", size=9, pady=4, padx=10,
            tip="Opens Settings > System > Recovery. Click 'Reinstall now' next to 'Fix problems using Windows Update'. "
                "Keeps your files, apps and settings. About 1 hour.").pack(side="right")
        t = tk.Frame(c, bg="#2a2213")
        t.pack(side="left", fill="x", expand=True)
        h = tk.Frame(t, bg="#2a2213")
        h.pack(anchor="w")
        when = datetime.date.fromisoformat(last).strftime("%b %d").replace(" 0", " ")
        lbl(h, "Windows repair failed (" + when + ")", 10, GOLD, bold=True).pack(side="left")
        info(h, "Windows repairs itself (DISM) with clean files from Windows Update. If Windows Update can't send them, "
                "the repair fails (0x800f081f or 0x800f0915). A Windows ISO only helps if it's as new as the updates on this PC, "
                "and most downloaded ISOs are older. The fix that always works: Windows' own reinstall, which puts a fresh copy "
                "of Windows on top and keeps your files and apps.", "#2a2213").pack(side="left", padx=6)
        lbl(t, "No clean repair files. A reinstall fixes it and keeps your files.", 9, "#f3d9a2", wrap=px(420)).pack(anchor="w")

    def reinstall_keep_files(self):
        self.open_settings("recovery")
        self.toast("In Settings: click 'Reinstall now' next to 'Fix problems using Windows Update'.", 9000)

    def fix_button(self, probs):
        """The banner button does exactly what the scan found, nothing more."""
        keys = [k for _t, k in probs]
        if keys == ["restore"]:
            return "Make a restore point", self.fix_found, "Makes a save point you can go back to. Takes about 1 minute."
        if keys == ["drive"]:
            return "Open Drive health", lambda: self.show("drives"), "Shows which drive has a warning and what to do."
        steps = self.found_steps(keys)
        slow = "image" in keys
        tip = "Does only this: " + ", ".join(n[0].lower() + n[1:] for n, _d, _a in steps) + (". Takes 15–30 minutes." if slow else ". Takes a few minutes.")
        n = len([k for k in keys if k != "drive"])
        if "drive" in keys:
            tip += " A drive warning can't be fixed by software: open Drive health for that one."
            return f"Fix {n} of {len(keys)}", self.fix_found, tip
        return ("Fix it" if n == 1 else "Fix " + plural(n, "problem")), self.fix_found, tip

    def found_steps(self, keys):
        rp = ("Make a restore point", "A save point you can go back to if anything goes wrong.", ("ps", CMD["restore_point"]))
        steps = [rp]
        if "pxhlpa" in keys:
            steps.append(("Turn off the old disc driver", "Microsoft known issue: it makes updates restart the PC over and over.", ("cmd", CMD["pxhlpa"])))
        if "wu" in keys or "image" in keys:
            steps.append(("Reset Windows Update", "Clears the stuck update queue. Repairs download through it, so it goes first.", self._reset_wu))
            steps.append(("Sync the clock", "A wrong clock can block downloads and updates.", self._clock))
        if "image" in keys:
            steps.append(("Repair the Windows image", "Gets clean copies of broken parts from Microsoft.", self._image_step()))
            steps.append(("Check system files", "Finds damaged Windows files and replaces them.", ("cmd", CMD["sfc"])))
        if "space" in keys:
            steps.append(("Free up space", "Removes old update files and temp files.", self._space))
        if "recovery" in keys:
            steps.append(("Turn on Windows Recovery", "So the PC can repair itself if it won't start.", ("cmd", CMD["recovery_on"])))
        return steps

    def fix_found(self):
        """Fix only what the scan found, then scan again so the user sees the result."""
        keys = [k for _t, k in (self.scan or {}).get("problems", [])] if isinstance(self.scan, dict) else []
        if not keys:
            return self.fix_everything()
        steps = self.found_steps(keys)
        title = "Making a restore point" if keys == ["restore"] else "Fixing what the scan found"
        note = None if keys == ["restore"] else ("Restart your PC when you can." if "image" in keys or "pxhlpa" in keys else None)
        self.job(title, steps, done_note=note, on_done=lambda ok: self.do_scan())

    def fix_everything(self):
        steps = [("Make a restore point", "A save point you can go back to if anything goes wrong.", ("ps", CMD["restore_point"])),
                 ("Reset Windows Update", "Clears the stuck update queue. Repairs download through it, so it goes first.", self._reset_wu),
                 ("Sync the clock", "A wrong clock can block downloads and updates.", self._clock),
                 ("Repair the Windows image", "Gets clean copies of broken parts from Microsoft.", self._image_step()),
                 ("Check system files", "Finds damaged Windows files and replaces them.", ("cmd", CMD["sfc"])),
                 ("Free up space", "Removes old update files and temp files.", self._space),
                 ("Turn on Windows Recovery", "So the PC can repair itself if it won't start.", ("cmd", CMD["recovery_on"])),
                 ("Check the disk", "Looks for disk errors. Fixes them at the next restart if needed.", ("cmd", CMD["chkdsk"]))]
        if self.scan and self.scan not in ("busy",) and self.scan.get("pxhlpa"):
            steps.insert(1, ("Turn off the old disc driver", "Microsoft known issue: it makes updates restart the PC over and over.", ("cmd", CMD["pxhlpa"])))
        self.job("Full repair", steps, done_note="Restart your PC when you can.", on_done=lambda ok: self.do_scan())

    def do_scan_later(self):
        self.scan = None

    def _reset_wu(self, on_line):
        run("net stop wuauserv /y & net stop bits /y & net stop cryptsvc /y & net stop msiserver /y", on_line=on_line)
        for attempt in range(4):
            code, out = run("sc query wuauserv", on_line=None)
            if DEMO or "STOPPED" in out:
                break
            on_line("Windows Update is still busy, waiting…")
            time.sleep(5)
            run("net stop wuauserv /y", on_line=on_line)
        else:
            run("net start cryptsvc & net start bits & net start wuauserv", on_line=on_line)
            return False, "Windows Update is busy right now. Restart the PC, then try again."
        code, out = run("(if exist %windir%\\SoftwareDistribution.old rd /s /q %windir%\\SoftwareDistribution.old) & "
                        "ren %windir%\\SoftwareDistribution SoftwareDistribution.old & "
                        "(if exist %windir%\\System32\\catroot2.old rd /s /q %windir%\\System32\\catroot2.old) & "
                        "ren %windir%\\System32\\catroot2 catroot2.old", on_line=on_line)
        run("net start cryptsvc & net start bits & net start wuauserv", on_line=on_line)
        if "denied" in out.lower() or "being used" in out.lower():
            return False, "Some update files are in use. Restart the PC, then try again."
        return True, "Done"

    def _clock(self, on_line):
        # Windows needs a few seconds after a restart before it has time data, so wait and retry
        run('net start w32time & w32tm /config /manualpeerlist:"time.windows.com,0x9 time.nist.gov,0x9" '
            '/syncfromflags:manual /reliable:no /update & net stop w32time & net start w32time', on_line=on_line)
        for attempt in range(3):
            time.sleep(0 if DEMO else 5)
            code, out = run("w32tm /resync /rediscover", on_line=on_line)
            low = out.lower()
            if code == 0 and "did not resync" not in low and "error" not in low:
                return True, "Synced"
        # Time servers blocked (common with some routers and VPNs): check the clock against a web server instead
        try:
            req = urllib.request.Request("https://www.microsoft.com", method="HEAD", headers={"User-Agent": APP})
            with urllib.request.urlopen(req, timeout=10) as r:
                web = datetime.datetime.strptime(r.headers["Date"], "%a, %d %b %Y %H:%M:%S GMT")
            off = (datetime.datetime.utcnow() - web).total_seconds()
            on_line(f"Time servers didn't answer. Checked against microsoft.com instead: your clock is off by {abs(off):.0f} seconds.")
            if abs(off) <= 120:
                return True, "Clock is correct"
            local = (web + (datetime.datetime.now() - datetime.datetime.utcnow())).strftime("%Y-%m-%d %H:%M:%S")
            code, _ = run(f"Set-Date -Date '{local}'", ps=True, on_line=on_line)
            return code == 0, "Clock set from the internet" if code == 0 else "Clock is wrong and couldn't be fixed"
        except Exception:
            return False, "Couldn't reach a time server (your network may be blocking it)"

    def _image_step(self):
        last = state_get("no_source")
        try:
            recent = last and (datetime.date.today() - datetime.date.fromisoformat(last)).days <= 7
        except Exception:
            recent = False
        if not recent:
            return ("cmd", CMD["dism_repair"])

        iso_failed = state_get("iso_failed")

        def skip(on_line):
            if iso_failed:
                on_line("Skipped: neither Windows Update nor the Windows ISO could supply the damaged parts. "
                        "The fix that's left is Windows' own reinstall, which keeps your files.")
                return False, "Needs a Windows reinstall (keeps your files)"
            on_line("Skipped: on " + last + ", Windows Update couldn't supply repair files for this PC. Trying again "
                    "would take 15 minutes and fail the same way. Use 'Repair using a Windows ISO'.")
            return False, "Needs a Windows ISO (online repair already failed)"
        return skip

    def _clock_job(self):
        self.job("Sync the clock", [("Sync the clock", "Syncs with Microsoft's time server.", self._clock)])

    def _space(self, on_line):
        a, _ = run(CMD["cleanup"], on_line=on_line)
        run(CMD["temp"], ps=True, on_line=on_line)
        return a == 0, "Done" if a == 0 else "Partly done"

    def make_restore_point(self):
        self.run_one("Make a restore point", "ps", CMD["restore_point"], "A save point for Windows, apps and settings.")

    # ----- All tools -----
    def page_tools(self, p):
        self.header(p, "All tools", "Pick one fix if you know what you need. Rest the mouse on a name to see what it does.")
        groups = [
            ("WINDOWS UPDATE", [
                ("Updates won't install at all", "Finds services, settings and leftovers that block updates.", lambda: self.show("updates"), None),
                ("Reset Windows Update", "Clears the stuck update queue and starts fresh.", "cmd", CMD["reset_wu"]),
                ("Run Microsoft's update troubleshooter", "Windows' own tool for fixing updates.", "cmd", "start ms-settings:troubleshoot"),
                ("Undo the last big update", "Removes the last monthly update. Restart afterward.", "ps", CMD["undo_lcu"]),
                ("Reinstall Windows, keep my files", "Windows' own reinstall. Keeps files and apps.", "cmd", "start ms-settings:recovery")]),
            ("SYSTEM FILES", [
                ("Full repair (all fixes)", "Runs every repair in order, even ones the scan found nothing for. 15–30 minutes.", self.fix_everything, None),
                ("Quick check", "Checks the Windows image for damage. Changes nothing.", "cmd", CMD["dism_check"]),
                ("Repair Windows image", "Downloads clean parts from Microsoft.", "cmd", CMD["dism_repair"]),
                ("Repair using a Windows ISO", "When online repair fails (0x800f081f). Pick a Windows 11 ISO file.", self.iso_repair, None),
                ("Repair system files", "Finds and replaces damaged Windows files.", "cmd", CMD["sfc"]),
                ("Clean up old components", "Removes old update leftovers to free space.", "cmd", CMD["cleanup"])]),
            ("STARTUP", [
                ("Restart into Safe Mode", "Starts with basic drivers. Goes back to normal by itself.", lambda: self.boot("safe"), None),
                ("Restart into Recovery", "Opens the blue repair menu.", lambda: self.boot("recovery"), None),
                ("Turn on Recovery tools", "Lets the PC repair itself when it won't start.", "cmd", CMD["recovery_on"]),
                ("Make a Rescue USB", "For a PC that won't start.", lambda: self.show("rescue"), None)]),
            ("DISK AND HARDWARE", [
                ("Check the disk", "Looks for disk errors. Changes nothing.", "cmd", CMD["chkdsk"]),
                ("Fix disk errors", "Fixes errors at the next restart. Can take an hour.", "cmd", CMD["chkdsk_fix"]),
                ("Drive health and wear", "Health, life used and temperature of every drive.", lambda: self.show("drives"), None),
                ("Test memory (RAM)", "Restarts and tests your memory.", "cmd", CMD["memtest"]),
                ("Free up space", "Removes old update files and temp files.", self._space_job, None)]),
            ("NETWORK AND APPS", [
                ("Reset network", "Fixes a lost internet connection. Restart afterward. You may need to type your Wi-Fi password again.", "cmd", CMD["net_reset"]),
                ("Sync the clock", "A wrong clock breaks updates and websites.", self._clock_job, None),
                ("Reset Microsoft Store", "Fixes Store apps that won't download.", "cmd", CMD["store_reset"]),
                ("Fix Start menu and Search", "Re-registers the Start menu and search.", "ps", CMD["startmenu"]),
                ("Remove a stuck app", "Even if Windows blocks its uninstaller.", lambda: self.show("apps"), None)]),
            ("TASKBAR AND ICONS", [
                ("Restart the taskbar", "Restarts Explorer. Gentlest fix for missing icons.", "ps", CMD["explorer"]),
                ("Rebuild icon cache", "Fixes blank or wrong icons.", "ps", CMD["icon_cache"]),
                ("Turn tray icons back on", "Opens the taskbar icon switches.", "cmd", "start ms-settings:taskbar"),
                ("Repair taskbar parts", "Re-registers the taskbar and Start menu.", "ps", CMD["startmenu"])]),
            ("UPDATE CONTROL", [
                ("Pause updates 7 days", "Same as the Pause button in Settings. Gives Microsoft time to release a fix.", "ps", pause_updates_cmd(7)),
                ("Pause updates 5 weeks", "The longest pause Windows allows.", "ps", pause_updates_cmd(35)),
                ("Resume updates", "Ends the pause.", "ps", RESUME_UPDATES),
                ("Check Microsoft known issues", "Bugs in updates, in plain words.", lambda: self.show("news"), None)]),
            ("UNDO AND HELP", [
                ("Make a restore point now", "A save point for Windows and settings.", "ps", CMD["restore_point"]),
                ("Go back to a restore point", "Pick a restore point by date.", lambda: self.show("restore"), None),
                ("Read my crash log", "Crashes in plain words, ready to ask AI.", lambda: self.show("crash"), None),
                ("Get help online", "Opens WinMend's GitHub page, where you can ask for help.", lambda: open_url(ISSUES_URL), None)]),
        ]
        g = tk.Frame(p, bg=BG)
        g.pack(fill="x")
        for n, (gname, tools) in enumerate(groups):
            o, c = card(g)
            o.grid(row=n // 2, column=n % 2, sticky="nsew", padx=(0, 12) if n % 2 == 0 else 0, pady=(0, 12))
            g.columnconfigure(n % 2, weight=1, uniform="tg")
            lbl(c, gname, 9, ACC, bold=True).pack(anchor="w", pady=(0, 4))
            for name, tip, kind, cmd in tools:
                r = tk.Frame(c, bg=CARD, pady=4)
                r.pack(fill="x")
                l = lbl(r, name, 10, bold=True, bg=CARD)
                l.pack(side="left")
                Tip(l, tip)
                if cmd is None:
                    btn(r, "Open" if kind not in (self.iso_repair, self._space_job, self._clock_job) else "Run", kind, "normal", size=9, padx=10, pady=3, tip=tip).pack(side="right")
                else:
                    btn(r, "Run", lambda n=name, k=kind, c=cmd, t=tip: self.run_one(n, k, c, t), "normal", size=9, padx=10, pady=3, tip=tip).pack(side="right")
                if self.adv.get() and cmd:
                    self.cmdline(c, cmd, CARD)

    def _space_job(self):
        self.job("Free up space", [("Free up space", "Old update files and temp files.", self._space)])

    def iso_repair(self):
        have = messagebox.askyesnocancel(APP, "Repair using a Windows ISO\n\nDo you already have a Windows 11 ISO file?\n\n"
                                         "Yes: pick the file.\nNo: WinMend opens Microsoft's free download page. Pick the same language as this PC, "
                                         "download the ISO, then click this button again.", parent=self.root)
        if have is None:
            return
        if not have:
            open_url("https://www.microsoft.com/software-download/windows11")
            return
        iso = filedialog.askopenfilename(title="Pick a Windows 11 ISO file", filetypes=[("Windows ISO", "*.iso")], parent=self.root)
        if iso:
            self.job("Repair using a Windows ISO", [("Repair using a Windows ISO", "Uses the ISO as the source for clean Windows files.",
                                                     ("ps", iso_repair_cmd(iso.replace("/", "\\"))))],
                     on_done=lambda ok: ok and (state_set("no_source", None), state_set("iso_failed", None)))

    # ----- Drive health -----
    def page_drives(self, p):
        self.header(p, "Drive health", "Checks every SSD, NVMe and hard drive, and catches programs that wear them out.")
        disks = getattr(self, "disks", None)
        if disks is None:
            self.big_card(p, "Check my drives", "Reads each drive's own health sensors. Takes a few seconds.", "Check now", self.load_disks)
        else:
            o, c = card(p)
            o.pack(fill="x")
            hdr = tk.Frame(c, bg=CARD)
            hdr.pack(fill="x")
            for t, w in [("Drive", 30), ("Health", 12), ("Life used", 10), ("Temp", 8), ("Hours on", 10)]:
                lbl(hdr, t, 9, SUB, bold=True, width=w).pack(side="left")
            for d in disks:
                r = tk.Frame(c, bg=CARD, pady=6)
                r.pack(fill="x")
                h = d.get("health") or "Unknown"
                col = ACC if h == "Healthy" else (GOLD if h == "Warning" else RED)
                lbl(r, f"{d.get('name')}  ·  {d.get('bus', '')} {d.get('media', '')}  ·  {d.get('size', '?')} GB", 10, bold=True, width=30, wrap=250).pack(side="left")
                lbl(r, "● " + {"Healthy": "Good"}.get(h, h), 10, col, bold=True, width=12).pack(side="left")
                lbl(r, f"{d['wear']}%" if d.get("wear") is not None else "-", 10, width=10).pack(side="left")
                lbl(r, f"{d['temp']} °C" if d.get("temp") else "-", 10, width=8).pack(side="left")
                lbl(r, f"{d['hours']:,}" if d.get("hours") else "-", 10, width=10).pack(side="left")
            self.cmdline(c, "Get-PhysicalDisk | Get-StorageReliabilityCounter  (Wear, Temperature, PowerOnHours)")
            btn(p, "Check again", self.load_disks, "normal", size=9).pack(anchor="w", pady=8)
        self.section(p, "Write watch")
        lbl(p, "Some drivers write to your drive all day while the PC does nothing. That wears out SSDs early.\n"
               "Known: NVIDIA drivers 621.14 and 621.24 (fixed in 621.40), AMD Adrenalin 26.10.1 and 26.10.2 (fixed in 26.11.1).", 9, SUB).pack(anchor="w")
        o, c = card(p)
        o.pack(fill="x", pady=8)
        self.ww = c
        ww = getattr(self, "ww_result", None)
        if ww is None:
            row = tk.Frame(c, bg=CARD)
            row.pack(fill="x")
            lbl(row, "Watch for 1 minute. Leave the PC alone while it measures.", 10, bg=CARD).pack(side="left")
            btn(row, "Start watching", self.write_watch, "primary", tip="Measures how much each program writes to your drives in 60 seconds.").pack(side="right")
        else:
            for name, gbh in ww:
                r = tk.Frame(c, bg=CARD, pady=4)
                r.pack(fill="x")
                bad = gbh >= 1
                lbl(r, name, 10, bold=True, bg=CARD).pack(side="left")
                lbl(r, f"● {gbh:.1f} GB / hour", 10, RED if bad else ACC, bold=True, bg=CARD).pack(side="right")
                if bad and ("nvdisplay" in name.lower() or "nvcontainer" in name.lower()):
                    btn(r, "Update NVIDIA driver", lambda: open_url("https://www.nvidia.com/Download/index.aspx"), "primary", size=9, pady=3).pack(side="right", padx=8)
                if bad and "amd" in name.lower():
                    btn(r, "Update AMD driver", lambda: open_url("https://www.amd.com/en/support/download/drivers.html"), "primary", size=9, pady=3).pack(side="right", padx=8)
            btn(c, "Watch again", self.write_watch, "normal", size=9).pack(anchor="w", pady=(8, 0))
            self.cmdline(c, "psutil per-process io_counters().write_bytes sampled over 60 seconds")

    def load_disks(self):
        demo = [{"name": "Samsung 990 PRO 2TB", "health": "Healthy", "media": "SSD", "bus": "NVMe", "size": 1863, "wear": 7, "temp": 44, "hours": 5120},
                {"name": "WD Blue 2TB", "health": "Warning", "media": "HDD", "bus": "SATA", "size": 1863, "wear": None, "temp": 41, "hours": 21000}]
        s = ("@(Get-PhysicalDisk|%{$c=$_|Get-StorageReliabilityCounter -EA SilentlyContinue;@{name=$_.FriendlyName;health=$_.HealthStatus.ToString();"
             "media=$_.MediaType.ToString();bus=$_.BusType.ToString();size=[math]::Round($_.Size/1GB);wear=$c.Wear;temp=$c.Temperature;hours=$c.PowerOnHours}})")

        def done(r):
            self.disks = r if isinstance(r, list) else ([r] if r else [])
            if self.page == "drives":
                self.show("drives")
        self.bg(lambda: ps_json(s, demo), done)

    def write_watch(self):
        try:
            import psutil
        except ImportError:
            psutil = None
        if psutil is None and not DEMO:
            messagebox.showinfo(APP, "Write watch needs the free psutil add-on.\nRun WinMend.bat once and it installs it for you.", parent=self.root)
            return
        self.toast("Watching for 60 seconds. Leave the PC alone…", 6000)

        def work():
            if DEMO:
                time.sleep(2)
                return [("NVDisplay.Container.exe", 2.9), ("SearchIndexer.exe", 0.04), ("MsMpEng.exe", 0.02)]
            def snap():
                d = {}
                for pr in psutil.process_iter(["name"]):
                    try:
                        d[pr.pid] = (pr.info["name"], pr.io_counters().write_bytes)
                    except Exception:
                        pass
                return d
            a = snap()
            time.sleep(60)
            b = snap()
            tot = {}
            for pid, (name, wb) in b.items():
                if pid in a:
                    tot[name] = tot.get(name, 0) + max(0, wb - a[pid][1])
            top = sorted(tot.items(), key=lambda x: -x[1])[:6]
            return [(n, v * 60 / 1e9) for n, v in top]

        def done(r):
            self.ww_result = r or []
            if self.page == "drives":
                self.show("drives")
        self.bg(work, done)

    # ----- Fix updates -----
    def page_updates(self, p):
        self.header(p, "Fix updates", "Updates that fail, get stuck or won't install at all.")
        bar = tk.Frame(p, bg=BG)
        bar.pack(fill="x", pady=(0, 14))
        for t, kind, c, tip, k in [("Reset Windows Update", "cmd", CMD["reset_wu"], "Clears the stuck update queue so updates can install again.", "primary"),
                                   ("Pause updates 7 days", "ps", pause_updates_cmd(7), "Same as the Pause button in Settings. Gives Microsoft time to release a fix.", "normal"),
                                   ("Undo last big update", "ps", CMD["undo_lcu"], "Removes the last monthly update. A restore point is made first. Restart afterward.", "normal")]:
            btn(bar, t, lambda t=t, kind=kind, c=c, tip=tip: self.undo_or_run(t, kind, c, tip), k, tip=tip).pack(side="left", padx=(0, 8))
        btn(bar, "Reinstall Windows, keep my files", lambda: self.open_settings("recovery"), "normal",
            tip="Opens Windows' own 'Fix problems using Windows Update'. Keeps your files and apps.").pack(side="left")
        self.cmdline(p, CMD["reset_wu"])
        self.section(p, "Why won't updates install?")
        lbl(p, "Tweak and debloat tools often leave settings behind that block updates. WinMend finds them.", 9, SUB).pack(anchor="w")
        self.block_purpose = getattr(self, "block_purpose", tk.BooleanVar(value=False))
        cb = tk.Checkbutton(p, text="I blocked updates on purpose (WinMend won't undo it)", variable=self.block_purpose, bg=BG, fg=TXT,
                            selectcolor=CARD, activebackground=BG, activeforeground=TXT, font=(FONT, 10))
        cb.pack(anchor="w", pady=6)
        o, c = card(p)
        o.pack(fill="x")
        res = getattr(self, "blockers", None)
        if res is None:
            r = tk.Frame(c, bg=CARD)
            r.pack(fill="x")
            lbl(r, "Checks services, blocking settings, update tasks and the hosts file.", 10, bg=CARD).pack(side="left")
            btn(r, "Check now", self.check_blockers, "primary").pack(side="right")
        else:
            found = [x for x in res if not x[2]]
            for name, desc, ok, fix_label in res:
                self.row(c, name, desc, [] if ok or not fix_label else [], None, ("● OK" if ok else "● " + fix_label, ACC if ok else RED))
            if found and not self.block_purpose.get():
                btn(c, f"Make updates work again ({len(found)} fixes)", self.fix_blockers, "primary",
                    tip="Turns services back on and removes settings that block updates. Saves a backup first. Undo is on this page.").pack(anchor="w", pady=(10, 0))
            if has_undo("updates_unblock"):
                btn(c, "Undo these fixes", lambda: (reg_undo("updates_unblock"), self.toast("Put back")), "normal", size=9).pack(anchor="w", pady=(6, 0))
        self.cmdline(p, "Get-Service wuauserv,bits,UsoSvc,WaaSMedicSvc · HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsUpdate · hosts file")
        self.section(p, "Error codes in plain words")
        o, c = card(p)
        o.pack(fill="x")
        for code, plain in [("0x800f081f / 0x800f0915", "Repair files not found. Try 'Repair using a Windows ISO' in All tools."),
                            ("0x800f0989 / 0x800f0993", "The update couldn't finish installing. Check Update news, then reset Windows Update."),
                            ("0x800f0922", "Not enough space or a .NET problem. Free up space and try again."),
                            ("0x80070002 / 0x8007000d", "Update files missing or damaged. Reset Windows Update."),
                            ("0x80240025", "Updates are turned off by a setting. Use 'Check now' above."),
                            ("0xc1900101", "A driver blocks the update. Update or remove old drivers.")]:
            r = tk.Frame(c, bg=CARD, pady=3)
            r.pack(fill="x")
            lbl(r, code, 9, GOLD, mono=True, bg=CARD, width=26).pack(side="left")
            lbl(r, plain, 9, bg=CARD, wrap=520).pack(side="left")

    def undo_or_run(self, t, kind, c, tip):
        if t.startswith("Undo"):
            if not self.confirm(APP, "Remove the last big Windows update?\n\nA restore point is made first. Restart when it's done."):
                return
            self.job(t, [("Make a restore point", "", ("ps", CMD["restore_point"])), (t, tip, (kind, c))], done_note="Restart your PC to finish.")
        else:
            self.run_one(t, kind, c, tip)

    def check_blockers(self):
        s = r"""
$o=@()
foreach($n in 'wuauserv','bits','UsoSvc','cryptsvc'){$sv=Get-Service $n -EA SilentlyContinue; if($sv){$o+=@{k='svc';n=$n;v=$sv.StartType.ToString()}}}
$p='HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate'
foreach($n in 'DisableWindowsUpdateAccess','WUServer','DoNotConnectToWindowsUpdateInternetLocations'){$v=(Get-ItemProperty $p -EA SilentlyContinue).$n; if($v){$o+=@{k='pol';n=$n;v="$v"}}}
foreach($n in 'NoAutoUpdate','UseWUServer'){$v=(Get-ItemProperty "$p\AU" -EA SilentlyContinue).$n; if($v){$o+=@{k='au';n=$n;v="$v"}}}
$h=Get-Content "$env:windir\System32\drivers\etc\hosts" -EA SilentlyContinue | ?{$_ -match '^\s*[0-9]' -and $_ -match 'update\.microsoft|windowsupdate|delivery\.mp\.microsoft'}
$o+=@{k='hosts';n='hosts';v=@($h).Count}
$t=@(Get-ScheduledTask -TaskPath '\Microsoft\Windows\WindowsUpdate\' -EA SilentlyContinue).Count
$o+=@{k='tasks';n='tasks';v=$t}
$o"""
        demo = [{"k": "svc", "n": "wuauserv", "v": "Disabled"}, {"k": "svc", "n": "bits", "v": "Manual"}, {"k": "svc", "n": "UsoSvc", "v": "Automatic"},
                {"k": "au", "n": "NoAutoUpdate", "v": "1"}, {"k": "hosts", "n": "hosts", "v": 2}, {"k": "tasks", "n": "tasks", "v": 1}]

        def done(r):
            r = r if isinstance(r, list) else ([r] if r else [])
            svc_off = [x["n"] for x in r if x["k"] == "svc" and x["v"] == "Disabled"]
            pol = [x["n"] for x in r if x["k"] in ("pol", "au")]
            hosts = sum(int(x["v"]) for x in r if x["k"] == "hosts")
            tasks = sum(int(x["v"]) for x in r if x["k"] == "tasks")
            self.blocker_data = (svc_off, pol, hosts)
            self.blockers = [
                ("Update services", "Windows Update needs its services to be allowed to start.", not svc_off, "Turned off: " + ", ".join(svc_off)),
                ("Settings that block updates", ("Found: " + "; ".join(POL_NAMES.get(n, n) for n in pol) + ".") if pol else
                 "A tweak or debloat tool can leave these behind (error 0x80240025).", not pol, f"Found {len(pol)}"),
                ("Microsoft update servers", "The hosts file can block Microsoft's update sites.", hosts == 0, "Blocked"),
                ("Update tasks", "Scheduled tasks that start updates.", tasks > 0, "Missing (use 'Reinstall Windows, keep my files')"),
            ]
            if self.page == "updates":
                self.show("updates")
        self.bg(lambda: ps_json(s, demo), done)

    def fix_blockers(self):
        svc_off, pol, hosts = self.blocker_data

        def fix(on_line):
            for n in svc_off:
                run(f"sc.exe config {n} start= demand", on_line=on_line)
            base = "SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsUpdate"
            for n in pol:
                path = base + "\\AU" if n in ("NoAutoUpdate", "UseWUServer") else base
                reg_del("HKLM", path, n, "updates_unblock")
                on_line(f"Removed setting {n}")
            if hosts:
                hp = os.path.join(os.environ.get("windir", "C:\\Windows"), "System32", "drivers", "etc", "hosts")
                if not DEMO:
                    shutil.copy(hp, os.path.join(DATA, "hosts.backup"))
                    lines = open(hp, encoding="utf-8", errors="replace").read().splitlines()
                    keep = [l for l in lines if not (re.match(r"^\s*\d", l) and re.search(r"update\.microsoft|windowsupdate|delivery\.mp\.microsoft", l))]
                    open(hp, "w", encoding="utf-8").write("\n".join(keep) + "\n")
                on_line("Unblocked Microsoft update servers in the hosts file (backup saved)")
            run("net start wuauserv", on_line=on_line)
            return True, "Done"
        self.job("Make updates work again", [("Make a restore point", "", ("ps", CMD["restore_point"])),
                                             ("Remove what blocks updates", "Turns services back on and removes blocking settings.", fix)],
                 on_done=lambda ok: (setattr(self, "blockers", None)))

    # ----- Update news + Check for updates -----
    def page_news(self, p):
        self.header(p, "Update news", "Windows update bugs in plain words. Know before you install.")
        o, c = card(p, "#1f2a26", "#2f5246", 18, 16)
        o.pack(fill="x")
        top = tk.Frame(c, bg="#1f2a26")
        top.pack(fill="x")
        t = tk.Frame(top, bg="#1f2a26")
        t.pack(side="left", fill="x", expand=True)
        lbl(t, "Check for updates", 14, bold=True).pack(anchor="w")
        lbl(t, "Checks Windows, WinMend and the list of known update bugs. Nothing installs until you say so.", 10, "#c9d1da").pack(anchor="w")
        btn(top, "Check now", lambda: self.check_updates(), "primary", size=12, padx=20, pady=10,
            tip="One click. Checks Windows Update, WinMend updates and known bugs.").pack(side="right")
        nd = getattr(self, "news", None)
        if nd == "busy":
            lbl(c, "Checking…", 10, BLUE).pack(anchor="w", pady=(10, 0))
        elif nd:
            for name, text, col, b in nd["rows"]:
                r = tk.Frame(c, bg="#1f2a26", pady=6)
                r.pack(fill="x")
                tk.Frame(c, bg="#2f5246", height=1).pack(fill="x")
                lbl(r, name, 10, SUB, width=12).pack(side="left")
                lbl(r, "● " + text, 10, col, wrap=520).pack(side="left")
                if b:
                    btn(r, b[0], b[1], "normal", size=9, pady=4, tip=b[2]).pack(side="right")
            lbl(c, "Last checked: " + nd["when"], 9, DIM).pack(anchor="w", pady=(6, 0))
        self.cmdline(c, "Microsoft.Update.Session COM: Search(\"IsInstalled=0 and Type='Software'\") · GitHub releases API: " + GITHUB_REPO + " · " + FEED_URL)
        self.section(p, "Latest Windows update bugs")
        o, c = card(p)
        o.pack(fill="x")
        items = nd.get("feed") if isinstance(nd, dict) else None
        if not items:
            lbl(c, "Click Check now to load the list. You can also read Microsoft's own page:", 10, bg=CARD).pack(anchor="w")
        else:
            for it in items[:12]:
                r = tk.Frame(c, bg=CARD, pady=6)
                r.pack(fill="x")
                tk.Frame(c, bg=LINE, height=1).pack(fill="x")
                lbl(r, it.get("date", ""), 9, DIM, width=10).pack(side="left", anchor="n")
                m = tk.Frame(r, bg=CARD)
                m.pack(side="left", fill="x", expand=True)
                lbl(m, it["title"], 10, bold=True, wrap=560).pack(anchor="w")
                if it.get("desc"):
                    lbl(m, it["desc"], 9, SUB, wrap=560).pack(anchor="w")
                if it.get("link"):
                    btn(r, "Read more", lambda u=it["link"]: open_url(u), "normal", size=9, pady=3).pack(side="right")
        btn(c, "Open Microsoft's known issues page", lambda: open_url(self.release_health_url()), "link", bg=CARD, padx=0).pack(anchor="w", pady=(8, 0))
        self.section(p, "Read it anywhere")
        o, c = card(p)
        o.pack(fill="x")
        h = tk.Frame(c, bg=CARD)
        h.pack(fill="x")
        lbl(h, "The same list on the web, no WinMend needed. Share it with anyone.", 10, bg=CARD).pack(side="left")
        info(h, "The page also has an RSS link for news apps like Feedly or Inoreader, so new bugs come to you.").pack(side="left", padx=6)
        r = tk.Frame(c, bg=CARD)
        r.pack(fill="x", pady=(8, 0))
        lbl(r, BUGS_PAGE, 9, BLUE, mono=True, bg="#11161b", padx=8, pady=6).pack(side="left")
        btn(r, "Open in browser", lambda: open_url(BUGS_PAGE), "primary", size=9).pack(side="left", padx=(8, 0))
        btn(r, "Copy link", lambda: (self.root.clipboard_clear(), self.root.clipboard_append(BUGS_PAGE), self.toast("Link copied")), "normal", size=9).pack(side="left", padx=8)

    def release_health_url(self):
        ver = "26h2"
        try:
            v = reg_get("HKLM", "SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion", "DisplayVersion")
            if v:
                ver = str(v[0]).lower()
        except Exception:
            pass
        return f"https://learn.microsoft.com/windows/release-health/status-windows-11-{ver}"

    def check_updates(self, quiet=False):
        if not quiet:
            self.news = "busy"
            if self.page == "news":
                self.show("news")

        def work():
            res = {"rows": [], "feed": [], "when": datetime.datetime.now().strftime("%b %d, %I:%M %p")}
            # 1. WinMend
            newer = None
            try:
                req = urllib.request.Request(f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest", headers={"User-Agent": APP})
                with urllib.request.urlopen(req, timeout=8) as f:
                    rel = json.load(f)
                tag = rel.get("tag_name", "").lstrip("vV")
                if tag and [int(x) for x in re.findall(r"\d+", tag)] > [int(x) for x in re.findall(r"\d+", VERSION)]:
                    newer = (tag, rel.get("html_url", REPO_URL + "/releases"))
            except Exception:
                pass
            if newer:
                res["rows"].append(("WinMend", f"Version {newer[0]} is ready", GOLD,
                                    ("Download", lambda u=newer[1]: open_url(u), "Opens the release page. Download it and unzip it over this folder.")))
            else:
                res["rows"].append(("WinMend", f"v{VERSION} is the newest version", ACC, None))
            res["newer"] = newer
            if quiet:
                return res
            # 2. Windows Update
            s = ("$o=@();try{$u=(New-Object -ComObject Microsoft.Update.Session).CreateUpdateSearcher().Search(\"IsInstalled=0 and Type='Software' and IsHidden=0\").Updates;"
                 "foreach($x in $u){$o+=$x.Title}}catch{$o+='ERROR'};$o")
            ups = ps_json(s, ["2026-12 Security Update for Windows 11 (KB5135566)", "2026-12 Out-of-band Update (KB5143899)"])
            ups = ups if isinstance(ups, list) else ([ups] if ups else [])
            # 3. Known bugs feed
            feed = []
            try:
                req = urllib.request.Request(FEED_URL, headers={"User-Agent": APP})
                with urllib.request.urlopen(req, timeout=8) as f:
                    xml = f.read().decode("utf-8", "replace")
                import xml.etree.ElementTree as ET
                for it in ET.fromstring(xml).iter("item"):
                    d = it.findtext("pubDate") or ""
                    feed.append({"title": it.findtext("title") or "", "desc": re.sub("<[^>]+>", "", it.findtext("description") or "")[:220],
                                 "link": it.findtext("link"), "date": " ".join(d.split()[1:3]) if d else ""})
            except Exception:
                if DEMO:
                    feed = [{"title": "December update fails at 99% (0x800f081f)", "desc": "Happens on PCs that installed the October 28 preview update. Microsoft is investigating. Retrying won't help.", "date": "Dec 11", "link": None},
                            {"title": "Bluetooth hands-free calls stop working (KB5135566)", "desc": "Microsoft released an emergency fix, KB5143899. Find it in Optional updates.", "date": "Dec 10", "link": None},
                            {"title": "Printing fails after the November update", "desc": "Confirmed by Microsoft. No fix yet. Devices page has a workaround.", "date": "Nov 20", "link": None}]
            res["feed"] = feed
            bug_text = " ".join((x["title"] + " " + x.get("desc", "")) for x in feed)
            if ups == ["ERROR"]:
                res["rows"].insert(0, ("Windows", "Windows Update didn't answer. Try 'Reset Windows Update'.", RED, None))
            elif not ups:
                res["rows"].insert(0, ("Windows", "Up to date", ACC, None))
            else:
                for u in ups[:4]:
                    kb = re.search(r"KB\d+", u)
                    buggy = kb and kb.group(0) in bug_text and "fix" not in u.lower() and "out-of-band" not in u.lower()
                    if buggy:
                        res["rows"].insert(0, ("Windows", u + " · has a known bug", GOLD,
                                               ("Wait for the fix", lambda: self.run_one("Pause updates 7 days", "ps", pause_updates_cmd(7)),
                                                "Pauses updates for 7 days so this buggy update doesn't install yet.")))
                    else:
                        res["rows"].insert(0, ("Windows", u, BLUE, ("Install", lambda: self.open_settings("windowsupdate"),
                                                                     "Opens Windows Update so you can install it.")))
            return res

        def done(r):
            if r is None:
                self.news = None
                return
            if quiet:
                if r.get("newer"):
                    self.toast(f"WinMend {r['newer'][0]} is ready. Open Update news to download it.", 7000)
                return
            self.news = r
            if self.page == "news":
                self.show("news")
        self.bg(work, done)

    # ----- Zero AI -----
    def page_zeroai(self, p):
        self.header(p, "Zero AI", "Turn off the AI features in Windows 11, and keep them off. Everything has Undo.")
        self.big_card(p, f"{len(ZERO_AI)} AI features can be turned off", "Windows has no single off switch, so WinMend turns off each one for you. Your PC keeps getting security updates.",
                      "Turn off all AI", self.zero_all, tip="Turns off every item below. A restore point is made first. Undo puts it all back.")
        o, c = card(p)
        o.pack(fill="x")
        for name, desc, regs, extra in ZERO_AI:
            self.row(c, name, desc, [lambda f, it=(name, desc, regs, extra): btn(f, "Turn off", lambda: self.zero_one(it), "normal", size=9, pady=4)],
                     "; ".join(f"{h}\\{k}\\{n}={v}" for h, k, n, v in regs) + ("  ·  " + extra if extra else ""),
                     zero_state(name, regs))
        lbl(p, "Off: WinMend's lock is set. Not locked: WinMend's setting isn't there, though the feature may already be off in Settings. "
               "Turn off adds the lock so big updates are less likely to turn it back on.", 9, SUB, wrap=760).pack(anchor="w", pady=(6, 0))
        r = tk.Frame(p, bg=BG)
        r.pack(fill="x", pady=12)
        if has_undo("zeroai"):
            btn(r, "Undo Zero AI", lambda: (reg_undo("zeroai"), self.toast("AI settings put back. Restart to finish."), self.show("zeroai")), "normal",
                tip="Puts every AI setting back the way it was. The Copilot app can be installed again from the Store.").pack(side="left")
        lbl(p, "Turned off with Microsoft's own settings, not ripped out, so Windows updates keep working. Big updates can turn some back on: "
               "come back here and click Turn off all AI again.", 9, SUB, wrap=760).pack(anchor="w")

    def zero_one(self, it):
        name, desc, regs, extra = it
        def f(on_line):
            ok = all(reg_set(h, k, n, v, "zeroai") for h, k, n, v in regs)
            if extra:
                run(extra, ps=True, on_line=on_line)
            return ok, "Turned off" if ok else "Partly done"
        self.job(f"Turn off {name}", [(name, desc, f)], done_note="Restart to finish.", on_done=lambda ok: self.show("zeroai") if self.page == "zeroai" else None)

    def zero_all(self):
        steps = [("Make a restore point", "", ("ps", CMD["restore_point"]))]
        for name, desc, regs, extra in ZERO_AI:
            def f(on_line, regs=regs, extra=extra):
                ok = all(reg_set(h, k, n, v, "zeroai") for h, k, n, v in regs)
                if extra:
                    run(extra, ps=True, on_line=on_line)
                return ok, "Turned off" if ok else "Partly done"
            steps.append((name, desc, f))
        self.job("Turn off all AI", steps, done_note="Restart to finish.", on_done=lambda ok: self.show("zeroai") if self.page == "zeroai" else None)

    # ----- Remove apps -----
    def page_apps(self, p):
        self.header(p, "Remove apps", "Removes apps even when Windows blocks their uninstaller. Smart App Control stays on.")
        self.section(p, "How WinMend removes a blocked app")
        for n, t, l in [("1", "Use Microsoft's own installer", "If the app was installed as an MSI, Microsoft's signed installer removes it. Smart App Control allows that."),
                        ("2", "Clean removal", "Closes the app, moves its folder to WinMend's safe box and removes it from the Installed apps list."),
                        ("3", "Put it back", "Removed apps stay in the safe box. Click 'Put back' to restore them.")]:
            r = tk.Frame(p, bg=BG, pady=3)
            r.pack(fill="x")
            lbl(r, n, 11, ACC, bold=True, width=3).pack(side="left", anchor="n")
            m = tk.Frame(r, bg=BG)
            m.pack(side="left")
            lbl(m, t, 10, bold=True).pack(anchor="w")
            lbl(m, l, 9, SUB).pack(anchor="w")
        if os.path.isdir(REMOVED) and os.listdir(REMOVED):
            self.section(p, "In the safe box")
            o, c = card(p)
            o.pack(fill="x")
            for d in sorted(os.listdir(REMOVED)):
                self.row(c, d, "Removed by WinMend (click Put back to restore it)", [lambda f, d=d: btn(f, "Put back", lambda: self.put_back(d), "normal", size=9, pady=4)])
        self.section(p, "Your apps")
        top = tk.Frame(p, bg=BG)
        top.pack(fill="x", pady=(0, 10))
        self.app_filter = getattr(self, "app_filter", tk.StringVar())
        e = tk.Entry(top, textvariable=self.app_filter, bg=CARD, fg=TXT, insertbackground=TXT, relief="flat", font=(FONT, 11))
        e.pack(side="left", fill="x", expand=True, ipady=7)
        e.bind("<Return>", lambda ev: self.show("apps"))
        btn(top, "Search", lambda: self.show("apps"), "normal").pack(side="left", padx=8)
        apps = getattr(self, "apps", None)
        o, c = card(p)
        o.pack(fill="x")
        if apps is None:
            lbl(c, "Loading your apps…", 10, BLUE, bg=CARD).pack(anchor="w")
            self.bg(self.list_apps, lambda r: (setattr(self, "apps", r or []), self.show("apps") if self.page == "apps" else None))
        else:
            q = self.app_filter.get().lower().strip()
            shown = [a for a in apps if q in a["name"].lower()][:60]
            for a in shown:
                self.row(c, a["name"], (a.get("publisher") or "") + (f" · {a['version']}" if a.get("version") else ""),
                         [lambda f, a=a: btn(f, "Remove", lambda: self.remove_app(a), "normal", size=9, pady=4,
                                             tip="Tries the app's own uninstaller first. If Windows blocks it, WinMend offers a clean removal.")],
                         a.get("uninstall"))
            if not shown:
                lbl(c, "No apps match.", 10, SUB, bg=CARD).pack(anchor="w")

    def list_apps(self):
        s = (r"$k='HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*','HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*','HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*';"
             r"@(Get-ItemProperty $k -EA SilentlyContinue | ?{$_.DisplayName -and -not $_.SystemComponent -and -not $_.ParentKeyName} | "
             r"%{@{name=$_.DisplayName;publisher=$_.Publisher;version=$_.DisplayVersion;uninstall=$_.UninstallString;quiet=$_.QuietUninstallString;loc=$_.InstallLocation;key=$_.PSPath -replace '^.*::',''}} | Sort-Object {$_.name})")
        demo = [{"name": "Old CAD program 2019", "publisher": "CADsoft", "version": "19.2", "uninstall": "C:\\Program Files\\OldCAD\\unins000.exe", "loc": "C:\\Program Files\\OldCAD", "key": "HKEY_LOCAL_MACHINE\\SOFTWARE\\...\\OldCAD"},
                {"name": "VLC media player", "publisher": "VideoLAN", "version": "3.0.21", "uninstall": "C:\\Program Files\\VideoLAN\\VLC\\uninstall.exe", "loc": "", "key": ""},
                {"name": "Photo tool 3.2", "publisher": "", "version": "3.2", "uninstall": "MsiExec.exe /X{1234-ABCD}", "loc": "", "key": ""}]
        r = ps_json(s, demo)
        r = r if isinstance(r, list) else ([r] if r else [])
        seen, out = set(), []
        for a in r:
            if a.get("name") and a["name"] not in seen:
                seen.add(a["name"])
                out.append(a)
        return out

    def remove_app(self, a):
        if not self.confirm(APP, f"Remove {a['name']}?"):
            return
        u = a.get("uninstall") or ""
        m = re.search(r"\{[0-9A-Fa-f\-]+\}", u)
        if "msiexec" in u.lower() and m:
            cmd = f"msiexec /x {m.group(0)} /qb /norestart"
        else:
            cmd = a.get("quiet") or u
            if cmd and not cmd.startswith('"') and ".exe" in cmd.lower() and " " in cmd.split(".exe")[0]:
                i = cmd.lower().index(".exe") + 4
                cmd = f'"{cmd[:i]}"{cmd[i:]}'
        def go(on_line):
            if not cmd:
                return False, "No uninstaller"
            code, out = run(cmd, on_line=on_line)
            return code in (0, 3010, 1641), "Removed" if code in (0, 3010, 1641) else "Blocked or failed"

        def after(ok):
            self.apps = None
            if not ok and a.get("loc"):
                if self.confirm(APP, f"Windows blocked or failed the uninstaller for {a['name']}.\n\nRemove it the clean way?\n"
                                     "WinMend closes it, moves its folder to the safe box and takes it off the apps list. You can put it back."):
                    self.clean_remove(a)
            elif not ok:
                messagebox.showinfo(APP, "The uninstaller didn't work and Windows doesn't say where the app lives.\n"
                                         "Try restarting into Safe Mode (Boot options), then remove it again.", parent=self.root)
            if self.page == "apps":
                self.show("apps")
        self.job(f"Remove {a['name']}", [("Run the app's uninstaller", "", go)], on_done=after)

    def clean_remove(self, a):
        safe = re.sub(r'[\\/:*?"<>|]', "_", a["name"])
        dest = os.path.join(REMOVED, safe)

        def f(on_line):
            os.makedirs(dest, exist_ok=True)
            loc = a["loc"].rstrip("\\")
            run(f"Get-Process | ?{{$_.Path -like '{loc}\\*'}} | Stop-Process -Force -EA SilentlyContinue", ps=True, on_line=on_line)
            if a.get("key"):
                run(f'reg export "{a["key"]}" "{os.path.join(dest, "uninstall.reg")}" /y', on_line=on_line)
            json.dump({"name": a["name"], "loc": loc, "key": a.get("key")}, open(os.path.join(dest, "winmend.json"), "w"))
            if not DEMO:
                if os.path.isdir(loc):
                    shutil.move(loc, os.path.join(dest, "files"))
                if a.get("key"):
                    run(f'reg delete "{a["key"]}" /f', on_line=on_line)
            log(f"Clean removal of {a['name']} -> {dest}")
            return True, "Removed"
        self.job(f"Clean removal: {a['name']}", [("Make a restore point", "", ("ps", CMD["restore_point"])), ("Close and remove", "", f)],
                 on_done=lambda ok: self.show("apps") if self.page == "apps" else None)

    def put_back(self, d):
        dest = os.path.join(REMOVED, d)
        try:
            meta = json.load(open(os.path.join(dest, "winmend.json")))
        except Exception:
            meta = {}
        def f(on_line):
            if not DEMO and meta.get("loc") and os.path.isdir(os.path.join(dest, "files")):
                shutil.move(os.path.join(dest, "files"), meta["loc"])
            reg = os.path.join(dest, "uninstall.reg")
            if os.path.exists(reg):
                run(f'reg import "{reg}"', on_line=on_line)
            shutil.rmtree(dest, ignore_errors=True)
            return True, "Put back"
        self.job(f"Put back {d}", [("Put the app back", "", f)], on_done=lambda ok: (setattr(self, "apps", None), self.show("apps")))

    # ----- BitLocker -----
    def page_bitlocker(self, p):
        self.header(p, "BitLocker safety", "Make sure you can always get back into your own files.")
        st = getattr(self, "bl", None)
        if st is None:
            lbl(p, "Checking drive C:…", 10, BLUE).pack(anchor="w")
            s = (r"$v=Get-BitLockerVolume -MountPoint $env:SystemDrive -EA SilentlyContinue; $k=$v.KeyProtector|?{$_.KeyProtectorType -eq 'RecoveryPassword'}|Select-Object -First 1;"
                 r"""@{status="$($v.ProtectionStatus)";pct=$v.EncryptionPercentage;id="$($k.KeyProtectorId)";key="$($k.RecoveryPassword)";auto=(Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\BitLocker' -EA SilentlyContinue).PreventDeviceEncryption}""")
            demo = {"status": "On", "pct": 100, "id": "{1A2B3C4D-0000-1111-2222-333344445555}", "key": "123456-654321-111111-222222-333333-444444-555555-666666", "auto": None}
            self.bg(lambda: ps_json(s, demo), lambda r: (setattr(self, "bl", r or {"status": "Unknown"}), self.show("bitlocker") if self.page == "bitlocker" else None))
            return
        on = st.get("status") == "On" or (st.get("pct") or 0) > 0
        if on:
            self.big_card(p, "Drive C: is encrypted", "If you lose the recovery key, nobody can get your files back. Save a copy now.",
                          "Save my key", self.save_key, bg="#2a2213", border="#5a4620", color=GOLD)
        else:
            self.big_card(p, "Drive C: is not encrypted", "No BitLocker key needed. You can stop Windows from turning it on by itself.", None, None)
        o, c = card(p)
        o.pack(fill="x")
        if on:
            kid = (st.get("id") or "").strip("{}")[:8]
            self.row(c, "1. Save a copy of your key", f"Key ID starts with {kid}. Print it or save it to a USB stick. Keep it away from this PC.",
                     [lambda f: btn(f, "Print", self.print_key, "normal", size=9, pady=4),
                      lambda f: btn(f, "Save to USB", self.save_key, "normal", size=9, pady=4)], "manage-bde -protectors -get C:")
            self.row(c, "2. Pause BitLocker before BIOS updates", "BIOS and firmware updates can trigger the key screen. Pauses it for one restart.",
                     [lambda f: btn(f, "Pause for 1 restart", lambda: self.run_one("Pause BitLocker", "ps", "Suspend-BitLocker -MountPoint $env:SystemDrive -RebootCount 1"), "normal", size=9, pady=4)],
                     "Suspend-BitLocker -MountPoint C: -RebootCount 1")
            self.row(c, "3. Turn encryption off", "Decrypts the drive. Your files stay. It takes a while, and someone who steals the PC could then read your files.",
                     [lambda f: btn(f, "Turn off", self.bl_off, "danger", size=9, pady=4)], "manage-bde -off C:")
        self.row(c, "4. Stop Windows from turning it on again", "Keeps Windows from encrypting the drive by itself after a reset or reinstall.",
                 [lambda f: btn(f, "Stop it", lambda: (reg_set("HKLM", "SYSTEM\\CurrentControlSet\\Control\\BitLocker", "PreventDeviceEncryption", 1, "bitlocker"),
                                                        self.toast("Windows won't turn on encryption by itself")), "normal", size=9, pady=4)],
                 "HKLM\\SYSTEM\\CurrentControlSet\\Control\\BitLocker PreventDeviceEncryption = 1",
                 ("● Stopped", ACC) if st.get("auto") == 1 else None)
        o, c = card(p, "#1a2433", "#2c4466")
        o.pack(fill="x", pady=14)
        lbl(c, "Already locked out on another PC? Try these in order", 11, BLUE, bold=True).pack(anchor="w")
        lbl(c, "1. Undo what changed. If it started after a BIOS update or the screen says Secure Boot changed, put those BIOS settings back.\n"
               "2. Find the key. Match the Key ID on the blue screen at account.microsoft.com/devices/recoverykey. Also check work or school accounts, printouts and USB sticks.\n"
               "3. Use the Rescue USB. It unlocks the drive with your key and copies your files out.\n\n"
               "No key at all? No one can unlock it, including paid 'BitLocker unlock' services. Don't pay them.", 9, "#c9d1da", wrap=760).pack(anchor="w", pady=(4, 0))
        btn(c, "Open Microsoft's key page", lambda: open_url("https://account.microsoft.com/devices/recoverykey"), "link", bg="#1a2433", padx=0).pack(anchor="w", pady=(6, 0))

    def key_text(self):
        st = self.bl or {}
        return (f"BitLocker recovery key for drive C: on this PC\nSaved by WinMend on {datetime.date.today()}\n\n"
                f"Key ID: {st.get('id', '')}\nRecovery key: {st.get('key', '')}\n\n"
                "Keep this away from the PC. If the PC asks for a BitLocker key, check that the Key ID matches, then type the recovery key.\n")

    def save_key(self):
        if not (self.bl or {}).get("key"):
            messagebox.showinfo(APP, "This drive has no recovery key to save.", parent=self.root)
            return
        f = filedialog.asksaveasfilename(title="Save your BitLocker key (pick your USB stick)", initialfile="BitLocker key C.txt",
                                         defaultextension=".txt", parent=self.root)
        if f:
            open(f, "w", encoding="utf-8").write(self.key_text())
            log(f"BitLocker key saved to {f}")
            self.toast("Key saved. Keep that USB stick somewhere safe.")

    def print_key(self):
        path = os.path.join(DATA, "BitLocker key C.txt")
        open(path, "w", encoding="utf-8").write(self.key_text())
        run(f'notepad /p "{path}"')
        self.root.after(8000, lambda: os.path.exists(path) and os.remove(path))
        self.toast("Sent to your printer")

    def bl_off(self):
        if self.confirm(APP, "Turn off BitLocker on drive C:?\n\nYour files stay. It takes a while, and you can keep using the PC.\n"
                             "Without encryption, someone who steals the PC could read your files."):
            self.run_one("Turn off BitLocker", "cmd", "manage-bde -off %SystemDrive%", "Decrypting in the background.")

    # ----- Devices -----
    def page_devices(self, p):
        self.header(p, "Devices", "Printer, sound, Bluetooth and Wi-Fi stopped working after an update? Fix it here.")
        dev = getattr(self, "devs", None)
        if dev is None:
            self.bg(lambda: ps_json("@(Get-PnpDevice -PresentOnly -EA SilentlyContinue | ?{$_.Status -ne 'OK' -and $_.Status -ne 'Unknown'} | %{@{name=$_.FriendlyName;cls=$_.Class;status=$_.Status}})",
                                    [{"name": "USB Audio Device", "cls": "MEDIA", "status": "Error"}]),
                    lambda r: (setattr(self, "devs", r if isinstance(r, list) else ([r] if r else [])), self.show("devices") if self.page == "devices" else None))
        elif dev:
            self.big_card(p, f"{len(dev)} device{'s' if len(dev) > 1 else ''} with a problem", " · ".join(f"{d['name']} ({d['cls']})" for d in dev[:4]),
                          None, None, bg="#2a1d1c", border="#5a2f2a", color=RED)
        else:
            self.big_card(p, "All devices report OK", "If something still doesn't work, use the fixes below.", None, None)
        o, c = card(p)
        o.pack(fill="x")
        rows = [("Printer won't print", "Restarts the print service and clears stuck print jobs. The November 2026 update broke printing on some PCs.", "cmd", CMD["spooler"]),
                ("No sound", "Restarts the Windows sound services. Fixes many 'no audio' and USB headset problems.", "ps", CMD["sound"]),
                ("Bluetooth not working", "Restarts the Bluetooth service.", "ps", CMD["bluetooth"]),
                ("No internet", "Resets Wi-Fi and network settings. Restart afterward. You may need to type your Wi-Fi password again.", "cmd", CMD["net_reset"])]
        for t, d, k, cmd in rows:
            self.row(c, t, d, [lambda f, t=t, k=k, cmd=cmd, d=d: btn(f, "Fix it", lambda: self.run_one(t, k, cmd, d), "primary", size=9, pady=4, tip=d)], cmd)
        self.row(c, "Emergency fixes from Microsoft", "When Microsoft rushes out a fix (like KB5143899 for Bluetooth calls in December), it often waits under Optional updates.",
                 [lambda f: btn(f, "Show optional updates", lambda: self.open_settings("windowsupdate-optionalupdates"), "normal", size=9, pady=4)],
                 "start ms-settings:windowsupdate-optionalupdates")
        self.row(c, "Printers & scanners", "Remove your printer and add it again.",
                 [lambda f: btn(f, "Open", lambda: self.open_settings("printers"), "normal", size=9, pady=4)], "start ms-settings:printers")
        btn(p, "Check devices again", lambda: (setattr(self, "devs", None), self.show("devices")), "normal", size=9).pack(anchor="w", pady=10)

    # ----- Clean up Windows -----
    def page_cleanup(self, p):
        self.header(p, "Clean up Windows", "Turn off ads, nags and slow-downs. Only settings change. Everything has Undo.")
        self.big_card(p, "Free up space: Junk files", "Temp files, update leftovers, error reports and browser caches. See how much they take, pick what goes.",
                      "Scan junk files", self.junk_files, tip="Only looks. Nothing is deleted until you click Delete.")
        self.big_card(p, "Clean up all", "Turns off every item below in one click. Nothing gets deleted.", "Clean up all", self.cleanup_all,
                      tip="A restore point is made first. Undo puts it all back.")
        o, c = card(p)
        o.pack(fill="x")
        for name, desc, regs in CLEANUP:
            self.row(c, name, desc, [lambda f, it=(name, desc, regs): btn(f, "Turn off", lambda: self.cleanup_one(it), "normal", size=9, pady=4)],
                     "; ".join(f"{h}\\{k}\\{n}={v}" for h, k, n, v in regs[:3]) + (" …" if len(regs) > 3 else ""),
                     lock_state(regs))
        self.row(c, "Pre-installed junk apps", "Games and trials you never asked for. You pick what goes. Store apps can be put back.",
                 [lambda f: btn(f, "Pick and remove", self.junk_picker, "normal", size=9, pady=4)], "Get-AppxPackage <name> | Remove-AppxPackage")
        self.row(c, "Slow startup", "Choose which apps start with Windows.",
                 [lambda f: btn(f, "Pick what starts", lambda: self.open_settings("startupapps"), "normal", size=9, pady=4)], "start ms-settings:startupapps")
        self.row(c, "Use a local account", "Use this PC without a Microsoft account. Your files and apps stay. Save your BitLocker key first.",
                 [lambda f: btn(f, "Switch to local", self.local_account, "normal", size=9, pady=4)], "Settings › Accounts › Your info › Sign in with a local account instead")
        lbl(p, "Off: WinMend's lock is set. Not locked: WinMend's setting isn't there, though the feature may already be off in Settings. "
               "Turn off adds the lock so big updates are less likely to turn it back on.", 9, SUB, wrap=760).pack(anchor="w", pady=(6, 0))
        r = tk.Frame(p, bg=BG)
        r.pack(fill="x", pady=12)
        if has_undo("cleanup"):
            btn(r, "Undo clean up", lambda: (reg_undo("cleanup"), self.toast("Settings put back. Sign out and back in to finish."), self.show("cleanup")), "normal").pack(side="left")
        o, c = card(p)
        o.pack(fill="x")
        lbl(c, "Older PC? Speed it up", 11, ACC, bold=True).pack(anchor="w")
        lbl(c, "For PCs with 4–8 GB of RAM: turn off startup apps you don't need, pick 'Adjust for best performance' and keep 20 GB free on C:.", 9, "#c9d1da", wrap=760).pack(anchor="w")
        btn(c, "Open performance options", lambda: run("SystemPropertiesPerformance.exe"), "normal", size=9).pack(anchor="w", pady=(8, 0))

    def cleanup_one(self, it):
        name, desc, regs = it
        def f(on_line):
            ok = all(reg_set(h, k, n, v, "cleanup") for h, k, n, v in regs)
            return ok, "Turned off" if ok else "Partly done"
        self.job(name, [(name, desc, f)], done_note="Sign out and back in to see every change.", on_done=lambda ok: self.show("cleanup") if self.page == "cleanup" else None)

    def cleanup_all(self):
        steps = [("Make a restore point", "", ("ps", CMD["restore_point"]))]
        for name, desc, regs in CLEANUP:
            steps.append((name, desc, lambda on_line, regs=regs: (all(reg_set(h, k, n, v, "cleanup") for h, k, n, v in regs), "Turned off")))
        self.job("Clean up Windows", steps, done_note="Sign out and back in to see every change.", on_done=lambda ok: self.show("cleanup") if self.page == "cleanup" else None)

    def junk_picker(self):
        def got(r):
            r = r if isinstance(r, list) else ([r] if r else [])
            if not r:
                messagebox.showinfo(APP, "No junk apps found. Nice and clean.", parent=self.root)
                return
            w = tk.Toplevel(self.root)
            w.title(f"{APP} · Pick apps to remove")
            w.configure(bg=BG, padx=20, pady=16)
            lbl(w, "Pick what to remove", 14, bold=True).pack(anchor="w")
            lbl(w, "These can be installed again from the Microsoft Store.", 9, SUB).pack(anchor="w", pady=(0, 8))
            vars_ = []
            for a in r:
                v = tk.BooleanVar(value=True)
                tk.Checkbutton(w, text=a, variable=v, bg=BG, fg=TXT, selectcolor=CARD, activebackground=BG, activeforeground=TXT,
                               font=(FONT, 10)).pack(anchor="w")
                vars_.append((a, v))
            def go():
                pick = [a for a, v in vars_ if v.get()]
                w.destroy()
                if pick:
                    self.job("Remove junk apps", [(a, "", ("ps", f"Get-AppxPackage -Name '{a}' | Remove-AppxPackage -EA SilentlyContinue")) for a in pick])
            btn(w, "Remove picked apps", go, "primary").pack(anchor="w", pady=(12, 0))
            self.center_on_app(w)
        names = ",".join(f"'{j}'" for j in JUNK)
        self.bg(lambda: ps_json(f"@(Get-AppxPackage | ?{{@({names}) -contains $_.Name}} | %{{$_.Name}})",
                                ["Clipchamp.Clipchamp", "Microsoft.BingNews", "Microsoft.MicrosoftSolitaireCollection"]), got)

    def page_junk(self, p):
        self.header(p, "Junk files", "Free up space. Temp files and leftovers pile up and fill your drive. Your own files are never touched.")
        self.big_card(p, "Scan junk files", "See how much space each kind of junk takes, then pick what goes.", "Scan junk files", self.junk_files,
                      tip="Only looks. Nothing is deleted until you click Delete.")
        o, c = card(p)
        o.pack(fill="x")
        lbl(c, "What WinMend cleans", 11, ACC, bold=True).pack(anchor="w", pady=(0, 4))
        for key, name, desc, paths, days, on in JUNK_FILES:
            lbl(c, f"●  {name}", 10, TXT, bold=True).pack(anchor="w", pady=(4, 0))
            lbl(c, desc, 9, SUB, wrap=760).pack(anchor="w", padx=(18, 0))
        lbl(p, "Files in use are skipped and go next time. Never touched: documents, photos, downloads, settings, logins and browser history.",
            9, SUB, wrap=760).pack(anchor="w", pady=(8, 0))

    # ----- Export / Import WinMend's data (Documents\sky_Apps\WinMend) -----
    def export_data(self):
        import zipfile
        f = filedialog.asksaveasfilename(title="Export WinMend data", initialdir=os.path.dirname(DATA),
                                         initialfile=f"WinMend data {datetime.date.today()}.zip",
                                         defaultextension=".zip", filetypes=[("Zip file", "*.zip")], parent=self.root)
        if not f:
            return
        try:
            n = 0
            with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
                for d, subs, files in os.walk(DATA):
                    for name in files:
                        full = os.path.join(d, name)
                        if os.path.abspath(full) == os.path.abspath(f):
                            continue
                        z.write(full, os.path.relpath(full, DATA)); n += 1
            log(f"Exported WinMend data ({n} files) to {f}")
            self.toast(f"Exported {n} files to {os.path.basename(f)}")
        except Exception as e:
            messagebox.showerror(APP, f"Couldn't export: {e}", parent=self.root)

    def import_data(self):
        import zipfile
        f = filedialog.askopenfilename(title="Import WinMend data", initialdir=os.path.dirname(DATA),
                                       filetypes=[("Zip file", "*.zip")], parent=self.root)
        if not f:
            return
        if not messagebox.askyesno(APP, "Load WinMend data from this file?\nYour current data is saved in a backup first.", parent=self.root):
            return
        try:
            with zipfile.ZipFile(f) as z:
                names = [m for m in z.namelist() if not m.endswith("/")]
                bad = [m for m in names if os.path.isabs(m) or ".." in m.replace("\\", "/").split("/")]
                if bad or not names:
                    raise ValueError("this isn't a WinMend Export file")
                bdir = os.path.join(DATA, "Backup")
                os.makedirs(bdir, exist_ok=True)
                keep = os.path.join(bdir, f"Before import {datetime.datetime.now():%Y-%m-%d_%H%M}.zip")
                with zipfile.ZipFile(keep, "w", zipfile.ZIP_DEFLATED) as kz:
                    for d, subs, files in os.walk(DATA):
                        for name in files:
                            full = os.path.join(d, name)
                            if full != keep:
                                kz.write(full, os.path.relpath(full, DATA))
                for m in names:
                    out = os.path.join(DATA, m)
                    os.makedirs(os.path.dirname(out), exist_ok=True)
                    with z.open(m) as src, open(out, "wb") as dst:
                        shutil.copyfileobj(src, dst)
            log(f"Imported WinMend data ({len(names)} files) from {f}. Backup of the old data: {keep}")
            messagebox.showinfo(APP, f"Imported {len(names)} files.\nRestart WinMend to use them.\n\nYour old data is in:\n{keep}", parent=self.root)
        except Exception as e:
            messagebox.showerror(APP, f"Couldn't import: {e}", parent=self.root)

    def center_on_app(self, w):
        """Open a pop-up window in the middle of WinMend, not in the corner of the screen."""
        w.update_idletasks()
        r = self.root
        x = r.winfo_rootx() + (r.winfo_width() - w.winfo_reqwidth()) // 2
        y = r.winfo_rooty() + (r.winfo_height() - w.winfo_reqheight()) // 3
        w.geometry(f"+{max(0, x)}+{max(0, y)}")

    def junk_files(self):
        """Scan the junk-file places, show their size, delete what the user ticks."""
        lines = []
        for key, name, desc, paths, days, on in JUNK_FILES:
            if key == "bin":
                lines.append("$b=0; try{(New-Object -ComObject Shell.Application).NameSpace(10).Items() | %{$b+=$_.Size}}catch{}; "
                             "$o+=@{k='bin';b=[double]$b}")
            else:
                lines.append(f"$b=(Get-ChildItem -Path {junk_ps_paths(paths)} -Recurse -Force -File -EA SilentlyContinue | "
                             f"?{{$_.LastWriteTime -lt (Get-Date).AddDays(-{days}) -and $_.FullName -notlike '*\\WinMendMount*'}} | Measure-Object Length -Sum).Sum; $o+=@{{k='{key}';b=[double]$b}}")
        script = "$o=@(); " + "; ".join(lines) + "; $o"
        demo = [{"k": "temp", "b": 2.1e9}, {"k": "wu", "b": 8.4e8}, {"k": "do", "b": 1.3e9}, {"k": "wer", "b": 4.2e7},
                {"k": "web", "b": 6.1e8}, {"k": "bin", "b": 3.3e8}]
        self.toast("Scanning junk files… about 30 seconds.")

        def got(r):
            r = r if isinstance(r, list) else ([r] if r else [])
            size = {x.get("k"): float(x.get("b") or 0) for x in r if isinstance(x, dict)}
            w = tk.Toplevel(self.root)
            w.title(f"{APP} · Junk files")
            w.configure(bg=BG, padx=20, pady=16)
            w.transient(self.root)
            lbl(w, "Pick what to delete", 14, bold=True).pack(anchor="w")
            lbl(w, "Windows and your apps make these again by themselves. Files in use are skipped.", 9, SUB).pack(anchor="w", pady=(0, 8))
            vars_ = []
            total = tk.StringVar()

            def upd():
                t = sum(size.get(k, 0) for k, v in vars_ if v.get())
                total.set(f"Delete picked ({human_size(t)})")
            for key, name, desc, paths, days, on in JUNK_FILES:
                b = size.get(key, 0)
                if b < 1048576:   # under 1 MB isn't worth a step: show "nothing" and leave it off
                    b = size[key] = 0
                v = tk.BooleanVar(value=on and b > 0)
                row = tk.Frame(w, bg=BG)
                row.pack(fill="x", pady=2)
                tk.Checkbutton(row, text=f"{name}  ·  {human_size(b)}", variable=v, command=upd, bg=BG, fg=TXT, selectcolor=CARD,
                               activebackground=BG, activeforeground=TXT, font=(FONT, 10, "bold"),
                               state="normal" if b > 0 else "disabled").pack(anchor="w")
                lbl(row, desc, 9, SUB, wrap=520).pack(anchor="w", padx=(26, 0))
                vars_.append((key, v))
            upd()

            def go():
                pick = [k for k, v in vars_ if v.get()]
                w.destroy()
                if pick:
                    self.delete_junk(pick)
            b = btn(w, "", go, "primary")
            b.configure(textvariable=total)
            b.pack(anchor="w", pady=(12, 0))
            self.center_on_app(w)
        self.bg(lambda: ps_json(script, demo), got)

    def delete_junk(self, keys):
        steps = []
        for key, name, desc, paths, days, on in JUNK_FILES:
            if key not in keys:
                continue
            if key == "bin":
                cmd = "Clear-RecycleBin -Force -EA SilentlyContinue"
            else:
                cmd = (f"$f=@(Get-ChildItem -Path {junk_ps_paths(paths)} -Recurse -Force -File -EA SilentlyContinue | "
                       f"?{{$_.LastWriteTime -lt (Get-Date).AddDays(-{days}) -and $_.FullName -notlike '*\\WinMendMount*'}}); $b=0; "
                       "foreach($x in $f){try{$l=$x.Length; Remove-Item -LiteralPath $x.FullName -Force -EA Stop; $b+=$l}catch{}}; "
                       "'FREED ' + [math]::Round($b/1MB)")
                if key == "wu":   # Windows Update keeps its folder busy: pause it while cleaning
                    cmd = "Stop-Service wuauserv,bits -Force -EA SilentlyContinue; " + cmd + "; Start-Service wuauserv,bits -EA SilentlyContinue"
                if key == "do":
                    cmd = "Delete-DeliveryOptimizationCache -Force -EA SilentlyContinue; " + cmd

            def f(on_line, cmd=cmd, key=key):
                if DEMO:
                    on_line(f"[demo] {cmd[:90]}…")
                    return True, "Deleted"
                code, out = run(cmd, ps=True, on_line=on_line)
                m = re.search(r"FREED (\d+)", out or "")
                return True, (f"Freed {human_size(int(m.group(1)) * 1048576)}" if m else "Emptied" if key == "bin" else "Done")
            steps.append((name, desc, f))
        self.job("Delete junk files", steps, done_note="Files that were in use were skipped. They go next time.")

    def local_account(self):
        if self.confirm(APP, "Switch to a local account?\n\nWindows opens 'Your info'. Click 'Sign in with a local account instead' and follow the steps.\n"
                             "Your files and apps stay.\n\nTip: save your BitLocker key first (BitLocker page)."):
            self.open_settings("yourinfo")

    # ----- Rescue USB -----
    def page_rescue(self, p):
        self.header(p, "PC won't start? Make a Rescue USB", "Do this on any working Windows PC. Then start the broken PC from the USB.")
        o, c = card(p)
        o.pack(fill="x")
        for n, t, l in [("1", "Plug in a USB stick", "8 GB or bigger, or a USB SSD for big files. Everything on it will be erased."),
                        ("2", "Click Make Rescue USB", "WinMend builds it by itself in 5 to 10 minutes. Watch each step in the Activity panel."),
                        ("3", "Start the broken PC from the USB", "Turn it on and tap the boot menu key (often F12, F11, Esc or F9). Pick the USB. "
                              "After about a minute, the WinMend Rescue menu opens by itself.")]:
            r = tk.Frame(c, bg=CARD, pady=6)
            r.pack(fill="x")
            lbl(r, n, 13, ACC, bold=True, width=3).pack(side="left", anchor="n")
            m = tk.Frame(r, bg=CARD)
            m.pack(side="left")
            lbl(m, t, 11, bold=True).pack(anchor="w")
            lbl(m, l, 9, SUB, wrap=760).pack(anchor="w")
        btn(c, "Make Rescue USB", self.make_usb, "primary", size=12, pady=10,
            tip="Opens Windows' Recovery Drive maker. When it's done, pick the stick and WinMend copies its rescue menu onto it.").pack(fill="x", pady=(12, 0))
        btn(c, "Already have a recovery USB? Add WinMend to it", self.add_to_usb, "link", bg=CARD, padx=0).pack(anchor="w", pady=(8, 0))
        btn(c, "Or use Windows' Recovery Drive tool instead", self.make_usb_windows, "link", bg=CARD, padx=0).pack(anchor="w", pady=(2, 0))
        self.cmdline(c, "RecoveryDrive.exe · then copies WinMend\\rescue.cmd + WinMend.py to the stick")
        self.section(p, "On the broken PC")
        lbl(p, "Start from the USB. About a minute later, the WinMend Rescue menu opens by itself. Type a number and press Enter.", 10, wrap=760).pack(anchor="w")
        lbl(p, "It finds Windows by itself and offers:\n"
               "auto-repair startup · undo stuck updates · repair system files · check the disk · rebuild boot files · show why it failed · unlock BitLocker. "
               "Press W for Windows' own Recovery menu.",
            9, SUB, wrap=760).pack(anchor="w")
        o, c = card(p, "#2a2213", "#5a4620")
        o.pack(fill="x", pady=14)
        lbl(c, "No other PC? Turn the broken PC off during startup three times in a row. Windows Recovery opens by itself. "
               "Then: Troubleshoot › Advanced options › Startup Repair, or Uninstall Updates.", 9, "#f3d9a2", wrap=760).pack(anchor="w")
        self.section(p, "Be ready")
        o, c = card(p)
        o.pack(fill="x")
        self.row(c, "Turn on Windows Recovery", "Lets the PC repair itself when it won't start.",
                 [lambda f: btn(f, "Turn on", lambda: self.run_one("Turn on Windows Recovery", "cmd", CMD["recovery_on"]), "normal", size=9, pady=4)], CMD["recovery_on"])
        self.row(c, "Save my BitLocker key", "The broken PC may ask for it.",
                 [lambda f: btn(f, "Open", lambda: self.show("bitlocker"), "normal", size=9, pady=4)])

    def make_usb(self):
        """One button. WinMend builds the Rescue USB itself: no Windows tool, no backup question. Every step shows in the Activity panel."""
        disks = usb_disks()
        if isinstance(disks, dict):
            disks = [disks]
        if not disks:
            messagebox.showinfo(APP, "Plug in a USB stick (8 GB or bigger), wait a few seconds, then click Make Rescue USB again.", parent=self.root)
            return
        disk = disks[0]
        if len(disks) > 1:
            names = "\n".join(f"{i + 1}. {d['name']}  {d['gb']} GB  {' '.join(x + ':' for x in d.get('letters') or [])}" for i, d in enumerate(disks))
            from tkinter import simpledialog
            k = simpledialog.askinteger(APP, "More than one USB stick is plugged in. Which one?\n\n" + names, parent=self.root,
                                        minvalue=1, maxvalue=len(disks))
            if not k:
                return
            disk = disks[k - 1]
        where = " ".join(x + ":" for x in disk.get("letters") or []) or "no drive letter"
        if not messagebox.askyesno(APP, f"Everything on this USB stick will be erased:\n\n{disk['name']}  ·  {disk['gb']} GB  ·  {where}\n\n"
                                        "Make the WinMend Rescue USB on it? (About 5 to 10 minutes.)", icon="warning", parent=self.root):
            return
        found = {}

        def prep(on_line):
            ok, msg, files = format_usb(disk["n"], on_line)
            if not ok:
                return False, msg
            found["root"] = msg
            if files:
                on_line(f"Start part: {msg} (WINMEND, FAT32, 2 GB). Your files part: {files} (WINMEND-FILES, NTFS, any file size).")
                return True, f"Ready: {msg} and {files}"
            return True, "Ready: " + msg

        def need_root(fn):
            def step(on_line):
                if "root" not in found:
                    return False, "Skipped: the stick wasn't prepared"
                return fn(found["root"], on_line)
            return step

        self.job("Make Rescue USB", [
            ("Copy Windows Recovery from this PC", "The small repair system Windows already has. No backup of your files.", get_winre),
            ("Add the WinMend menu to it", "So the stick opens WinMend by itself on any PC.",
             lambda on_line: add_winmend_to_wim(os.path.join(build_dir(), "boot.wim"), on_line) if not DEMO else (True, "Added")),
            ("Erase and prepare the stick", "A small start part (WINMEND) and the rest for your files, any size (WINMEND-FILES).", prep),
            ("Make the stick able to start a PC", "Copies the startup files and writes the boot list.", need_root(write_boot_files)),
            ("Add WinMend to the stick", "rescue.cmd, the WinMend folder and Python for the WinMend screen.", need_root(copy_winmend_to)),
            ("Check the stick", "Makes sure every file is really there.", need_root(check_stick))],
            done_note="To use it: start the broken PC, tap the boot menu key (often F12, F11, Esc or F9) and pick the USB.")

    def make_usb_windows(self):
        """The old way, with Windows' own Recovery Drive tool (it asks about a system backup)."""
        before = {r: m for r, m, _ in recovery_sticks()}
        t0 = time.time()
        found = {}

        def make(on_line):
            on_line("In Windows' Recovery Drive window: untick 'Back up system files to the recovery drive'. Then Next, pick the stick, Create.")
            run("start /wait RecoveryDrive.exe")
            for _ in range(2880):
                if DEMO or not recovery_drive_open():
                    break
                time.sleep(5)
            return True, "Windows finished"

        def find(on_line):
            if DEMO:
                found["root"] = "E:\\"
                return True, "Found E:\\ (RECOVERY)"
            sticks = recovery_sticks()
            new = [x for x in sticks if x[1] > t0 - 60 or before.get(x[0]) != x[1]]
            pick = (new or sticks or [None])[0]
            if not pick:
                return False, "No recovery stick found. Did Windows finish making it?"
            found["root"] = pick[0]
            return True, f"Found {pick[0]} ({pick[2] or 'no name'})"

        def copy(on_line):
            return copy_winmend_to(found["root"], on_line) if "root" in found else (False, "Skipped: no stick")

        def boot(on_line):
            return usb_boot_to_winmend(found["root"], on_line) if "root" in found else (False, "Skipped: no stick")

        self.job("Make Rescue USB (Windows' tool)", [
            ("Make the recovery stick", "Windows' own tool. Untick 'Back up system files', then Next and Create.", make),
            ("Find the stick", "WinMend finds the stick Windows just made.", find),
            ("Add WinMend to the stick", "rescue.cmd, the WinMend folder and Python for the WinMend screen.", copy),
            ("Make the stick open WinMend by itself", "Takes 2 to 5 minutes.", boot)],
            done_note="To use it: start the broken PC, tap the boot menu key and pick the USB.")

    def add_to_usb(self):
        """For a recovery stick made earlier. Finds it by itself; asks only if there is more than one or none."""
        sticks = recovery_sticks()
        if len(sticks) == 1:
            root = sticks[0][0]
        else:
            d = filedialog.askdirectory(title="Pick the recovery USB stick (the drive named RECOVERY)", parent=self.root)
            if not d:
                return
            root = os.path.splitdrive(d)[0] + "\\" if IS_WIN else d
        self.job("Add WinMend to the USB", [
            ("Add WinMend to the stick", "rescue.cmd and the WinMend folder go to the top of " + root, lambda on_line: copy_winmend_to(root, on_line)),
            ("Make the stick open WinMend by itself", "No blue screens or typing. Takes 2 to 5 minutes.",
             lambda on_line: usb_boot_to_winmend(root, on_line))],
            done_note="To test it: restart, tap the boot menu key and pick the USB.")

    # ----- Go back in time -----
    def page_restore(self, p):
        self.header(p, "Go back in time", "Put Windows back the way it was before the bad update. Your own files are not touched.")
        pts = getattr(self, "points", None)
        if pts is None:
            lbl(p, "Finding your restore points…", 10, BLUE).pack(anchor="w")
            s = "@(Get-ComputerRestorePoint -EA SilentlyContinue | %{@{n=$_.SequenceNumber;d=$_.Description;t=$_.ConvertToDateTime($_.CreationTime).ToString('yyyy-MM-dd HH:mm')}})"
            now = datetime.datetime.now()
            demo = [{"n": 12, "d": "WinMend save point", "t": (now - datetime.timedelta(hours=26)).strftime("%Y-%m-%d %H:%M")},
                    {"n": 11, "d": "Windows Modules Installer", "t": (now - datetime.timedelta(hours=50)).strftime("%Y-%m-%d %H:%M")},
                    {"n": 10, "d": "Installed NVIDIA driver", "t": (now - datetime.timedelta(hours=75)).strftime("%Y-%m-%d %H:%M")}]
            self.bg(lambda: ps_json(s, demo), lambda r: (setattr(self, "points", r if isinstance(r, list) else ([r] if r else [])),
                                                        self.show("restore") if self.page == "restore" else None))
            return
        if not pts:
            self.big_card(p, "No restore points yet", "System Restore is off or has no points. Turn it on and make one now, so you're ready next time.",
                          "Turn on and make one", self.make_restore_point, bg="#2a2213", border="#5a4620", color=GOLD)
        else:
            o, c = card(p)
            o.pack(fill="x")
            for i, pt in enumerate(sorted(pts, key=lambda x: x["t"], reverse=True)[:10]):
                try:
                    dt = datetime.datetime.strptime(pt["t"], "%Y-%m-%d %H:%M")
                    when = f"{ago(dt)} · {dt.strftime('%A %b %d, %I:%M %p')}"
                except Exception:
                    when = pt["t"]
                self.row(c, when, pt.get("d", ""),
                         [lambda f, pt=pt, when=when: btn(f, "Go back to this", lambda: self.restore_to(pt, when), "primary" if i == 0 else "normal", size=9, pady=4,
                                                         tip="Restarts the PC and puts Windows, apps and settings back to this point. Takes 15-30 minutes.")],
                         f"Restore-Computer -RestorePoint {pt['n']}")
        self.section(p, "Be ready next time")
        o, c = card(p)
        o.pack(fill="x")
        self.row(c, "Make a restore point now", "Works even if Windows already made one today.",
                 [lambda f: btn(f, "Make one now", self.make_restore_point, "primary", size=9, pady=4)], CMD["restore_point"])
        self.row(c, "Point-in-time restore", "Windows 11's newer way back, in Recovery settings. Goes back up to 72 hours.",
                 [lambda f: btn(f, "Open Recovery settings", lambda: self.open_settings("recovery"), "normal", size=9, pady=4)], "start ms-settings:recovery")
        self.row(c, "Windows' own restore window", "The classic System Restore list.",
                 [lambda f: btn(f, "Open", lambda: run("start rstrui.exe"), "normal", size=9, pady=4)], "rstrui.exe")
        btn(p, "Refresh list", lambda: (setattr(self, "points", None), self.show("restore")), "normal", size=9).pack(anchor="w", pady=10)
        lbl(p, "PC won't start? Windows Recovery and the Rescue USB can go back in time too.", 9, SUB).pack(anchor="w")

    def restore_to(self, pt, when):
        if self.confirm(APP, f"Go back to {when}?\n\nThe PC restarts and puts Windows, apps and settings back. Your own files are not touched.\n"
                             "Save your work first. Keep the PC plugged in."):
            self.run_one("Go back in time", "ps", f"Restore-Computer -RestorePoint {pt['n']} -Confirm:$false", "The PC restarts by itself.")

    # ----- Crash log -----
    def page_crash(self, p):
        self.header(p, "Crash log", "What crashed, why, and what to do. In plain words.")
        cr = getattr(self, "crashes", None)
        if cr is None:
            lbl(p, "Reading Windows' crash records…", 10, BLUE).pack(anchor="w")
            s = r"""$since=(Get-Date).AddDays(-14)
$e=@(Get-WinEvent -FilterHashtable @{LogName='System';Id=1001,41;StartTime=$since} -EA SilentlyContinue)
$a=@(Get-WinEvent -FilterHashtable @{LogName='Application';Id=1000;StartTime=$since} -EA SilentlyContinue)
$w=@(Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Microsoft-Windows-WHEA-Logger';StartTime=$since} -EA SilentlyContinue)
@(($e+$a+$w)|Sort-Object TimeCreated -Descending|Select-Object -First 25|%{@{t=$_.TimeCreated.ToString('yyyy-MM-dd HH:mm');id=$_.Id;p=$_.ProviderName;m=(($_.Message -split "`n")[0..3] -join ' ');a=$(if($_.Id -eq 1000 -and $_.Properties.Count -gt 3){[string]$_.Properties[0].Value});d=$(if($_.Id -eq 1000 -and $_.Properties.Count -gt 3){[string]$_.Properties[3].Value})}})"""
            demo = [{"t": "2026-12-16 21:42", "id": 1001, "p": "Microsoft-Windows-WER-SystemErrorReporting", "m": "The computer has rebooted from a bugcheck. The bugcheck was: 0x000000d1 (0x0000000000000000, ...)."},
                    {"t": "2026-12-15 11:03", "id": 41, "p": "Microsoft-Windows-Kernel-Power", "m": "The system has rebooted without cleanly shutting down first."},
                    {"t": "2026-12-14 18:20", "id": 1000, "p": "Application Error", "m": "Faulting application name: steam.exe, version: 10.0 Faulting module name: steamclient64.dll"},
                    {"t": "2026-12-12 08:01", "id": 19, "p": "Microsoft-Windows-WHEA-Logger", "m": "A corrected hardware error has occurred. Component: Processor Core"}]
            self.bg(lambda: ps_json(s, demo), lambda r: (setattr(self, "crashes", r if isinstance(r, list) else ([r] if r else [])),
                                                        self.show("crash") if self.page == "crash" else None))
            return
        rows = [self.plain_crash(x) for x in cr]
        if rows:
            self.big_card(p, f"{len(rows)} problem{'s' if len(rows) > 1 else ''} in the last 2 weeks", "Copy the report below into an AI chat for help, or use the fixes.",
                          None, None, bg="#2a1d1c", border="#5a2f2a", color=RED)
            o, c = card(p)
            o.pack(fill="x")
            for when, what, col, why, fix in rows:
                r = tk.Frame(c, bg=CARD, pady=6)
                r.pack(fill="x")
                tk.Frame(c, bg=LINE, height=1).pack(fill="x")
                lbl(r, when, 9, SUB, width=17).pack(side="left", anchor="n")
                lbl(r, "● " + what, 10, col, bold=True, width=24).pack(side="left", anchor="n")
                lbl(r, why, 9, bg=CARD, wrap=330).pack(side="left", anchor="n", fill="x", expand=True)
                if fix:
                    btn(r, fix[0], fix[1], "normal", size=9, pady=3, tip=fix[2]).pack(side="right")
        else:
            self.big_card(p, "No crashes in the last 2 weeks", "Nice. Nothing to fix here.", None, None)
        self.section(p, "Ask AI for help")
        o, c = card(p)
        o.pack(fill="x")
        rep = self.crash_report(rows)
        t = tk.Text(c, height=12, bg="#0f1216", fg="#c9d1da", font=(MONO, 9), relief="flat", wrap="word")
        t.insert("1.0", rep)
        t.pack(fill="x")
        r = tk.Frame(c, bg=CARD)
        r.pack(fill="x", pady=(10, 0))
        btn(r, "Copy report", lambda: (self.root.clipboard_clear(), self.root.clipboard_append(t.get("1.0", "end")), self.toast("Report copied")), "primary").pack(side="left")
        btn(r, "Save as file", lambda: self.save_text(t.get("1.0", "end"), "WinMend crash report.txt"), "normal").pack(side="left", padx=8)
        btn(r, "Copy and open an AI chat", lambda: (self.root.clipboard_clear(), self.root.clipboard_append(t.get("1.0", "end")), open_url(AI_CHAT_URL),
                                                     self.toast("Copied. Paste it into the chat.")), "normal").pack(side="left")
        lbl(c, "Your name and PC name are removed. Nothing is sent unless you paste it.", 9, DIM).pack(anchor="w", pady=(8, 0))
        btn(p, "Read again", lambda: (setattr(self, "crashes", None), self.show("crash")), "normal", size=9).pack(anchor="w", pady=10)

    def plain_crash(self, x):
        m, pid = x.get("m", ""), x.get("id")
        when = x.get("t", "")
        if pid == 1001 and "bugcheck" in m.lower():
            code = re.search(r"0x[0-9a-fA-F]+", m)
            c = hex(int(code.group(0), 16)) if code else "?"
            return (when, "Blue screen", RED, f"{c}: {BUGCHECK.get(c, 'Windows stopped to protect itself')}.",
                    ("Roll back driver", lambda: run("start devmgmt.msc"), "Opens Device Manager. Right-click the device › Properties › Driver › Roll Back."))
        if pid == 41:
            return (when, "PC turned off suddenly", GOLD, "No blue screen saved. Usually power, heat or a hard reset.",
                    ("Check temps", lambda: self.show("drives"), "Checks drive temperatures. Also clean fans and check the power cable."))
        if pid == 1000:
            app = re.search(r"application name:\s*([^,\s]+)", m, re.I)
            mod = re.search(r"module name:\s*([^,\s]+)", m, re.I)
            name = (app.group(1) if app else "") or (x.get("a") or "").strip() or "an app"   # message text can be missing: use the event's own fields
            part = (mod.group(1) if mod else "") or (x.get("d") or "").strip() or "an unknown part"
            return (when, "App crash: " + name, GOLD, f"Crashed in {part}.",
                    ("Repair app", lambda: self.open_settings("appsfeatures"), f"Opens Installed apps. Find {name} › ⋯ › Modify or Repair. If it keeps crashing, uninstall and install it again."))
        if "WHEA" in x.get("p", ""):
            return (when, "Hardware warning", BLUE, "The hardware reported an error" + (" and fixed it by itself." if "corrected" in m.lower() else "."), None)
        return (when, "Problem", GOLD, m[:120], None)

    def crash_report(self, rows):
        ver = reg_get("HKLM", "SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion", "DisplayVersion")
        build = reg_get("HKLM", "SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion", "CurrentBuild")
        lines = ["WinMend crash report (personal info removed)",
                 f"Windows 11 {ver[0] if ver else ''}, build {build[0] if build else ''}", "", "Last 2 weeks:"]
        for when, what, _c, why, _f in rows[:15]:
            lines.append(f"- {when}  {what}: {why}")
        lines += ["", "Question: What is causing these crashes, and what should I try first?"]
        txt = "\n".join(lines)
        for v in (os.environ.get("USERNAME"), os.environ.get("COMPUTERNAME")):
            if v and len(v) > 2:
                txt = re.sub(re.escape(v), "[removed]", txt, flags=re.I)
        return txt

    def save_text(self, text, name):
        f = filedialog.asksaveasfilename(initialfile=name, defaultextension=".txt", parent=self.root)
        if f:
            open(f, "w", encoding="utf-8").write(text)
            self.toast("Saved")

    # ----- Boot options -----
    def page_boot(self, p):
        self.header(p, "Boot options", "Restart into any special mode with one click. No tapping keys at startup, no menus.")
        g = tk.Frame(p, bg=BG)
        g.pack(fill="x")
        for n, (k, (name, desc, cmd)) in enumerate(BOOT.items()):
            o, c = card(g, CARD, "#2f5246" if k == "safe" else LINE)
            o.grid(row=n // 3, column=n % 3, sticky="nsew", padx=(0, 10), pady=(0, 10))
            g.columnconfigure(n % 3, weight=1, uniform="b")
            lbl(c, name, 11, bold=True).pack(anchor="w")
            lbl(c, desc, 9, SUB, wrap=230).pack(anchor="w", pady=(2, 8), fill="x")
            self.cmdline(c, cmd)
            btn(c, "Restart into it", lambda k=k: self.boot(k), "primary" if k == "safe" else "normal", size=9, pady=5).pack(fill="x", side="bottom")
        o, c = card(p, "#1f2a26", "#2f5246")
        o.pack(fill="x", pady=8)
        lbl(c, "✓ Back to normal by itself", 10, ACC, bold=True).pack(anchor="w")
        lbl(c, "Safe Mode and Basic display last for one start only, so you can't get stuck. You get 10 seconds to cancel.", 9, "#c9d1da").pack(anchor="w")
        o, c = card(p)
        o.pack(fill="x", pady=6)
        lbl(c, "Also from the tray", 11, bold=True).pack(anchor="w")
        lbl(c, "Right-click the WinMend icon by the clock › Restart into › pick one.", 9, SUB).pack(anchor="w")
        self.row(c, "Want the startup menu off again?", "Stops showing the list of choices at every start.",
                 [lambda f: btn(f, "Turn off startup menu", lambda: self.run_one("Turn off startup menu", "cmd",
                                "bcdedit /set {bootmgr} displaybootmenu no & bcdedit /deletevalue {default} bootmenupolicy"), "normal", size=9, pady=4)])

    def boot(self, k):
        name, desc, cmd = BOOT[k]
        if not self.confirm(APP, f"Restart into {name}?\n\n{desc}\n\nSave your work. The PC restarts in 10 seconds."):
            return
        self.job(f"Restart into {name}", [(name, "Restarting in 10 seconds…", ("cmd", cmd))],
                 done_note="Changed your mind? Click 'Cancel restart' in the tray, or run: shutdown /a")
        self.cancel_banner()

    def cancel_banner(self):
        w = tk.Toplevel(self.root)
        w.title(APP)
        w.configure(bg="#2a2213", padx=18, pady=14)
        w.attributes("-topmost", True)
        lbl(w, "Restarting in 10 seconds. Save your work.", 11, GOLD, bold=True).pack(side="left")
        btn(w, "Cancel", lambda: (run("shutdown /a"), run(f'reg delete {RUNONCE} /v "*WinMendNormal" /f & bcdedit /deletevalue {{current}} safeboot'),
                                  w.destroy(), self.toast("Restart canceled")), "normal").pack(side="left", padx=12)
        w.after(11000, lambda: w.winfo_exists() and w.destroy())

    def undo_all(self):
        if self.confirm(APP, "Put back every setting WinMend changed?"):
            n = sum(reg_undo(g) for g in list(_load_undo().keys()))
            self.toast(f"Put back {plural(n, 'setting')}. Restart to finish.")

    # ----- Support -----
    def page_support(self, p):
        self.header(p, "Support WinMend", "WinMend is free and open source. If it saved your PC or your files, you can help keep it going.")
        g = tk.Frame(p, bg=BG)
        g.pack(fill="x")
        for i, (title, sub, label, act, tip) in enumerate([
                ("☕ Buy me a coffee", "Quick and easy. Card, Apple Pay or Google Pay.", "Open Buy me a coffee", lambda: open_url(SUPPORT_COFFEE), SUPPORT_COFFEE),
                ("💳 Donate by card", "Secure payment through Square.", "Donate by card", lambda: open_url(SUPPORT_CARD), SUPPORT_CARD),
                ("₿ Bitcoin", SUPPORT_BTC, "Copy address", self.copy_btc, "Copies the address. Paste it into your wallet.")]):
            o, c = card(g, "#211c12", "#5a4620", 18, 16)
            o.grid(row=0, column=i, sticky="nsew", padx=(0, 12))
            g.columnconfigure(i, weight=1, uniform="s")
            lbl(c, title, 13, GOLD, bold=True).pack(anchor="w")
            lbl(c, sub, 9, "#c9d1da", wrap=230, mono=i == 2).pack(anchor="w", pady=(4, 12), fill="x")
            btn(c, label, act, "primary", tip=tip).pack(fill="x", side="bottom")
        self.section(p, "Other ways to help")
        o, c = card(p)
        o.pack(fill="x")
        self.row(c, "Report a problem or suggest a fix", "Tell us what broke on your PC. Real problems make WinMend better.",
                 [lambda f: btn(f, "Open", lambda: open_url(ISSUES_URL), "normal", size=9, pady=4)], ISSUES_URL)
        self.row(c, "Star WinMend on GitHub", "Helps other people find it.",
                 [lambda f: btn(f, "Open", lambda: open_url(REPO_URL), "normal", size=9, pady=4)], REPO_URL)
        self.row(c, "More free apps by skyDev", "Anti Ripple.",
                 [lambda f: btn(f, "Visit", lambda: open_url(SITE), "normal", size=9, pady=4)], SITE)
        lbl(p, f"WinMend v{VERSION} · Made by skyDev · MIT license · Every fix uses Windows' own tools.", 9, DIM).pack(anchor="w", pady=14)

    # ----- Tray -----
    def start_tray(self):
        try:
            import pystray
            from PIL import Image
        except Exception:
            return
        try:
            img = Image.open(os.path.join(HERE, "WinMend.png")).convert("RGBA").resize((64, 64), Image.LANCZOS)
        except Exception:
            img = Image.new("RGB", (64, 64), ACC)
        c = self.call
        I = pystray.MenuItem
        menu = pystray.Menu(
            I("Open WinMend", lambda: c(self.unhide), default=True),
            I("Full repair (all fixes)", lambda: c(lambda: (self.unhide(), self.fix_everything()))),
            I("Make a restore point", lambda: c(self.make_restore_point)),
            I("Go back to a restore point", lambda: c(lambda: (self.unhide(), self.show("restore")))),
            I("Restart into", pystray.Menu(*[I(BOOT[k][0], self._boot_action(k)) for k in BOOT])),
            I("Cancel restart", lambda: run("shutdown /a")),
            I("Pause updates 7 days", lambda: c(lambda: self.run_one("Pause updates 7 days", "ps", pause_updates_cmd(7)))),
            I("Turn off all AI", lambda: c(lambda: (self.unhide(), self.zero_all()))),
            I("Check for updates", lambda: c(lambda: (self.unhide(), self.show("news"), self.check_updates()))),
            I("Bigger text", lambda: c(lambda: (self.unhide(), self.set_zoom(0.1)))),
            I("Smaller text", lambda: c(lambda: (self.unhide(), self.set_zoom(-0.1)))),
            pystray.Menu.SEPARATOR,
            I("☕ Support WinMend", lambda: c(lambda: (self.unhide(), self.show("support")))),
            I("Exit", lambda: c(self.quit)))
        try:
            self.tray = pystray.Icon(APP, img, f"{APP} - fix Windows in a few clicks", menu)
            self.tray.run_detached()
        except Exception:
            self.tray = None

    def _boot_action(self, k):
        return lambda: self.call(lambda: (self.unhide(), self.boot(k)))

    def unhide(self):
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", True)   # Windows doesn't always let a window jump to the front: pin it for a moment
        self.root.after(300, lambda: self.root.attributes("-topmost", False))
        self.root.focus_force()

    def listen_for_show(self):
        """Open WinMend again while it's already running: the running one shows its window, no second copy."""
        import socket
        try:
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.bind(("127.0.0.1", SHOW_PORT))
            srv.listen(4)
        except OSError:
            return

        def loop():
            while True:
                try:
                    c, _ = srv.accept()
                    with c:
                        c.settimeout(2)
                        if c.recv(8) == b"show":
                            c.sendall(b"ok")
                            self.call(self.unhide)
                except OSError:
                    continue
        threading.Thread(target=loop, daemon=True).start()

    def close(self):
        if self.tray:
            self.root.withdraw()
            if not getattr(self, "_told", False):
                self._told = True
                try:
                    self.tray.notify("WinMend is still here by the clock. Right-click it for quick fixes.", APP)
                except Exception:
                    pass
        else:
            self.quit()

    def quit(self):
        if self.running and not messagebox.askyesno(APP, "A fix is still running.\n\nIf you close WinMend, Windows' repair tool keeps going in the background, "
                                                          "but you won't see when it's done or if it worked. Better to let it finish.\n\nClose anyway?", parent=self.root):
            return
        if self.tray:
            try:
                self.tray.stop()
            except Exception:
                pass
        self.root.destroy()

    def run(self):
        if not DEMO:
            self.listen_for_show()
        self.root.mainloop()


# =====================================================================
# WinMend Rescue screen: opens on the Rescue USB when a PC won't start.
# Each button runs the same tested step as the text menu (rescue.cmd), in its own window.
# =====================================================================
def srt_summary(text):
    """Turn Windows' Automatic Repair log (SrtTrail.txt) into plain words: (what Windows found, what to try)."""
    low = text.lower()
    causes = re.findall(r"root cause found:\s*-+\s*(.+)", text, re.I)
    m = re.search(r"number of root causes\s*=\s*(\d+)", text, re.I)
    n = int(m.group(1)) if m else len(causes)
    failed = [t.strip() for t, c in re.findall(r"name:\s*(.+?)\s*\n\s*result:[^\n]*error code\s*=\s*(0x[0-9a-f]+)", text, re.I) if int(c, 16)]
    ctext = (" ".join(causes) + " " + " ".join(failed)).lower()
    if "recently serviced boot binary" in low:
        tip = ("A Windows update broke startup.", "undo")
    elif "boot configuration" in ctext:
        tip = ("The boot list is damaged.", "boot")
    elif "boot critical file" in low or "corrupt" in ctext:
        tip = ("A Windows system file is damaged.", "sfc")
    elif "disk" in ctext:
        tip = ("The drive has errors.", "disk")
    elif n == 0 and not failed:
        tip = ("Windows checked startup and found nothing broken. A program, driver or setting change is the likely cause.", "restore")
    else:
        tip = ("Windows found a problem it couldn't fix.", "auto")
    found = [c.strip() for c in causes] + ([f"Tests that failed: {', '.join(failed)}"] if failed else [])
    return n, found, tip


def read_text_any(path):
    """Windows writes its repair log as UTF-16; other logs are UTF-8 or the local code page."""
    raw = open(path, "rb").read()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff") or raw[1:2] == b"\x00":
        t = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-16-le", "replace")
    else:
        try:
            t = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            t = raw.decode("mbcs" if IS_WIN else "latin-1", "replace")
    return t.replace("\r", "").replace("\u200e", "")


class RescueApp:
    STEPS = [  # key (the same number as in the text menu), title, one line, kind (rescue.cmd option or own action)
        ("1", "Auto-repair startup", "Undo stuck updates, rebuild boot files, repair system files. 20 to 40 minutes.", "primary"),
        ("2", "Go back in time", "System Restore: put Windows back to a save point. Your files are not touched.", "primary"),
        ("3", "Undo stuck updates", "For a PC that broke after a Windows update.", "normal"),
        ("4", "Repair system files", "Finds and fixes damaged Windows files. 15 to 30 minutes.", "normal"),
        ("5", "Rebuild boot files", "For 'boot device not found' or a black screen at start.", "normal"),
        ("6", "Check and fix the disk", "Fixes drive errors (chkdsk).", "normal"),
        ("7", "Show why it failed", "Reads Windows' repair log and says what to try.", "normal"),
        ("8", "Unlock a BitLocker drive", "Needs your 48-digit recovery key (aka.ms/myrecoverykey).", "normal"),
        ("9", "Copy my files to the USB", "Saves Desktop, Documents, Pictures and more to the stick, or to any other drive you pick.", "normal"),
        ("W", "Windows Recovery menu", "Windows' own options: Startup Repair, Reset, UEFI settings.", "normal")]
    NEEDS_WIN = set("1234567" + "9")

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("WinMend Rescue")
        self.root.configure(bg=BG)
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.root.geometry(f"{sw}x{sh}+0+0" if not DEMO else "1180x760")
        try:
            ico = os.path.join(HERE, "WinMend.ico")
            if IS_WIN and os.path.exists(ico):
                self.root.iconbitmap(ico)
        except Exception:
            pass
        self.small = sh < 800 or sw < 1100
        self.proc = None
        self.busy = None
        self.cards = {}
        self.win = None
        # The rescue.cmd copied with this WinMend.py first (same version, same option numbers), then the one in the startup image
        self.rescue = next((f for f in (os.path.join(os.path.dirname(APP_DIR), "rescue.cmd"),
                                        os.path.join(os.environ.get("WINDIR", r"X:\Windows"), "System32", "rescue.cmd")) if os.path.exists(f)), None)
        self.build()
        self.refresh()
        self.root.after(1000, self.poll)

    # ----- finding Windows -----
    def find_win(self):
        if DEMO:
            return "C"
        for d in "CDEFGHIJKLMNOPQRSTUVWYZ":
            if os.path.exists(f"{d}:\\Windows\\System32\\config\\SYSTEM"):
                return d
        return None

    def refresh(self):
        self.win = self.find_win()
        if self.win:
            self.status.configure(text=f"Windows found on drive {self.win}:   (drive letters change in Recovery; this is your usual C: drive)", fg=ACC)
        else:
            self.status.configure(text="Windows not found. The drive may be locked by BitLocker: click Unlock a BitLocker drive.", fg=GOLD)
        for k, (outer, parts) in self.cards.items():
            off = (self.busy is not None) or (k in self.NEEDS_WIN and not self.win)
            hl = (not self.win and k == "8")
            for w in parts:
                w.configure(fg=DIM if off and not hl else (GOLD if hl else w._fg))
            outer.configure(bg=GOLD if hl else (ACC if k in ("1", "2") and not off else LINE))

    # ----- screen -----
    def build(self):
        r = self.root
        pad = 18 if self.small else 30
        top = tk.Frame(r, bg=BG)
        top.pack(fill="x", padx=pad, pady=(pad, 6))
        lbl(top, "WinMend Rescue", 22 if self.small else 28, ACC, bold=True).pack(anchor="w")
        lbl(top, "Your PC won't start? Pick a fix. Start with Auto-repair, or Go back in time if it broke after installing something.",
            10 if self.small else 12, SUB).pack(anchor="w", pady=(2, 0))
        self.status = lbl(top, "", 10 if self.small else 11, ACC, bold=True)
        self.status.pack(anchor="w", pady=(8, 0))

        grid = tk.Frame(r, bg=BG)
        grid.pack(fill="both", expand=True, padx=pad, pady=8)
        cols = 2 if self.small else 3
        for i in range(cols):
            grid.grid_columnconfigure(i, weight=1, uniform="c")
        for i, (key, title, line, kind) in enumerate(self.STEPS):
            outer = tk.Frame(grid, bg=LINE, cursor="hand2")
            outer.grid(row=i // cols, column=i % cols, sticky="nsew", padx=6, pady=6)
            inner = tk.Frame(outer, bg=CARD, padx=14, pady=10 if self.small else 14, cursor="hand2")
            inner.pack(fill="both", expand=True, padx=2 if kind == "primary" else 1, pady=2 if kind == "primary" else 1)
            t = lbl(inner, title, 12 if self.small else 14, TXT, bold=True, bg=CARD)
            t.pack(anchor="w")
            d = lbl(inner, line, 9 if self.small else 10, SUB, bg=CARD)
            d.pack(anchor="w", fill="x", pady=(3, 0))
            # Wrap the line to the card's real width, so nothing is cut off on small screens
            inner.bind("<Configure>", lambda e, d=d: d.configure(wraplength=max(120, e.width - 32)), add="+")
            t._fg, d._fg = TXT, SUB
            for w in (outer, inner, t, d):
                w.bind("<Button-1>", lambda e, k=key, n=title: self.pick(k, n))
                w.bind("<Enter>", lambda e, f=inner, ws=(inner, t, d): [x.configure(bg=CARD2) for x in ws])
                w.bind("<Leave>", lambda e, f=inner, ws=(inner, t, d): [x.configure(bg=CARD) for x in ws])
            self.cards[key] = (outer, (t, d))

        self.note = lbl(r, "", 10 if self.small else 11, BLUE, bold=True, wrap=1100)
        self.note.pack(anchor="w", padx=pad + 6, pady=(0, 6))
        bar = tk.Frame(r, bg=BG)
        bar.pack(fill="x", padx=pad, pady=(0, pad))
        btn(bar, "Restart the PC", self.restart, "primary", size=12, pady=10,
            tip="Restart and see if Windows starts. Take the USB out first, or pick Windows in the boot menu.").pack(side="left")
        btn(bar, "Text menu", self.text_menu, "normal", size=11, pady=10,
            tip="Close this screen and open the green text menu. Same fixes, with the keyboard.").pack(side="left", padx=10)
        lbl(bar, f"WinMend {VERSION}  ·  free and open source  ·  Support: buymeacoffee.com/skydev1975n", 9, DIM).pack(side="right")

    # ----- actions -----
    def pick(self, key, title):
        if self.busy is not None:
            self.note.configure(text=f"Wait: {self.busy} is still running in its own window.", fg=GOLD)
            return
        if key in self.NEEDS_WIN and not self.win:
            self.note.configure(text="Windows wasn't found. Click Unlock a BitLocker drive first.", fg=GOLD)
            return
        if key == "7":
            return self.show_why()
        if key == "2":
            return self.system_restore()
        if DEMO:
            self.note.configure(text=f"[demo] would run: rescue.cmd run {key}", fg=BLUE)
            return
        if not self.rescue:
            self.note.configure(text="rescue.cmd is missing from this USB. Click Text menu, or make the stick again.", fg=RED)
            return
        self.start([os.environ.get("COMSPEC", "cmd.exe"), "/c", self.rescue, "run", key], title)

    def start(self, args, title):
        try:
            self.proc = subprocess.Popen(args, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        except Exception as e:
            self.note.configure(text=f"Couldn't start {title}: {e}", fg=RED)
            return
        self.busy = title
        self.note.configure(text=f"Running: {title}. Follow the black window. Don't turn the PC off.", fg=GOLD)
        self.refresh()

    def poll(self):
        if self.proc is not None and self.proc.poll() is not None:
            done, self.busy, self.proc = self.busy, None, None
            self.refresh()
            self.note.configure(text=f"Finished: {done}. Next: Restart the PC to see if Windows starts.", fg=ACC)
        self.root.after(1000, self.poll)

    def system_restore(self):
        exe = os.path.join(os.environ.get("WINDIR", r"X:\Windows"), "System32", "rstrui.exe")
        if DEMO:
            self.note.configure(text=f"[demo] would run: rstrui.exe /offline:{self.win}:\\Windows=active", fg=BLUE)
            return
        if os.path.exists(exe):
            self.start([exe, f"/offline:{self.win}:\\Windows=active"], "Go back in time")
        elif self.rescue:
            self.note.configure(text="System Restore opens from the Windows Recovery menu: Troubleshoot > Advanced options > System Restore.", fg=BLUE)
            self.start([os.environ.get("COMSPEC", "cmd.exe"), "/c", self.rescue, "run", "W"], "Windows Recovery menu")

    def show_why(self):
        f = f"{self.win}:\\Windows\\System32\\LogFiles\\Srt\\SrtTrail.txt"
        w = tk.Toplevel(self.root)
        w.title("Why it failed")
        w.configure(bg=BG)
        w.geometry("760x480")
        w.transient(self.root)
        lbl(w, "Why Windows didn't start", 16, ACC, bold=True).pack(anchor="w", padx=20, pady=(18, 8))
        try:
            text = read_text_any(os.environ.get("WM_SRT", f) if DEMO else f)
        except Exception:
            text = None
        go = None
        if not text:
            lbl(w, "Windows hasn't written a repair log yet. That's normal if it never tried to repair itself.", 11, SUB, wrap=700).pack(anchor="w", padx=20)
            lbl(w, "Try Auto-repair startup first.", 11, TXT, bold=True).pack(anchor="w", padx=20, pady=(10, 0))
            go = ("1", "Auto-repair startup")
        else:
            n, found, (say, todo) = srt_summary(text)
            lbl(w, say, 12, TXT, bold=True, wrap=700).pack(anchor="w", padx=20)
            for x in found[:6]:
                lbl(w, "•  " + x, 10, SUB, wrap=700).pack(anchor="w", padx=28, pady=(4, 0))
            go = {"undo": ("3", "Undo stuck updates"), "boot": ("5", "Rebuild boot files"), "sfc": ("4", "Repair system files"),
                  "disk": ("6", "Check and fix the disk"), "restore": ("2", "Go back in time"), "auto": ("1", "Auto-repair startup")}[todo]
            lbl(w, f"Best next step: {go[1]}", 12, ACC, bold=True).pack(anchor="w", padx=20, pady=(14, 0))
        bar = tk.Frame(w, bg=BG)
        bar.pack(side="bottom", fill="x", padx=20, pady=18)
        btn(bar, go[1], lambda: (w.destroy(), self.pick(go[0], go[1])), "primary", size=11).pack(side="left")
        btn(bar, "Close", w.destroy, "normal", size=11).pack(side="left", padx=10)
        lbl(bar, "Log: " + f, 8, DIM).pack(side="right")

    def restart(self):
        if self.busy is not None:
            self.note.configure(text=f"Wait until {self.busy} has finished.", fg=GOLD)
            return
        if DEMO:
            self.note.configure(text="[demo] would run: wpeutil reboot", fg=BLUE)
            return
        subprocess.Popen(["wpeutil", "reboot"])

    def text_menu(self):
        self.root.destroy()

    def run(self):
        self.root.mainloop()

# ---------- The same Rescue screen drawn with plain Windows windows (no Tk) ----------
# Windows Recovery has no taskbar, and Tk (the toolkit the main app uses) crashes without one.
# So on the stick the screen is drawn with Windows' own drawing calls, like System Restore is.
def rgb(hexcolor):
    h = hexcolor.lstrip("#")
    return int(h[0:2], 16) | (int(h[2:4], 16) << 8) | (int(h[4:6], 16) << 16)


class RescueLayout:
    """The Rescue screen in the WinMend app's own layout: top bar, sidebar, cards, support box.
    Drawn by Windows on the stick, by Pillow in tests. Keys are the text menu's option numbers."""
    SIDE_ITEMS = [("home", "Fix startup"), ("2", "Go back in time"), ("9", "Copy my files"), ("8", "BitLocker"),
                  ("7", "Why it failed"), ("W", "Recovery menu"), ("restart", "Restart the PC"), ("text", "Text menu")]
    LADDER = [("3", "1  Undo stuck updates"), ("4", "2  Repair system files"), ("5", "3  Rebuild boot files"), ("2", "4  Go back in time")]
    PROBLEMS = [("3", "Broke after an update"), ("2", "Broke after installing something"), ("5", "Black screen at start"),
                ("6", "Disk errors"), ("8", "Locked by BitLocker"), ("9", "Save my files first"),
                ("7", "Why did it fail?"), ("W", "Windows Recovery menu")]

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.small = h < 800 or w < 1100
        self.top_h, self.side_w, self.foot_h = 50, 210, 34
        self.x0 = self.side_w + (24 if self.small else 34)
        self.x1 = w - (20 if self.small else 30)
        self.boxes = []  # (key, rect) filled while painting, used for clicks

    # ----- pieces -----
    def side_rect(self, i):
        y = self.top_h + 14 + i * 36
        return (8, y, self.side_w - 8, y + 32)

    def paint(self, p, st):
        W, H = self.w, self.h
        self.boxes = []
        hov = st.get("hover")
        p.fill((0, 0, W, H), BG)
        # top bar
        p.fill((0, 0, W, self.top_h), SIDE)
        p.text((22, 0, 200, self.top_h), "WinMend", 14, TXT, True, center=False, vcenter=True)
        p.fill((132, 14, 250, 36), "#2a2416")
        p.text((132, 14, 250, 36), "Rescue mode", 10, GOLD, True, center=True)
        sup = "Support WinMend:  buymeacoffee.com/skydev1975n"
        p.fill((W - 380, 10, W - 14, 40), "#2a2416")
        p.text((W - 380, 10, W - 14, 40), sup, 10, GOLD, True, center=True)
        # sidebar
        p.fill((0, self.top_h, self.side_w, H - self.foot_h), SIDE)
        for i, (key, name) in enumerate(self.SIDE_ITEMS):
            r = self.side_rect(i)
            active = key == "home"
            if active:
                p.fill(r, "#1f3a33")
            elif hov == (key, r):
                p.fill(r, CARD)
            p.text((r[0] + 14, r[1], r[2], r[3]), "●   " + name, 11, TXT if active else "#c9d1da", active, vcenter=True)
            if not active:
                self.boxes.append((key, r))
        sb = (10, H - self.foot_h - 150, self.side_w - 10, H - self.foot_h - 12)
        if sb[1] > self.side_rect(len(self.SIDE_ITEMS))[1]:
            p.fill(sb, "#211c12")
            p.frame(sb, "#5a4620", 1)
            p.text((sb[0] + 12, sb[1] + 10, sb[2] - 8, sb[1] + 32), "Support WinMend", 11, GOLD, True)
            p.text((sb[0] + 12, sb[1] + 34, sb[2] - 8, sb[1] + 70), "Free and open source. Helped you?", 9, SUB, False, True)
            p.text((sb[0] + 12, sb[1] + 72, sb[2] - 8, sb[1] + 108), "buymeacoffee.com/ skydev1975n", 9, GOLD, True, True)
            p.text((sb[0] + 12, sb[3] - 24, sb[2] - 8, sb[3] - 6), f"v{VERSION} · by skyDev", 8, DIM)
        # footer
        p.fill((0, H - self.foot_h, W, H), SIDE)
        p.text((self.side_w + 10, H - self.foot_h, W - 20, H), "●  Safe: these fixes don't touch your personal files.", 9, SUB, vcenter=True)
        p.text((W - 420, H - self.foot_h, W - 20, H), f"WinMend {VERSION}  ·  free and open source", 9, DIM, right=True, vcenter=True)
        if st.get("why"):
            return self.paint_why(p, st)
        self.paint_home(p, st)

    def button(self, p, key, r, label, primary, hov, size=13):
        if primary:
            p.fill(r, "#5ee0b5" if hov == (key, r) else ACC)
            p.text(r, label, size, ACC_TXT, True, center=True)
        else:
            p.fill(r, "#353c47" if hov == (key, r) else CARD2)
            p.text(r, label, size, TXT, True, center=True)
        self.boxes.append((key, r))

    def paint_home(self, p, st):
        x0, x1, sm, hov = self.x0, self.x1, self.small, st.get("hover")
        busy = st["busy"]
        y = self.top_h + (18 if sm else 28)
        p.text((x0, y, x1, y + 40), "Let's fix your PC", 22 if sm else 25, TXT, True)
        y += 40 if sm else 46
        p.text((x0, y, x1, y + 24), "One click. WinMend repairs what stops Windows from starting.", 11 if sm else 12, SUB)
        y += 32 if sm else 40
        # status card (green when Windows is found, gold when it isn't)
        ch = 86 if sm else 100
        card = (x0, y, x1, y + ch)
        found = bool(st["win"])
        p.fill(card, "#1a2a25" if found else "#2a2416")
        p.frame(card, "#2b5446" if found else "#5a4620", 1)
        bw = 230 if sm else 250
        bx = (x1 - bw - 20, y + (ch - 46) // 2, x1 - 20, y + (ch - 46) // 2 + 46)
        if found:
            p.text((x0 + 22, y + 14, bx[0] - 16, y + 42), f"Windows found on drive {st['win']}:", 15 if sm else 17, ACC, True)
            p.text((x0 + 22, y + 44, bx[0] - 16, y + ch - 8), "Start with Auto-repair: it fixes most startup problems. "
                   "In Recovery, drive letters change: this is your usual C: drive.", 10 if sm else 11, TXT, False, True)
            self.button(p, "1", bx, "Auto-repair startup", True, hov, 13 if sm else 14)
        else:
            p.text((x0 + 22, y + 14, bx[0] - 16, y + 42), "Windows not found", 15 if sm else 17, GOLD, True)
            p.text((x0 + 22, y + 44, bx[0] - 16, y + ch - 8), "The drive may be locked by BitLocker. Unlock it with your recovery key, "
                   "then the fixes open up.", 10 if sm else 11, TXT, False, True)
            self.button(p, "8", bx, "Unlock BitLocker", True, hov, 13 if sm else 14)
        y += ch + 8
        note, color = st["note"]
        p.text((x0 + 2, y, x1, y + 22), note or " ", 11 if sm else 12, color, True)
        y += 26 if sm else 30
        # the fix ladder
        lh = 62 if sm else 70
        box = (x0, y, x1, y + lh)
        p.fill(box, CARD)
        p.frame(box, LINE, 1)
        p.text((x0 + 18, y + 8, x1, y + 26), "Still broken? Try the next fix, gentlest first:", 10, SUB)
        cx = x0 + 18
        for key, label in self.LADDER:
            w = 26 + 7 * len(label)
            r = (cx, y + 30, cx + w, y + lh - 8)
            self.button(p, key, r, label, False, hov, 10 if sm else 11)
            cx += w + 8
        y += lh + (12 if sm else 18)
        # what's wrong
        p.text((x0, y, x1, y + 26), "What's wrong? Click it.", 13 if sm else 15, TXT, True)
        y += 30 if sm else 36
        cols, gap = 4, 8
        bwid = (x1 - x0 - gap * (cols - 1)) // cols
        bh = 48 if sm else 50
        for i, (key, label) in enumerate(self.PROBLEMS):
            bx0 = x0 + (i % cols) * (bwid + gap)
            by0 = y + (i // cols) * (bh + gap)
            r = (bx0, by0, bx0 + bwid, by0 + bh)
            p.fill(r, "#353c47" if hov == (key, r) else CARD)
            p.text((r[0] + 16, r[1] + 4, r[2] - 10, r[3] - 4), label, 11 if sm else 12, TXT, True, True, vcenter=True)
            self.boxes.append((key, r))
        y += 2 * bh + gap + (12 if sm else 18)
        # restore point card, like the app's
        rh = 60 if sm else 70
        if y + rh < self.h - self.foot_h - 6:
            card = (x0, y, x1, y + rh)
            p.fill(card, CARD)
            p.frame(card, LINE, 1)
            p.text((x0 + 20, y + 8, x1 - 200, y + 32), "Restore point", 13 if sm else 14, TXT, True)
            p.text((x0 + 20, y + 32, x1 - 200, y + rh - 6), "Put Windows back to a save point. Your files are not touched.", 10 if sm else 11, SUB)
            self.button(p, "2", (x1 - 180, y + (rh - 40) // 2, x1 - 18, y + (rh - 40) // 2 + 40), "Go back to one", False, hov, 12)

    def paint_why(self, p, st):
        x0, x1, hov = self.x0, self.x1, st.get("hover")
        y = self.top_h + 28
        p.text((x0, y, x1, y + 40), "Why Windows didn't start", 24, TXT, True)
        y += 50
        say, items, go_label = st["why"]
        box = (x0, y, x1, min(y + 340, self.h - self.foot_h - 20))
        p.fill(box, CARD)
        p.frame(box, ACC, 1)
        yy = y + 18
        p.text((x0 + 22, yy, x1 - 22, yy + 56), say, 14, TXT, True, True)
        yy += 60
        for it in items[:6]:
            p.text((x0 + 32, yy, x1 - 22, yy + 24), "•  " + it, 11, SUB)
            yy += 24
        p.text((x0 + 22, yy + 8, x1 - 22, yy + 34), "Best next step: " + go_label, 14, ACC, True)
        by = box[3] - 64
        w1 = max(220, 11 * len(go_label) + 40)
        self.button(p, "why_go", (x0 + 22, by, x0 + 22 + w1, by + 44), go_label, True, hov, 13)
        self.button(p, "why_close", (x0 + 34 + w1, by, x0 + 154 + w1, by + 44), "Close", False, hov, 13)

    def hit(self, x, y, st=None):
        """(key, box) under the mouse, or None."""
        for key, r in reversed(self.boxes):
            if r[0] <= x < r[2] and r[1] <= y < r[3]:
                return (key, r)
        return None


class RescueWin:
    """WinMend Rescue screen with Windows' own window and drawing calls (works in Windows Recovery)."""
    def __init__(self):
        import ctypes.wintypes as wt
        self.wt = wt
        self.u = ctypes.WinDLL("user32", use_last_error=True)
        self.g = ctypes.WinDLL("gdi32", use_last_error=True)
        self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        self.proc = None
        self.st = {"win": None, "busy": None, "hover": None, "note": ("", BLUE), "why": None}
        self.why_go = None
        self.fonts = {}
        # The rescue.cmd copied with this WinMend.py first (same version, same option numbers), then the one in the startup image
        self.rescue = next((f for f in (os.path.join(os.path.dirname(APP_DIR), "rescue.cmd"),
                                        os.path.join(os.environ.get("WINDIR", r"X:\Windows"), "System32", "rescue.cmd")) if os.path.exists(f)), None)
        self.setup_api()
        self.st["win"] = RescueApp.find_win(self)

    # ----- Windows API types -----
    def setup_api(self):
        wt, u, g, k = self.wt, self.u, self.g, self.k
        LRESULT = ctypes.c_ssize_t
        self.WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)

        class WNDCLASSEXW(ctypes.Structure):
            _fields_ = [("cbSize", wt.UINT), ("style", wt.UINT), ("lpfnWndProc", self.WNDPROC), ("cbClsExtra", ctypes.c_int),
                        ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON), ("hCursor", wt.HANDLE),
                        ("hbrBackground", wt.HBRUSH), ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR), ("hIconSm", wt.HICON)]

        class PAINTSTRUCT(ctypes.Structure):
            _fields_ = [("hdc", wt.HDC), ("fErase", wt.BOOL), ("rcPaint", wt.RECT), ("fRestore", wt.BOOL),
                        ("fIncUpdate", wt.BOOL), ("rgbReserved", ctypes.c_byte * 32)]
        self.WNDCLASSEXW, self.PAINTSTRUCT = WNDCLASSEXW, PAINTSTRUCT
        sig = [
            (u.DefWindowProcW, LRESULT, [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]),
            (u.RegisterClassExW, wt.ATOM, [ctypes.POINTER(WNDCLASSEXW)]),
            (u.CreateWindowExW, wt.HWND, [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                          ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]),
            (u.ShowWindow, wt.BOOL, [wt.HWND, ctypes.c_int]),
            (u.UpdateWindow, wt.BOOL, [wt.HWND]),
            (u.GetMessageW, wt.BOOL, [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT]),
            (u.TranslateMessage, wt.BOOL, [ctypes.POINTER(wt.MSG)]),
            (u.DispatchMessageW, LRESULT, [ctypes.POINTER(wt.MSG)]),
            (u.PostQuitMessage, None, [ctypes.c_int]),
            (u.DestroyWindow, wt.BOOL, [wt.HWND]),
            (u.SetTimer, ctypes.c_size_t, [wt.HWND, ctypes.c_size_t, wt.UINT, wt.LPVOID]),
            (u.InvalidateRect, wt.BOOL, [wt.HWND, wt.LPVOID, wt.BOOL]),
            (u.BeginPaint, wt.HDC, [wt.HWND, ctypes.POINTER(PAINTSTRUCT)]),
            (u.EndPaint, wt.BOOL, [wt.HWND, ctypes.POINTER(PAINTSTRUCT)]),
            (u.GetClientRect, wt.BOOL, [wt.HWND, ctypes.POINTER(wt.RECT)]),
            (u.FillRect, ctypes.c_int, [wt.HDC, ctypes.POINTER(wt.RECT), wt.HBRUSH]),
            (u.DrawTextW, ctypes.c_int, [wt.HDC, wt.LPCWSTR, ctypes.c_int, ctypes.POINTER(wt.RECT), wt.UINT]),
            (u.GetSystemMetrics, ctypes.c_int, [ctypes.c_int]),
            (u.LoadCursorW, wt.HANDLE, [wt.HINSTANCE, wt.LPVOID]),
            (u.SetCursor, wt.HANDLE, [wt.HANDLE]),
            (u.SetForegroundWindow, wt.BOOL, [wt.HWND]),
            (g.CreateSolidBrush, wt.HBRUSH, [wt.COLORREF]),
            (g.DeleteObject, wt.BOOL, [wt.HGDIOBJ]),
            (g.SelectObject, wt.HGDIOBJ, [wt.HDC, wt.HGDIOBJ]),
            (g.SetTextColor, wt.COLORREF, [wt.HDC, wt.COLORREF]),
            (g.SetBkMode, ctypes.c_int, [wt.HDC, ctypes.c_int]),
            (g.CreateFontW, wt.HFONT, [ctypes.c_int] * 5 + [wt.DWORD] * 8 + [wt.LPCWSTR]),
            (g.CreateCompatibleDC, wt.HDC, [wt.HDC]),
            (g.CreateCompatibleBitmap, wt.HBITMAP, [wt.HDC, ctypes.c_int, ctypes.c_int]),
            (g.BitBlt, wt.BOOL, [wt.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HDC, ctypes.c_int, ctypes.c_int, wt.DWORD]),
            (g.DeleteDC, wt.BOOL, [wt.HDC]),
            (k.GetModuleHandleW, wt.HMODULE, [wt.LPCWSTR]),
        ]
        for fn, res, args in sig:
            fn.restype, fn.argtypes = res, args

    # ----- painter used by RescueLayout -----
    def fill(self, r, color):
        b = self.g.CreateSolidBrush(rgb(color))
        self.u.FillRect(self.dc, ctypes.byref(self.wt.RECT(*r)), b)
        self.g.DeleteObject(b)

    def frame(self, r, color, width=1):
        x1, y1, x2, y2 = r
        for rr in ((x1, y1, x2, y1 + width), (x1, y2 - width, x2, y2), (x1, y1, x1 + width, y2), (x2 - width, y1, x2, y2)):
            self.fill(rr, color)

    def font(self, size, bold):
        key = (size, bold)
        if key not in self.fonts:
            self.fonts[key] = self.g.CreateFontW(-int(size * 1.33), 0, 0, 0, 700 if bold else 400, 0, 0, 0, 1, 0, 0, 5, 0, "Segoe UI")
        return self.fonts[key]

    def text(self, r, s, size, color, bold=False, wrap=False, center=False, right=False, vcenter=False):
        if wrap and vcenter:   # Windows can't center wrapped text up and down: measure it, then place it
            h = self.measure(r, s, size, bold)
            x1, y1, x2, y2 = r
            top = y1 + max(0, (y2 - y1 - h) // 2)
            r = (x1, top, x2, y2)
            vcenter = False
        self.g.SelectObject(self.dc, self.font(size, bold))
        self.g.SetTextColor(self.dc, rgb(color))
        self.g.SetBkMode(self.dc, 1)  # transparent
        flags = 0x10 if wrap else 0x20  # DT_WORDBREAK or DT_SINGLELINE
        if center:
            flags |= 0x1 | 0x4  # DT_CENTER | DT_VCENTER
        elif right:
            flags |= 0x2
        if vcenter and not wrap:
            flags |= 0x4  # DT_VCENTER
        flags |= 0x800 | 0x8000  # DT_NOPREFIX | DT_END_ELLIPSIS
        self.u.DrawTextW(self.dc, s, -1, ctypes.byref(self.wt.RECT(*r)), flags)

    def measure(self, r, s, size, bold):
        self.g.SelectObject(self.dc, self.font(size, bold))
        rc = self.wt.RECT(*r)
        self.u.DrawTextW(self.dc, s, -1, ctypes.byref(rc), 0x10 | 0x400 | 0x800)  # DT_WORDBREAK | DT_CALCRECT | DT_NOPREFIX
        return rc.bottom - rc.top

    # ----- window -----
    def run(self):
        u, wt = self.u, self.wt
        self.wndproc = self.WNDPROC(self.on_msg)  # keep a reference, or Python frees it
        hinst = self.k.GetModuleHandleW(None)
        wc = self.WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(self.WNDCLASSEXW)
        wc.lpfnWndProc = self.wndproc
        wc.hInstance = hinst
        wc.hCursor = u.LoadCursorW(None, ctypes.c_void_p(32512))  # IDC_ARROW
        wc.lpszClassName = "WinMendRescue"
        if not u.RegisterClassExW(ctypes.byref(wc)):
            raise OSError(f"RegisterClassExW failed ({ctypes.get_last_error()})")
        self.hand = u.LoadCursorW(None, ctypes.c_void_p(32649))  # IDC_HAND
        self.arrow = wc.hCursor
        sw, sh = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
        self.layout = RescueLayout(sw, sh)
        self.hwnd = u.CreateWindowExW(0, "WinMendRescue", "WinMend Rescue", 0x90000000, 0, 0, sw, sh, None, None, hinst, None)  # WS_POPUP|WS_VISIBLE
        if not self.hwnd:
            raise OSError(f"CreateWindowExW failed ({ctypes.get_last_error()})")
        u.ShowWindow(self.hwnd, 5)
        u.UpdateWindow(self.hwnd)
        u.SetForegroundWindow(self.hwnd)
        u.SetTimer(self.hwnd, 1, 1000, None)
        msg = wt.MSG()
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            u.TranslateMessage(ctypes.byref(msg))
            u.DispatchMessageW(ctypes.byref(msg))

    def redraw(self):
        self.u.InvalidateRect(self.hwnd, None, False)

    def on_msg(self, hwnd, msg, wp, lp):
        try:
            if msg == 0x000F:  # WM_PAINT
                ps = self.PAINTSTRUCT()
                hdc = self.u.BeginPaint(hwnd, ctypes.byref(ps))
                w, h = self.layout.w, self.layout.h
                mem = self.g.CreateCompatibleDC(hdc)
                bmp = self.g.CreateCompatibleBitmap(hdc, w, h)
                old = self.g.SelectObject(mem, bmp)
                self.dc = mem
                self.layout.paint(self, self.st)
                self.g.BitBlt(hdc, 0, 0, w, h, mem, 0, 0, 0x00CC0020)  # SRCCOPY
                self.g.SelectObject(mem, old)
                self.g.DeleteObject(bmp)
                self.g.DeleteDC(mem)
                self.u.EndPaint(hwnd, ctypes.byref(ps))
                return 0
            if msg == 0x0014:  # WM_ERASEBKGND: drawn in WM_PAINT, no flicker
                return 1
            if msg == 0x0200:  # WM_MOUSEMOVE
                x, y = ctypes.c_short(lp & 0xFFFF).value, ctypes.c_short((lp >> 16) & 0xFFFF).value
                k = self.layout.hit(x, y, self.st)
                if k != self.st["hover"]:
                    self.st["hover"] = k
                    self.redraw()
                return 0
            if msg == 0x0020:  # WM_SETCURSOR
                self.u.SetCursor(self.hand if self.st["hover"] else self.arrow)
                return 1
            if msg == 0x0202:  # WM_LBUTTONUP
                x, y = ctypes.c_short(lp & 0xFFFF).value, ctypes.c_short((lp >> 16) & 0xFFFF).value
                k = self.layout.hit(x, y, self.st)
                if k:
                    self.click(k[0])
                    self.st["hover"] = None
                    self.redraw()
                return 0
            if msg == 0x0100 and wp == 0x1B:  # Esc = text menu
                self.close()
                return 0
            if msg == 0x0113:  # WM_TIMER
                self.poll()
                return 0
            if msg == 0x0002:  # WM_DESTROY
                self.u.PostQuitMessage(0)
                return 0
        except Exception as e:
            log(f"Rescue screen error: {e!r}")
        return self.u.DefWindowProcW(hwnd, msg, wp, lp)

    # ----- actions (same steps as the text menu) -----
    def say(self, text, color=BLUE):
        self.st["note"] = (text, color)

    def click(self, key):
        if key == "restart":
            if self.st["busy"]:
                return self.say(f"Wait until {self.st['busy']} has finished.", GOLD)
            subprocess.Popen(["wpeutil", "reboot"])
            return
        if key == "text":
            return self.close()
        if key == "why_close":
            self.st["why"] = None
            return
        if key == "why_go":
            self.st["why"] = None
            key = self.why_go
        if self.st["busy"]:
            return self.say(f"Wait: {self.st['busy']} is still running in its own window.", GOLD)
        title = next((t for k, t, *_ in RescueApp.STEPS if k == key), key)
        if key in RescueApp.NEEDS_WIN and not self.st["win"]:
            return self.say("Windows wasn't found. Click Unlock a BitLocker drive first.", GOLD)
        if key == "7":
            return self.show_why()
        if key == "2":
            exe = os.path.join(os.environ.get("WINDIR", r"X:\Windows"), "System32", "rstrui.exe")
            if os.path.exists(exe):
                return self.start([exe, f"/offline:{self.st['win']}:\\Windows=active"], "Go back in time")
            key, title = "W", "Windows Recovery menu"
            self.say("System Restore is in the Windows Recovery menu: Troubleshoot > Advanced options > System Restore.")
        if not self.rescue:
            return self.say("rescue.cmd is missing from this USB. Click Text menu, or make the stick again.", RED)
        self.start([os.environ.get("COMSPEC", "cmd.exe"), "/c", self.rescue, "run", key], title)

    def start(self, args, title):
        try:
            self.proc = subprocess.Popen(args, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        except Exception as e:
            return self.say(f"Couldn't start {title}: {e}", RED)
        self.st["busy"] = title
        self.say(f"Running: {title}. Follow the window on top. Don't turn the PC off.", GOLD)

    def poll(self):
        if self.proc is not None and self.proc.poll() is not None:
            done = self.st["busy"]
            self.proc, self.st["busy"] = None, None
            self.st["win"] = RescueApp.find_win(self)
            self.say(f"Finished: {done}. Next: Restart the PC to see if Windows starts.", ACC)
            self.u.SetForegroundWindow(self.hwnd)
            self.redraw()

    def show_why(self):
        f = f"{self.st['win']}:\\Windows\\System32\\LogFiles\\Srt\\SrtTrail.txt"
        names = {"undo": ("3", "Undo stuck updates"), "boot": ("5", "Rebuild boot files"), "sfc": ("4", "Repair system files"),
                 "disk": ("6", "Check and fix the disk"), "restore": ("2", "Go back in time"), "auto": ("1", "Auto-repair startup")}
        try:
            n, found, (say, todo) = srt_summary(read_text_any(f))
        except Exception:
            found, say, todo = [], "Windows hasn't written a repair log yet. That's normal if it never tried to repair itself.", "auto"
        self.why_go, label = names[todo]
        self.st["why"] = (say, found, label)

    def close(self):
        self.u.DestroyWindow(self.hwnd)


class PilPainter:
    """Draws RescueLayout into a picture, to check the Windows screen on any computer."""
    def __init__(self, w, h):
        from PIL import Image, ImageDraw
        self.img = Image.new("RGB", (w, h))
        self.d = ImageDraw.Draw(self.img)

    def fill(self, r, c):
        self.d.rectangle((r[0], r[1], r[2] - 1, r[3] - 1), fill=c)

    def frame(self, r, c, width=1):
        self.d.rectangle((r[0], r[1], r[2] - 1, r[3] - 1), outline=c, width=width)

    def text(self, r, s, size, color, bold=False, wrap=False, center=False, right=False, vcenter=False):
        from PIL import ImageFont
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else ""), int(size * 1.33 * 0.92))
        x1, y1, x2, y2 = r
        lines = [s]
        if wrap:
            lines, cur = [], ""
            for wd in s.split():
                t = (cur + " " + wd).strip()
                if self.d.textlength(t, font=f) > x2 - x1 and cur:
                    lines.append(cur)
                    cur = wd
                else:
                    cur = t
            lines.append(cur)
        lh = int(size * 1.33 * 1.25)
        y = y1 + ((y2 - y1 - lh * len(lines)) / 2 if (vcenter or center) else 0)
        for ln in lines:
            tw = self.d.textlength(ln, font=f)
            x = x1 + ((x2 - x1 - tw) / 2 if center else (x2 - x1 - tw if right else 0))
            yy = y
            self.d.text((x, yy), ln, font=f, fill=color)
            y += int(size * 1.33 * 1.25)


def main():
    if RESCUE:
        log(f"--- WinMend {VERSION} Rescue screen started ---")
        # On the stick: Windows' own windows (Tk crashes in Recovery, which has no taskbar). Demo: the Tk version.
        (RescueWin() if IS_WIN and not DEMO else RescueApp()).run()
        return
    # Already open (or hidden by the clock)? Show that window instead of starting a second WinMend.
    if not DEMO and tell_running_winmend():
        return
    if IS_WIN and not DEMO and not is_admin():
        if relaunch_as_admin():
            return
        r = tk.Tk()
        r.withdraw()
        messagebox.showwarning(APP, "WinMend needs administrator rights to repair Windows.\nRight-click WinMend.bat and pick 'Run as administrator'.")
        return
    if IS_WIN:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    log(f"--- WinMend {VERSION} started{' (demo)' if DEMO else ''} ---")
    WinMend().run()


if __name__ == "__main__":
    main()
