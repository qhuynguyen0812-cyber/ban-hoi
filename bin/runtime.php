<?php
// Tạo cấu hình trước khi Composer có mặt. Không đọc thông tin đăng nhập của người dùng.
declare(strict_types=1);
if(PHP_SAPI!=='cli')exit;
$base=str_replace('\\','/',dirname(__DIR__));
$php=$base.'/.local/php';
$ca=$base.'/.local/ca.pem';
if(!is_file($ca)){
    $contents=file_get_contents('phar://'.$base.'/.local/composer.phar/vendor/composer/ca-bundle/res/cacert.pem');
    if(!$contents||!str_contains($contents,'BEGIN CERTIFICATE')||file_put_contents($ca,$contents)===false){
        throw new RuntimeException('Không thể tạo gói chứng chỉ HTTPS.');
    }
}
// Apache trên Windows có thể nạp PHP ở địa chỉ bộ nhớ khác nhau. Tách bộ đệm giữa các hồ sơ.
$pool=$dir??$php;
$cache=$pool.'/opcache';
if(!is_dir($cache)&&!mkdir($cache,0700,true)&&!is_dir($cache))throw new RuntimeException('Không tạo được thư mục OPcache.');
$cacheId='banhoi_'.substr(hash('sha256',$pool),0,20);
$ini=<<<INI
extension_dir="$php/ext"
extension=mbstring
extension=pdo_mysql
extension=openssl
extension=curl
extension=zip
extension=sodium
extension=intl
date.timezone=UTC
curl.cainfo="$base/.local/ca.pem"
openssl.cafile="$base/.local/ca.pem"
display_errors=Off
log_errors=On
error_reporting=E_ALL
expose_php=Off
post_max_size=1M
allow_url_include=Off
zend_extension=opcache
opcache.enable=1
opcache.enable_cli=0
opcache.cache_id="$cacheId"
opcache.file_cache="$cache"
opcache.file_cache_fallback=1
opcache.revalidate_freq=0
opcache.memory_consumption=64
INI;
if(file_put_contents("$pool/php.ini",$ini."\n")===false)throw new RuntimeException('Không ghi được php.ini.');
