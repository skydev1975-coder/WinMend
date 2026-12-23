@echo off
rem WinMend Rescue - how to copy files yourself. Type  copyhelp  at the Rescue prompt.
setlocal
set "F="
for %%d in (C D E F G H I J K L M N O P Q R S T U V W Y Z) do if not defined F if exist "%%d:\WinMendFiles.txt" set "F=%%d:"
if not defined F for %%d in (C D E F G H I J K L M N O P Q R S T U V W Y Z) do if not defined F if exist "%%d:\WinMend\WinMend.py" set "F=%%d:"
if not defined F set "F=E:"
cls
echo.
echo   ==========  WinMend Rescue: copy files yourself  ==========
echo.
echo   The easy way: type  rescue  and pick 9. It saves your personal folders.
echo.
echo   Your WinMend stick for saving files is drive %F%
echo.
echo   COPY A FOLDER
echo     robocopy "FROM" "TO" /E
echo.
echo     robocopy "C:\Users\YourName\Downloads" "%F%\Saved files\Downloads" /E
echo     robocopy "C:\Games\MyGame\Saves" "%F%\Saved files\Game saves" /E
echo.
echo   COPY ONE FILE
echo     copy "C:\Users\YourName\Videos\movie.mkv" "%F%\Saved files\"
echo.
echo   FIND THINGS
echo     dir C:\                 what is on drive C:
echo     dir C:\Users            your user name
echo     dir "C:\Users\YourName"  your folders
echo.
echo   GOOD TO KNOW
echo   - In Recovery, drive letters change. Check with dir before copying.
echo   - Put quotes around anything with spaces.
echo   - robocopy never deletes anything. Don't add /MIR or /PURGE.
echo   - "*EXTRA" in the list only means a file is already there.
echo   - Stop a copy: Ctrl+C, then Y.
echo   - Done? Type  rescue  to go back to the menu.
echo.
