<?php
declare(strict_types=1);
namespace BanHoi\Games;

use BanHoi\Play;
use function BanHoi\{config,decode,encode,num,row};

// Chỉ chạy bằng PHP CLI trên ván thử vừa tạo của turns.mjs.
if(PHP_SAPI!=='cli')exit(41);
require __DIR__.'/../src/bootstrap.php';
if(realpath(\BanHoi\dataDir())!==realpath(__DIR__.'/../.local/qa')
    || config('url')!=='http://127.0.0.1:8795' || config('mail')['mode']!=='preview'
    || config('db')['host']!=='127.0.0.1' || config('db')['port']!==33367)exit(41);

// Thay hàm trong đúng không gian tên và tiến trình kiểm thử, giữ nguyên xúc xắc của web.
function random_int(int $min,int $max): int {
    if($min!==1 || $max!==6)throw new \LogicException('Không phải xúc xắc sáu mặt');
    return 6;
}

$input=decode(stream_get_contents(STDIN));
$mid=num($input['match']);
$uid=num($input['user']);
$test=row("SELECT m.id FROM matches m JOIN rooms r ON r.id=m.room_id JOIN games g ON g.id=m.game_id
    WHERE m.id=? AND m.version=0 AND m.state='live' AND r.host_id=? AND r.name=? AND r.access_mode='pin'
    AND g.slug IN ('pho','ludo')",[$mid,$uid,$input['room']]);
if(!$test || !preg_match('/^QA-clock-[a-f0-9]{10}$/D',$input['room']))exit(42);
echo encode(Play::command(['match'=>$mid,'version'=>0,'command'=>bin2hex(random_bytes(16)),
    'action'=>['type'=>'roll']],['id'=>$uid]));
