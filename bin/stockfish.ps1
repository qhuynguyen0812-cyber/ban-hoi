param(
    [string]$CacheDirectory='',
    [switch]$CacheOnly
)
# Cong cu UCI tuy chon, chi giai nen trong .local. Khong cai dich vu hay sua PATH.
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$local=Join-Path $root '.local'
$null=[IO.Directory]::CreateDirectory($local)
if(!$CacheDirectory){$CacheDirectory=$local}
$name='stockfish-19-x64.zip'
$archive=Join-Path $local $name
$archiveHash='3c8bf1f9ea66a09350a40df4f632288285ac206d99f33ab5842c408fc30b48a7'
$exeHash='45bc8e4969147db9c2eb533810637994619bff0eacc81ccfd9854394901bcbd0'
$folder=Join-Path $local 'stockfish-19'
$exe=Join-Path $folder 'stockfish.exe'
if(Test-Path -LiteralPath $exe -PathType Leaf){
    if((Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash -ne $exeHash){throw 'Sai SHA256 cua stockfish.exe. Khong su dung tep nay.'}
    Write-Output 'Stockfish 19: SHA256 OK.'
    return
}
if(!(Test-Path -LiteralPath $archive -PathType Leaf)){
    $cached=Join-Path $CacheDirectory $name
    if(Test-Path -LiteralPath $cached -PathType Leaf){
        if((Get-FileHash -LiteralPath $cached -Algorithm SHA256).Hash -ne $archiveHash){throw 'Sai SHA256 trong cache Stockfish.'}
        Copy-Item -LiteralPath $cached -Destination $archive
    }else{
        if($CacheOnly){throw "Thieu $name trong cache."}
        $uri='https://github.com/official-stockfish/Stockfish/releases/download/sf_19/stockfish-windows-x86-64-universal.zip'
        $part=Join-Path $local ($name+'.part-'+[guid]::NewGuid().ToString('N'))
        Write-Host 'Tai Stockfish 19 x64 tu kho chinh thuc cua Stockfish.'
        try{
            $old=$ProgressPreference
            try{
                $ProgressPreference='SilentlyContinue'
                Invoke-WebRequest -UseBasicParsing -Uri $uri -OutFile $part -TimeoutSec 180
            }finally{$ProgressPreference=$old}
            if((Get-FileHash -LiteralPath $part -Algorithm SHA256).Hash -ne $archiveHash){throw 'Sai SHA256 goi tai Stockfish.'}
            Move-Item -LiteralPath $part -Destination $archive
        }finally{if(Test-Path -LiteralPath $part){Remove-Item -LiteralPath $part -Force}}
    }
}
if((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $archiveHash){throw 'Sai SHA256 goi Stockfish.'}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$null=[IO.Directory]::CreateDirectory($folder)
$zip=[IO.Compression.ZipFile]::OpenRead($archive)
try{
    $files=[ordered]@{
        'stockfish/Copying.txt'='Copying.txt'
        'stockfish/README.md'='README.md'
        'stockfish/wiki/UCI-Protocol-and-Stockfish-Commands.md'='UCI.md'
        'stockfish/stockfish-windows-x86-64-universal.exe'='stockfish.exe'
    }
    foreach($key in $files.Keys){
        $dest=Join-Path $folder $files[$key]
        if(!(Test-Path -LiteralPath $dest)){
            [IO.Compression.ZipFileExtensions]::ExtractToFile($zip.GetEntry($key),$dest,$false)
        }
    }
}finally{$zip.Dispose()}
if((Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash -ne $exeHash){throw 'Sai SHA256 chuong trinh Stockfish.'}
Write-Output 'Stockfish 19: SHA256 OK.'
