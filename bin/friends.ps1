param(
    [ValidateSet('start','stop','status')][string]$Action='start',
    [switch]$Open
)
# Chia se tam thoi. Khong thay doi firewall, dich vu Windows hay ho so site.
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
Set-Location -LiteralPath $root
$tools=Join-Path $root '.local\friends-tools'
$null=New-Item -ItemType Directory -Force -Path $tools
$ts=(Get-Command tailscale.exe).Source
$addrPattern='^https://[a-z0-9-]+\.[a-z0-9-]+\.ts\.net:8443$'
$fileNow="$tools\current.txt"
$shortcut="$tools\Ban-Hoi.url"
$node=(Get-Command node.exe).Source
$ps="$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
function Get-BanHoiFunnelUrl {
    $device=(& $ts status --json | ConvertFrom-Json)
    if($LASTEXITCODE -or $device.BackendState -ne 'Running' -or !$device.Self.Online){throw 'Tailscale chua san sang.'}
    $name=$device.Self.DNSName.TrimEnd('.')
    $addr="https://$($name):8443"
    if($addr -cnotmatch $addrPattern){throw 'Ten mien Tailscale khong hop le.'}
    $info=(& $ts serve status --json | ConvertFrom-Json)
    if($LASTEXITCODE){throw 'Khong doc duoc trang thai Tailscale.'}
    foreach($item in @($info)+@($info.Foreground.PSObject.Properties.Value)){
        if($item.TCP.'8443' -or $item.Web.PSObject.Properties.Name -match ':8443$'){throw '8443 da duoc dung. Khong thay doi dich vu khac.'}
    }
    if(Get-NetTCPConnection -State Listen -LocalPort 8443 -ErrorAction SilentlyContinue){throw 'Cong 8443 da duoc dung.'}
    return $addr
}
function Get-BanHoiShareProcess([string]$Name){
    if(!$work -or !(Test-Path -LiteralPath "$work\$Name.json")){return $null}
    $record=Get-Content -LiteralPath "$work\$Name.json" -Raw | ConvertFrom-Json
    $proc=Get-Process -Id $record.id -ErrorAction SilentlyContinue
    $expected=if($Name -eq 'tunnel'){$ts}else{$node}
    if($proc -and $proc.Path -eq $expected -and $proc.StartTime.ToUniversalTime().Ticks.ToString() -eq $record.time){return $proc}
    return $null
}
function Start-BanHoiShareProcess([string]$Name,[string]$Exe,[string[]]$Arguments){
    $p=Start-Process -FilePath $Exe -WorkingDirectory $root -WindowStyle Hidden -ArgumentList $Arguments -PassThru -RedirectStandardOutput "$work\$Name.out.log" -RedirectStandardError "$work\$Name.err.log"
    try{
        @{id=$p.Id;time=$p.StartTime.ToUniversalTime().Ticks.ToString()} | ConvertTo-Json | Set-Content -LiteralPath "$work\$Name.json" -Encoding ASCII
    }catch{
        if(!$p.HasExited){Stop-Process -InputObject $p}
        throw
    }
}
function Stop-BanHoiShare {
    foreach($n in 'tunnel','gateway'){
        $p=Get-BanHoiShareProcess $n
        if($p){
            Stop-Process -InputObject $p
            if(!$p.WaitForExit(12000)){throw "Khong dung duoc $n."}
        }
    }
    [IO.File]::WriteAllText("$tools\link.txt",'Da tat chia se. Mo lai bang Mo-cho-ban-be.cmd.')
    if(Test-Path -LiteralPath $shortcut){[IO.File]::WriteAllText($shortcut,"[InternetShortcut]"+[Environment]::NewLine+"URL=about:blank"+[Environment]::NewLine)}
    if(Test-Path -LiteralPath "$root\.local\friends\config.json"){
        & $ps -NoProfile -File "$PSScriptRoot\site.ps1" -ProfileName friends -Action stop
        if($LASTEXITCODE){throw 'Khong dung duoc ho so friends.'}
    }
}
function Get-BanHoiShareAddress {
    if(!(Get-BanHoiShareProcess 'gateway') -or !(Get-BanHoiShareProcess 'tunnel')){return $null}
    if(!(Test-Path -LiteralPath "$work\ready.txt")){return $null}
    $url=[IO.File]::ReadAllText("$work\ready.txt").Trim()
    if($url -cmatch $addrPattern){return $url}
    return $null
}
function Test-BanHoiPublicPage([string]$Url) {
    try{
        $boot=Invoke-RestMethod -Uri "$Url/api.php?op=boot" -TimeoutSec 9 -MaximumRedirection 0
        return ($boot.data.socket.origin -ceq $Url -and $boot.data.games.Count -gt 0 -and !$boot.data.providers.Count)
    }catch{return $false}
}
function Show-BanHoiShare([string]$Url){
    [IO.File]::WriteAllText("$tools\link.txt","$Url/")
    [IO.File]::WriteAllLines($shortcut,@('[InternetShortcut]',"URL=$Url/"),[Text.Encoding]::ASCII)
    Write-Output "Ban Hoi: $Url/"
    if($Open){
        Write-Output 'Cung mo dia chi nay. Chon Choi ngay > Ghep nhanh > Moi ban > Tao lien ket moi.'
        Write-Output 'Giu may bat va co mang. Dung-cho-ban-be.cmd se ngat truy cap tu ben ngoai.'
        Start-Process "$Url/"
    }
}
function Start-BanHoiShare {
    $url=Get-BanHoiFunnelUrl
    $run=[guid]::NewGuid().ToString('N')
    $work=Join-Path $tools $run
    $null=New-Item -ItemType Directory -Path $work
    [IO.File]::WriteAllText($fileNow,$run)
    try{
        Start-BanHoiShareProcess 'gateway' $node @('bin/friends-gateway.mjs',$run)
        for($i=0;$i -lt 80;$i++){
            if(Test-Path -LiteralPath "$work\port.txt"){break}
            if(!(Get-BanHoiShareProcess 'gateway')){throw 'Loi khoi dong cong chia se.'}
            Start-Sleep -Milliseconds 125
        }
        $port=[int][IO.File]::ReadAllText("$work\port.txt")
        if($port -lt 1025 -or $port -gt 65535){throw 'Cong chia se khong hop le.'}
        # Phien rieng tu tat khi tien trinh nay ket thuc. Khong dung reset hay thay doi 443.
        Start-BanHoiShareProcess 'tunnel' $ts @('funnel','--https=8443',"http://127.0.0.1:$port")
        for($i=0;$i -lt 100;$i++){
            if(!(Get-BanHoiShareProcess 'tunnel')){throw 'Khong mo duoc Tailscale Funnel.'}
            $lines=(Get-Content -LiteralPath "$work\tunnel.out.log","$work\tunnel.err.log" -ErrorAction SilentlyContinue) -join [Environment]::NewLine
            if($lines.Contains($url)){break}
            Start-Sleep -Milliseconds 200
        }
        if(!$lines.Contains($url)){throw 'Chua nhan duoc dia chi tu Tailscale Funnel.'}
        & $ps -NoProfile -File "$PSScriptRoot\site.ps1" -ProfileName friends -Action start -PublicOrigin $url
        if($LASTEXITCODE){throw 'Loi khoi dong ho so choi chung.'}
        [IO.File]::WriteAllText("$work\open.txt",$url)
        for($i=0;$i -lt 100;$i++){
            $ready=Get-BanHoiShareAddress
            if($ready){break}
            Start-Sleep -Milliseconds 150
        }
        if(!$ready){throw 'Cong chia se chua san sang.'}
        $ok=$false
        $until=[DateTime]::UtcNow.AddSeconds(120)
        while([DateTime]::UtcNow -lt $until){
            if(Test-BanHoiPublicPage $url){$ok=$true;break}
            if(!(Get-BanHoiShareAddress)){throw 'Mat tien trinh chia se.'}
            Start-Sleep -Seconds 4
        }
        if(!$ok){throw 'Chua xac nhan duoc ket noi Internet.'}
    }catch{
        Write-Warning "Xem nhat ky rieng tai $work"
        Stop-BanHoiShare
        throw
    }
    Show-BanHoiShare $ready
}
$gate=[System.Threading.Mutex]::new($false,'Local\BanHoi-friends-share')
$locked=$false
try{
    try{$locked=$gate.WaitOne(150000)}catch [System.Threading.AbandonedMutexException]{$locked=$true}
    if(!$locked){throw 'Dang xu ly lenh mo hoac tat khac.'}
    $work=$null
    if(Test-Path -LiteralPath $fileNow){
        $current=[IO.File]::ReadAllText($fileNow).Trim()
        if($current -cnotmatch '^[a-f0-9]{32}$'){throw 'Sai ma phien chia se.'}
        $work=Join-Path $tools $current
    }
    if($Action -eq 'stop'){Stop-BanHoiShare;Write-Output 'Da ngat chia se Ban Hoi.';exit 0}
    $active=Get-BanHoiShareAddress
    if($active){
        # PID cua duong ham van co the con khi PHP, MySQL, Socket.IO hoac worker da tat.
        & $ps -NoProfile -File "$PSScriptRoot\site.ps1" -ProfileName friends -Action check
        if($LASTEXITCODE -ne 0){
            if($Action -eq 'status'){throw 'Thieu dich vu. Dung Mo-cho-ban-be.cmd de khoi phuc.'}
            & $ps -NoProfile -File "$PSScriptRoot\site.ps1" -ProfileName friends -Action repair -PublicOrigin $active
            if($LASTEXITCODE){throw 'Chua khoi phuc duoc ho so choi chung.'}
        }
        if(!(Test-BanHoiPublicPage $active)){
            throw 'Chua xac nhan duoc trang HTTPS. Giu nguyen cac ban, kiem tra mang va thu lai.'
        }
        if($Action -eq 'status'){Write-Output "$active/"}else{Show-BanHoiShare $active}
        exit 0
    }
    if($Action -eq 'status'){Write-Output 'Da tat chia se.';exit 0}
    if($work){Stop-BanHoiShare}
    Start-BanHoiShare
}finally{
    if($locked){$gate.ReleaseMutex()}
    $gate.Dispose()
}
