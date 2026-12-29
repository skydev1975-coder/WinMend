# 🛡 WinMend

**[⬇ Download WinMend 1.3.2 (.exe)](https://github.com/skydev1975-coder/WinMend/releases/latest/download/WinMend1.3.2.exe)** · ready to run, nothing to install. Just double-click it.

**[⬇ Download WinMend 1.3.2 (.py zip)](https://github.com/skydev1975-coder/WinMend/releases/latest/download/WinMend1.3.2.zip)** · the readable code. Unzip it, then double-click `WinMend.bat`.

Not sure which? Take the **.exe**. Pick the **.py zip** if you'd rather read every line before you run it. Old 32-bit Windows 10? Use [WinMend1.3.2-32bit.exe](https://github.com/skydev1975-coder/WinMend/releases/latest/download/WinMend1.3.2-32bit.exe).

**Fix Windows 11 in a few clicks.** Bad updates, broken files, PCs that won't start, BitLocker lock-outs, drives wearing out, AI you didn't ask for. No commands to type.

Free and open source. One readable Python file, so you can see exactly what it does. The .exe is built from that same file by GitHub, not on anyone's PC.

> **Windows won't start? Your files are probably still there.**
>
> Most PCs that won't start have a bad update, broken startup files or damaged system files. The drive itself is fine. The WinMend Rescue USB starts the PC from the stick instead of Windows, finds your drive, and saves your Desktop, Documents, Downloads, Pictures, Videos, Music and OneDrive to the stick, **before** you try any repair. Files of any size fit, even big videos and AI models.
>
> It can't save them if the drive is locked by BitLocker and you don't have the key (option 8 unlocks it if you do), if the drive is physically dying, if the PC's disk needs a driver the stick doesn't have (making the stick on the same PC model avoids this), or if OneDrive files are online-only (those are safe in the cloud).
>
> **Tip:** make the Rescue USB today, while your PC works. See [PC won't start?](#pc-wont-start)

## Support WinMend

WinMend is free. If it saved your PC or your files, you can help keep it going:

- ☕ [Buy me a coffee](https://buymeacoffee.com/skydev1975n)
- 💳 [Donate by card](https://square.link/u/V0XEInQx) (secure payment through Square)
- ₿ Bitcoin: `3KTYCLkBbWiJEiszsNtQheNNH8Gmxtk2LE`

The same links are always visible in the app: in the left menu, the bottom bar and the **☕ Support WinMend** button.

## Start it

**With the .exe:** double-click **WinMend1.3.2.exe**, then click **Yes** when Windows asks for administrator rights. Repairs need them. That's it.

**With the .py zip:**
1. Unzip it.
2. Double-click **WinMend.bat**.
3. Click **Yes** when Windows asks for administrator rights.

No Python yet? WinMend.bat opens the free download page. Install it, tick **Add python.exe to PATH**, then double-click WinMend.bat again. The first start installs everything else by itself, in one step, from `requirements.txt` (three small free add-ons for the tray icon and Write watch). Doing it by hand? `pip install -r requirements.txt` is all it takes.

## What it does

| Screen | What you get |
|---|---|
| Health check | One scan, then one button that fixes only what it found (for example **Make a restore point** or **Fix 3 problems**), then it scans again so you see the result. After a fix (even after a restart), a **Last fix** card says what was done and what to do next. **Full repair** in All tools runs every fix |
| All tools | Every single fix, with a tip on each one |
| Drive health | Health, life used and temperature of every SSD, NVMe and hard drive. **Write watch** catches drivers that wear out your SSD |
| Fix updates | Reset Windows Update, pause, undo the last big update, and remove leftover settings from tweak tools that block updates |
| Update news | **Check for updates**: Windows, WinMend and a list of known update bugs in plain words |
| Zero AI | Turns off Copilot, Recall, Click to Do and AI in Settings, Notepad, Paint and Edge. Undo for all |
| Remove apps | Removes apps even when Windows blocks the uninstaller. Removed apps can be put back |
| BitLocker | Save or print your recovery key, pause before BIOS updates, turn it off, stop Windows turning it on by itself |
| Devices | Printer, sound, Bluetooth and Wi-Fi fixes, plus Microsoft's emergency fixes |
| Clean up Windows | Ads, web results in search, OneDrive nags, junk apps, startup apps, local account. Undo for all |
| Rescue USB | For a PC that won't start (see below) |
| Go back in time | Your restore points with plain dates. One click to go back. Make one any time |
| Crash log | Blue screens and crashes in plain words, and a clean report to paste into an AI chat |
| Boot options | Restart into Safe Mode, Recovery, BIOS and more with one click. Goes back to normal by itself |
| Activity panel | Opens beside WinMend during every fix, with each step, live details and the Repair log with the exact commands |

**Copilot shows up on Windows 10 too.** On our Windows 10 22H2 test laptop, after Windows 10's end of support, WinMend's Zero AI found the Copilot app installed. Zero AI shows it as **Partly off: app still installed**, and **Turn off** removes it. Zero AI works on Windows 10 and 11.

Switch **Simple / Advanced** at the top. Advanced shows the real Windows command behind every button.

Text too small (for example on a 4K screen or a TV)? Click **A+** at the top, or press **Ctrl** and **+**. **A−** or **Ctrl** and **−** makes it smaller, and **Ctrl** and **0** goes back to 100%. WinMend remembers your choice.

The WinMend icon by the clock has quick fixes too: right-click it.

## PC won't start?

**On a working PC**, WinMend builds the Rescue USB by itself and shows every step:

![Make Rescue USB in WinMend: 6 of 6 steps worked](screenshots/winmend-rescue-usb.png)

**On the broken PC**, the stick opens the WinMend Rescue screen by itself, with mouse and buttons (real photos from a test laptop):

![WinMend Rescue screen inside Windows Recovery](screenshots/rescue-screen.jpg)

If a PC can't show the screen, the same fixes open as a text menu:

![WinMend Rescue text menu after starting from the USB](screenshots/rescue-menu.jpg)

Copy my files lists every drive the PC can see. Here an external SSD (F: and G:) showed up right after being plugged in:

![Copy my files: pick the stick or any other drive, with free space shown](screenshots/rescue-save-to-any-drive.jpg)

![Copy my files: 29.7 GB saved to the USB with a progress bar, 100% done](screenshots/rescue-copy-done.jpg)

On a working PC: plug in a USB stick (8 GB or bigger) or a USB SSD, and click **Rescue USB › Make Rescue USB**. WinMend builds the stick by itself in 5 to 10 minutes and shows every step.

> **Big files fit.** Many PCs now hold huge files: videos, game files, virtual machines and AI models that are often 10 GB to 100 GB each. Most rescue sticks are FAT32, which can't hold any file over 4 GB. WinMend splits the stick in two:
>
> - **WINMEND** (2 GB, FAT32) starts the PC. Every PC can start from FAT32, whatever the brand.
> - **WINMEND-FILES** (the rest, NTFS) is where "Copy my files" saves. Any file size fits.
>
> Use a USB SSD and the whole SSD (minus 2 GB) is room for your files. Before copying, WinMend checks the space. If your files don't fit, it says how much they need and lets you pick a bigger drive.

> **Save to any drive, not just the stick.** Copy my files lists every drive the PC can see, with its free space: the WinMend stick, a second internal disk, or an external SSD or hard drive. Press Enter to save to the stick, or type another drive's letter.
> Tested on a real laptop: an external SSD plugged into the USB-C port while WinMend Rescue was already running showed up right away (as F: and G:, its two parts). Just reopen Copy my files, no restart needed.
> The PC's own Windows drive (usually C:) is left off the list on purpose: it's the drive you're rescuing files from, so saving back onto it wouldn't protect them.

On the broken PC: start from the USB (tap the boot menu key, often F12, F11, Esc or F9, and pick the USB). After about a minute, the WinMend Rescue screen opens by itself: big buttons you click with the mouse. (If a PC can't show it, the same fixes open as a text menu.) It finds Windows by itself and can:

auto-repair startup · go back in time (System Restore) · undo stuck updates · repair system files · check the disk · rebuild boot files · show why it failed · unlock BitLocker · copy your files to the USB or to any other drive the PC can see (Desktop, Documents, Downloads, Pictures, Videos, Music, OneDrive) · open Windows' own Recovery menu (W)

Want to copy a folder that option 9 doesn't cover? Pick 0, then type `copyhelp`. It shows a short guide with ready-to-use robocopy examples for your stick.

If the menu doesn't open by itself (a USB made with an older WinMend): Troubleshoot › Command Prompt, then type `D:\rescue` (or `E:\rescue`).

## Is it safe?

- Every button uses Windows' own tools: DISM, SFC, chkdsk, bcdedit, manage-bde, PowerShell.
- A restore point is made before every big fix.
- Settings changes have Undo. Everything is written to the Repair log.
- All of WinMend's files (Repair log, Undo data, backups) are in **Documents › sky_Apps › WinMend**, easy to find and back up. **Export** and **Import** (next to the Repair log) put them all in one .zip, for example to move them to a new PC. Removed apps waiting in the safe box stay in `C:\ProgramData\WinMend\Removed apps`, because they are whole app folders.
- Nothing is downloaded from strange sites. The only internet use: Windows Update, the update check on GitHub, and the update-bugs list.

**Virus scan (WinMend 1.3.1):** [60 of 61 antivirus engines found nothing](https://www.virustotal.com/gui/file/e0912e98cda97c99dc6cba0677a063a5e366a7f8f99f72b8cfad6eae51c5442b) on VirusTotal, including Microsoft, Kaspersky, Malwarebytes, McAfee, Symantec, Sophos, Avast and AVG.

One engine, Huorong, flags it as "KillWin". That's a false alarm: it reacts to the commands a repair tool has to use, like `bcdedit` and `shutdown /r` for Safe Mode and Recovery, `chkdsk` and `manage-bde` for BitLocker. Each one only runs when you click its button. The full code is in `WinMend.py`, so you can check every line yourself.

**About the .exe:** an .exe made from Python sometimes gets a false alarm from a few antivirus engines, because some bad programs are packed the same way. It's the same WinMend.py inside. Every release lists the SHA-256 fingerprint and a VirusTotal scan of each file, so you can check yours is the original. If you'd rather not trust an .exe, take the .py zip.

## What WinMend changes on your PC

Nothing runs until you click a button. Every command below is written to the Repair log (`Documents\sky_Apps\WinMend\Repair log.txt`) with its full output.

| Button | What it runs | How to undo |
|---|---|---|
| Make a restore point | `Checkpoint-Computer` (turns System Restore on for C: if it was off, and allows more than one restore point a day) | Delete it in System Protection |
| Repair the Windows image | `DISM /Online /Cleanup-Image /RestoreHealth` | Nothing to undo: it only replaces damaged Windows parts |
| Check system files | `sfc /scannow` | Nothing to undo: it only replaces damaged Windows files |
| Reset Windows Update | Stops the update services, renames `SoftwareDistribution` and `catroot2` to `.old` (deleting older `.old` copies first), starts the services again | Windows rebuilds both folders by itself |
| Sync the clock | `w32tm /resync` with time.windows.com, or sets the time from microsoft.com if time servers are blocked | Settings > Time and language |
| Free up space | `DISM /StartComponentCleanup` and deletes temp files | Nothing to undo: temp files only |
| Check the disk | `chkdsk C: /scan` (fix: `chkdsk C: /f /r` on the next restart) | Nothing to undo |
| Undo last update | `Remove-WindowsPackage` for the newest cumulative update | Install it again from Windows Update |
| Pause updates | Sets the pause dates Windows Settings uses | Resume updates button |
| Zero AI | Sets Microsoft's own policy values for Copilot, Recall, Click to Do and AI in apps; removes the Copilot app | Undo settings button (old values are saved in `undo.json`) |
| BitLocker: stop auto-encryption | `PreventDeviceEncryption = 1` | Undo settings button |
| Safe Mode, Basic display, Startup menu | `bcdedit` plus a one-time RunOnce entry that switches it back after one restart | Automatic, or Cancel restart in the tray |
| Make Rescue USB | Asks which USB stick, then erases it, makes a 2 GB FAT32 start part (WINMEND) and an NTFS part for your files (WINMEND-FILES), copies this PC's Windows Recovery (turning Recovery off and on for a moment with `reagentc` so the file can be copied), this PC's boot files, and writes a boot list with `bcdedit /store` on the stick only | Format the stick again |
| Add WinMend to the USB | Copies WinMend to the USB, then edits only the USB's startup image (`sources\boot.wim`) with `dism` so it opens the WinMend menu. The old start file is kept as `winpeshl.winmend-backup.ini` | Make the USB again with Windows' Recovery Drive tool |
| Windows Recovery, BIOS | `reagentc /enable`, `shutdown /r /o` or `/fw` | Nothing to undo: a normal restart |
| Network, printer, sound, Bluetooth fixes | `netsh winsock reset`, clears the print queue, restarts the service | Nothing to undo: services restart normally |
| Turn off the old disc driver | `sc config PxHlpa64 start= disabled` (Microsoft known issue) | `sc config PxHlpa64 start= system` |

## No tracking

WinMend collects nothing and sends nothing. No account, no ads, no analytics. It connects to only three places:

- Windows Update, through Windows' own tools, when you run an update fix
- api.github.com, to check for a newer WinMend version
- antiripple.github.io, for the update-bugs list (also readable at https://antiripple.github.io/winmend/)

Buttons that open a web page (Microsoft's download page, driver pages, your BitLocker key page) open it in your own browser.

## Check your download

Each release lists the SHA-256 fingerprint of its zip. To check yours, open PowerShell in your Downloads folder and run:

```
Get-FileHash WinMend1.1.1.zip
```

The number must match the one on the release page. If it doesn't, don't run it and download it again from GitHub.

## How it was built

Every bug found while testing on a real PC, why it happened and how it was fixed: [DEVLOG.md](DEVLOG.md). Short version: [CHANGELOG.md](CHANGELOG.md).

## Problems or ideas

[Open an issue](https://github.com/skydev1975-coder/WinMend/issues). Real problems from real PCs make WinMend better.

## License

MIT · Made by skyDev · [Anti Ripple](https://antiripple.github.io)

**[Get more apps on App Hub](https://antiripple.github.io/hub/)**
