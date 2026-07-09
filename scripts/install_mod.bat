@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
set "JAR_PATH="

for %%F in ("%SCRIPT_DIR%*.jar") do (
  set "JAR_PATH=%%~fF"
  goto :found_jar
)

echo No Minecraft Remote jar was found next to this script.
exit /b 1

:found_jar
set "MODS_DIR=%APPDATA%\.minecraft\mods"

if not exist "%MODS_DIR%" (
  mkdir "%MODS_DIR%"
)

for %%F in ("%MODS_DIR%\minecraft-remote*.jar") do (
  if exist "%%~fF" (
    if /I not "%%~fF"=="%JAR_PATH%" del /F /Q "%%~fF"
  )
)

copy /Y "%JAR_PATH%" "%MODS_DIR%\" >nul

for %%F in ("%JAR_PATH%") do (
  echo Installed %%~nxF to "%MODS_DIR%".
)
