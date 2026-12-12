@echo off
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "%~dp0deploy.ps1" %*
exit /b %errorlevel%
