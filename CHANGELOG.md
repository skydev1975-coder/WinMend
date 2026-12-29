# WinMend changelog

## Next version (not released yet)
- New: **WinMend .exe**, ready to run with nothing to install (64-bit, plus 32-bit for old Windows 10). It's built by GitHub from the same WinMend.py, and the Rescue USB made with it carries WinMend.exe, so no Python is needed there either.
- New: **requirements.txt**. Everything the .py version needs installs in one step (WinMend.bat does it for you).
- WinMend's files (Repair log, Undo data, backups) moved to **Documents › sky_Apps › WinMend**, copied over once from the old place. The old copy is kept.
- New: **Export** and **Import** next to the Repair log: all of WinMend's data in one .zip. Import saves a backup of your current data first.
- Every release now lists the SHA-256 fingerprint and a VirusTotal scan of each file.
- README: Zero AI also finds the Copilot app on Windows 10 (seen on a Windows 10 22H2 laptop after end of support).
- Crash log: app crashes now show the app's real name (and the part that crashed) even when Windows' crash message is missing, instead of "App crash: app". Repair app now says which app to look for.

## 1.3.1 (Dec 28, 2026)
- Remove apps: "How WinMend removes a blocked app" and the safe box (Put back) now sit at the top, above your app list, so they're not lost at the bottom.
- Zero AI now also finds the new Copilot desktop app (the 3.66 GB one in Installed apps) and **Turn off** uninstalls it quietly, with no "Are you sure?" box. If Copilot's files are already gone and its uninstaller breaks, WinMend clears the leftover entry and saves a backup of it first.
- Zero AI: Copilot now also checks for the Copilot app. If the settings are off but the app is still installed, it shows "Partly off: app still installed" instead of Off. Found while testing next to O&O ShutUp10.
- Pop-up windows (Junk files, Pick apps to remove) open in the middle of WinMend instead of the top-left corner.
- New: Junk files, with its own page in the sidebar and a card at the top of Clean up Windows. Scan shows how much space temp files, Windows Update leftovers, the update sharing cache, error reports, browser caches and the Recycle Bin take. You pick what goes. Your own files are never touched, and files in use are skipped.
- Error 0x80073701 now shows "Some system files are missing", 0x800F0984 shows "Windows' update storage is missing a file", and 0x8007025D shows "Windows setup files are damaged" (Microsoft: the install media is corrupt; redownload it). All three come from December update failures on Microsoft's forums.
- Fix updates now names the setting it found that blocks updates, in plain words (for example "automatic updates are turned off"), instead of just "Found 1".

## 1.3.0
- The Rescue USB now opens the full WinMend screen: big buttons you click with the mouse, in WinMend's dark look. It has the same layout as the WinMend app (top bar, sidebar, cards, support box) and is drawn with Windows' own windows, so it works inside Windows Recovery, which has no taskbar. Auto-repair, Go back in time (System Restore), Undo stuck updates, Repair system files, Rebuild boot files, Check the disk, Unlock BitLocker, Copy my files, and Windows' own Recovery menu.
- The text menu now matches the screen: same fixes in the same order, each with a one-line description, plus 2 Go back in time (System Restore straight on the restore point list). Restart is now R.
- Copy my files now lists every drive the PC can see (a second disk, an external drive) with its free space, and lets you pick where to save. Enter alone saves to the stick, like before.
- "Show why it failed" now reads Windows' repair log for you and says the best next step in plain words. When Windows finds nothing broken (common after installing a program or driver), it points you to Go back in time.
- Make Rescue USB copies the Python already on your PC to the stick (about 40 MB, no download), so the screen works on a PC that won't start.
- The green text menu is still there as a backup: if the screen can't open on some PC, or you click Text menu, the same fixes work with the keyboard.
- WinMend no longer starts a scan by itself when it opens. The Health check shows the Scan now button, and you decide when.
- Opening WinMend while it's already running (or hidden by the clock) now brings that window to the front right away, instead of starting a second copy and asking for administrator again.
- WinMend opens in the middle of the screen at a roomier size (1452 x 898), so everything on the Health check fits without scrolling.
- Error 0x800736B3 now shows "Windows' update files are damaged" instead of "Didn't work". Found in a real r/WindowsHelp thread; the fix that worked there was Reinstall Windows, keep my files.
- Error 0x800704CF now shows "Can't reach the network", and 0x80070306 shows "Windows hit errors during the update". Both come from December update failure reports.
- Error 0x800F0831 now shows "Windows' update storage is damaged" (Microsoft: the component store is corrupted), and 0x800F0991 shows "The update couldn't finish installing". Both hit December updates; the fix people reported for 0x800F0831 was Reinstall Windows, keep my files.

## 1.2.1 (Dec 20, 2026)
- Zero AI and Clean up Windows show clearer labels: "Off" when WinMend's lock is set, "Partly off" when only some of it is, and "Not locked" when it isn't there. Before, a feature you had already turned off in Settings or with another tool showed as "On", because WinMend can only see its own settings. Thanks to NULLKOMMA_0 on Reddit for reporting it.
- "Copy and open an AI chat" (Crash log) now opens duck.ai: private, and no account needed.

## 1.2.0 (Dec 18, 2026)
The Rescue USB, rebuilt and tested on real PCs (a Windows 11 desktop and a Windows 10 MSI laptop). Test builds of this version were called 1.1.5; they were never released.

**Make Rescue USB**
- WinMend builds the whole stick by itself, with no Windows Recovery Drive tool and no "Back up system files" question. It copies this PC's own small Windows Recovery, adds the WinMend menu to it, erases and prepares the stick (after you confirm which stick), writes the startup files, adds WinMend and checks every file. Every step shows in the Activity panel. About 5 to 10 minutes.
- Big files fit: the stick gets a 2 GB FAT32 start part (WINMEND) and the rest as NTFS (WINMEND-FILES), so saved files can be any size: videos, game files, AI models. A USB SSD works too. Sticks under 6 GB keep one FAT32 part.
- The stick opens the WinMend menu by itself on any PC. The menu is stored inside the stick's startup image, so it never has to search for the stick.
- WinMend's dark background instead of Windows' plain blue behind the menu.

**Rescue menu**
- "Copy my files" (8): checks the space first, then shows its own copy screen with a live progress bar and spinner, the folder it is saving now and an OK line for each folder done. Saves Desktop, Documents, Downloads, Pictures, Videos, Music and OneDrive. Skips Windows' system folders and shortcut loops, copies 8 files at a time, and won't save onto the PC's own Windows drive. If the files don't fit, it lists the other drives so you can pick a bigger one.
- New: type copyhelp for a short guide to copying any folder or file yourself, with your stick's drive letter already filled in.
- Auto-repair (1) ends with a short result list: what worked, what didn't, and what to try next. Every repair (2, 3, 4, 5) says in plain words whether it worked.
- "Unlock BitLocker" (7) shows whether the key worked, says "No drive is locked" when there is nothing to unlock, and accepts "C", "c" or "C:".
- "Show why it failed" (6) explains when there is no log yet.
- The menu can't vanish: if anything stops it, it opens again by itself. Only 0 leaves it, and then it says how to get back (type rescue).
- Stray spaces or wrong keys in the menu no longer break it.
- Fixed: options 6 and 7 used findstr, which Windows Recovery doesn't have.
- Fixed: "Rebuild boot files" printed bcdboot's help text instead of rebuilding.
- Fixed: "Undo stuck updates" warned that DISM's scratch space might be too small.
- Works on recovery systems in other languages: if the free space can't be read, copying still goes ahead.

**App**
- The taskbar shows the WinMend shield instead of the Python logo, and the tray icon is sharper.

## 1.1.4 (Dec 18, 2026)
- Fixed: the Rescue USB never got WinMend on it. "Make Rescue USB" only opened Windows' Recovery Drive tool, and the user had to notice a short message and click "Add WinMend to it" afterward. On the test PC that step never ran, so the stick booted to Windows' blue keyboard screen with no WinMend on it. Now one button did every step.
- "Add WinMend to it" finds the recovery stick by itself. It only asks when there is more than one or none.

## 1.1.3 (Dec 18, 2026)
- The Rescue USB opens the WinMend Rescue menu by itself. No blue screens, no Command Prompt, no typing. Start the PC from the USB, wait about a minute, pick a number.
- **Add WinMend to the USB** also sets the USB to start WinMend by itself (2 to 5 minutes). It only changes the USB, never this PC. Run it again on a USB you already made to update it.
- New in the Rescue menu: **[W] Windows Recovery menu** opens Windows' own tools (System Restore, Startup Repair).
- Not yet tested on a real PC boot. If the menu doesn't open by itself, the old way still works: Troubleshoot › Command Prompt › D:\rescue.

## 1.1.2 (Dec 18, 2026)
- Update news: "Read it anywhere" now opens a normal web page with the update-bugs list (antiripple.github.io/winmend/), with Open in browser and Copy link. Before, it gave the RSS feed link, which browsers show as code.
- The update-bugs list now works. The feed WinMend reads did not exist on the website before, so Check now never loaded any bugs.
- New on Health check, after a Windows repair has failed (0x800f081f or 0x800f0915) in the last 30 days: a short bar with **Reinstall Windows, keep my files** and **Use a Windows ISO**. Tap the i for why. It doesn't show on PCs where the repair never failed.

## 1.1.1 (Dec 17, 2026)
- The Health check button now does only what the scan found. One missing restore point shows **Make a restore point** (1 minute), not a 30-minute repair of everything. Several problems show **Fix 3 problems**, and the tip lists exactly what it will do.
- After a fix, WinMend scans again by itself, so you see right away that the problem is gone.
- New **Last fix** card: WinMend remembers what the last fix did. The first time you open it afterward (for example after a restart), it scans by itself and shows when the fix ran, how many steps worked, which ones didn't, and **Next:** what to do now ("Restart your PC", "Click Fix it", or "Nothing. Your PC is fixed.").
- The old "Fix everything" is now **Full repair (all fixes)** in All tools and the tray menu, for when the PC still acts up but the scan finds nothing.
- README: new "What WinMend changes on your PC" table (every button, the command it runs, how to undo it), "No tracking", and how to check your download's SHA-256.

## 1.1.0 (Dec 17, 2026)
- New: text size buttons (A− and A+) at the top, from 80% to 250%. Also Ctrl and +, Ctrl and −, and Ctrl and 0, plus "Bigger text" and "Smaller text" in the tray menu. WinMend remembers your choice. Great for 4K screens and TVs.
- Full grammar and wording pass on every screen, tip and message, and on the USB rescue menu.
- "1 updates", "2 drive(s)" and similar now read correctly ("1 update", "2 drives").

## 1.0.10 (Dec 17, 2026)
- Fixed: on screens with Windows scaling above 100% (like 150% or 200%), the left menu was cut off and text wrapped too early. The menu, the Activity panel and text widths now grow with your screen scale.

## 1.0.9 (Dec 17, 2026)
- Fixed: "Repair using a Windows ISO" said Done even when the repair failed. It now reports the real result.
- The ISO repair shows the ISO's version next to this PC's, and warns when the ISO is older.
- When the ISO can't fix it either, WinMend offers the last fix: "Reinstall Windows, keep my files" (Windows' own repair that keeps files, apps and settings), and explains your PC still works fine.
- Fix everything remembers this too and points straight to the reinstall instead of repeating repairs that can't work.

## 1.0.8 (Dec 17, 2026)
- Sync the clock: if time servers are blocked (some routers and VPNs do this), WinMend checks your clock against microsoft.com instead. If it's right, the step passes. If it's wrong, WinMend sets it.

## 1.0.7 (Dec 17, 2026)
- WinMend checks if a repair from earlier (DISM, file check, disk check) is still running in the background, and asks you to wait or restart instead of starting a second one that would fail.
- Reset Windows Update waits until the update service has really stopped. If Windows is busy, it says so plainly and doesn't leave things half reset.
- Sync the clock: fixed the order of steps that caused error 0x80070426.
- Fix everything also remembers repair-file failures from older WinMend versions, using the Repair log.
- Closing WinMend during a fix now explains that Windows' repair tool keeps running in the background.

## 1.0.6 (Dec 17, 2026)
- Fix everything remembers when Windows Update couldn't supply repair files. For 7 days it skips that 15-minute step and points straight to "Repair using a Windows ISO". A successful ISO repair clears this.
- Sync the clock restarts the time service, waits for it, and tries up to 3 times. If it still can't sync, it says your network may block time servers.

## 1.0.5 (Dec 17, 2026)
- Check the disk progress now updates on one line too, instead of filling the Repair log.

## 1.0.4 (Dec 17, 2026)
- Fixed: the BitLocker page couldn't read the drive's status or key (a quoting bug made the check fail).
- Sync the clock now uses Microsoft's time server and only says Done when the clock really synced.
- Buttons that open Windows Settings show "Opening…" right away, since Settings can be slow to appear.

## 1.0.3 (Dec 17, 2026)
- Exit asks first if a fix is still running, so a repair isn't stopped halfway.
- A step that was stopped early now says "Stopped before it finished" instead of a long number.
- Open folder in the Repair log opens straight away and no longer logs a false "exit 1".

## 1.0.2 (Dec 17, 2026)
- New Activity panel attached to the right side of WinMend: the fix steps and the Repair log in one place, so you see everything that happens. No more separate window.
- The window grows to make room for the panel, and Hide puts it away. Fixes keep running.
- Repair log in the left menu now opens the panel.
- Long fixes show short step rows; rest the mouse on a step to read what it does.

## 1.0.1 (Dec 17, 2026)
- Fix everything now resets Windows Update and syncs the clock before repairing the Windows image, because the repair downloads its files through Windows Update.
- Errors are shown in plain words with the real code (for example "Couldn't find clean repair files (0x800F0915)") instead of a long number.
- When Windows can't get repair files, WinMend offers "Repair using a Windows ISO" right away, and opens Microsoft's free download page if you don't have one.
- Details no longer fill up with hundreds of progress lines: DISM and SFC progress updates on one line.

## 1.0.0 (Dec 17, 2026)
- First release.
- Health check and Fix everything.
- All tools, Drive health with Write watch, Fix updates, Update news with Check for updates.
- Zero AI, Remove apps, BitLocker safety, Devices, Clean up Windows.
- Rescue USB with the WinMend Rescue menu (rescue.cmd).
- Go back in time, Crash log with Ask AI report, Boot options, Repair log.
- Simple and Advanced modes, tips on every button, tray icon with quick fixes.
- Support links always visible: Buy me a coffee, Donate by card, Bitcoin.
