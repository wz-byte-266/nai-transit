@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -Command "$a=Read-Host 'Admin password (10-256 characters)' -AsSecureString; $b=Read-Host 'Repeat password' -AsSecureString; $x=[Net.NetworkCredential]::new('', $a).Password; if($x -cne [Net.NetworkCredential]::new('', $b).Password -or $x.Trim().Length -lt 10 -or $x.Length -gt 256){throw 'Invalid or mismatched password'}; $OutputEncoding=[Text.UTF8Encoding]::new($false); $x | node setup-admin.mjs"
pause
