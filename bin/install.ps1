param(
    [string]$CacheDirectory='',
    [switch]$CacheOnly
)
# Local dependencies only. No services, global installers, firewall or execution policy changes.
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
Set-Location -LiteralPath $root
$local=Join-Path $root '.local'
$null=New-Item -ItemType Directory -Force -Path $local
if(!$CacheDirectory){$CacheDirectory=$local}
$cache=(Resolve-Path -LiteralPath $CacheDirectory).Path
if(![Environment]::Is64BitOperatingSystem){throw 'Can Windows x64.'}
$node=(Get-Command node.exe -ErrorAction SilentlyContinue).Source
$npm=(Get-Command npm.cmd -ErrorAction SilentlyContinue).Source
if(!$node -or !$npm){throw 'Can Node.js 20 tro len va npm trong PATH.'}
$version=& $node -v
if($LASTEXITCODE -or $version -notmatch '^v([0-9]+)\.' -or [int]$Matches[1] -lt 20){throw 'Can Node.js 20 tro len.'}
Add-Type -AssemblyName System.IO.Compression.FileSystem
function Get-BanHoiPackage([string]$Name,[string]$Hash,[string[]]$Urls) {
    $target=Join-Path $local $Name
    foreach($item in @($target,(Join-Path $cache $Name))){
        if(Test-Path -LiteralPath $item -PathType Leaf){
            if((Get-FileHash -Algorithm SHA256 -LiteralPath $item).Hash -eq $Hash){
                if($item -ne $target){Copy-Item -LiteralPath $item -Destination $target}
                Write-Host "SHA256 OK: $Name"
                return $target
            }
            if($item -eq $target){throw "Sai SHA256 cua $target. Giu nguyen tep de kiem tra."}
        }
    }
    if($CacheOnly){throw "Khong co goi hop le trong cache: $Name"}
    $curl=(Get-Command curl.exe -ErrorAction SilentlyContinue).Source
    foreach($url in $Urls){
        $part=Join-Path $local ($Name+'.part-'+[guid]::NewGuid().ToString('N'))
        Write-Host "Tai $Name tu $(([System.Uri]$url).Host)"
        try{
            if($curl){
                & $curl --silent --show-error --fail --location --proto '=https' --proto-redir '=https' --connect-timeout 25 --max-time 900 --retry 1 --output $part $url
                if($LASTEXITCODE){continue}
            }else{
                Invoke-WebRequest -Uri $url -OutFile $part -UseBasicParsing -TimeoutSec 900
            }
            if((Get-FileHash -Algorithm SHA256 -LiteralPath $part).Hash -ne $Hash){
                Write-Warning "Sai SHA256, khong dung $part"
                continue
            }
            Move-Item -LiteralPath $part -Destination $target
            Write-Host "SHA256 OK: $Name"
            return $target
        }catch{Write-Warning $_.Exception.Message}
    }
    throw "Khong tai duoc $Name co SHA256 dung. Xem README.md va thu lai."
}
function Expand-BanHoiPackage([string]$Archive,[string]$Destination,[bool]$Apache) {
    $rootDir=[IO.Path]::GetFullPath($Destination).TrimEnd('\')+'\'
    $zip=[System.IO.Compression.ZipFile]::OpenRead($Archive)
    try{
        foreach($entry in $zip.Entries){
            $name=$entry.FullName.Replace('\','/')
            if(!$entry.Name){continue}
            if($Apache){
                $name=$name -replace '^xampp/',''
                # Conf rieng, khong sao chep chung chi va khoa mau cua XAMPP.
                if($name -notmatch '^apache/(bin/|modules/|conf/mime[.]types$|LICENSE[.]txt$|NOTICE[.]txt$|ABOUT_APACHE[.]txt$)'){continue}
            }
            $path=[IO.Path]::GetFullPath([IO.Path]::Combine($rootDir,$name))
            if(!$path.StartsWith($rootDir,[StringComparison]::OrdinalIgnoreCase) -or $name.Contains(':')){throw 'Duong dan goi nen khong hop le.'}
            if(Test-Path -LiteralPath $path -PathType Leaf){continue}
            $null=[IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($path))
            [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,$path,$false)
        }
    }finally{$zip.Dispose()}
}
$phpBin="$local\php\php.exe"
$apacheBin="$local\xampp\apache\bin\httpd.exe"
$phpName='php-8.2.36-Win32-vs16-x64.zip'
$xamppName='xampp-portable-windows-x64-8.2.12-0-VS16.zip'
$xampp=Get-BanHoiPackage 'xampp.zip' 'ce3bdf852bd62c7363cb51d66e709b6a9bf5f3ea59bc1712ffda11d9238e5651' @(
    "https://sourceforge.net/projects/xampp/files/XAMPP%20Windows/8.2.12/$xamppName/download",
    "https://downloads.sourceforge.net/project/xampp/XAMPP%20Windows/8.2.12/$xamppName")
$phpZip=Get-BanHoiPackage 'php.zip' '324a5d297a82e2d8f3748c8a30b61247cb70fa1fc54927f6ccb5d9272ee437f7' @(
    "https://downloads.php.net/~windows/releases/$phpName","https://windows.php.net/downloads/releases/$phpName",
    "https://downloads.php.net/~windows/releases/archives/$phpName","https://windows.php.net/downloads/releases/archives/$phpName")
$composer=Get-BanHoiPackage 'composer.phar' '564e8ef1c09f08d3e3244b652e61379ee5153a8ea014debce0490ac9f81ec8de' @(
    'https://getcomposer.org/download/2.11.4/composer.phar','https://getcomposer.org/download/latest-stable/composer.phar')
Expand-BanHoiPackage $xampp "$local\xampp" $true
Expand-BanHoiPackage $phpZip "$local\php" $false
$null=[IO.Directory]::CreateDirectory("$local\xampp\apache\logs")
if(!(Test-Path -LiteralPath $phpBin) -or !(Test-Path -LiteralPath $apacheBin)){throw 'Thieu runtime sau khi giai nen.'}
$env:Path="$local\php;$env:Path"
& $phpBin -n bin/runtime.php
if($LASTEXITCODE){throw 'Loi tao php.ini. Kiem tra Microsoft Visual C++ Redistributable x64.'}
$env:COMPOSER_HOME="$local\composer-home"
$env:COMPOSER_CAFILE="$local\ca.pem"
$env:COMPOSER_NO_INTERACTION='1'
& $phpBin $composer install --no-dev --prefer-dist --no-plugins --no-scripts --no-interaction --no-progress --optimize-autoloader
if($LASTEXITCODE){throw 'Loi cai thu vien PHP.'}
if(!(Test-Path -LiteralPath 'node_modules')){
    & $npm ci --no-audit --no-fund --ignore-scripts
}else{
    & $npm install --no-audit --no-fund --ignore-scripts --no-save
}
if($LASTEXITCODE){throw 'Loi cai thu vien JS.'}
& $node bin/assets.mjs
if($LASTEXITCODE){throw 'Loi chuan bi giao dien.'}
try{
    $null=Get-BanHoiPackage 'fairy-stockfish-14-lb.exe' '2fe12ff0fcad0295482cab7660e1fcc24259cebc4ef164839fb16c9f9cabfc99' @(
        'https://github.com/fairy-stockfish/Fairy-Stockfish/releases/download/fairy_sf_14/fairy-stockfish-largeboard_x86-64.exe'
    )
}catch{
    Write-Warning ("Co tuong van co may PHP. Khong tai duoc Fairy-Stockfish: " + $_.Exception.Message)
}
try{
    & "$PSScriptRoot\stockfish.ps1" -CacheDirectory $cache -CacheOnly:$CacheOnly
}catch{
    Write-Warning ("May co PHP van hoat dong. Khong tai duoc Stockfish: " + $_.Exception.Message)
}
Write-Host 'San sang. Mo Mo-Ban-Hoi.cmd de chay.'
