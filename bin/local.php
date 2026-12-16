<?php
declare(strict_types=1);
namespace BanHoi;
if (PHP_SAPI!=='cli') exit;
require __DIR__.'/../src/bootstrap.php';
$dir=str_replace('\\','/',dataDir());
$base=str_replace('\\','/',realpath(ROOT));
$task=$argv[1]??'';
if($task==='setup'){
    $web=num($argv[2],1025,65000);
    $port=num($argv[3],1025,65000);
    $ws=$web+1;
    if(!is_dir($dir)) mkdir($dir,0700,true);
    if(!is_file("$dir/config.json")){
        $c=decode(file_get_contents(ROOT.'/config.example.json'));
        $c['url']="http://127.0.0.1:$web";
        $c['originSocket']="http://127.0.0.1:$ws";
        $c['db']['port']=$port;
        $c['db']['password']=opaque();
        $c['secret']=opaque(64);
        file_put_contents("$dir/config.json",json_encode($c,JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES));
        $rootPass=opaque();
        file_put_contents("$dir/mysql-owner.json",encode(['user'=>'root','password'=>$rootPass]));
        file_put_contents("$dir/setup.sql","ALTER USER 'root'@'localhost' IDENTIFIED BY '$rootPass';\n".
            "CREATE DATABASE IF NOT EXISTS banhoi CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;\n".
            "CREATE USER IF NOT EXISTS 'banhoi'@'127.0.0.1' IDENTIFIED BY '{$c['db']['password']}';\n".
            "GRANT SELECT, INSERT, UPDATE, DELETE ON banhoi.* TO 'banhoi'@'127.0.0.1';\n");
    }
    demand(config('url')==="http://127.0.0.1:$web" && config('db')['port']===$port,'Cổng khác cấu hình cũ');
    $apache=$base.'/.local/xampp/apache';
    $php=$base.'/.local/php';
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
opcache.revalidate_freq=0
opcache.memory_consumption=64
INI;
    file_put_contents("$php/php.ini",$ini."\n");
    $http=<<<CONF
ServerRoot "$apache"
Listen 127.0.0.1:$web
ServerName 127.0.0.1:$web
ServerTokens Prod
ServerSignature Off
PidFile "$dir/httpd.pid"
ErrorLog "$dir/apache.log"
LogLevel warn
ThreadsPerChild 140
MaxConnectionsPerChild 0
Timeout 30
KeepAlive On
KeepAliveTimeout 3
LoadModule authz_core_module modules/mod_authz_core.so
LoadModule dir_module modules/mod_dir.so
LoadModule env_module modules/mod_env.so
LoadModule headers_module modules/mod_headers.so
LoadModule mime_module modules/mod_mime.so
LoadModule deflate_module modules/mod_deflate.so
LoadModule filter_module modules/mod_filter.so
LoadFile "$php/php8ts.dll"
LoadFile "$php/libssh2.dll"
LoadModule php_module "$php/php8apache2_4.dll"
PHPIniDir "$php"
SetEnv BANHOI_DATA "$dir"
TypesConfig "$apache/conf/mime.types"
AddType font/woff2 .woff2
AddOutputFilterByType DEFLATE text/css text/html application/json image/svg+xml text/javascript application/javascript
DirectoryIndex index.php
<FilesMatch "\.php$">
  SetHandler application/x-httpd-php
</FilesMatch>
Header always set X-Content-Type-Options "nosniff"
Header always set X-Frame-Options "DENY"
Header always set Referrer-Policy "no-referrer"
DocumentRoot "$base/public"
<Directory />
  AllowOverride None
  Require all denied
</Directory>
<Directory "$base/public">
  Options None
  Require all granted
  LimitRequestBody 65536
</Directory>
CONF;
    file_put_contents("$dir/apache.conf",$http."\n");
    file_put_contents("$dir/my.ini","[mysqld]\ndatadir=\"$dir/mysql\"\nbind-address=127.0.0.1\nport=$port\n".
      "mysqlx=OFF\nskip-log-bin\nsecure-file-priv=NULL\nlocal-infile=0\n".
      "max_connections=180\ninnodb_buffer_pool_size=128M\nlog-error=\"$dir/mysql.log\"\npid-file=\"$dir/mysql.pid\"\n".
      "character-set-server=utf8mb4\ncollation-server=utf8mb4_0900_ai_ci\ndefault-time-zone='+00:00'\n");
    echo "Da tao cau hinh rieng cho $web\n";
    exit;
}
if($task==='install'||$task==='shutdown'){
    $owner=connectDb(decode(file_get_contents("$dir/mysql-owner.json")));
    // Tránh thao tác nhầm khi cổng đã được một phiên MySQL khác dùng.
    demand(realpath($owner->query('SELECT @@datadir')->fetchColumn())===realpath("$dir/mysql"),'Sai thư mục MySQL');
    if($task==='shutdown'){ $owner->exec('SHUTDOWN');exit; }
    require __DIR__.'/migrate.php';
    if(is_file("$dir/setup.sql")) unlink("$dir/setup.sql");
} else {
    throw new \RuntimeException('Lệnh không hợp lệ');
}
