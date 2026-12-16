<?php
declare(strict_types=1);
namespace BanHoi;
if(PHP_SAPI!=='cli') exit;
require_once __DIR__.'/../src/bootstrap.php';
if(!isset($owner)){
    $owner=connectDb(['user'=>getenv('DB_OWNER_USER'),'password'=>getenv('DB_OWNER_PASSWORD')]);
}
$owner->exec("CREATE TABLE IF NOT EXISTS schema_versions (filename VARCHAR(80) PRIMARY KEY, checksum CHAR(64) NOT NULL, applied_at DATETIME DEFAULT CURRENT_TIMESTAMP)");
foreach(glob(ROOT.'/database/*.sql') as $file){
    $name=basename($file);
    $sql=str_replace("\r\n","\n",file_get_contents($file));
    $hash=hash('sha256',$sql);
    $q=$owner->prepare("SELECT checksum FROM schema_versions WHERE filename=?");
    $q->execute([$name]);
    if($old=$q->fetchColumn()){
        demand(hash_equals($old,$hash),"Đã thay đổi bản SQL đã chạy $name");
        continue;
    }
    // Chỉ chạy tập lệnh SQL phiên bản do dự án cung cấp qua kết nối cài đặt.
    $owner->exec($sql);
    $owner->prepare("INSERT INTO schema_versions(filename,checksum) VALUES (?,?)")->execute([$name,$hash]);
    echo "OK $name\n";
}
if(!val("SELECT 1 FROM users WHERE role='admin' AND status='active'")){
    $password=opaque(18);
    $creds=dataDir().'/QUAN-TRI.txt';
    demand(!file_exists($creds),'Đã có tệp thông tin quản trị.');
    tx(function()use($password,$creds){
        $id=insert("INSERT INTO users (username,display_name,password_hash,role,avatar_url) VALUES ('quantri','Quản trị Bàn Hội',?,'admin','tiger')",[password_hash($password,PASSWORD_BCRYPT,['cost'=>11])]);
        query('INSERT INTO preferences(user_id) VALUES (?)',[$id]);
        demand(file_put_contents($creds,"Tai khoan: quantri\r\nMat khau ban dau: $password\r\nDoi mat khau ngay khi dang nhap. Khong chia se tep nay.\r\n")!==false);
    });
    echo "Da tao quan tri vien. Xem QUAN-TRI.txt trong thu muc du lieu rieng.\n";
}
echo "MySQL ".val('SELECT VERSION()').', '.val('SELECT COUNT(*) FROM games')." tro choi.\n";
