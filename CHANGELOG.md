# WinMend changelog

## 1.1.5 (Dec 18, 2026)
- **Make Rescue USB** builds the whole stick by itself, with no Windows Recovery Drive tool and no "Back up system files" question. It copies this PC's own small Windows Recovery, adds the WinMend menu to it, erases and prepares the stick (after you confirm which stick), writes the startup files, adds WinMend and checks every file. Every step and every copied file shows in the Activity panel. About 5 to 10 minutes; an 8 GB stick is enough. Windows' own tool is still there as a link.
- The stick opens WinMend on any PC (tested on a desktop and an MSI laptop): the WinMend menu is stored inside the stick's startup image, so it never has to search for the stick. On an MSI laptop the search failed and Windows' blue keyboard screen took over. Windows Recovery now only opens when you pick W.
- Fixed: "Rebuild boot files" in the Rescue menu printed bcdboot's help text instead of rebuilding (wrong options). It now runs `bcdboot <Windows>\Windows` and says if it worked.
- "Copy my files to this USB" (8) checks the space first. If your files don't fit on the stick, it says how much they need, lists the other drives with their free space, and lets you pick a bigger USB drive or an external disk.
- While option 8 copies, the screen says how to stop it (Ctrl+C, then Y) and that what is already copied stays saved.
- "Copy my files to this USB" (8) is quiet now: one line per folder ("Saving sky\Documents ...") and one Done line, instead of pages of copy-tool reports. It also skips Windows' empty system folders (Public, Default).
- Fixed: the dark background only reached one of the two background files (Windows protects winre.jpg inside the image). WinMend now takes ownership of it first, the same way you would by hand.
- "Copy my files" (8) shows its own copy screen with a live progress bar and spinner ([#########-----] 42%   12450 of 29681 MB), the folder it is saving now, and an OK line for each folder that is done. Press S to stop (Ctrl+C if this recovery system has no choice tool).
- New on the Rescue USB: type  copyhelp  for a short guide to copying any folder or file yourself with robocopy. It shows your stick's drive letter in ready-to-use examples.
- Rescue menu checked line by line and made sturdier:
  - Auto-repair (1) ends with a short result list: what worked and what didn't, and what to try next.
  - Every repair (2, 3, 4, 5) now says in plain words whether it worked.
  - "Copy my files" (8) also saves Downloads, Videos, Music and OneDrive, skips Windows' own system folders and shortcut loops, copies faster (8 files at a time), and won't save onto the PC's own Windows drive.
  - "Unlock BitLocker" (7) says "No drive is locked" when there is nothing to unlock, and "Drive C: is not locked" if you pick an unlocked drive, instead of asking for a key you don't need.
  - "Unlock BitLocker" (7) shows whether the key worked instead of jumping back to the menu, and accepts "C:" or "c" as the letter.
  - "Show why it failed" (6) explains when there is no log yet.
  - Typing extra spaces or a wrong key in the menu no longer breaks it.
  - Works on recovery systems in other languages: if the free space can't be read, copying still goes ahead.
- Rescue USB holds big files: the stick now has a 2 GB FAT32 start part (WINMEND) and the rest as NTFS (WINMEND-FILES), so "Copy my files" saves files of any size (videos, game files, AI models). A USB SSD works too.
- The Rescue menu can't vanish anymore: if anything in it stops, it opens again by itself. Only 0 (Exit to Command Prompt) leaves the menu, and then it says how to get back (type rescue).
- Fixed: "Unlock a BitLocker drive" (7) and "Show why it failed" (6) in the Rescue menu used findstr, which Windows Recovery doesn't have. They now filter the text themselves. "Copy my files" uses xcopy if robocopy is missing.
- Rescue menu: "Undo stuck updates" gives DISM working space on the PC's own drive, so it no longer warns that "the scratch directory size might be insufficient".
- The Rescue USB shows WinMend's dark background behind the menu instead of Windows' plain blue. (The short "Loading files..." screen before it belongs to the PC's startup and can't be recolored.)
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
