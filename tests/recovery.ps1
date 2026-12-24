# Chi chay QA trong ban. Khong dung cac dich vu cua nguoi choi.
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
Set-Location -LiteralPath $root
$dir=Join-Path $root '.local\qa'
$cfg=[IO.File]::ReadAllText("$dir\config.json") | ConvertFrom-Json
if($cfg.url -ne 'http://127.0.0.1:8795' -or $cfg.mail.mode -ne 'preview' -or
   $cfg.db.port -ne 33367 -or $cfg.db.host -ne '127.0.0.1'){throw 'Chi chay trong QA.'}
$env:BANHOI_DATA=$dir
$exe="$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
function Invoke-BanHoiQaAction([string]$Operation,[int]$Expected=0){
    & $exe -NoProfile -NonInteractive -File bin/site.ps1 -ProfileName qa -Action $Operation
    if($LASTEXITCODE -ne $Expected){throw "Sai trang thai $Operation, ma $LASTEXITCODE"}
}
function Read-BanHoiQaProcess([string]$Name) {
    $record=[IO.File]::ReadAllText("$dir\$Name.process.json") | ConvertFrom-Json
    $proc=Get-Process -Id $record.id
    if($proc.StartTime.ToUniversalTime().Ticks.ToString() -ne $record.time -or $proc.Path -ne $record.path){throw "Sai tien trinh $Name"}
    return $proc
}
Invoke-BanHoiQaAction 'check'
$check="namespace BanHoi; require 'src/bootstrap.php'; if(config('db')['port']!==33367 || val('SELECT COUNT(*) FROM matches WHERE live_room_id IS NOT NULL') || val('SELECT COUNT(*) FROM queue_entries'))exit(41);"
& "$root\.local\php\php.exe" -r $check
if($LASTEXITCODE){throw 'Can QA trong ban.'}
$hash=(Get-FileHash -LiteralPath "$dir\config.json").Hash
$before=@{}
foreach($n in 'db','socket','web','worker','mail'){$before[$n]=Read-BanHoiQaProcess $n}
try{
    [IO.File]::WriteAllText("$dir\workers.state",'stop')
    foreach($n in 'worker','mail'){
        if(!$before[$n].WaitForExit(16000)){throw "Khong dung duoc $n"}
    }
    Invoke-BanHoiQaAction 'check' 3
    Write-Output 'OK - phat hien dung hai tac vu nen.'
}finally{
    Invoke-BanHoiQaAction 'repair'
}
Invoke-BanHoiQaAction 'check'
foreach($n in 'db','socket','web'){
    if((Read-BanHoiQaProcess $n).StartTime -ne $before[$n].StartTime){throw "Doi tien trinh $n"}
}
if((Get-FileHash -LiteralPath "$dir\config.json").Hash -ne $hash){throw 'Cau hinh thay doi.'}
Write-Output 'OK - khoi phuc hai tac vu nen, giu nguyen PHP, MySQL, Socket.IO va cau hinh.'
