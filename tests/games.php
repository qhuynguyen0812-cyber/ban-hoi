<?php
declare(strict_types=1);
namespace BanHoi;
use BanHoi\Games\{Colors,Ludo,Town};
require __DIR__.'/../src/bootstrap.php';
function check(bool $ok,string $name): void {
    if(!$ok)throw new \Exception('Sai: '.$name);
    echo "Đạt • ".$name."\n";
}
function rejects(callable $go): bool {
    try{$go();}catch(Problem){return true;}
    return false;
}
$s=Colors::init(6,['hand'=>6]);
check(count($s['deck'])===68 && count($s['hands'][5])===6 && strlen($s['discard'][0])===2,'Bộ bài 105 lá, 6 người');
$s=Colors::init(2,['hand'=>6]);
$s['hands']=[['g1','*4+','*w'],['y1','b2']];$s['discard']=['g5'];$s['suit']='g';
check(Colors::legal($s,0)===[0,2] && rejects(fn()=>Colors::act($s,0,['type'=>'card','index'=>1,'suit'=>'r'])),'Bão +4 bị chặn khi có lá cùng màu');
check(rejects(fn()=>Colors::act($s,0,['type'=>'card','index'=>2])),'Đổi màu cần chọn chất');
Colors::act($s,0,['type'=>'card','index'=>2,'suit'=>'r']);
check($s['suit']==='r' && $s['turn']===1,'Đổi màu');
$s['hands'][1]=['rr','g4'];
Colors::act($s,1,['type'=>'card','index'=>0]);
check(count($s['hands'][1])===3 && $s['turn']===1,'Đảo chiều hai người và phạt quên báo');
$s['hands'][1]=['*4+','g8'];
Colors::act($s,1,['type'=>'card','index'=>0,'declare'=>true,'suit'=>'g']);
check(count($s['hands'][1])===1&&count($s['hands'][0])===6&&$s['turn']===1,'Báo lá cuối và phạt rút bốn');
$s['hands'][0]=['g5','g2+','*w','*4+'];Colors::act($s,1,['type'=>'card','index'=>0]);
check($s['winners']===[1] && $s['score']===[0,80],'Chấm điểm theo lá còn lại');
$s['deck']=[];$s['discard']=['b1','g3'];
Colors::act($s,$s['turn'],['type'=>'draw']);
check($s['discard']===['g3'],'Giữ lá trên cùng khi xào lại');
$spec=Colors::view($s,null);
check(!$spec['hand']&&!isset($spec['hands'])&&!isset($spec['deck'])&&!isset($spec['discard']) && $spec['legal']===[],'Khán giả không nhìn thấy lá riêng');
$s=Ludo::init(2,['safe'=>false]);
$s['die']=5;check(Ludo::legal($s)===[],'Không xuất ngựa với 5');
$s['die']=6;Ludo::act($s,0,['type'=>'horse','horse'=>0]);
check($s['turn']===0 && $s['horses'][0][0]===0,'Đổ sáu xuất quân và thêm lượt');
$s['horses'][1][1]=30;$s['die']=4; Ludo::act($s,0,['type'=>'horse','horse'=>0]);
check($s['horses'][1][1]===-1 && $s['horses'][0][0]===4,'Đá đối thủ');
$s=Ludo::init(2,['safe'=>true]); $s['horses'][1][0]=26;$s['die']=6;
check(!Ludo::legal($s),'Vạch an toàn');
$s['horses'][0]=[57,57,57,55]; $s['die']=3;
check(!Ludo::legal($s),'Không vượt đích');
$s['die']=2; Ludo::act($s,0,['type'=>'horse','horse'=>3]);
check($s['winners']===[0],'Đúng đích đủ bốn ngựa');
$s=Ludo::init(3,['safe'=>false]);$s['score']=[2,0,0];$s['horses'][0]=[57,57,8,2];$s['out']=[0];$s['die']=5;
Ludo::withdraw($s,0);
check($s['turn']===1 && $s['die']===0 && $s['score'][0]===0 && $s['horses'][0]=== [-1,-1,-1,-1],'Rút khỏi bàn ba người trả quân và điểm, không giữ lượt');
$s=Town::init(2,['rounds'=>8]);$s['pos'][0]=1;
check(count(Town::map())===40 && rejects(fn()=>Town::act($s,0,['type'=>'buy'])),'Bốn mươi ô và ngăn mua trước khi đến');
Town::land($s); Town::act($s,0,['type'=>'buy','price'=>0]);
check($s['owner'][1]===0 && $s['coins'][0]===1390,'Máy chủ định giá đất');
for($k=0;$k<3;$k++)Town::act($s,0,['type'=>'build','lot'=>1]);
check($s['coins'][0]===1240 && rejects(fn()=>Town::act($s,0,['type'=>'build','lot'=>1])),'Giới hạn xây ba tầng');
Town::act($s,0,['type'=>'sell','lot'=>1]);
check($s['level'][1]===2 && $s['coins'][0]===1275,'Bán lại với giá 70%');
Town::act($s,0,['type'=>'end']);$s['pos'][1]=1;Town::land($s);
check($s['coins']===[1352,1423],'Chuyển tiền thuê theo tầng');
$s['coins'][1]=10;$s['owner'][5]=1;Town::land($s);
check($s['phase']==='debt' && $s['debt']===67 && rejects(fn()=>Town::act($s,1,['type'=>'end'])),'Yêu cầu bán tài sản trả nợ');
Town::act($s,1,['type'=>'sell','lot'=>5]);
check($s['debt']===0 && $s['coins'][0]===1429,'Tất toán khoản nợ');
$s['pos'][1]=26;Town::land($s);
check($s['jail'][1]===2 && $s['pos'][1]===10,'Tạm giữ');
$s['pos'][1]=1;$s['coins'][1]=1;Town::land($s);
check($s['winners']===[0] && $s['out']===[1],'Phá sản');
foreach([[Colors::class,['hand'=>6],6],[Ludo::class,['safe'=>false],4],[Town::class,['rounds'=>18],4]] as [$engine,$rules,$max]){
    $total=0;
    for($run=0;$run<60;$run++){
        $n=2+$run%($max-1);
        $s=$engine::init($n,$rules);
        for($k=0;$k<4000 && !isset($s['winners']);$k++){
            $actor=$s['turn'];
            if(in_array($actor,$s['out'],true))throw new \Exception('Lượt của người đã bị loại');
            $engine::act($s,$actor,$engine::bot($s));
            if(isset($s['coins']) && min($s['coins'])<0)throw new \Exception('Tiền âm');
            if(isset($s['hands']) && array_sum(array_map('count',$s['hands']))+count($s['deck'])+count($s['discard'])!==105)throw new \Exception('Mất bài');
        }
        if(!isset($s['winners']))throw new \Exception('Kẹt ván '.$engine);
        $total+=$k;
    }
    check($total>60,"60 ván $engine · $total lệnh đến khi kết thúc");
}
