<?php
declare(strict_types=1);
namespace BanHoi\Games {
    // Báo lỗi nếu máy thử gọi bộ sinh số của bàn thật trong lúc chọn hành động.
    function random_int(int $min,int $max): int {
        if(!empty($GLOBALS['thinking']))throw new \LogicException('Máy đã thử gieo trước khi quyết định.');
        return \random_int($min,$max);
    }
}
namespace BanHoi {
use BanHoi\Games\{Chess,Colors,Ludo,Town,Skyways,Pearls};
require __DIR__.'/../src/bootstrap.php';
if(PHP_SAPI!=='cli')exit(40);
function check(bool $ok,string $name): void {
    if(!$ok)throw new \RuntimeException('Sai chiến thuật · '.$name);
    echo "Đạt • $name\n";
}
function think(string $engine,array $s): array {
    $GLOBALS['thinking']=true;
    try{return $engine::expert($s);}
    finally{$GLOBALS['thinking']=false;}
}
$s=Chess::init(2,['clock'=>300])+['botLevel'=>'expert'];
foreach(['f2f3','e7e5','g2g4'] as $m)Chess::act($s,$s['turn'],['type'=>'move','move'=>$m]);
check(think(Chess::class,$s)===['type'=>'move','move'=>'d8h4'],'Cờ vua PHP chiếu hết trong một nước');
check(!isset(Chess::view($s,0)['uciPosition']) && count(explode(' ',Chess::fen($s)))===6,'Ẩn lệnh UCI, dựng thế cờ từ PHP');
$s=Colors::init(2,['hand'=>6])+['botLevel'=>'expert'];
$s['hands'][0]=['g9','gs','gr'];$s['discard']=['g4'];$s['suit']='g';
for($n=0;$n<3;$n++){
    $a=think(Colors::class,$s);
    check($s['turn']===0 && $a['declare'] && $a['type']==='card','Sắc màu giữ chuỗi và báo lá cuối · nước '.($n+1));
    Colors::act($s,0,$a);
}
check($s['winners']===[0],'Sắc màu kết thúc trước khi đối thủ được đi');
$s=Colors::init(4,['hand'=>5])+['botLevel'=>'expert'];
$s['hands'][0]=['g9','gs','g1','b2','*w'];$s['discard']=['g4'];$s['suit']='g';
$a=think(Colors::class,$s);
for($j=1;$j<4;$j++){
    $hand=$s['hands'][$j];
    $s['hands'][$j]=array_splice($s['deck'],0,5,$hand);
}
$s['deck']=array_reverse($s['deck']);
check(think(Colors::class,$s)===$a,'Sắc màu giữ nguyên quyết định khi đổi toàn bộ bài kín và đảo chồng rút');
$s['hands'][0]=['*4+','g8'];
check(think(Colors::class,$s)['index']===1,'Không đánh Bão khi còn bài cùng màu');
$s=Ludo::init(2,['safe'=>false]);$s['horses']=[[54,19,-1,-1],[48,-1,-1,-1]];$s['die']=3;
check(think(Ludo::class,$s)['horse']===1,'Cá ngựa ưu tiên đá ngựa đối phương sắp về');
$s['horses'][0]=[57,57,54,57];
check(think(Ludo::class,$s)['horse']===2,'Cá ngựa chốt đích khi đủ bốn quân');
$s['die']=0;
check(think(Ludo::class,$s)===['type'=>'roll'],'Cá ngựa gửi lệnh tung, chỉ PHP quyết định mặt xúc xắc');
$s=Town::init(2,['rounds'=>18]);$s['phase']='buy';$s['pos']=[7,0];
check(think(Town::class,$s)['type']==='buy','Phố hội đầu tư ở lô có triển vọng thu tiền thuê');
$s['round']=18;$s['pos'][1]=12;
check(think(Town::class,$s)['type']==='end','Phố hội không mua đất khi đối thủ không còn cơ hội ghé');
$s['phase']='debt';$s['debt']=30;$s['coins'][0]=0;$s['creditor']=1;$s['owner'][7]=0;
$a=think(Town::class,$s);
check($a===['type'=>'sell','lot'=>7],'Phố hội bán đúng đất của mình để thanh toán nợ');
Town::act($s,0,$a);
check(!$s['debt'] && $s['phase']==='manage','Thanh toán xong tiếp tục đúng giai đoạn');
$s=Skyways::init(2,['wind'=>1]);
$s['owner']=array_fill(0,36,1);
foreach([0,8,10,13,17] as $p)$s['owner'][$p]=0;
$s['steps']=32;$s['wind']=[0,0];$s['owner'][14]=$s['owner'][16]=null;
$s['tiles'][14]='gold';$s['tiles'][16]='cloud';
$a=think(Skyways::class,$s);
check($a['cell']===14,'Cầu Mây giành đèn vàng chung ở hai nước cuối');
Skyways::act($s,0,$a);Skyways::act($s,1,think(Skyways::class,$s));
check($s['winners']===[0],'Cầu Mây tính thắng sau nước đáp trả cuối');
$s=Pearls::init(2,['voyages'=>6]);$s['round']=6;$s['turn']=1;
$s['score']=[13,8];$s['cargo'][1]=6;$s['gems'][1]=[1,1,0];$s['depth']=[1,1,1];
check(think(Pearls::class,$s)===['type'=>'bank'],'Đảo Ngọc giữ chắc chiến thắng thay vì lặn thêm');
$s['score']=[20,14];$s['cargo'][1]=0;$s['gems'][1]=[0,0,0];$s['depth']=[0,0,0];
check(think(Pearls::class,$s)===['type'=>'dive','reef'=>2],'Đảo Ngọc chọn Vực Sâu khi chỉ 7 điểm mới thắng');
$s['score']=[17,0];$s['cargo'][1]=11;$s['gems'][1]=[0,1,1];
check(think(Pearls::class,$s)===['type'=>'dive','reef'=>0],'Đảo Ngọc tính đủ thưởng bộ ba, chọn đường thắng an toàn');
}
