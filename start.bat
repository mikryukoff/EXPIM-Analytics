@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
set "PYTHONUTF8=1"
pushd "%~dp0" || goto :directory_error
title EXPIM Analytics

echo EXPIM Analytics
set "EXPIM_UV_INSTALL_DIR=%LOCALAPPDATA%\EXPIM Analytics\uv"
set "UV_EXE="
where uv.exe >nul 2>&1 && set "UV_EXE=uv.exe"
if defined UV_EXE goto :uv_ready
if exist "%EXPIM_UV_INSTALL_DIR%\uv.exe" set "UV_EXE=%EXPIM_UV_INSTALL_DIR%\uv.exe"
if defined UV_EXE goto :uv_ready
if exist "%USERPROFILE%\.local\bin\uv.exe" set "UV_EXE=%USERPROFILE%\.local\bin\uv.exe"
if defined UV_EXE goto :uv_ready
if exist "%USERPROFILE%\.cargo\bin\uv.exe" set "UV_EXE=%USERPROFILE%\.cargo\bin\uv.exe"
if defined UV_EXE goto :uv_ready

echo uv не найден. Можно скачать официальный релиз uv 0.10.8 с GitHub.
echo Установка выполняется только в папку текущего пользователя, без прав администратора.
choice /C YN /N /M "Установить uv? [Y/N] "
if errorlevel 2 goto :cancelled
if not errorlevel 1 goto :failed

rem Download the official binary archive, verify its published SHA256,
rem and extract only uv.exe. No PowerShell execution-policy changes.
powershell.exe -NoProfile -NonInteractive -Command ^
    "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue';" ^
    "$arch=$env:PROCESSOR_ARCHITEW6432; if (-not $arch) {$arch=$env:PROCESSOR_ARCHITECTURE};" ^
    "switch ($arch) { 'AMD64' {$target='x86_64'; $hash='2e70ecd22196cbd9d14eefb700814bcafc5b75a0d8275b52e8402e5fe256d928'} 'ARM64' {$target='aarch64'; $hash='20db25dc446f9a75d1cfde0a5f4b021e1b2eb266e600a610d32c7ca5d7ff83bf'} default {throw 'Для этого запуска требуется 64-битная Windows.'} };" ^
    "$dest=$env:EXPIM_UV_INSTALL_DIR; [void][IO.Directory]::CreateDirectory($dest); $zip=[IO.Path]::Combine($dest,([Guid]::NewGuid().ToString()+'.zip')); $stage=[IO.Path]::Combine($dest,([Guid]::NewGuid().ToString()+'.tmp'));" ^
    "try { $url='https://github.com/astral-sh/uv/releases/download/0.10.8/uv-'+$target+'-pc-windows-msvc.zip'; Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $zip -TimeoutSec 180; if ((Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash -ne $hash) {throw 'Контрольная сумма uv не совпала.'};" ^
    "Add-Type -AssemblyName System.IO.Compression.FileSystem; $archive=[IO.Compression.ZipFile]::OpenRead($zip); try { $entries=@($archive.Entries | Where-Object {$_.Name -eq 'uv.exe'}); if ($entries.Count -ne 1) {throw 'В архиве не найден uv.exe.'}; [IO.Compression.ZipFileExtensions]::ExtractToFile($entries[0],$stage) } finally {$archive.Dispose()}; [IO.File]::Move($stage,[IO.Path]::Combine($dest,'uv.exe'))" ^
    "} finally { [IO.File]::Delete($zip); [IO.File]::Delete($stage) }"
if errorlevel 1 goto :install_error
set "UV_EXE=%EXPIM_UV_INSTALL_DIR%\uv.exe"

:uv_ready
"%UV_EXE%" --version
if errorlevel 1 goto :install_error
set "UV_PROJECT_ENVIRONMENT=.venv"
set "UV_PYTHON_DOWNLOADS=never"
"%UV_EXE%" python find --no-python-downloads 3.13 >nul 2>&1
if not errorlevel 1 goto :sync
echo Python 3.13 не найден. uv может скачать его для текущего пользователя.
choice /C YN /N /M "Установить Python 3.13? [Y/N] "
if errorlevel 2 goto :cancelled
if not errorlevel 1 goto :failed
set "UV_PYTHON_DOWNLOADS=automatic"

:sync
echo Проверяем зависимости по uv.lock. При первом запуске нужен интернет.
"%UV_EXE%" sync --locked --no-dev --inexact --python 3.13
if errorlevel 1 goto :sync_error
echo Запускаем приложение. Для остановки нажмите Ctrl+C.
".venv\Scripts\python.exe" main.py %*
if errorlevel 1 goto :failed
popd
exit /b 0

:install_error
echo Не удалось подготовить uv. Проверьте подключение к интернету и доступ к GitHub.
goto :failed
:sync_error
echo Не удалось подготовить Python 3.13 или зависимости. Проверьте интернет и сообщения выше.
goto :failed
:cancelled
echo Запуск отменён. Установка не продолжена.
goto :failed
:failed
echo EXPIM Analytics не запущен или завершился с ошибкой.
pause
popd
exit /b 1
:directory_error
echo Не удалось открыть папку проекта. Распакуйте архив полностью и повторите запуск.
pause
exit /b 1
