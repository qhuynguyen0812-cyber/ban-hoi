<?php
declare(strict_types=1);
namespace BanHoi;
use BanHoi\Games\Xiangqi as X;
require __DIR__.'/../src/bootstrap.php';

$count=0;
function verify(bool $condition,string $what): void {
    global $count;
    if(!$condition)throw new \RuntimeException($what);
    $count++;
}
function illegal(callable $f,string $what): void {
    try{$f();}catch(Problem){verify(true,$what);return;}
    verify(false,$what);
}
function pos(string $pieces,int $turn=0): array {
    $b=str_repeat('.',90);
    foreach(explode(' ',$pieces) as $v)$b[(9-(int)$v[2])*9+ord($v[1])-97]=$v[0];
    return X::position($b,$turn);
}
function moves(array $s,string $yes,string $no=''): void {
    foreach(array_filter(explode(' ',$yes)) as $m)verify(in_array($m,$s['legal'],true),"Thiếu $m");
    foreach(array_filter(explode(' ',$no)) as $m)verify(!in_array($m,$s['legal'],true),"Thừa $m");
}
function line(array $s,string $moves): array {
    foreach(explode(' ',$moves) as $m){
        verify(!isset($s['winners']),"Kết thúc sớm trước $m");
        X::act($s,$s['turn'],['type'=>'move','move'=>$m]);
    }
    return $s;
}
function perft(array $s,int $depth): int {
    $moves=X::legal($s);
    if($depth===1)return count($moves);
    $n=0;
    foreach($moves as $m)$n+=perft(X::step($s,$m),$depth-1);
    return $n;
}
$s=X::init(2,['clock'=>180]);
verify($s['clocks']===[180000,180000] && $s['turn']===0 && !$s['check'],'Giờ và bên đi trước');
verify(X::fen($s)==='rnbakabnr/9/1c5c1/p1p1p1p1p/9/9/P1P1P1P1P/1C5C1/9/RNBAKABNR w - - 0 1','Thế đầu');
foreach([1=>44,2=>1920,3=>79666] as $depth=>$nodes)verify(perft($s,$depth)===$nodes,"Cây nước cấp $depth");
moves($s,'b2e2 b2b9 b0c2 e0e1 c0e2 d0e1','b2b7 b2b8 b2b0 e0e9 a0a4 b0d1 e3f3 e3e2 e3e5');
moves(pos('Ke0 ke9 Re3'),'e3e8 e3e1','e3d3 e3i3 e3e9');
moves(pos('Ke0 ke9 Pe4 Ad0 Bc4 Nd5 Pc5 Pb3'),'d0e1 d5f6 d5e7 c4e2','d0c1 c4a2 c4e6 c4a6 d5b6 d5b4');
moves(pos('Kd0 ke9 Pf5 Pa9 pg6'),'f5e5 f5g5 f5f6 a9b9','f5f4 a9a8 d0c0 d0e1');
moves(pos('Kd0 ke9 pg4 pa0',1),'g4g3 g4f4 g4h4 a0b0','g4g5 a0a1 e9d8');
moves(pos('Kf1 ke9 Cb3 Pb4 rb6 nb8 pg3'),'b3b6 b3f3 b3a3 b3b0','b3g3 b3b5 b3b8');
moves(pos('Ke0 kd9 ca0 Pa1 Rd2'),'d2d1','d2d0');
verify(pos('Ke0 kd9 ca0 Pa1 Rd2')['check']===false,'Pháo không ngòi');
verify(pos('Ke0 kd9 ca0 Pb0')['check'],'Pháo có ngòi');
verify(!pos('Ke0 kd9 ca0 Pb0 Pc0')['check'],'Pháo hai ngòi');
verify(pos('Ke0 kd9 nc1')['check'] && !pos('Ke0 kd9 nc1 Pd1')['check'],'Cản chân Mã khi chiếu');
verify(pos('Ke0 kd9 pe1')['check'] && pos('Ke0 kd9 pf0')['check'],'Tốt chiếu');
verify(pos('Ke0 ke9')['check'],'Lộ mặt Tướng');
moves(pos('Ke0 kd9 re6 Ra1'),'a1e1 e0f0','a1b1 e0d0 e0e1');
$mate=pos('Kd0 ke9 Rf7 Ra8 Nc7');
$done=line($mate,'a8e8');
verify($done['winners']===[0] && $done['reason']==='Chiếu bí','Chiếu bí');
$stuck=line(pos('Kd0 ke9 Rf6 Ra7'),'a7a8');
verify($stuck['winners']===[0] && $stuck['reason']==='Hết nước đi hợp lệ' && !$stuck['check'],'Bí nước vẫn thua');
$force=line(pos('Ke0 kd9 Bc0 pe2'),'c0e2');
verify($force['winners']===[] && $force['reason']==='Hai bên chỉ còn quân phòng thủ','Chỉ còn quân thủ');
$draw=line($s,'b0c2 b9c7 c2b0 c7b9 b0c2 b9c7 c2b0 c7b9');
verify($draw['winners']===[] && $draw['reason']==='Lặp thế ba lần','Hòa lặp thế');
$loop=line(pos('Kf0 ke9 Rd7'),'d7e7 e9d9 e7d7 d9e9 d7e7 e9d9 e7d7 d9e9');
verify($loop['winners']===[1] && $loop['reason']==='Đỏ chiếu dai','Chiếu dai bị xử thua');
$loop=line(pos('Kf0 ke9 Re7',1),'e9d9 e7d7 d9e9 d7e7 e9d9 e7d7 d9e9 d7e7');
verify($loop['winners']===[1] && $loop['reason']==='Đỏ chiếu dai','Lặp khi bên bị chiếu đang đi');
$limit=$s;$limit['half']=119;
verify(line($limit,'g3g4')['winners']===[],'Hòa sau 120 nửa nước');
$reset=line($limit,'b2b9');
verify(!$reset['half'] && count($reset['trail'])===1 && !isset($reset['winners']),'Đặt lại bộ đếm khi bắt');
foreach(['b2b7','g3g4q','e7e5',[],null] as $move)illegal(fn()=>X::act($s,0,['type'=>'move','move'=>$move]),'Nước giả');
illegal(fn()=>X::act($s,1,['type'=>'move','move'=>'b2e2']),'Sai lượt');
illegal(fn()=>X::act($s,1,['type'=>'offer']),'Mời hòa trái lượt');
X::act($s,0,['type'=>'offer']);
illegal(fn()=>X::act($s,0,['type'=>'accept']),'Tự nhận hòa');
$agreement=$s;
X::act($agreement,1,['type'=>'accept']);
verify($agreement['winners']===[],'Hòa do thỏa thuận');
X::act($s,1,['type'=>'decline']);
illegal(fn()=>X::act($s,0,['type'=>'offer']),'Không spam lời mời');
$s['botLevel']='expert';
$after=line($s,'h2e2 b9c7');
verify(str_ends_with($after['uciPosition'],' moves h3e3 b10c8'),'Tọa độ UCI');
foreach([0,1,null] as $seat){
    $view=X::view($after,$seat);
    verify(!array_intersect(['uciPosition','trail','offeredAt'],array_keys($view)),'Chỉ gửi thông tin công khai');
}
foreach([$mate,$s,$after] as $test){
    $easy=X::bot($test);$hard=X::expert($test);
    moves($test,$easy['move'].' '.$hard['move']);
    if($test===$mate)verify(line($test,$hard['move'])['winners']===[0],'Máy PHP thấy đòn kết thúc');
}
echo "Đạt $count kiểm tra Cờ tướng.\n";
