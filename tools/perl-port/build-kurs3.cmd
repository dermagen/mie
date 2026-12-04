@echo off
rem Сборка курса v3 (src3 -> MIE-kurs3.html) без Python: вместо python3 вызывается Perl-перенос из этой папки.
rem Использование:  tools\perl-port\build-kurs3.cmd [выходной.html]
rem Без аргумента пишет MIE-kurs3.html в корень репозитория. Нужен Git для Windows (его perl.exe).
setlocal
chcp 65001 >nul
set "HERE=%~dp0"
for %%R in ("%HERE%..\..") do set "ROOT=%%~fR"
set "GITPERL="
if exist "%ProgramFiles%\Git\usr\bin\perl.exe" set "GITPERL=%ProgramFiles%\Git\usr\bin\perl.exe"
if not defined GITPERL if exist "%ProgramFiles(x86)%\Git\usr\bin\perl.exe" set "GITPERL=%ProgramFiles(x86)%\Git\usr\bin\perl.exe"
if not defined GITPERL if exist "%LOCALAPPDATA%\Programs\Git\usr\bin\perl.exe" set "GITPERL=%LOCALAPPDATA%\Programs\Git\usr\bin\perl.exe"
if not defined GITPERL (
  echo Не найден perl.exe из Git для Windows. Установите Git или поправьте путь в %~nx0.
  exit /b 1
)
rem Папка переноса стоит в PATH первой, чтобы build.pl нашёл python3 здесь, а не заглушку Microsoft Store.
for %%P in ("%GITPERL%") do set "PATH=%HERE%;%%~dpP;%PATH%"
rem MSYS-Perl понимает только прямые слэши: иначе build.pl не найдёт свою папку.
set "SCRIPT=%ROOT%\src3\build.pl"
set "SCRIPT=%SCRIPT:\=/%"
"%GITPERL%" "%SCRIPT%" %*
exit /b %ERRORLEVEL%
