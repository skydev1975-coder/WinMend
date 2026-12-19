@echo off
rem WinMend Rescue - fixes a PC that won't start. Runs from the Windows Recovery Command Prompt.
rem Free and open source. Made by skyDev - https://antiripple.github.io
setlocal enabledelayedexpansion
title WinMend Rescue
color 0A
rem This menu can run from the USB stick or from inside the stick's startup image (X:).
rem It never needs to know the stick's drive letter to start; it looks for the stick and for Windows each time the menu shows.
set "USB="
set "WIN="

:menu
call :findusb
if not defined WIN call :findwin
cls
echo.
echo   ==================  WinMend Rescue  ==================
echo.
if defined WIN (
  echo   Windows found on drive %WIN%:
  echo   In Recovery, drive letters change, so %WIN%: may be your usual C: drive.
) else (
  echo   Windows NOT found. The drive may be locked by BitLocker.
  echo   Pick 7 to unlock it.
)
echo.
echo   [1] Auto-repair startup  (recommended: runs 2, 5 and 3)
echo   [2] Undo stuck updates
echo   [3] Repair system files
echo   [4] Check and fix the disk
echo   [5] Rebuild boot files
echo   [6] Show why it failed
echo   [7] Unlock a BitLocker drive
echo   [8] Copy my files to this USB
echo   [9] Restart the PC
echo   [W] Windows Recovery menu  (System Restore, Startup Repair)
echo   [0] Exit to Command Prompt
echo.
echo   Support WinMend:  buymeacoffee.com/skydev1975n
echo.
set "c="
set /p "c=  Type a number and press Enter (Enter alone = 1): "
if "%c%"=="" set "c=1"
if "%c%"=="0" (echo.>X:\WinMend.exit 2>nul & exit /b)
if "%c%"=="9" wpeutil reboot & exit /b
if /i "%c%"=="W" goto winre
if "%c%"=="7" goto unlock
if not defined WIN (echo. & echo   Windows not found. Unlock the drive first [7]. & pause & goto menu)
if "%c%"=="1" goto auto
if "%c%"=="2" goto revert
if "%c%"=="3" goto sfc
if "%c%"=="4" goto disk
if "%c%"=="5" goto boot
if "%c%"=="6" goto why
if "%c%"=="8" goto copy
goto menu

:auto
echo.
echo   Auto-repair: undo stuck updates, rebuild boot files, repair system files.
echo   This can take 20-40 minutes. Don't turn the PC off.
call :do_revert
call :do_boot
call :do_sfc
echo.
echo   Done. Pick 9 to restart and see if Windows starts.
pause
goto menu

:revert
call :do_revert
pause
goto menu

:sfc
call :do_sfc
pause
goto menu

:boot
call :do_boot
pause
goto menu

:disk
echo.
echo   Checking and fixing drive %WIN%: ...
echo [%date% %time%] chkdsk %WIN%: /f >> "%LOGF%"
chkdsk %WIN%: /f
pause
goto menu

:why
echo.
set "SRT=%WIN%:\Windows\System32\LogFiles\Srt\SrtTrail.txt"
if exist "%SRT%" (
  echo   From Windows' Automatic Repair log. Look for "Root cause found":
  echo.
  for /f "delims=" %%l in ('type "%SRT%"') do (
    set "ln=%%l"
    if not "!ln:Root cause=!"=="!ln!" echo   !ln!
    if not "!ln:Repair action=!"=="!ln!" echo   !ln!
    if not "!ln:Result=!"=="!ln!" echo   !ln!
    if not "!ln:Error code=!"=="!ln!" echo   !ln!
  )
  echo.
  echo   Tip: "Boot critical file ... is corrupt"  = pick 3 or 5
  echo        "A recently serviced boot binary"    = pick 2
  echo        "Boot configuration is corrupt"       = pick 5
) else (
  echo   No Automatic Repair log was found.
)
pause
goto menu

:unlock
echo.
echo   Drives and their state:
if not exist "%WINDIR%\System32\manage-bde.exe" (
  echo   This recovery system has no BitLocker tool. Pick W, then Troubleshoot: Windows asks for the key there.
  pause
  goto menu
)
for /f "delims=" %%l in ('manage-bde -status 2^>nul') do (
  set "ln=%%l"
  if not "!ln:Volume =!"=="!ln!" echo   !ln!
  if not "!ln:Lock Status=!"=="!ln!" echo   !ln!
)
echo.
set "L="
set /p "L=  Type the letter of the locked drive (for example C): "
if "%L%"=="" goto menu
for /f "delims=" %%l in ('manage-bde -protectors -get %L%: -Type RecoveryPassword 2^>nul') do (
  set "ln=%%l"
  if not "!ln:ID:=!"=="!ln!" echo   !ln!
)
echo.
echo   On your phone, go to aka.ms/myrecoverykey and find the key with this ID.
set "K="
set /p "K=  Type the 48-digit recovery key (with dashes): "
if "%K%"=="" goto menu
manage-bde -unlock %L%: -RecoveryPassword %K%
echo [%date% %time%] unlock %L%: >> "%LOGF%"
set "WIN="
goto menu

:copy
echo.
if not defined USB if not defined FILES (
  echo   The WinMend USB stick was not found. Unplug it, plug it in again, wait 10 seconds, then pick 8 again.
  pause
  goto menu
)
set "TO=%USB%"
if defined FILES set "TO=%FILES%"
echo   Checking how much space your files need. Please wait...
set /a NEED=0
for /d %%u in ("%WIN%:\Users\*") do (
  if /i not "%%~nxu"=="Public" if /i not "%%~nxu"=="Default" if /i not "%%~nxu"=="Default User" if /i not "%%~nxu"=="All Users" (
    for %%f in (Desktop Documents Pictures) do if exist "%%u\%%f" (
      call :sizemb "%%u\%%f"
      set /a NEED+=SZ
    )
  )
)
:pickdest
call :freemb %TO%
if %NEED% GEQ %FREE% goto nospace
set "DEST=%TO%\Saved files"
set "BAD=0"
echo.
echo   Your files need about %NEED% MB. Drive %TO% has %FREE% MB free.
echo   Saving Desktop, Documents and Pictures to drive %TO%
echo   This can take a while if there are many files. Please wait...
echo   To stop the copy: press Ctrl+C, then Y. What is already copied stays on drive %TO%
echo.
for /d %%u in ("%WIN%:\Users\*") do (
  if /i not "%%~nxu"=="Public" if /i not "%%~nxu"=="Default" if /i not "%%~nxu"=="Default User" if /i not "%%~nxu"=="All Users" (
    call :save "%%u" "%%~nxu" Desktop
    call :save "%%u" "%%~nxu" Documents
    call :save "%%u" "%%~nxu" Pictures
  )
)
echo.
if "%BAD%"=="0" (echo   Done. Your files are on drive %TO%, in the folder "Saved files".) else (echo   Done, but some files could not be copied. The rest are on drive %TO%, in "Saved files".)
pause
goto menu

:save
if not exist "%~1\%~3" exit /b
echo   Saving %~2\%~3 ...
if exist "%WINDIR%\System32\robocopy.exe" (
  robocopy "%~1\%~3" "%DEST%\%~2\%~3" /E /R:1 /W:1 /NFL /NDL /NP /NJH /NJS >nul 2>&1
  if errorlevel 8 set "BAD=1"
) else (
  xcopy "%~1\%~3" "%DEST%\%~2\%~3\" /E /I /C /H /Y /Q >nul 2>&1
  if errorlevel 1 set "BAD=1"
)
exit /b

:nospace
echo.
echo   Your Desktop, Documents and Pictures need about %NEED% MB.
echo   Drive %TO% has only %FREE% MB free, so they won't fit.
echo.
echo   Plug in a bigger USB drive or an external disk and wait 10 seconds.
echo   Drives you can save to:
for %%d in (C D E F G H I J K L M N O P Q R S T U V W Y Z) do (
  if /i not "%%d:"=="%WIN%:" if /i not "%%d"=="X" if exist "%%d:\" (
    call :freemb %%d:
    echo     %%d:   !FREE! MB free
  )
)
echo.
set "L="
set /p "L=  Type a drive letter and press Enter, or Enter alone to go back: "
if not defined L goto menu
set "TO=%L:~0,1%:"
if not exist "%TO%\" (
  echo   Drive %TO% was not found.
  set "TO=%USB%"
  if defined FILES set "TO=%FILES%"
  pause
  goto nospace
)
goto pickdest

:sizemb
set "B="
for /f "tokens=1-3" %%a in ('dir /s /a /-c "%~1" 2^>nul') do if /i "%%b"=="File(s)" set "B=%%c"
call :tomb
set "SZ=%MB%"
exit /b

:freemb
set "B="
for /f "tokens=1-3" %%a in ('dir /-c %1\ 2^>nul') do if /i "%%b"=="Dir(s)" set "B=%%c"
call :tomb
set "FREE=%MB%"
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
if defined USB (set "LOGF=%USB%\WinMend_rescue_log.txt") else (set "LOGF=X:\WinMend_rescue_log.txt")
exit /b

:findwin
for %%d in (C D E F G H I J K L M N O P Q R S T U V W Y Z) do (
  if not defined WIN if exist "%%d:\Windows\System32\config\SYSTEM" set "WIN=%%d"
)
exit /b

:do_revert
echo.
echo   Undoing stuck updates on %WIN%: ...
echo [%date% %time%] dism revertpendingactions %WIN%: >> "%LOGF%"
rem Recovery runs from a small memory drive, so DISM gets working space on the PC's own drive
if not exist "%WIN%:\Windows\Temp\WinMend" mkdir "%WIN%:\Windows\Temp\WinMend"
dism /Image:%WIN%:\ /ScratchDir:%WIN%:\Windows\Temp\WinMend /Cleanup-Image /RevertPendingActions
if exist "%WIN%:\Windows\WinSxS\pending.xml" ren "%WIN%:\Windows\WinSxS\pending.xml" pending.xml.winmend
exit /b

:do_boot
echo.
echo   Saving a copy of the boot list to the USB first...
bcdedit /export "%USB%\WinMend_bcd_backup" >nul 2>&1
echo   Rebuilding boot files for Windows on %WIN%: ...
echo [%date% %time%] bcdboot %WIN%:\Windows >> "%LOGF%"
bcdboot %WIN%:\Windows
if errorlevel 1 (echo   Rebuilding boot files did not work. See WinMend_rescue_log.txt on the USB.) else (echo   Boot files rebuilt.)
exit /b

:do_sfc
echo.
echo   Repairing system files on %WIN%: (15-30 minutes) ...
echo [%date% %time%] sfc offline %WIN%: >> "%LOGF%"
sfc /scannow /offbootdir=%WIN%:\ /offwindir=%WIN%:\Windows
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
