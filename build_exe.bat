@echo off
rem Build the Windows one-folder exe (see dancesport.spec for details).
rem   build_exe.bat        -> lite  (dist\DanceSport-Planner-Player)
rem   build_exe.bat full   -> full  (dist\DanceSport-Planner-Player-Full, + Demucs)
rem   build_exe.bat player -> player (dist\DanceSport-Player, no analysis stack)
rem Double-clicking it builds the lite flavor; on an error the window stays
rem open long enough to read what went wrong.
rem Plain ASCII on purpose - this prints through a cp1252 Windows console.
setlocal
cd /d "%~dp0"

set DANCESPORT_BUILD=lite
set APP_NAME=DanceSport-Planner-Player
if /I "%~1"=="full" set DANCESPORT_BUILD=full
if /I "%~1"=="full" set APP_NAME=DanceSport-Planner-Player-Full
if /I "%~1"=="player" set DANCESPORT_BUILD=player
if /I "%~1"=="player" set APP_NAME=DanceSport-Player
rem The locked install (every package pinned with hashes, PyInstaller included).
set LOCK=requirements.lock
if /I "%~1"=="player" set LOCK=requirements-player.lock
if /I "%~1"=="full" set LOCK=requirements-full.lock

set PY=%~dp0.venv\Scripts\python.exe
if not exist "%PY%" goto :no_venv

rem PyInstaller bundles whatever it finds in this interpreter, so a venv that is
rem missing a dependency still "builds" - it just yields an .exe that dies on
rem launch with "PySide6 not found". Check before spending the build time.
rem The player flavor is built without librosa on purpose (see BUILD.md), so
rem demanding it here would refuse the very venv that flavor wants.
set DEPS=PySide6, numpy, mutagen
if /I not "%DANCESPORT_BUILD%"=="player" set DEPS=PySide6, librosa, numpy, mutagen
"%PY%" -c "import %DEPS%" || goto :no_deps
rem The FULL flavor bundles torch and Demucs, and the spec only leaves them IN
rem when they are importable. Without this check a venv built from
rem requirements.lock (which has neither) still "builds full" and quietly
rem yields the lite binary under the full name - the opposite of the flavor
rem the tester build is for. requirements-full.lock has both.
if /I "%DANCESPORT_BUILD%"=="full" (
  "%PY%" -c "import torch, demucs, transformers" || goto :no_full_deps
)
"%PY%" -c "import PyInstaller" || goto :no_pyinstaller

rem The manual as a PDF, which the spec bundles (tools\build_manual_pdf, printed
rem by Edge or Chrome). Without one the build goes on, only without a manual.
"%PY%" -m tools.docs.build_manual_pdf || echo NOTE: no manual PDF printed - see above.

rem The Whisper model the lyrics analysis runs on, bundled by the spec so the app
rem never downloads it at first use. The player build downloads it after asking.
if /I not "%DANCESPORT_BUILD%"=="player" "%PY%" -m tools.assets.fetch_whisper_model || goto :no_model

"%PY%" -m PyInstaller "%~dp0dancesport.spec" --noconfirm || goto :failed

rem The player's download carries the manual beside the .exe, next to its README:
rem Manual.pdf in English, Handbuch.pdf in German.
if /I "%DANCESPORT_BUILD%"=="player" if exist "%~dp0docs\manual\manual.pdf" (
  copy /y "%~dp0docs\manual\manual.pdf" "%~dp0dist\%APP_NAME%\Manual.pdf" >nul
  echo Copied Manual.pdf next to the app.
)
if /I "%DANCESPORT_BUILD%"=="player" if exist "%~dp0docs\manual\de\manual.pdf" (
  copy /y "%~dp0docs\manual\de\manual.pdf" "%~dp0dist\%APP_NAME%\Handbuch.pdf" >nul
  echo Copied Handbuch.pdf next to the app.
)
rem And the licence texts in a folder of their own; the bundle has them too.
if /I "%DANCESPORT_BUILD%"=="player" (
  if not exist "%~dp0dist\%APP_NAME%\Licenses" mkdir "%~dp0dist\%APP_NAME%\Licenses"
  copy /y "%~dp0LICENSE" "%~dp0dist\%APP_NAME%\Licenses\" >nul
  copy /y "%~dp0ICONS-LICENSE.txt" "%~dp0dist\%APP_NAME%\Licenses\" >nul
  copy /y "%~dp0THIRD_PARTY_LICENSES.md" "%~dp0dist\%APP_NAME%\Licenses\" >nul
  copy /y "%~dp0speech\LICENSE-AUDIO.md" "%~dp0dist\%APP_NAME%\Licenses\" >nul
  copy /y "%~dp0licenses\GPL-2.0.txt" "%~dp0dist\%APP_NAME%\Licenses\" >nul
  copy /y "%~dp0licenses\GPL-3.0.txt" "%~dp0dist\%APP_NAME%\Licenses\" >nul
  copy /y "%~dp0licenses\LGPL-2.1.txt" "%~dp0dist\%APP_NAME%\Licenses\" >nul
  copy /y "%~dp0licenses\LGPL-3.0.txt" "%~dp0dist\%APP_NAME%\Licenses\" >nul
  copy /y "%~dp0licenses\PYTHON-LICENSE.txt" "%~dp0dist\%APP_NAME%\Licenses\" >nul
  echo Copied the licence texts into Licenses.
)

rem ffmpeg is looked up next to the .exe first (shared.audio.audio_probes.find_ffmpeg), and
rem PyInstaller wipes dist\%APP_NAME% on every build - so put it back each time.
rem It is not in the repository (see BUILD.md); without it the packaged app
rem does no loudness analysis and asks for one on first start.
set FFMPEG=%~dp0ffmpeg.exe
if not exist "%FFMPEG%" set FFMPEG=%~dp0ffmpeg-9.0.2-essentials_build\bin\ffmpeg.exe
if exist "%FFMPEG%" (
  copy /y "%FFMPEG%" "%~dp0dist\%APP_NAME%\ffmpeg.exe" >nul
  echo Copied ffmpeg.exe next to the app.
) else (
  echo NOTE: no ffmpeg.exe found next to build_exe.bat - see BUILD.md.
  echo       The packaged app will ask for one on first start.
)

rem fpcalc (Chromaprint) is the same story: found next to the .exe first
rem (shared.audio.chromaprint.find_fpcalc), not in the repository. Without it
rem Check duplicates simply does not offer the same-recording search.
set FPCALC=%~dp0fpcalc.exe
if not exist "%FPCALC%" for /d %%D in ("%~dp0chromaprint-fpcalc-*") do if exist "%%D\fpcalc.exe" set FPCALC=%%D\fpcalc.exe
if exist "%FPCALC%" (
  copy /y "%FPCALC%" "%~dp0dist\%APP_NAME%\fpcalc.exe" >nul
  echo Copied fpcalc.exe next to the app.
) else (
  echo NOTE: no fpcalc.exe found next to build_exe.bat - see BUILD.md.
)

rem The commit this build is made from: build_installer.bat builds again
rem instead of wrapping an older folder under the current version. A build with
rem uncommitted edits in it is no commit's build and says so.
git rev-parse HEAD > "%~dp0dist\%APP_NAME%\build_commit.txt" 2>nul
for /f "delims=" %%S in ('git status --porcelain -uno 2^>nul') do echo uncommitted-changes> "%~dp0dist\%APP_NAME%\build_commit.txt"

echo.
echo Built dist\%APP_NAME%\%APP_NAME%.exe
echo The app keeps its data (database, settings, playlists) next to the .exe.
echo To use it for real, copy the folder somewhere else first: the next build
echo replaces dist\%APP_NAME%, and stops while your data is in it.
endlocal
exit /b 0

:no_venv
echo ERROR: no build venv at .venv\Scripts\python.exe
echo   fix: py -m venv .venv ^&^& .venv\Scripts\pip install -r %LOCK%
goto :stop

:no_deps
echo ERROR: the build venv is missing one of: %DEPS%
echo   fix: .venv\Scripts\pip install -r %LOCK%
goto :stop

:no_full_deps
echo ERROR: the FULL build needs torch, demucs and transformers in the venv.
echo   A venv from requirements.lock has none of them, and PyInstaller would
echo   quietly produce the lite binary under the full name.
echo   fix: .venv\Scripts\pip install -r requirements-full.lock
goto :stop

:no_model
echo ERROR: the Whisper model for the lyrics analysis could not be fetched.
echo   It is downloaded once into models\whisper-small; see the message above.
goto :stop

:no_pyinstaller
echo ERROR: PyInstaller is not installed in the build venv
echo   fix: .venv\Scripts\pip install -r %LOCK%
goto :stop

:failed
echo ERROR: the %DANCESPORT_BUILD% build failed - see the PyInstaller output above.
goto :stop

:stop
echo.
pause
endlocal
exit /b 1
