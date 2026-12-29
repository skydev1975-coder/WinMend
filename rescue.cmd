@echo off
rem WinMend Rescue - fixes a PC that won't start. Runs from the Windows Recovery Command Prompt.
rem Free and open source. Made by skyDev - https://antiripple.github.io
setlocal enabledelayedexpansion
rem Background copy job started by option 8 (runs quietly while the menu shows the progress bar)
if /i "%~1"=="bgcopy" goto bgcopy
rem One option straight away, started by a button on the WinMend screen: "rescue.cmd run 1". The window closes when it's done.
set "ONE="
if /i "%~1"=="run" set "ONE=%~2"
title WinMend Rescue
color 0A
rem This menu can run from the USB stick or from inside the stick's startup image (X:).
rem It never needs to know the stick's drive letter to start; it looks for the stick and for Windows each time the menu shows.
set "USB="
set "WIN="
set "FILES="
set "LOGF=X:\WinMend_rescue_log.txt"
if defined ONE (
  call :findusb
  call :findwin
  set "c=!ONE!"
  goto pick
)

:menu
if defined ONE exit /b
call :findusb
if not defined WIN call :findwin
cls
echo.
echo   ==========================  WinMend Rescue  ==========================
echo.
echo   Your PC won't start? Pick a fix. Start with 1, or 2 if it broke after installing something.
if defined WIN (
  echo   Windows found on drive %WIN%:  drive letters change in Recovery, this is your usual C: drive.
) else (
  echo   Windows NOT found. The drive may be locked by BitLocker: pick 8 to unlock it.
  echo   If 8 shows no drives, this stick may lack this PC's disk driver. Make the stick on this PC if you can.
)
echo.
echo   [1] Auto-repair startup       Undo updates, rebuild boot, repair files. 20-40 min.
echo   [2] Go back in time           System Restore to a save point. Your files are not touched.
echo   [3] Undo stuck updates        For a PC that broke after a Windows update.
echo   [4] Repair system files       Finds and fixes damaged Windows files. 15-30 min.
echo   [5] Rebuild boot files        For "boot device not found" or a black screen at start.
echo   [6] Check and fix the disk    Fixes drive errors (chkdsk).
echo   [7] Show why it failed        Reads Windows' repair log and says what to try.
echo   [8] Unlock a BitLocker drive  Needs your 48-digit recovery key.
echo   [9] Copy my files to the USB  Saves Desktop, Documents, Pictures and more.
echo                                 To the stick, or to any other drive this PC sees.
echo   [W] Windows Recovery menu     Startup Repair, Reset, UEFI settings.
echo.
echo   [R] Restart the PC      [0] Exit to Command Prompt
echo.
echo   WinMend - free and open source  -  Support: buymeacoffee.com/skydev1975n
echo.
set "c="
set /p "c=  Type a number or letter and press Enter (Enter alone = 1): "
if not defined c set "c=1"
set "c=!c:"=!"
set "c=!c: =!"
if not defined c set "c=1"
set "c=!c:~0,1!"
:pick
if "!c!"=="0" (echo.>X:\WinMend.exit 2>nul & exit /b)
if /i "!c!"=="R" (echo. & echo   Restarting the PC... & wpeutil reboot & exit /b)
if /i "!c!"=="W" goto winre
if "!c!"=="8" goto unlock
for %%n in (1 2 3 4 5 6 7 9) do if "!c!"=="%%n" if not defined WIN (echo. & echo   Windows not found. Unlock the drive first [8]. & pause & goto menu)
if "!c!"=="1" goto auto
if "!c!"=="2" goto restore
if "!c!"=="3" goto revert
if "!c!"=="4" goto sfc
if "!c!"=="5" goto boot
if "!c!"=="6" goto disk
if "!c!"=="7" goto why
if "!c!"=="9" goto copy
goto menu

:restore
rem System Restore straight on the restore point list (no Troubleshoot screens). Falls back to Windows' Recovery menu.
if exist X:\Windows\System32\rstrui.exe (
  echo.
  echo   Opening System Restore. Pick a restore point, then Next and Finish.
  X:\Windows\System32\rstrui.exe /offline:%WIN%:\Windows=active
  goto menu
)
echo.
echo   System Restore is in the Windows Recovery menu: Troubleshoot, Advanced options, System Restore.
pause
goto winre

:auto
echo.
echo   Auto-repair: undo stuck updates, rebuild boot files, repair system files.
echo   This can take 20-40 minutes. Don't turn the PC off.
call :do_revert
call :do_boot
call :do_sfc
echo.
echo   ----------------  Auto-repair results  ----------------
echo     Undo stuck updates:   !R_REVERT!
echo     Rebuild boot files:   !R_BOOT!
echo     Repair system files:  !R_SFC!
echo.
echo   Pick R to restart and see if Windows starts.
echo   Still not starting? Pick 7 to see why, or 2 to go back in time.
pause
goto menu

:revert
call :do_revert
echo.
echo   Result: !R_REVERT!
pause
goto menu

:sfc
call :do_sfc
echo.
echo   Result: !R_SFC!
pause
goto menu

:boot
call :do_boot
echo.
echo   Result: !R_BOOT!
pause
goto menu

:disk
echo.
echo   Checking and fixing drive %WIN%: ...
echo [%date% %time%] chkdsk %WIN%: /f >> "%LOGF%" 2>nul
chkdsk %WIN%: /f
set "E=!errorlevel!"
echo.
if "!E!"=="0" (echo   Result: no problems found.) else if "!E!"=="1" (echo   Result: problems were found and fixed.) else if "!E!"=="2" (echo   Result: the disk was checked and tidied up.) else (echo   Result: chkdsk could not finish [code !E!]. The drive may be failing: copy your files first [9].)
echo [%date% %time%]    chkdsk exit !E! >> "%LOGF%" 2>nul
pause
goto menu

:why
echo.
set "SRT=%WIN%:\Windows\System32\LogFiles\Srt\SrtTrail.txt"
if exist "%SRT%" (
  echo   From Windows' Automatic Repair log. Look for "Root cause found":
  echo.
  set "HIT=0"
  for /f "delims=" %%l in ('type "%SRT%"') do (
    set "ln=%%l"
    set "show="
    if not "!ln:Root cause=!"=="!ln!" set "show=1"
    if not "!ln:Repair action=!"=="!ln!" set "show=1"
    if not "!ln:Result=!"=="!ln!" set "show=1"
    if not "!ln:Error code=!"=="!ln!" set "show=1"
    if defined show (echo   !ln!& set "HIT=1")
  )
  if "!HIT!"=="0" echo   The log has no repair results in it.
  echo.
  echo   Tip: "Boot critical file ... is corrupt"  = pick 4 or 5
  echo        "A recently serviced boot binary"    = pick 3
  echo        "Boot configuration is corrupt"       = pick 5
  echo        "Number of root causes = 0"           = nothing broken: pick 2, go back in time
) else (
  echo   No Automatic Repair log was found.
  echo   That's normal if Windows hasn't tried to repair itself yet. Try 1 first.
)
pause
goto menu

:unlock
echo.
if not exist "%WINDIR%\System32\manage-bde.exe" (
  echo   This recovery system has no BitLocker tool. Pick W, then Troubleshoot: Windows asks for the key there.
  pause
  goto menu
)
echo   Drives and their state:
set "SAW=" & set "ANYLOCK="
for /f "delims=" %%l in ('manage-bde -status 2^>nul') do (
  set "ln=%%l"
  if not "!ln:Volume =!"=="!ln!" echo   !ln!
  if not "!ln:Lock Status=!"=="!ln!" (
    echo   !ln!
    set "SAW=1"
    if "!ln:Unlocked=!"=="!ln!" if not "!ln:Locked=!"=="!ln!" set "ANYLOCK=1"
  )
)
echo.
rem Only when the status could be read (English recovery system) and no drive is locked
if defined SAW if not defined ANYLOCK (
  echo   No drive is locked, so there is nothing to unlock.
  if not defined WIN echo   Windows still wasn't found: this stick may not have this PC's disk driver.
  pause
  goto menu
)
set "L="
set /p "L=  Type the letter of the locked drive (for example C), or Enter alone to go back: "
if not defined L goto menu
set "L=!L:"=!"
set "L=!L: =!"
if not defined L goto menu
set "L=!L:~0,1!"
set "ISLOCK="
set "SAWL="
for /f "delims=" %%l in ('manage-bde -status %L%: 2^>nul') do (
  set "ln=%%l"
  if not "!ln:Lock Status=!"=="!ln!" (
    set "SAWL=1"
    if "!ln:Unlocked=!"=="!ln!" if not "!ln:Locked=!"=="!ln!" set "ISLOCK=1"
  )
)
if defined SAWL if not defined ISLOCK (
  echo.
  echo   Drive %L%: is not locked. Nothing to do.
  pause
  goto menu
)
echo.
echo   The key ID for drive !L!: is:
for /f "delims=" %%l in ('manage-bde -protectors -get %L%: -Type RecoveryPassword 2^>nul') do (
  set "ln=%%l"
  if not "!ln:ID:=!"=="!ln!" echo   !ln!
)
echo.
echo   On your phone, go to aka.ms/myrecoverykey and find the key with this ID.
set "K="
set /p "K=  Type the 48-digit recovery key (with dashes), or Enter alone to go back: "
if not defined K goto menu
set "K=!K:"=!"
set "K=!K: =!"
if not defined K goto menu
manage-bde -unlock %L%: -RecoveryPassword %K%
set "E=!errorlevel!"
if not "!E!"=="0" (
  echo.
  echo   That didn't unlock it. Check the key: 8 groups of 6 digits with dashes. Then pick 8 again.
  echo [%date% %time%] unlock !L!: failed >> "%LOGF%" 2>nul
) else (
  echo.
  echo   Drive !L!: is unlocked. The menu will look for Windows again.
  echo [%date% %time%] unlock !L!: ok >> "%LOGF%" 2>nul
  set "WIN="
)
pause
goto menu

:copy
echo.
set "TO="
if defined USB set "TO=%USB%"
if defined FILES set "TO=%FILES%"
echo   Checking how much space your files need. This can take a minute...
set /a NEED=0
for /d %%u in ("%WIN%:\Users\*") do (
  call :isuser "%%~nxu"
  if defined OKU (
    for %%f in (Desktop Documents Downloads Pictures Videos Music) do if exist "%%u\%%f" (
      call :sizemb "%%u\%%f"
      set /a NEED+=SZ
    )
    for /d %%o in ("%%u\OneDrive*") do (
      call :sizemb "%%o"
      set /a NEED+=SZ
    )
  )
)
rem Let the user pick where to save: the stick, or any other drive this PC can see (a second disk, an external drive).
:copywhere
echo.
echo   Your files need about !NEED! MB. Drives you can save to:
for %%d in (C D E F G H I J K L M N O P Q R S T U V W Y Z) do (
  if /i not "%%d:"=="%WIN%:" if exist "%%d:\" (
    call :freemb %%d:
    set "TAG="
    if /i "%%d:"=="%TO%" set "TAG=    = this WinMend stick"
    echo     %%d:   !FREETXT! free!TAG!
  )
)
echo.
set "L="
if defined TO (
  set /p "L=  Press Enter to save to %TO%, or type another drive letter and press Enter: "
) else (
  set /p "L=  Type a drive letter and press Enter, or Enter alone to go back: "
)
if defined L set "L=!L:"=!"
if defined L set "L=!L: =!"
if not defined L if not defined TO goto menu
if defined L set "TO=!L:~0,1!:"
if not exist "!TO!\" (
  echo   Drive !TO! was not found.
  set "TO="
  pause
  goto copywhere
)
:pickdest
if /i "%TO%"=="%WIN%:" (
  echo.
  echo   Drive %TO% is the PC's own Windows drive. Pick a USB drive or an external disk.
  goto nospace_list
)
call :freemb %TO%
if !NEED! GEQ !FREE! goto nospace
set "DEST=%TO%\Saved files"
set "BAD=0"
if !NEED! LSS 1 set "NEED=1"
set "CANSTOP="
if exist "%WINDIR%\System32\choice.exe" if exist "%WINDIR%\System32\taskkill.exe" set "CANSTOP=1"
echo.
echo   Your files need about !NEED! MB. Drive %TO% has !FREE! MB free.
echo   Saving Desktop, Documents, Downloads, Pictures, Videos, Music and OneDrive to drive %TO%
echo   This can take a while if there are many files. Please wait...
if defined CANSTOP (echo   To stop: press S. What is already copied stays on drive %TO%) else (echo   To stop: press Ctrl+C and answer Y. If it asks again, answer N to get back to the menu.)
echo.
del /q X:\wm_done.txt X:\wm_bad.txt X:\wm_now.txt X:\wm_stop.txt X:\wm_list.txt 2>nul
rem The copy runs in the background; this screen measures what has arrived on the stick and redraws every 2 seconds.
start "" /b cmd /c call "%~f0" bgcopy %WIN% "%DEST%"
set "SPIN=|/-\"
set "LAST="
set "FIN="
set /a T=0
:progress
set "NOW="
if exist X:\wm_now.txt set /p NOW=<X:\wm_now.txt
if defined NOW if not "!NOW!"=="!LAST!" (
  if defined LAST >>X:\wm_list.txt echo     OK   !LAST!
  set "LAST=!NOW!"
)
if exist X:\wm_done.txt goto copydone
if !T! GEQ 20 if not defined NOW (
  echo.
  echo   The copy didn't start. Try 9 again, or pick 0 and type  copyhelp  to copy by hand.
  pause
  goto menu
)
call :sizemb "%DEST%"
set /a P=SZ*100/NEED
if !P! GTR 99 set "P=99"
set /a FILL=P*30/100
set "BAR="
for /l %%i in (1,1,30) do if %%i LEQ !FILL! (set "BAR=!BAR!#") else (set "BAR=!BAR!-")
set /a S=T%%4
for %%s in (!S!) do set "SP=!SPIN:~%%s,1!"
call :copyscreen
echo   !SP! [!BAR!] !P!%%   !SZ! of !NEED! MB
echo.
if defined NOW echo   Now saving: !NOW!
set /a T+=1
if defined CANSTOP (
  choice /c SX /t 2 /d X /n >nul
  if not errorlevel 2 goto copystop
) else (
  ping -n 3 127.0.0.1 >nul 2>&1
)
goto progress

:copyscreen
cls
echo.
echo   ==================  Copy my files  ==================
echo.
echo   Saving your files to drive %TO%, about !NEED! MB in all.
if not defined FIN if defined CANSTOP (echo   To stop: press S. What is already copied stays on drive %TO%) else (echo   To stop: press Ctrl+C and answer Y. If it asks again, answer N.)
echo.
if exist X:\wm_list.txt type X:\wm_list.txt
echo.
exit /b

:copystop
echo X>X:\wm_stop.txt
echo.
echo   Stopping the copy...
for /l %%i in (1,1,15) do if not exist X:\wm_done.txt (taskkill /im robocopy.exe /f >nul 2>&1 & ping -n 2 127.0.0.1 >nul 2>&1)
del /q X:\wm_stop.txt 2>nul
echo.
echo   Stopped. What was already copied is on drive %TO%, in "Saved files".
echo [%date% %time%] copy files to %TO% stopped >> "%LOGF%" 2>nul
pause
goto menu

:copydone
set "FIN=1"
if defined LAST >>X:\wm_list.txt echo     OK   !LAST!
if exist X:\wm_bad.txt set "BAD=1"
call :sizemb "%DEST%"
call :copyscreen
echo     [##############################] 100%%   !SZ! MB saved
echo.
echo [%date% %time%] copy files to %TO% bad=!BAD! >> "%LOGF%" 2>nul
if "!BAD!"=="0" (
  echo   Done. Your files are on drive %TO%, in the folder "Saved files".
  echo   To copy other folders yourself: pick 0, then type  copyhelp
) else (
  echo   Done, but some files could not be copied. The rest are on drive %TO%, in "Saved files".
  echo   Files that live only in OneDrive's cloud can't be copied here; they are safe online.
)
pause
goto menu

:bgcopy
rem Runs in the background: %2 = Windows drive letter, %3 = where to save. Quiet; reports through files on X:.
set "WIN=%~2"
set "DEST=%~3"
for /d %%u in ("%WIN%:\Users\*") do (
  call :isuser "%%~nxu"
  if defined OKU (
    for %%f in (Desktop Documents Downloads Pictures Videos Music) do call :bsave "%%u" "%%~nxu" "%%f"
    for /d %%o in ("%%u\OneDrive*") do call :bsave "%%u" "%%~nxu" "%%~nxo"
  )
)
echo done>X:\wm_done.txt
exit /b

:bsave
if exist X:\wm_stop.txt exit /b
if not exist "%~1\%~3" exit /b
>X:\wm_now.txt echo %~2\%~3
if exist "%WINDIR%\System32\robocopy.exe" (
  robocopy "%~1\%~3" "%DEST%\%~2\%~3" /E /XJ /MT:8 /R:1 /W:1 /NFL /NDL /NP /NJH /NJS >nul 2>&1
  if errorlevel 8 echo X>X:\wm_bad.txt
) else (
  xcopy "%~1\%~3" "%DEST%\%~2\%~3\" /E /I /C /H /Y /Q >nul 2>&1
  if errorlevel 1 echo X>X:\wm_bad.txt
)
exit /b

:nospace
echo.
echo   Your files need about !NEED! MB.
echo   Drive %TO% has only !FREE! MB free, so they won't fit.
:nospace_list
echo.
echo   Plug in a bigger USB drive or an external disk and wait 10 seconds.
echo   Drives you can save to:
for %%d in (C D E F G H I J K L M N O P Q R S T U V W Y Z) do (
  if /i not "%%d:"=="%WIN%:" if exist "%%d:\" (
    call :freemb %%d:
    echo     %%d:   !FREETXT! free
  )
)
echo.
set "L="
set /p "L=  Type a drive letter and press Enter, or Enter alone to go back: "
if not defined L goto menu
set "L=!L:"=!"
set "L=!L: =!"
if not defined L goto menu
set "TO=!L:~0,1!:"
if not exist "!TO!\" (
  echo   Drive !TO! was not found.
  pause
  goto nospace_list
)
goto pickdest

:isuser
set "OKU=1"
for %%x in (Public Default "Default User" "All Users" defaultuser0 WDAGUtilityAccount) do if /i "%~1"=="%%~x" set "OKU="
exit /b

echo   Saving %~2\%~3 ...
if exist "%WINDIR%\System32\robocopy.exe" (
  robocopy "%~1\%~3" "%DEST%\%~2\%~3" /E /XJ /MT:8 /R:1 /W:1 /NFL /NDL /NP /NJH /NJS >nul 2>&1
  if errorlevel 8 set "BAD=1"
) else (
  xcopy "%~1\%~3" "%DEST%\%~2\%~3\" /E /I /C /H /Y /Q >nul 2>&1
  if errorlevel 1 set "BAD=1"
)
exit /b

:sizemb
set "B="
for /f "tokens=1-3" %%a in ('dir /s /a /-c "%~1" 2^>nul') do if /i "%%b"=="File(s)" set "B=%%c"
call :tomb
set "SZ=!MB!"
exit /b

:freemb
set "B="
for /f "tokens=1-3" %%a in ('dir /-c %1\ 2^>nul') do if /i "%%b"=="Dir(s)" set "B=%%c"
rem If the free space can't be read (for example a non-English recovery system), don't block the copy
if not defined B (set "FREE=999999999" & set "FREETXT=unknown" & exit /b)
call :tomb
set "FREE=!MB!"
set "FREETXT=!MB! MB"
exit /b

:tomb
set "MB=0"
if not defined B exit /b
if "!B:~6!"=="" exit /b
set "MB=!B:~0,-6!"
exit /b

rem ----- helpers -----
:findusb
if not defined FILES for %%d in (C D E F G H I J K L M N O P Q R S T U V W Y Z) do if not defined FILES if exist "%%d:\WinMendFiles.txt" set "FILES=%%d:"
if defined USB exit /b
set "S=%~d0"
if /i not "%S%"=="X:" if exist "%S%\rescue.cmd" set "USB=%S%"
for %%d in (C D E F G H I J K L M N O P Q R S T U V W Y Z) do if not defined USB if exist "%%d:\WinMend\WinMend.py" set "USB=%%d:"
for %%d in (C D E F G H I J K L M N O P Q R S T U V W Y Z) do if not defined USB if exist "%%d:\WinMend\WinMend.exe" set "USB=%%d:"
if defined USB set "LOGF=%USB%\WinMend_rescue_log.txt"
exit /b

:findwin
for %%d in (C D E F G H I J K L M N O P Q R S T U V W Y Z) do (
  if not defined WIN if exist "%%d:\Windows\System32\config\SYSTEM" set "WIN=%%d"
)
exit /b

:do_revert
echo.
echo   Undoing stuck updates on %WIN%: ...
echo [%date% %time%] dism revertpendingactions %WIN%: >> "%LOGF%" 2>nul
rem Recovery runs from a small memory drive, so DISM gets working space on the PC's own drive
if not exist "%WIN%:\Windows\Temp\WinMend" mkdir "%WIN%:\Windows\Temp\WinMend" 2>nul
dism /Image:%WIN%:\ /ScratchDir:%WIN%:\Windows\Temp\WinMend /Cleanup-Image /RevertPendingActions
set "E=!errorlevel!"
set "P=0"
if exist "%WIN%:\Windows\WinSxS\pending.xml" (
  ren "%WIN%:\Windows\WinSxS\pending.xml" pending.xml.winmend 2>nul
  set "P=1"
)
if "!E!"=="0" (set "R_REVERT=done") else if "!P!"=="1" (set "R_REVERT=stuck update file moved aside") else (set "R_REVERT=no stuck update found")
echo [%date% %time%]    dism exit !E! pending=!P! >> "%LOGF%" 2>nul
exit /b

:do_boot
echo.
set "BK=X:"
if defined USB set "BK=%USB%"
echo   Saving a copy of the boot list first...
bcdedit /export "%BK%\WinMend_bcd_backup" >nul 2>&1
echo   Rebuilding boot files for Windows on %WIN%: ...
echo [%date% %time%] bcdboot %WIN%:\Windows >> "%LOGF%" 2>nul
bcdboot %WIN%:\Windows
set "E=!errorlevel!"
if "!E!"=="0" (set "R_BOOT=worked") else (set "R_BOOT=did not work [code !E!]")
echo [%date% %time%]    bcdboot !R_BOOT! >> "%LOGF%" 2>nul
exit /b

:do_sfc
echo.
echo   Repairing system files on %WIN%: (15-30 minutes) ...
echo [%date% %time%] sfc offline %WIN%: >> "%LOGF%" 2>nul
sfc /scannow /offbootdir=%WIN%:\ /offwindir=%WIN%:\Windows
set "E=!errorlevel!"
if not "!E!"=="0" (set "R_SFC=finished with problems, see the lines above") else (set "R_SFC=finished")
echo [%date% %time%]    sfc !R_SFC! >> "%LOGF%" 2>nul
exit /b

:winre
if exist X:\sources\recovery\recenv.exe (
  X:\sources\recovery\recenv.exe
) else (
  echo.
  echo   The Windows Recovery menu is not on this USB.
  pause
)
goto menu
