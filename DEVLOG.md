# WinMend development log

How WinMend was built and tested, in order. Every problem here came from a real test run on a Windows 11 26H2 PC (build 26300.10253) on December 17, 2026. Each entry says what went wrong, why, and how it was fixed.

For the short version, see [CHANGELOG.md](CHANGELOG.md).

---

## The idea

People on Reddit (r/Windows, r/WindowsHelp, r/FuckMicrosoft) keep hitting the same Windows 11 problems: updates that fail, PCs stuck in repair loops, BitLocker lock-outs, AI features they never asked for, apps that won't uninstall. The fixes exist inside Windows, but they're hidden behind commands most people don't know.

WinMend puts those fixes behind plain buttons. Every button runs Windows' own tools (DISM, SFC, chkdsk, bcdedit, manage-bde, PowerShell), makes a restore point first, and writes everything to a Repair log.

Before any code, the whole app was designed as a clickable mockup: every screen, with tooltips and a Simple/Advanced switch. The Problem list board maps each real Reddit problem to the screen that fixes it.

---

## 1.0.0: first build

Built from the mockup: Health check, Fix everything, All tools, Drive health with Write watch, Fix updates, Update news with Check for updates, Zero AI, Remove apps, BitLocker, Devices, Clean up Windows, Rescue USB (with rescue.cmd), Go back in time, Crash log, Boot options and Repair log. Also Simple/Advanced mode, a tip on every button, a tray icon and support links on every screen.

Tested on Linux in a safe demo mode (nothing runs, every screen is checked).

## 1.0.1: first real run

**What happened**
- "Repair the Windows image" failed with **code 2148469013**.
- The details box filled with hundreds of lines like `[====63.0%====]` and `Verification 22% complete.`

**Why**
- 2148469013 is **0x800F0915**: "The repair content could not be found anywhere." DISM downloads clean parts through Windows Update, but Fix everything ran DISM *before* resetting Windows Update, so it had no working source.
- DISM and SFC redraw their progress on one line, and WinMend saved every redraw as a new line.
- The error number was shown raw, with no next step.

**Fix**
- New order: restore point, **Reset Windows Update**, sync the clock, *then* repair the image.
- Errors are shown in plain words with the hex code: "Couldn't find clean repair files (0x800F0915)".
- Progress lines replace each other instead of piling up.
- When repair files can't be found, a gold box offers **Repair using a Windows ISO** right away.

## 1.0.2: Activity panel

**Request:** see 100% of what's going on, and combine the "Fixing your PC" window with the Repair log.

**Fix:** the separate window became an **Activity panel** docked on the right side of WinMend: the steps at the top, the live Repair log below. The window grows to make room for it. Long fixes use short step rows, with the details in tooltips.

## 1.0.3: closing during a fix

**What happened:** the log showed `sfc /scannow` ending with **exit 1073807364**.

**Why:** that's 0x40010004. The system file check was stopped because WinMend was closed while it ran. "Open folder" also logged a false `exit 1`, because explorer.exe always returns 1.

**Fix**
- Exit asks first if a fix is still running.
- 0x40010004 shows as "Stopped before it finished".
- Open folder uses Windows directly and no longer logs a fake error.

## 1.0.4: BitLocker page bug and clock

**What happened**
- The BitLocker check ended with **exit 1**, so the page couldn't read the drive's status or key.
- "Sync the clock" said **Done**, but Windows had answered "The computer did not resync because no time data was available."
- "Show optional updates" was clicked 4 times in a row.

**Why**
- A quoting mistake: the script had `\"` inside it, which PowerShell can't read.
- WinMend only looked at the exit code, which was 0 even though the sync failed.
- Windows Settings takes a few seconds to open, with no sign that anything is happening.

**Fix**
- Fixed the quoting (later confirmed working: the same check now ends with exit 0).
- The clock step reads Windows' answer and only says Done if the sync really worked.
- Settings buttons show "Opening Windows Settings…" right away.

## 1.0.5: chkdsk progress

**What happened:** Check the disk filled the log with about 60 `Progress: … done` lines.

**Fix:** that progress format is now recognized too and updates on one line.

## 1.0.6: repeating a repair that can't work

**What happened:** Fix everything ran the 15-minute image repair again, and it failed again with 0x800F0915. The clock still couldn't sync.

**Why:** WinMend didn't remember that the online repair had already failed for lack of repair files. Windows also needs a few seconds after setting up the time service before it can sync.

**Fix**
- WinMend remembers a "no repair files" failure for 7 days and skips that step, pointing straight to **Repair using a Windows ISO**.
- The clock step restarts the time service, waits, and tries up to 3 times.

## 1.0.7: two repairs at once

**What happened:** Reset Windows Update failed with "could not be stopped" and "Access is denied".

**Why:** WinMend had been closed while DISM was running. Windows' repair tool keeps going in the background, so when WinMend was opened again, two repairs were running at once and Windows Update was busy. The log also showed error **0x80070426** in the clock step: the time service was configured while it was stopped.

**Fix**
- Before any repair, WinMend checks if DISM, SFC or chkdsk is still running, and asks you to wait or restart instead of starting a second one. Confirmed on the real PC: it blocked 3 attempts while the old DISM was still running.
- Reset Windows Update waits until the update service has really stopped, and says so in plain words if Windows is busy.
- Fixed the order of the clock commands.
- WinMend reads the Repair log from older versions to remember earlier failures.

## 1.0.8: time servers blocked

**What happened:** even with the right order and 3 tries, the clock never synced.

**Why:** the network blocks time servers. Some routers and VPNs do this.

**Fix:** when time servers don't answer, WinMend checks the clock against microsoft.com instead. On the test PC it was only 18 seconds off, so the step now says "Clock is correct" instead of a false failure. If the clock were wrong, WinMend would set it.

## 1.0.9: the ISO repair said Done when it failed

**What happened:** "Repair using a Windows ISO" failed with 0x800F0915 but showed **Done**.

**Why**
- The script's last command was "unmount the ISO", which worked, and WinMend read that result instead of DISM's.
- The ISO from Microsoft is build **26300.9457**, and the PC is **26300.10253**. The damaged parts came from monthly updates installed after the ISO was made, so the ISO doesn't have them. Microsoft only offers the 9457 ISO for download.

**Fix**
- The ISO repair reports DISM's real result.
- It shows the ISO's version next to the PC's and warns when the ISO is older.
- When the ISO can't fix it either, WinMend offers the last fix: **Reinstall Windows, keep my files** (Settings › Recovery › Fix problems using Windows Update). It keeps files, apps and settings.

**Result on the test PC:** Windows downloaded "Windows 11, version 26H2 (repair version)" and reinstalled on top, keeping all files.

## 1.0.10: high-DPI screens

**What happened:** on a screen with Windows scaling above 100%, the left menu was cut off ("Health c", "Drive hea") and text wrapped too early.

**Why:** Windows made the text bigger, but the menu width, panel width and text-wrap widths were fixed pixel numbers.

**Fix:** WinMend measures the screen's scale at start and grows every fixed size to match. Tested on a simulated 150% screen.

## 1.1.0: text size and grammar

**Request:** text is hard to read on a 4K 60-inch TV at 3840×2160. Add a way to make it bigger, and check the grammar everywhere.

**Fix**
- **A− / A+** buttons at the top (80% to 250%), Ctrl and + / − / 0, and "Bigger text" / "Smaller text" in the tray. WinMend remembers the size. Tested on a simulated 4K screen at 100%, 200% and 250%.
- Full grammar pass on about 680 lines of text: plurals ("1 update", not "1 update(s)"), clumsy wording, one word for one thing ("restore point" everywhere), US spelling. The same pass covered the USB rescue menu and the README.

## 1.1.1: one button, the right fix

**What happened:** after "Fix problems using Windows Update", the scan found one problem: "No restore points" (Windows deletes them when it reinstalls itself). The big button said **Fix everything**, and so did the tester. But the right move was a 1-minute restore point, and Fix everything would have run a 30-minute repair of a PC that was already fixed.

**Why:** the button always ran all 8 repairs, whatever the scan found. A user reads "1 problem found" and "Fix everything" and expects it to fix that 1 problem.

**Fix**
- The button matches what was found: **Make a restore point**, **Fix it**, **Fix 3 problems** or **Open Drive health**. Its tip lists exactly what it will do and how long it takes.
- When the fix finishes, WinMend scans again by itself, so the next thing the user sees is the result ("Your PC looks healthy").
- **Last fix** card: the tester asked for WinMend to remember the last run and say what to do after it. WinMend now saves each fix's result (time, steps that worked, steps that didn't, restart needed). On the first start after a fix it scans by itself and shows that summary with one **Next:** line, worked out from the new scan: restart, the next button to click, "Reinstall Windows, keep my files" when the image repair failed, or "Nothing. Your PC is fixed."
- Running every repair is still there as **Full repair (all fixes)** in All tools and the tray menu.

## 1.1.2: the bug list that never loaded

**What happened:** Update news showed "Click Check now to load the list" even after Check now, and the feed link said Page Not Found.

**Why:** WinMend pointed to antiripple.github.io/winmend/feed.xml since 1.0.0, but that file was never put on the website. The app also handed people the RSS link, which a browser shows as raw code.

**Fix**
- The feed now exists on the website, with the current Windows 11 update bugs in plain words, from Microsoft's known-issues list. Every WinMend version reads it, no update needed.
- A normal web page with the same list: antiripple.github.io/winmend/. "Read it anywhere" now opens that page.
- A "Windows repair failed" bar on Health check with the fix that works (reinstall Windows, keep my files). It only shows after WinMend has really seen that failure, so healthy PCs don't get a scary message.

## 1.1.3: the Rescue USB starts WinMend by itself

**What happened:** starting a PC from the Rescue USB led to "Choose your keyboard layout", then Troubleshoot, then Command Prompt, then typing a drive letter. Too many steps for someone whose PC won't start.

**Fix:** "Add WinMend to the USB" now also edits the USB's own startup image (`sources\boot.wim`) with Windows' DISM tool. It adds a small start file that finds the WinMend Rescue menu on the USB and opens it. The original start file is kept as a backup, and if anything fails, the image is left unchanged. Only the USB is changed, never the PC. The menu has a new **W** option for Windows' own Recovery tools.

**Tested:** the app and the USB step in demo mode, and the start files against a fake DISM. Not yet tested on a real boot.

## 1.1.4: the Rescue USB that had no WinMend on it

**What happened:** the tester booted the Rescue USB on a desktop and a laptop. Both showed Windows' blue "Choose your keyboard layout" screen. In the USB's Command Prompt, `dir` showed only `EFI` and `sources`: no `rescue.cmd`, no `WinMend` folder.

**Why:** the Repair log showed "Make Rescue USB" started Windows' Recovery Drive tool 6 times, but "Add WinMend to the USB" never ran. The button only opened Windows' tool and showed a short message to click a second link afterward. Easy to miss, and nothing checked it.

**Fix:** one button does the whole job, shown step by step in the Activity panel: Windows makes the stick, WinMend waits until the tool is closed, finds the stick by itself (a USB drive with `EFI` and `sources\boot.wim`), copies itself, checks the files are there, and sets the stick to open WinMend by itself. If no stick is found, it says so.

**First real boot (MSI GF65 laptop):**
- The startup change worked: a "WinMend Rescue" window opened by itself. But it said "WinMend Rescue was not found on the USB" and opened Windows Recovery. In the Command Prompt, `D:\` had `rescue.cmd` and `WinMend` right there. The stick simply didn't have its drive letter yet when WinMend looked. Fix: keep looking for about 40 seconds.
- Started by hand, Auto-repair ran. "Rebuild boot files" printed bcdboot's help text: `/f ALL` only works together with `/s`. Fix: plain `bcdboot <drive>:\Windows`, which uses the PC's own boot partition, with a clear "worked / didn't work" line.
- The system file repair on the laptop found corrupt files and repaired them.

**Second real boot (desktop and MSI laptop):** the desktop opened the menu by itself. The MSI didn't: its USB stick gets a drive letter later than the desktop's, so the search failed and the fallback opened Windows' blue keyboard screen, which looked like WinMend "lost" to Windows. Waiting longer only moves the problem. The real fix doesn't depend on the hardware: the menu (`rescue.cmd`) now lives inside the stick's startup image (`X:\Windows\System32`), so it always starts. It looks for the stick only for saving the log and copying files, and checks again every time the menu shows. Windows Recovery opens only when you pick W.

**No more backup question:** Windows' Recovery Drive tool always asks to "Back up system files" (about 30 GB), and has no switch to skip it. That confuses people, since WinMend itself is tiny. So WinMend now builds the stick itself, the same way Windows' own install sticks are built: copy this PC's Windows Recovery image (`winre.wim`), put the WinMend menu inside it, format the stick as FAT32, copy this PC's signed boot files (`bootmgfw.efi` as `EFI\Boot\bootx64.efi`, `boot.sdi`) and write a boot list (`BCD`) that starts the image from memory. Only USB disks are listed, never the Windows disk, and it asks before erasing.

**Confirmed on real PCs:** the stick built by 1.2.0 (tested as 1.1.5) opened the WinMend Rescue menu by itself on both the desktop and the MSI GF65 laptop, with no blue screens and no typing. The system file repair ran from it and finished.

The same test found one more bug: option 7 (Unlock a BitLocker drive) stopped with "'findstr' is not recognized". Windows Recovery is a smaller Windows without findstr. Options 6 and 7 now pick out the lines they need with cmd itself, and option 8 falls back to xcopy if robocopy is missing.

Auto-repair on the MSI (which runs Windows 10, build 19045): "Rebuild boot files" now works ("Boot files successfully created"). DISM warned that its scratch space might be too small, because Recovery runs from a small memory drive. Fix: `/ScratchDir` on the PC's own drive.

When option 7 hit the findstr error, the whole menu ended and left a bare `X:\Windows\System32>` prompt. A normal user would be lost there. Fix: the menu now runs in its own process, and the start file reopens it whenever it stops. Only option 0 leaves it on purpose.

---

## 1.2.0: the Rescue USB that really works
Tested as 1.1.5 through many builds on a Windows 11 desktop and a Windows 10 MSI laptop, then released as 1.2.0. The notes below cover what went wrong on the way.

## What the test PC taught us

1. **Order matters.** Reset Windows Update before repairing the image, because the repair downloads through it.
2. **Exit codes lie.** Read what Windows actually says (clock sync, ISO repair), not just the last command's code.
3. **Closing the app doesn't stop Windows' tools.** Check for leftover repairs before starting new ones.
4. **Don't repeat what can't work.** Remember failures and point to the next fix.
5. **An ISO must be as new as the PC** to repair parts from monthly updates. If it isn't, "Fix problems using Windows Update" is the fix that works.
6. **Test on real screens.** High-DPI and TV setups need scaled sizes and a text size control.
7. **One button should mean one clear thing.** The button must say what it will do, and do only what the user needs. After a fix, show the result.
8. **Ship what the app links to.** A link in the app is part of the app. Check it works before release.
9. **Don't make the user remember step two.** If a job needs two steps, the button does both and checks the result.

### Rescue USB with NTFS for big files
PC startup firmware (UEFI) only reads FAT32, and FAT32 can't hold a file over 4 GB. So the stick is split: a 2 GB FAT32 part that starts the PC, and the rest as NTFS for saved files. A marker file `WinMendFiles.txt` tells rescue.cmd which drive is the files part, since letters change in Recovery. Sticks under 6 GB keep one FAT32 part.

### Rescue menu hardening (line-by-line review)
- Exit codes: DISM and manage-bde return negative numbers on failure, so `if errorlevel 1` misses them. Every result is now saved with `set E=!errorlevel!` and compared to 0.
- chkdsk exit 2 means "cleaned up", not failure.
- After unlocking BitLocker, the menu used to clear the screen at once, hiding whether the key worked. Now it pauses with a plain result.
- robocopy follows old "My Music"-style shortcut folders (junctions) inside Documents; `/XJ` skips them.
- OneDrive often holds the real Desktop and Documents; OneDrive* folders are now saved too.
- `dir` text is English-only ("File(s)", "Dir(s)"). If it can't be read, the free space shows as unknown and the copy isn't blocked.
- Menu input is trimmed to one character, with quotes and spaces removed, so stray input can't break the `if` lines.

### Progress bar in the Rescue copy
robocopy can't report progress to a batch script while it runs. So option 8 starts the copy in the background (`start /b cmd /c call rescue.cmd bgcopy ...`), and the menu measures the saved size on the stick every ~2 seconds with `dir /s`, against the total from the space check. First version redrew the bar on one line with a carriage return (`copy /Z` trick + `set /p`). On the real Recovery console it overlapped the folder lines (set /p strips the leading spaces meant to clear the line). Now the copy screen is cleared and redrawn every 2 seconds instead: header, OK list, bar, current folder. Tested: choice.exe or taskkill.exe is missing in this Windows Recovery, so stopping falls back to Ctrl+C. The background job reports the current folder, errors and "done" through small files on X:. Stop = S key (`choice` with a 2 s timeout), then `taskkill robocopy`. If choice or taskkill is missing, it falls back to Ctrl+C. Redirects are written as `>file echo text` so folder names ending in a digit can't be read as a handle number.
