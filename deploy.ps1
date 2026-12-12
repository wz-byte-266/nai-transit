param(
    [string]$Target=$env:NAI_SSH_TARGET,
    [string]$Port=$env:NAI_SSH_PORT,
    [string]$Config=$env:NAI_DEPLOY_CONFIG,
    [string]$IdentityFile=$env:NAI_SSH_IDENTITY
)
$ErrorActionPreference='Stop'
if($Target -notmatch '^[a-zA-Z0-9_][a-zA-Z0-9_.@-]*$'){throw 'Pass -Target user@host or set NAI_SSH_TARGET'}
$options=@('-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=15','-o','ServerAliveInterval=20','-o','ServerAliveCountMax=3')
if($Port){
    if($Port -notmatch '^\d{1,5}$' -or [int]$Port -lt 1 -or [int]$Port -gt 65535){throw 'Invalid SSH port'}
    $options+=@('-o',"Port=$Port")
}
if($IdentityFile){$options+=@('-i',(Resolve-Path -LiteralPath $IdentityFile).Path)}
$json='{}'
if($Config){$json=[IO.File]::ReadAllText((Resolve-Path -LiteralPath $Config).Path)}
if([string]::IsNullOrWhiteSpace($json)){throw 'Empty deployment configuration'}
$OutputEncoding=[Text.UTF8Encoding]::new($false)
$name='nai-'+[guid]::NewGuid().ToString('N')+'.py'
$installer=Join-Path $PSScriptRoot 'nai-vps.py'
& scp -q @options $installer "$Target`:$name"
if($LASTEXITCODE){throw 'SCP failed. Verify host key and SSH authentication.'}
$command="trap 'rm -f -- ./$name' EXIT; if [ `$(id -u) = 0 ]; then python3 ./$name --config -; else sudo -n python3 ./$name --config -; fi"
$json | & ssh -T @options $Target $command
if($LASTEXITCODE){throw "Remote deployment failed ($LASTEXITCODE)"}
