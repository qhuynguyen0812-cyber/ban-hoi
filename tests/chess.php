<?php
declare(strict_types=1);
namespace BanHoi;
use BanHoi\Games\Chess;
require __DIR__.'/../src/bootstrap.php';
function test(bool $p,string $name): void {
    if(!$p)throw new \Exception('Sai: '.$name);
    echo "Đạt • $name\n";
}
function fen(string $s): array {
    [$pos,$turn,$rights,$ep]=explode(' ',$s);
    $board=preg_replace_callback('/[1-8]/',fn($m)=>str_repeat('.',(int)$m[0]),str_replace('/','',$pos));
    return Chess::position($board,(int)($turn==='b'),$rights==='-'?'':$rights,$ep==='-'?-1:(8-(int)$ep[1])*8+ord($ep[0])-97);
}
function countMoves(array $s,int $depth): int {
    $legal=Chess::legal($s);
    if($depth===1)return count($legal);
    $total=0;
    foreach($legal as $m)$total+=countMoves(Chess::step($s,$m),$depth-1);
    return $total;
}
function line(array $s,string $steps): array {
    foreach(explode(' ',$steps) as $m)Chess::act($s,$s['turn'],['type'=>'move','move'=>$m]);
    return $s;
}
$bishop=fen('7k/8/8/8/8/8/8/K1B3r1 w - -')['board'];
test(Chess::noForce($bishop,0) && !Chess::noForce($bishop,1) && !Chess::noForce($bishop),'Hết giờ khi bên còn giờ chỉ có tượng đối đầu xe');
test(Chess::noForce(fen('7k/8/8/8/8/8/4Q3/K1b5 b - -')['board'],1),'Hết giờ khi bên còn giờ chỉ có tượng đối đầu hậu');
test(!Chess::noForce(fen('7k/8/8/8/8/8/3p4/K1B5 w - -')['board'],0),'Đối phương còn tốt có thể chặn đường thoát của vua');
test(!Chess::noForce(fen('7k/8/8/8/8/8/8/K1BB4 w - -')['board'],0),'Hai tượng khác màu ô đủ lực chiếu hết');
$s=Chess::init(2,['clock'=>300]);
test(countMoves($s,1)===20&&countMoves($s,2)===400&&countMoves($s,3)===8902&&countMoves($s,4)===197281,'Cây nước đi vị trí đầu tới độ sâu 4');
$kiwi=fen('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq -');
test(countMoves($kiwi,3)===97862,'Thế Kiwipete có 97.862 nhánh ở độ sâu 3');
test(countMoves(fen('8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - -'),4)===43238,'Cây tàn cuộc xe tốt');
test(line($s,'f2f3 e7e5 g2g4 d8h4')['winners']===[1],'Chiếu hết');
test(line($s,'g1f3 g8f6 f3g1 f6g8 g1f3 g8f6 f3g1 f6g8')['winners']===[],'Lặp thế ba lần');
$castled=line(fen('r3k2r/8/8/8/8/8/8/R3K2R w KQkq -'),'e1g1 e8c8');
test(substr($castled['board'],0,4)==='..kr' && substr($castled['board'],-3)==='RK.' && $castled['rights']==='','Nhập thành hai phía');
test(!in_array('e1g1',fen('4kr2/8/8/8/8/8/8/4K2R w K -')['legal']),'Không nhập thành qua ô bị chiếu');
test(!in_array('g5f6',fen('8/8/8/r4pPK/8/8/8/k7 w - f6')['legal']),'Không được bắt qua đường làm lộ vua');
test(line($s,'e2e4 a7a6 e4e5 d7d5 e5d6')['board'][27]==='.','Bắt tốt qua đường');
foreach(['q','r','b','n'] as $p)test(line(fen('7k/P7/8/8/8/8/8/K7 w - -'),'a7a8'.$p)['board'][0]===strtoupper($p),'Phong cấp '.$p);
test(line(fen('7k/5K2/4Q3/8/8/8/8/8 w - -'),'e6g6')['reason']==='Hết nước đi hợp lệ','Hết nước không bị chiếu');
$half=fen('7k/8/8/8/8/8/8/K1R5 w - -'); $half['half']=99;
test(line($half,'c1c2')['reason']==='Luật 50 nước','50 nước');
test(Chess::noForce(fen('7k/8/8/8/8/8/8/K1B5 w - -')['board']),'Thiếu lực');
Chess::act($s,0,['type'=>'offer']);Chess::act($s,1,['type'=>'accept']);
test($s['winners']===[],'Chấp nhận hòa');
