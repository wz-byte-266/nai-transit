$ErrorActionPreference='Stop'
$target=Read-Host 'SSH destination (user@host or SSH alias)'
if($target -notmatch '^[a-zA-Z0-9_][a-zA-Z0-9_.@-]*$'){throw 'Invalid SSH destination'}
$port=Read-Host 'SSH port [22]'
if(!$port){$port='22'}
if($port -notmatch '^\d{1,5}$'){throw 'Invalid SSH port'}
$name='nai-'+[guid]::NewGuid().ToString('N')+'.py'
$installer=Join-Path $PSScriptRoot 'nai-vps.py'
& scp -P $port $installer "$target`:$name"
if($LASTEXITCODE){throw 'Upload failed'}
& ssh -t -p $port $target "if [ `$(id -u) = 0 ]; then python3 ./$name; else sudo python3 ./$name; fi"
if($LASTEXITCODE){throw 'Check installation output'}
Write-Host 'Open http://127.0.0.1:18787 and keep this window open.'
& ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:18787:127.0.0.1:8787 -p $port $target
