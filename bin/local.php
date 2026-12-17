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
    $origin=$argv[4]??'';
    $sharing=$web===8815;
    if($sharing){
        demand($port===33387 && basename($dir)==='friends'
            && preg_match('~^https://[a-z0-9-]+\.[a-z0-9-]+\.ts\.net:8443$~D',$origin),
            'Địa chỉ chia sẻ không hợp lệ.');
    }else demand($origin==='' && basename($dir)!=='friends','Hồ sơ cục bộ không nhận tên miền.');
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
    if($sharing){
        // Tách dữ liệu và khóa của đường dẫn HTTPS khỏi bản chạy trên máy.
        $c=decode(file_get_contents("$dir/config.json"));
        demand($c['db']['host']==='127.0.0.1' && $c['db']['port']===$port
            && $c['mail']['mode']==='preview' && !$c['oauth']['google']['id'] && !$c['oauth']['facebook']['id']);
        $c['url']=$c['originSocket']=$origin;
        $c['relayOrigin']="http://127.0.0.1:$ws";
        $c['friendsOnly']=true;
        $tmp="$dir/config-".opaque(8).'.tmp';
        demand(file_put_contents($tmp,json_encode($c,JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES|JSON_THROW_ON_ERROR))!==false
            && rename($tmp,"$dir/config.json"),'Không thể ghi cấu hình chia sẻ.');
    }
    demand(config('url')===($sharing?$origin:"http://127.0.0.1:$web") && config('originSocket')===($sharing?$origin:"http://127.0.0.1:$ws")
        && config('db')['host']==='127.0.0.1' && config('db')['port']===$port,'Địa chỉ khác cấu hình cục bộ.');
    demand($web===8785 || config('mail')['mode']==='preview','Môi trường kiểm tra chỉ được tạo thư thử.');
    $apache=$base.'/.local/xampp/apache';
    require __DIR__.'/runtime.php';
    $http=<<<CONF
ServerRoot "$apache"
Listen 127.0.0.1:$web
ServerName 127.0.0.1:$web
ServerTokens Prod
ServerSignature Off
PidFile "$dir/httpd.pid"
ErrorLog "$dir/apache.log"
LogLevel warn
# WinNT giu mot luong khi doi yeu cau HTTP tiep theo tren cung ket noi.
ThreadsPerChild 256
MaxConnectionsPerChild 0
Timeout 30
KeepAlive On
KeepAliveTimeout 4
MaxKeepAliveRequests 500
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
PHPIniDir "$dir"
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
      "max_connections=280\ninnodb_buffer_pool_size=128M\nlog-error=\"$dir/mysql.log\"\npid-file=\"$dir/mysql.pid\"\n".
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
