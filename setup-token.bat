@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -Command "$s=Read-Host 'Paste NovelAI token (hidden, without Bearer)' -AsSecureString; if($s.Length){ConvertFrom-SecureString $s | Set-Content -Encoding ascii data/token.dpapi; Write-Host 'Saved'}"
pause
