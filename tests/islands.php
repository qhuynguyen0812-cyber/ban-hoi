<?php
declare(strict_types=1);
// CLI riêng. Mô phỏng từng mặt xúc xắc để kiểm đủ cả hai phía của mọi ngưỡng.
namespace BanHoi\Games {
    function random_int(int $min,int $max): int {
        if(isset($GLOBALS['testFace'])){
            if([$min,$max]!==[1,20])throw new \Exception('Sai khoảng gieo');
            return $GLOBALS['testFace'];
        }
        return \random_int($min,$max);
    }
}
namespace BanHoi {
use BanHoi\Games\{Skyways,Pearls};
require __DIR__.'/../src/bootstrap.php';
function test(bool $ok,string $why): void {if(!$ok)throw new \RuntimeException($why);}
function reject(callable $fn): void {
    try{$fn();}catch(Problem $p){return;}
    throw new \RuntimeException('Chấp nhận lệnh không hợp lệ');
}
function winOrder(array $s): array {
    $scores=array_diff_key($s['score'],array_flip($s['out']));
    return array_keys($scores,max($scores),true);
}
// Tính riêng theo khoảng cách Manhattan, không dùng hàm sinh đường trong trò.
function oracle(array $s,int $i): array {
    $legal=[];
    $flags=array_keys($s['owner'],$i,true);
    foreach(array_keys($s['owner'],null,true) as $p){
        $dist=9;$side=[];
        foreach($flags as $q){
            $x=$p%6-$q%6;
            $y=intdiv($p,6)-intdiv($q,6);
            if($x && $y)continue;
            $d=abs($x)+abs($y);
            $dist=min($dist,$d);
            if($d===1)$side[]=$q-$p;
        }
        if($dist>1+min(1,$s['wind'][$i]))continue;
        $bonus=0;
        foreach([1,6] as $step)if(in_array($step,$side,true) && in_array(-$step,$side,true))$bonus+=2;
        $legal[$p]=[$dist===2,$bonus,$bonus+($s['tiles'][$p]==='gold'?4:1)];
    }
    return $legal;
}
$long=in_array('--long',$argv,true);
test(Play::engine('cau-may')===Skyways::class && Play::engine('dao-ngoc')===Pearls::class,'Thiếu luật');
foreach([0,4,-1,2.5,'abc'] as $n)reject(fn()=>Rooms::rule('cau-may',['wind'=>$n]));
foreach([0,3,5,7,13,90] as $n)reject(fn()=>Rooms::rule('dao-ngoc',['voyages'=>$n]));
reject(fn()=>Skyways::init(3,['wind'=>1]));
reject(fn()=>Pearls::init(7,['voyages'=>6]));
$s=Skyways::init(2,['wind'=>1]);
foreach([['type'=>'bridge','cell'=>0],['type'=>'bridge','cell'=>5],['type'=>'bridge','cell'=>7],
    ['type'=>'bridge','cell'=>36],['type'=>'bridge','cell'=>-1],['type'=>'dive'],['type'=>'bridge','cell'=>false]] as $a){
    $old=$s;
    reject(function()use(&$s,$a){Skyways::act($s,0,$a);});
    test($s===$old,'Lệnh sai làm thay đổi bản đồ');
}
reject(fn()=>Skyways::act($s,1,['type'=>'bridge','cell'=>34]));
$s['owner'][1]=1;$s['tiles'][2]='wind';
Skyways::act($s,0,['type'=>'bridge','cell'=>2,'wind'=>99,'points'=>999]);
test($s['wind']===[1,1] && $s['owner'][1]===1 && $s['score']===[1,0],'Bay qua cờ đối thủ và hoàn gió');
$s['owner'][8]=$s['owner'][13]=$s['owner'][15]=$s['owner'][20]=1;
$s['tiles'][14]='gold';
Skyways::act($s,1,['type'=>'bridge','cell'=>14]);
test($s['score']===[1,8] && $s['wind'][1]===1,'Đèn vàng và hai cầu vuông góc');
$s['owner']=array_fill(0,36,0);$s['owner'][35]=1;
$s['owner'][3]=$s['owner'][4]=null;$s['wind']=[0,0];
Skyways::act($s,0,['type'=>'bridge','cell'=>3]);
test($s['turn']===0 && !isset($s['winners']),'Bỏ lượt đúng bên không còn đường');
$s['score']=[0,Skyways::legal($s)[4]['points']];
Skyways::act($s,0,['type'=>'bridge','cell'=>4]);
test($s['winners']===[0,1] && Skyways::legal($s)===[],'Hòa điểm khi kín bàn');
echo "Đạt • Cầu Mây từ chối nước sai, bay qua cờ, hoàn gió, nối hai trục, hết đường và hòa.\n";

$s=Skyways::init(2,['wind'=>2]);
foreach([1,34,2,33] as $p)Skyways::act($s,$s['turn'],['type'=>'bridge','cell'=>$p]);
test($s['turn']===1 && $s['steps']===4 && Skyways::view($s,1)['nextGust']===4,'Đổi gió sau bốn cờ mới');
$s['owner']=array_fill(0,36,0);$s['owner'][35]=1;$s['owner'][34]=$s['owner'][1]=null;
$s['wind']=[0,0];$s['steps']=31;
Skyways::act($s,1,['type'=>'bridge','cell'=>34]);
test($s['turn']===0 && !isset($s['winners']) && Skyways::view($s,0)['nextGust']===null,'Không treo lượt thưởng khi hết đường');
$skyCount=$long?1200:30;
$moves=0;$gusts=0;$layout=[];$wins=[0,0,0];$skips=0;
for($game=0;$game<$skyCount;$game++){
    $s=Skyways::init(2,['wind'=>1+$game%3]);
    $layout[implode('',$s['tiles'])]=1;
    $counts=array_count_values($s['tiles']);
    test($s['tiles']===array_reverse($s['tiles']) && $counts['wind']===4 && $counts['gold']===8,'Đảo đặc biệt có cặp trùng');
    while(!isset($s['winners'])){
        $i=$s['turn'];$opt=oracle($s,$i);
        $view=Skyways::view($s,null);
        test($s['steps']<34 && $opt && array_keys($view['legal'])===array_keys($opt),'Danh sách đảo sáng');
        foreach($opt as $p=>$expected){
            $m=$view['legal'][$p];
            test($s['owner'][$m['from']]===$i && [$m['far'],$m['bonus'],$m['points']]===$expected,'Giá và điểm dự kiến');
        }
        $a=$game%4===0?['type'=>'bridge','cell'=>array_rand($opt)]:Skyways::bot($s);
        $old=$s;$p=$a['cell'];
        Skyways::act($s,$i,$a);
        test($s['owner'][$p]===$i && $s['score'][$i]-$old['score'][$i]===$opt[$p][2],'Điểm sau khi cắm cờ');
        test($s['wind'][$i]===$old['wind'][$i]-(int)$opt[$p][0]+(int)($s['tiles'][$p]==='wind'),'Chi phí bay');
        if(!isset($s['winners'])){
            $expected=$s['steps']%4===0?$i:1-$i;
            if(!oracle($s,$expected)){$expected=1-$expected;$skips++;}
            if($s['steps']%4===0 && $expected===$i)$gusts++;
            test($s['turn']===$expected,'Bỏ nhầm lượt hoặc lỗi đổi gió');
        }
        $moves++;
    }
    test($s['steps']===34 && !in_array(null,$s['owner'],true) && $s['winners']===winOrder($s),'Kết thúc Cầu Mây');
    $wins[count($s['winners'])===2?2:$s['winners'][0]]++;
}
echo "Đạt • Cầu Mây $skyCount ván, $moves nước, ".count($layout)." bản đồ, $skips lượt bỏ, $gusts lần thêm lượt đổi gió. Thắng 1, thắng 2, hòa ".encode($wins).".\n";

$s=Pearls::init(3,['voyages'=>6]);
reject(fn()=>Pearls::act($s,0,['type'=>'bank']));
reject(fn()=>Pearls::act($s,1,['type'=>'dive','reef'=>0]));
reject(fn()=>Pearls::act($s,0,['type'=>'dive','reef'=>3]));
reject(fn()=>Pearls::act($s,0,['type'=>'dive','reef'=>'0e3']));
reject(fn()=>Pearls::act($s,0,['type'=>'unknown']));
test(Pearls::timeout($s)===['type'=>'dive','reef'=>0],'Thuyền trống hết giờ');
$cases=0;
foreach([0,1,2] as $k)for($level=0;$level<=4;$level++){
    $hits=0;
    for($face=1;$face<=20;$face++){
        $GLOBALS['testFace']=$face;
        $s=Pearls::init(2,['voyages'=>6]);
        $s['depth'][$k]=$level;$s['cargo'][0]=9;$s['gems'][0][0]=1;$s['score'][0]=5;
        $site=Pearls::view($s,null)['reefs'][$k];
        $risk=min(80,[0,15,35][$k]+15*$level);
        $gain=[2,4,7][$k]+$level;
        test($site['risk']===$risk && $site['value']===$gain,'Bảng giá và xoáy');
        test(Pearls::timeout($s)===['type'=>'bank'],'Cất kho khi hết giờ');
        Pearls::act($s,0,['type'=>'dive','reef'=>$k,'roll'=>99,'hit'=>false,'value'=>900]);
        $hit=$face<=$risk/5;
        test($s['last']['hit']===$hit && $s['last']['roll']===$face && $s['turn']===1,'Máy chủ quyết định xúc xắc');
        test($s['score']===[5,0] && $s['cargo']===[($hit?0:9+$gain),0],'Xoáy chỉ tác động thuyền');
        test($s['depth'][$k]===($hit?0:min(4,$level+1)),'Biến đổi rủi ro');
        $hits+=(int)$hit;$cases++;
    }
    test($hits*5===$risk,'Sai xác suất được hiển thị');
}
$s=Pearls::init(3,['voyages'=>6]);$s['depth']=[4,0,3];
$s['gems'][0]=[2,1,0];$s['cargo'][0]=8;
Pearls::act($s,0,['type'=>'dive','reef'=>2]);
test($s['score'][0]===23 && !$s['cargo'][0] && $s['depth']===[4,0,4] && $s['gems'][0]===[0,0,0],'Thưởng bộ ba không hạ sóng');
$s['cargo'][1]=11;
Pearls::act($s,1,['type'=>'bank']);
test($s['score'][1]===11 && $s['depth']===[3,0,3],'Về bến giảm từng bãi');
$s['round']=6;$s['score']=[10,10,99];$s['out'][]=2;
Pearls::withdraw($s,2);
test($s['winners']===[0,1],'Rút lượt chót không cộng điểm người bỏ cuộc');
$s=Pearls::init(4,['voyages'=>6]);$s['out']=[1];
Pearls::withdraw($s,1);
test($s['turn']===0 && $s['round']===1,'Rời ngoài lượt');
$s['round']=6;
Pearls::act($s,0,['type'=>'dive','reef'=>0]);
test($s['turn']===2 && $s['score'][0]===2 && !$s['cargo'][0],'Tự cất vòng chót và bỏ qua người rời');
unset($GLOBALS['testFace']);
echo "Đạt • Đảo Ngọc $cases phép thử xúc xắc, bộ ba, kho, hết giờ, rút ngoài lượt và hòa.\n";
$pearlCount=0;$actions=0;$sets=0;$whirls=0;
foreach([6,9,12] as $limit)for($n=2;$n<=6;$n++){
    for($game=0;$game<($long?200:10);$game++){
        $s=Pearls::init($n,['voyages'=>$limit]);$pearlCount++;
        for($j=0;$j<$n*$limit;$j++){
            $i=$s['turn'];
            test($s['round']===intdiv($j,$n)+1 && $i===$j%$n,'Thứ tự vòng đi biển');
            $before=$s;
            $a=$game%2===0?Pearls::bot($s):($s['cargo'][$i] && !random_int(0,4)?['type'=>'bank']:['type'=>'dive','reef'=>random_int(0,2)]);
            Pearls::act($s,$i,$a);
            $actions++;
            if(!empty($s['last']['hit']))$whirls++;
            if(!empty($s['last']['bonus']))$sets++;
            test($s['score'][$i]>=$before['score'][$i] && $s['cargo'][$i]>=0,'Kho không bao giờ giảm');
            test((int)isset($s['winners'])===(int)($j+1===$n*$limit),'Số vòng');
        }
        test($s['winners']===winOrder($s) && !array_sum($s['cargo']),'Tính người thắng cuối ván');
    }
}
echo "Đạt • Đảo Ngọc $pearlCount ván, $actions lượt với 2–6 ghế, $sets bộ ba, $whirls lần gặp xoáy.\n";
}
