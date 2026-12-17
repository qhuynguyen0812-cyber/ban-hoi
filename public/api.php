<?php
declare(strict_types=1);
namespace BanHoi;
require __DIR__.'/../src/bootstrap.php';

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header("Content-Security-Policy: default-src 'none'; frame-ancestors 'none'");
header('X-Content-Type-Options: nosniff');

function reply(int $status,array $data): never {
    $s=encode($data+['now'=>nowMs()]);
    http_response_code($status);
    echo $s;
    exit;
}
function pulse(?array $u): array {
    if(!$u)return ['room'=>null,'queued'=>null,'unread'=>0];
    $id=$u['id'];
    Auth::touch($id);
    $room=row('SELECT r.id,r.code,r.state,r.version,r.mode,g.slug FROM room_seats s JOIN rooms r ON r.id=s.room_id JOIN games g ON r.game_id=g.id WHERE s.user_id=?',[$id]);
    $queued=row("SELECT g.slug,q.capacity,q.elo,UNIX_TIMESTAMP(q.expires_at)*1000 AS untilMs FROM queue_entries q JOIN games g ON q.game_id=g.id WHERE user_id=? AND q.expires_at>NOW(3)",[$id]);
    $unread=val('SELECT COUNT(*) FROM notifications WHERE user_id=? AND read_at IS NULL',[$id]);
    return compact('room','queued','unread');
}
function getApi(string $op,array $a): mixed {
    $u=Auth::current(!in_array($op,['boot','home','games','game','rooms','ranking','search','profile','comments','ticket','summary'],true));
    if($op==='boot'){
        $providers=array_keys(array_filter(config('oauth'),fn($v)=>$v['id'] && $v['secret']));
        return ['csrf'=>Auth::csrf(),'user'=>$u,'canRefresh'=>!$u && !empty($_COOKIE['bh_refresh']),'socket'=>Auth::ticket($u),
            'providers'=>$providers,'community'=>config('community'),'contact'=>config('contact'),'games'=>Catalog::games(),'avatars'=>Auth::AVATARS]+pulse($u);
    }
    return match($op){
        'ticket'=>Auth::ticket($u), 'pulse'=>pulse($u),
        'home'=>Catalog::home(), 'games'=>Catalog::games($a), 'game'=>Catalog::game($a),
        'rooms'=>Catalog::rooms($a),'ranking'=>Catalog::leaders($a),'search'=>Catalog::search($a),
        'profile'=>Catalog::profile($a,$u),'history'=>Catalog::history($a,$u),
        'room'=>Rooms::read($a,$u),'replay'=>Play::replay($a,$u),'summary'=>Play::summary($a),
        'comments','friends','messages','notifications'=>Community::get($op,$a,$u),
        'admin'=>Admin::read($a,$u),
        default=>throw new Problem('Không có dữ liệu này.',404)
    };
}
function postApi(string $op,array $a): mixed {
    Auth::checkRequest();
    if($op==='refresh')return Auth::refresh();
    if($op==='logout')return Auth::logout();
    if(in_array($op,['forgot','reset','verify','unsubscribe'],true))return Auth::recover($op,$a);
    if(in_array($op,['guest','login','register'],true))return Auth::login($op,$a,Auth::current(false));
    $u=Auth::current();
    Auth::touch($u['id']);
    return match($op){
        'profile.save','preferences','password.change','email.change','email.resend','account.delete'=>Auth::settings($op,$a,$u),
        'create','quick','join','watch','ranked','cancel','ready','settings','bot','kick','leave','invite','start','close'=>Rooms::action($op,$a,$u),
        'play'=>Play::command($a,$u),
        'friend','message','report','support','comment','like','read'=>Community::action($op,$a,$u),
        'admin'=>Admin::action($a,$u),
        default=>throw new Problem('Không hỗ trợ thao tác này.',404)
    };
}
try{
    $op=field($_GET,'op',1,36);
    $method=$_SERVER['REQUEST_METHOD'];
    if($method==='GET')$data=getApi($op,$_GET);
    elseif($method==='POST'){
        $raw=file_get_contents('php://input',false,null,0,65537);
        demand(strlen($raw)<=65536,'Nội dung quá dài.',413);
        try{$a=decode($raw);}catch(\JsonException|\TypeError){throw new Problem('Dữ liệu gửi lên không hợp lệ.',400);}
        $data=postApi($op,$a);
    }else throw new Problem('Phương thức không hợp lệ.',405);
    reply(200,['data'=>$data]);
}catch(Problem $e){
    reply($e->getCode(),['error'=>$e->getMessage()]);
}catch(\Throwable $e){
    if($e instanceof \PDOException && ($e->errorInfo[1]??0)===1062)
        reply(409,['error'=>'Tên, email hoặc mục này đã tồn tại. Vui lòng kiểm tra lại.']);
    $id=opaque(6);
    error_log('Bàn Hội '.$id.' '.$e->getMessage().' · '.$e->getFile().':'.$e->getLine());
    reply(500,['error'=>'Không thể xử lý lúc này. Mã tra cứu '.$id]);
}
