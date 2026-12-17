<?php
declare(strict_types=1);
namespace BanHoi;

use PDO;
use PDOException;
use Throwable;
use RuntimeException;

const ROOT = __DIR__ . '/..';
require_once ROOT . '/vendor/autoload.php';
date_default_timezone_set('UTC');
function dataDir(): string {
    return getenv('BANHOI_DATA') ?: ROOT . '/.local/site';
}
function config(?string $key = null): mixed {
    static $options;
    $options ??= json_decode(ltrim(file_get_contents(dataDir().'/config.json'), "\xEF\xBB\xBF"),true,32,JSON_THROW_ON_ERROR);
    if(strlen($options['secret'] ?? '') < 48) throw new RuntimeException('Thiếu khóa ứng dụng');
    return $key ? $options[$key] : $options;
}
function connectDb(?array $cred=null): PDO {
    $c=config('db');
    // Tái sử dụng kết nối theo luồng Apache. Tài khoản cài đặt và tác vụ CLI luôn tách riêng.
    $persistent=$cred===null && PHP_SAPI==='apache2handler';
    $cred ??= $c;
    $pdo=new PDO("mysql:host={$c['host']};port={$c['port']};dbname={$c['schema']};charset=utf8mb4",
        $cred['user'],$cred['password'],[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC,PDO::ATTR_EMULATE_PREPARES=>false,
        PDO::ATTR_PERSISTENT=>$persistent]);
    $pdo->exec("SET time_zone='+00:00', SESSION transaction_isolation='READ-COMMITTED'");
    return $pdo;
}
final class Database {
    private static ?PDO $connection=null;
    public static function get(): PDO {
        return self::$connection ??= connectDb();
    }
    // Sau khi MySQL đóng một kết nối chờ, worker lấy kết nối mới ở vòng sau.
    // Không tự chạy lại câu lệnh đang ghi vì giao dịch có thể đã hoàn thành.
    public static function forget(): void { self::$connection=null; }
}
function db(): PDO { return Database::get(); }
function workerStopping(): bool {
    static $nextCheck=0;
    $time=nowMs();
    if($time<$nextCheck)return false;
    $nextCheck=$time+500;
    $file=dataDir().'/workers.state';
    return is_file($file) && trim(file_get_contents($file))==='stop';
}
function query(string $sql, array $args=[]): \PDOStatement {
    $q=db()->prepare($sql);
    foreach(array_values($args) as $i=>$v){
        $type=is_int($v)||is_bool($v)?PDO::PARAM_INT:($v===null?PDO::PARAM_NULL:PDO::PARAM_STR);
        $q->bindValue($i+1,$v,$type);
    }
    $q->execute();
    return $q;
}
function row(string $sql,array $args=[]): ?array { return query($sql,$args)->fetch() ?: null; }
function rows(string $sql,array $args=[]): array { return query($sql,$args)->fetchAll(); }
function val(string $sql,array $args=[]): mixed { return query($sql,$args)->fetchColumn(); }
function insert(string $sql,array $args=[]): int { query($sql,$args); return (int)db()->lastInsertId(); }
function tx(callable $fn): mixed {
    $db=db();
    if($db->inTransaction()) return $fn();
    for($tries=0;;$tries++){
        $db->beginTransaction();
        try {
            $out=$fn();
            $db->commit();
            return $out;
        } catch(Throwable $e) {
            if($db->inTransaction()) $db->rollBack();
            if($tries<3 && $e instanceof PDOException && in_array($e->errorInfo[1]??0,[1213,1205],true)){
                usleep(random_int(3000,18000));
                continue;
            }
            throw $e;
        }
    }
}
function encode(mixed $a): string { return json_encode($a,JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES|JSON_THROW_ON_ERROR); }
function decode(string $s): array { return json_decode($s,true,128,JSON_THROW_ON_ERROR); }
function nowMs(): int { return (int)floor(microtime(true)*1000); }
function stamp(int $ms): string { return gmdate('Y-m-d H:i:s',intdiv($ms,1000)).sprintf('.%03d',$ms%1000); }
function millis(?string $s): ?int { return $s===null?null:(int)round((float)(new \DateTimeImmutable($s))->format('U.u')*1000); }
function keyFor(string $purpose): string { return hash_hmac('sha256',$purpose,config('secret'),true); }
function digest(string $s): string { return hash('sha256',$s,true); }
function opaque(int $n=32): string { return rtrim(strtr(base64_encode(random_bytes($n)),'+/','-_'),'='); }
function html(string $s): string { return htmlspecialchars($s, ENT_QUOTES|ENT_SUBSTITUTE,'UTF-8'); }

function demand(mixed $ok,string $message='Dữ liệu không hợp lệ.',int $code=422): void {
    if(!$ok) throw new Problem($message,$code);
}
function field(array $a,string $key,int $min,int $max,?string $default=null): string {
    $value=$a[$key]??$default;
    demand(is_string($value) && mb_check_encoding($value) && !preg_match('/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/u',$value));
    $value=trim($value);
    demand(mb_strlen($value)>=$min && mb_strlen($value)<=$max,"Cần nhập từ $min đến $max ký tự.");
    return $value;
}
function num(mixed $v,int $min=1,int $max=PHP_INT_MAX): int {
    demand((is_int($v)||(is_string($v)&&preg_match('/^\d{1,16}$/D',$v))) && $v>=$min && $v<=$max,'Số nằm ngoài phạm vi cho phép.');
    return (int)$v;
}
function choice(mixed $v,array $values): mixed {
    demand(in_array($v,$values,true),'Lựa chọn không hợp lệ.');
    return $v;
}
function flag(mixed $v): bool { demand(is_bool($v)); return $v; }
function limit(string $scope,string $key,int $max,int $secs): void {
    $params=[$scope,digest($key),gmdate('Y-m-d H:i:s',intdiv(time(),$secs)*$secs)];
    query('INSERT INTO rate_limits(scope,key_hash,window_start,attempts) VALUES (?,?,?,1) ON DUPLICATE KEY UPDATE attempts=attempts+1',$params);
    demand(val('SELECT attempts FROM rate_limits WHERE scope=? AND key_hash=? AND window_start=?',$params)<=$max,
        'Thao tác quá nhanh. Anh chị vui lòng thử lại sau ít phút.',429);
}
function pageArgs(array $a,int $size=12): array {
    $page=num($a['page']??1,1,10000);
    return [$size,($page-1)*$size,$page];
}
function pattern(string $q): string {return '%'.strtr($q,['!'=>'!!','%'=>'!%','_'=>'!_']).'%';}
function queueEvent(string $event,array $users=[],array $publicData=[]): void {
    $audience=array_values(array_unique(array_map('intval',array_filter($users))));
    if(!$audience && !in_array($event,['lobby','broadcast'],true)) return;
    query("INSERT INTO outbox(channel,dedup_key,payload,due_at) VALUES ('socket',?,?,NOW(3))",
        [opaque(),encode(['event'=>$event,'users'=>$audience,'data'=>$publicData])]);
}
function notify(int $uid,string $title,string $text,string $link='',string $kind='info'): void {
    if(!val('SELECT web_on FROM preferences WHERE user_id=?',[$uid])) return;
    query('INSERT INTO notifications(user_id,kind,content) VALUES (?,?,?)',[$uid,$kind,encode(compact('title','text','link'))]);
    queueEvent('inbox',[$uid]);
}
function blocked(int $a,int $b): bool {
    return (bool)val('SELECT 1 FROM blocks WHERE (blocker_id=? AND blocked_id=?) OR (blocker_id=? AND blocked_id=?)',[$a,$b,$b,$a]);
}
function friends(int $a,int $b): bool {
    return (bool)val("SELECT 1 FROM friendships WHERE low_id=? AND high_id=? AND status='accepted'",[min($a,$b),max($a,$b)]);
}
function guardMember(array $user): void { demand($user['role']!=='guest','Tính năng này dành cho thành viên. Hãy đăng ký hoặc đăng nhập.',403); }
function guardAdmin(array $user): void { demand($user['role']==='admin','Chỉ quản trị viên được thực hiện thao tác này.',403); }
