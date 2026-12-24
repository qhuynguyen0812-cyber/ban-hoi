param(
    [ValidateSet('start','stop','restart','status','check','repair')][string]$Action='start',
    [ValidateSet('site','qa','trial','friends')][string]$ProfileName='site',
    [string]$PublicOrigin='',
    [switch]$Open
)
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
Set-Location -LiteralPath $root
$offset=@{site=0;qa=10;trial=20;friends=30}[$ProfileName]
$sharing=$ProfileName -eq 'friends'
if($sharing -and $Action -in @('start','restart','repair')){
    if($Open -or $PublicOrigin -cnotmatch '^https://[a-z0-9-]+\.[a-z0-9-]+\.ts\.net:8443$'){
        throw 'Hay dung Mo-cho-ban-be.cmd de nhan dia chi HTTPS.'
    }
}elseif($PublicOrigin){throw 'Chi ho so friends nhan dia chi HTTPS.'}
$web=8785+$offset
$ws=$web+1
$port=33357+$offset
$data="$root\.local\$ProfileName"
$env:BANHOI_DATA=$data
$php="$root\.local\php\php.exe"
$apache="$root\.local\xampp\apache\bin\httpd.exe"
$env:Path="$root\.local\php;$env:Path"
function Test-BanHoiPort([int]$PortNo){
    $socket=New-Object Net.Sockets.TcpClient
    try {
        $attempt=$socket.ConnectAsync('127.0.0.1',$PortNo)
        return ($attempt.Wait(400) -and $socket.Connected)
    } catch { return $false } finally {$socket.Dispose()}
}
function Wait-BanHoiPort([int]$PortNo,[bool]$Ready=$true) {
    for($i=0;$i -lt 100;$i++){
        if((Test-BanHoiPort $PortNo) -eq $Ready){return}
        Start-Sleep -Milliseconds 250
    }
    throw "Khong the doi trang thai cong $PortNo. Xem nhat ky trong $data"
}
function Get-BanHoiProcess([string]$Name){
    $path="$data\$Name.process.json"
    if(Test-Path -LiteralPath $path){
        $pinfo=Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
        $proc=Get-Process -Id $pinfo.id -ErrorAction SilentlyContinue
        if($proc -and $proc.Path -eq $pinfo.path -and $proc.StartTime.ToUniversalTime().Ticks.ToString() -eq $pinfo.time){return $proc}
    }
    return $null
}
function Start-BanHoiProcess([string]$Name,[string]$File,[string[]]$Arguments,[int]$Listen=0){
    $proc=Get-BanHoiProcess $Name
    if(!$proc){
        if($Listen -and (Test-BanHoiPort $Listen)){throw "Cong $Listen dang duoc dung boi ung dung khac."}
        $proc=Start-Process -FilePath $File -ArgumentList $Arguments -WorkingDirectory $root -PassThru -WindowStyle Hidden -RedirectStandardError "$data\$Name.err.log" -RedirectStandardOutput "$data\$Name.out.log"
        @{id=$proc.Id;path=(Resolve-Path -LiteralPath $File).Path;time=$proc.StartTime.ToUniversalTime().Ticks.ToString()} | ConvertTo-Json | Set-Content -LiteralPath "$data\$Name.process.json" -Encoding UTF8
    }
    if($Listen){Wait-BanHoiPort $Listen}
    if($proc.HasExited){throw "Loi $Name. Xem $data\$Name.err.log"}
}
if($Action -eq 'status'){
    foreach($name in 'db','web','socket','worker','mail'){Write-Output ("{0} {1}" -f $name,(Get-BanHoiProcess $name).Id)}
    exit 0
}
function Test-BanHoiReady {
    foreach($name in 'db','web','socket','worker','mail'){
        if(!(Get-BanHoiProcess $name)){return $false}
    }
    try {
        $health=Invoke-RestMethod -Uri "http://127.0.0.1:$web/health.php" -TimeoutSec 3
        $signal=Invoke-RestMethod -Uri "http://127.0.0.1:$ws/health" -TimeoutSec 3
        return ($health.ok -and $signal -eq 'banhoi-ws')
    }catch{return $false}
}
# Chi doi trang thai dich vu khi co lenh mo hoac khoi phuc.
if($Action -eq 'check'){
    if(Test-BanHoiReady){exit 0}
    exit 3
}
function Start-BanHoiApplication {
    [IO.File]::WriteAllText("$data\workers.state",'run')
    Start-BanHoiProcess 'socket' $node @('bin/realtime.mjs') $ws
    Start-BanHoiProcess 'web' $apache @('-f',"""$data\apache.conf""") $web
    foreach($name in 'worker','mail'){
        if(Test-Path -LiteralPath "bin/$name.php"){Start-BanHoiProcess $name $php @("bin/$name.php")}
    }
    # WinNT co the mo cong som, truoc khi tien trinh con nap xong PHP.
    $healthy=$false
    for($attempt=1;$attempt -le 12;$attempt++){
        if(Test-BanHoiReady){$healthy=$true;break}
        Start-Sleep -Milliseconds 350
    }
    if(!$healthy){throw "Chua mo duoc Ban Hoi. Kiem tra $data\apache.log, web.err.log va worker.err.log."}
    if($sharing){Write-Output 'Ban Hoi: friends ready';return}
    Write-Output "Ban Hoi: http://127.0.0.1:$web/"
    if($Open){Start-Process "http://127.0.0.1:$web/"}
}
function Invoke-BanHoiAction {
    # Mo lai trong trinh duyet khong can ghi lai tai nguyen khi ung dung dang chay.
    if($Action -eq 'start' -and $Open -and (Test-BanHoiReady)){
        Write-Output "Ban Hoi: http://127.0.0.1:$web/"
        Start-Process "http://127.0.0.1:$web/"
        return
    }
    if($Action -in @('stop','restart')){
        # Cho PHP hoan tat giao dich, ghi thu va tra lai khoa truoc khi tat MySQL.
        if((Get-BanHoiProcess 'mail') -or (Get-BanHoiProcess 'worker')){
            [IO.File]::WriteAllText("$data\workers.state",'stop')
            foreach($name in 'mail','worker'){
                $pending=Get-BanHoiProcess $name
                if($pending){$null=$pending.WaitForExit(20000)}
            }
        }
        foreach($name in 'mail','worker','socket','web'){
            $proc=Get-BanHoiProcess $name
            if($proc){
                if($name -eq 'web'){
                    # Apache WinNT co su kien dung theo PID. Cho cac yeu cau dang mo hoan tat truoc.
                    if($proc.Path -ne $apache){throw 'Sai duong dan Apache cua ho so.'}
                    $signal=$null
                    try{
                        if([Threading.EventWaitHandle]::TryOpenExisting("ap$($proc.Id)_shutdown",[ref]$signal)){
                            $null=$signal.Set()
                            if($proc.WaitForExit(20000)){
                                Wait-BanHoiPort $web $false
                                continue
                            }
                        }
                    }finally{if($signal){$signal.Dispose()}}
                    Write-Warning "Apache $($proc.Id) khong phan hoi. Dung rieng may chu cua ho so $ProfileName."
                    $children=Get-CimInstance -ClassName Win32_Process -Filter "ParentProcessId=$($proc.Id)" | Where-Object {$_.ExecutablePath -eq $apache}
                }
                Stop-Process -InputObject $proc
                if($name -eq 'web'){
                    foreach($child in $children){
                        $target=Get-Process -Id $child.ProcessId -ErrorAction SilentlyContinue
                        if($target -and $target.Path -eq $apache){ Stop-Process -InputObject $target -ErrorAction SilentlyContinue }
                    }
                    Wait-BanHoiPort $web $false
                }
            }
        }
        if(Get-BanHoiProcess 'db'){
            & $php bin/local.php shutdown
            if($LASTEXITCODE){throw 'Khong the dong MySQL rieng.'}
            Wait-BanHoiPort $port $false
            $dbProcess=Get-BanHoiProcess 'db'
            if($dbProcess){$null=$dbProcess.WaitForExit(20000)}
        }
        Write-Output 'Da dung Ban Hoi.'
        if($Action -eq 'stop'){return}
    }
    if($Action -eq 'repair' -and !(Test-Path -LiteralPath "$data\mysql\auto.cnf")){
        throw 'Khong khoi tao du lieu moi khi khoi phuc.'
    }
    if(!(Test-Path -LiteralPath $php) -or !(Test-Path -LiteralPath $apache) -or !(Test-Path 'vendor/autoload.php') -or !(Test-Path 'node_modules/socket.io') -or
       !(Test-Path 'node_modules/three') -or !(Test-Path 'node_modules/esbuild')){
        if($Action -eq 'repair'){throw 'Thieu goi cai dat. Hay kiem tra lai sau khi ket thuc cac van.'}
        & "$PSScriptRoot\install.ps1"
    }
    $mysql=(Get-Command mysqld.exe -ErrorAction SilentlyContinue).Source
    if(!$mysql -and (Test-Path -LiteralPath "$env:ProgramFiles\MySQL")){$mysql=Get-ChildItem -LiteralPath "$env:ProgramFiles\MySQL" -Filter mysqld.exe -Recurse | Select-Object -First 1 -ExpandProperty FullName}
    if(!$mysql){throw 'Can MySQL Server 8 de chay Ban Hoi.'}
    $node=(Get-Command node.exe).Source
    if($Action -eq 'repair'){
        # Giu nguyen cau hinh, tai nguyen va cac tien trinh tot. Tuyet doi khong chay setup/install.
        $cfg=[IO.File]::ReadAllText("$data\config.json") | ConvertFrom-Json
        $url=if($sharing){$PublicOrigin}else{"http://127.0.0.1:$web"}
        $origin=if($sharing){$PublicOrigin}else{"http://127.0.0.1:$ws"}
        if($cfg.url -cne $url -or $cfg.originSocket -cne $origin -or $cfg.db.port -ne $port -or
           $cfg.db.host -ne '127.0.0.1' -or ($ProfileName -ne 'site' -and $cfg.mail.mode -ne 'preview') -or
           ($sharing -and (!$cfg.friendsOnly -or $cfg.relayOrigin -ne "http://127.0.0.1:$ws" -or
           $cfg.oauth.google.id -or $cfg.oauth.facebook.id)) -or (Test-Path -LiteralPath "$data\setup.sql")){
            throw 'Sai cau hinh ho so, khong khoi phuc.'
        }
        Start-BanHoiProcess 'db' $mysql @("--defaults-file=""$data\my.ini""",'--console') $port
        Start-BanHoiApplication
        return
    }
    if($sharing){
        foreach($service in 'web','socket','db','worker','mail'){
            if(Get-BanHoiProcess $service){throw 'Hay tat ho so friends truoc khi doi ten mien.'}
        }
        & $php bin/local.php setup $web $port $PublicOrigin
    }else{
        & $php bin/local.php setup $web $port
    }
    if($LASTEXITCODE){throw 'Loi tao cau hinh.'}
    $mysqlArgs=@("--defaults-file=""$data\my.ini""",'--console')
    if(!(Test-Path -LiteralPath "$data\mysql\auto.cnf")){
        Write-Output 'Khoi tao du lieu cho lan dau...'
        $init=Start-Process -FilePath $mysql -ArgumentList ($mysqlArgs+'--initialize-insecure') -PassThru -Wait -WindowStyle Hidden -RedirectStandardError "$data\init.log"
        if($init.ExitCode){throw "Loi khoi tao MySQL. Xem $data\init.log"}
    }
    if(Test-Path -LiteralPath "$data\setup.sql"){$mysqlArgs+="--init-file=""$data\setup.sql"""}
    Start-BanHoiProcess 'db' $mysql $mysqlArgs $port
    & $php bin/local.php install
    if($LASTEXITCODE){throw 'Loi cai dat co so du lieu.'}
    if(!$sharing -or !(Test-Path -LiteralPath 'public/lib/icons.svg') -or !(Test-Path -LiteralPath 'public/lib/tableau.js')){
        & $node bin/assets.mjs
        if($LASTEXITCODE){throw 'Loi xuat tai nguyen.'}
    }
    Start-BanHoiApplication
}

# Hai lan nhay dup gan nhau khong duoc cung tao du lieu hoac chay trung worker.
$gate=[System.Threading.Mutex]::new($false,"Local\BanHoi-$web")
$acquired=$false
try{
    try{$acquired=$gate.WaitOne(30000)}catch [System.Threading.AbandonedMutexException]{$acquired=$true}
    if(!$acquired){throw "Ban Hoi dang khoi dong hoac dang tat o cong $web. Doi tien trinh truoc hoan tat."}
    Invoke-BanHoiAction
}finally{
    if($acquired){$gate.ReleaseMutex()}
    $gate.Dispose()
}
