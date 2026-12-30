@echo off
rem PDF 6x9 дюймов (MIE-kurs4.html -> MIE-kurs4-6x9.pdf) без Python: печать через headless Microsoft Edge.
rem Использование:  tools\perl-port\pdf-kurs4-6x9.cmd [вход.html [выход.pdf]]
rem Сначала соберите HTML (build-kurs4.cmd). Нужны Git для Windows (его perl.exe) и Microsoft Edge.
setlocal
chcp 65001 >nul
set "HERE=%~dp0"
set "GITPERL="
if exist "%ProgramFiles%\Git\usr\bin\perl.exe" set "GITPERL=%ProgramFiles%\Git\usr\bin\perl.exe"
if not defined GITPERL if exist "%ProgramFiles(x86)%\Git\usr\bin\perl.exe" set "GITPERL=%ProgramFiles(x86)%\Git\usr\bin\perl.exe"
if not defined GITPERL if exist "%LOCALAPPDATA%\Programs\Git\usr\bin\perl.exe" set "GITPERL=%LOCALAPPDATA%\Programs\Git\usr\bin\perl.exe"
if not defined GITPERL (
  echo Не найден perl.exe из Git для Windows. Установите Git или поправьте путь в %~nx0.
  exit /b 1
)
rem Скрипту нужны cygpath из той же папки Git и pdftotext (Git\mingw64\bin) — для выравнивания разделов на нечётные страницы.
for %%P in ("%GITPERL%") do set "PATH=%%~dpP;%%~dpP..\..\mingw64\bin;%PATH%"
rem MSYS-Perl понимает только прямые слэши.
set "SCRIPT=%HERE%pdf-6x9.pl"
set "SCRIPT=%SCRIPT:\=/%"
for %%R in ("%HERE%..\..") do set "ROOT=%%~fR"
set "ROOT=%ROOT:\=/%"
if "%~1"=="" ("%GITPERL%" "%SCRIPT%" "%ROOT%/MIE-kurs4.html") else ("%GITPERL%" "%SCRIPT%" %*)
exit /b %ERRORLEVEL%
