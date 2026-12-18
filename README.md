# 🛡 WinMend

**Fix Windows 11 in a few clicks.** Bad updates, broken files, PCs that won't start, BitLocker lock-outs, drives wearing out, AI you didn't ask for. No commands to type.

Free and open source. One readable Python file, so you can see exactly what it does.

## Support WinMend

WinMend is free. If it saved your PC or your files, you can help keep it going:

- ☕ [Buy me a coffee](https://buymeacoffee.com/skydev1975n)
- 💳 [Donate by card](https://square.link/u/V0XEInQx) (secure payment through Square)
- ₿ Bitcoin: `3KTYCLkBbWiJEiszsNtQheNNH8Gmxtk2LE`

The same links are always visible in the app: in the left menu, the bottom bar and the **☕ Support WinMend** button.

## Start it

1. Download the latest zip from [Releases](https://github.com/skydev1975-coder/WinMend/releases) and unzip it.
2. Double-click **WinMend.bat**.
3. Click **Yes** when Windows asks for administrator rights. Repairs need them.

No Python yet? WinMend.bat opens the free download page. Install it, tick **Add python.exe to PATH**, then double-click WinMend.bat again. The first start installs three small free add-ons (tray icon and Write watch).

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

Switch **Simple / Advanced** at the top. Advanced shows the real Windows command behind every button.

Text too small (for example on a 4K screen or a TV)? Click **A+** at the top, or press **Ctrl** and **+**. **A−** or **Ctrl** and **−** makes it smaller, and **Ctrl** and **0** goes back to 100%. WinMend remembers your choice.

The WinMend icon by the clock has quick fixes too: right-click it.

## PC won't start?

On a working PC: **Rescue USB › Make Rescue USB**, then **Add WinMend to it**.

On the broken PC: start from the USB › Troubleshoot › Command Prompt, then type `D:\rescue` (or `E:\rescue`). The WinMend Rescue menu finds Windows by itself and can:

auto-repair startup · undo stuck updates · repair system files · check the disk · rebuild boot files · show why it failed · unlock BitLocker · copy your files to the USB

## Is it safe?

- Every button uses Windows' own tools: DISM, SFC, chkdsk, bcdedit, manage-bde, PowerShell.
- A restore point is made before every big fix.
- Settings changes have Undo. Everything is written to the Repair log (`C:\ProgramData\WinMend`).
- Nothing is downloaded from strange sites. The only internet use: Windows Update, the update check on GitHub, and the update-bugs list.

**Virus scan:** [54 of 55 antivirus engines found nothing](https://www.virustotal.com/gui/file/d2bf431d08db2e822ed4d243345a9170f242ef6040d8648bc8358b3117b3194f) on VirusTotal, including Microsoft Defender, Kaspersky, ESET, Bitdefender, Malwarebytes, Norton (Symantec), Avast and AVG.

One engine, Huorong, flags it as "KillWin". That's a false alarm: it reacts to the commands a repair tool has to use, like `bcdedit` and `shutdown /r` for Safe Mode and Recovery, `chkdsk` and `manage-bde` for BitLocker. Each one only runs when you click its button. The full code is in `WinMend.py`, so you can check every line yourself.

## How it was built

Every bug found while testing on a real PC, why it happened and how it was fixed: [DEVLOG.md](DEVLOG.md). Short version: [CHANGELOG.md](CHANGELOG.md).

## Problems or ideas

[Open an issue](https://github.com/skydev1975-coder/WinMend/issues). Real problems from real PCs make WinMend better.

## License

MIT · Made by skyDev · [Anti Ripple](https://antiripple.github.io)
