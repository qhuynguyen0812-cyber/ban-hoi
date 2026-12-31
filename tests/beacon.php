<?php
declare(strict_types=1);
namespace BanHoi;
use BanHoi\Games\Beacon as B;
use Random\Engine\Mt19937;
use Random\Randomizer;
require __DIR__.'/../src/bootstrap.php';
if(PHP_SAPI!=='cli')exit(40);
$checks=0;
function ok(bool $ok,string $when): void {
    global $checks;
    if(!$ok)throw new \LogicException("Đèn Biển · $when");
    $checks++;
}
function invalid(callable $fn,string $why): void {
    try{$fn();}catch(Problem){ok(true,$why);return;}
    throw new \LogicException("Đã nhận lệnh sai · $why");
}
function turn(array &$s,string $card,?int $watch=null): void {
    B::act($s,$s['turn'],['type'=>'seal','card'=>$card,'target'=>$watch,'bonus'=>9999,'score'=>9999,'oil'=>9999]);
    $s=decode(encode($s));
}
function depart(array &$s,int $i): void {
    $s['out'][]=$i;
    B::withdraw($s,$i);
}
invalid(fn()=>B::init(7,['days'=>6]),'Quá sáu người');
invalid(fn()=>B::init(1,['days'=>6]),'Không đủ người');
invalid(fn()=>Rooms::rule('den-bien',['days'=>7]),'Sai hạn');
$s=B::init(3,['days'=>4]);
foreach([['type'=>'fish'],['type'=>'seal','card'=>'random'],['type'=>'seal','card'=>'watch'],
 ['type'=>'seal','card'=>'watch','target'=>0],['type'=>'seal','card'=>'watch','target'=>3]] as $a)
    invalid(fn()=>B::act($s,0,$a),'Chặn lá hoặc mục tiêu sai');
invalid(fn()=>B::act($s,1,['type'=>'seal','card'=>'oil']),'Sai lượt');
$s['weather']='sun';
turn($s,'watch',2);
$public=B::view($s,null);
ok(!array_intersect(['goals','goal','myCard','myTarget','progress','targets','sealed','forecast'],array_keys($public)),'Kín với khán giả');
ok($public['ready']===[true,false,false] && $public['score']===[0,0,0] && $public['oil']===0,'Chưa được tính điểm');
ok(B::view($s,0)['myTarget']===2 && B::view($s,0)['myCard']==='watch','Chính chủ thấy mục tiêu');
$other=$s;
$other['sealed'][0]='wreck';$other['targets'][0]=null;
$other['goals'][0]=$other['goals'][0]==='oil'?'net':'oil';
$other['forecast']=array_reverse($other['forecast']);
foreach([null,1,2] as $i)ok(B::view($s,$i)===B::view($other,$i),'Không suy ra lá đã úp');
turn($s,'watch',2);
turn($s,'wreck');
ok($s['oil']===4 && $s['score']===[5,5,0] && $s['last']['caught']===1,'Hai người cùng canh chỉ thu dầu một lần');
ok($s['day']===2 && $s['food']===2 && !array_filter($s['sealed']) && !array_filter($s['targets']),'Bữa tối và dọn bài');
$s['weather']='moon';
turn($s,'wreck');turn($s,'wreck');turn($s,'wreck');
ok($s['score']===[7,7,2] && $s['oil']===2 && $s['food']===0,'Trăng sáng chia tám điểm, thiếu một cá');
$s['weather']='shoal';
turn($s,'net');turn($s,'net');turn($s,'oil');
ok($s['food']===5 && $s['oil']===5 && $s['score']===[9,9,4],'Luồng cá và dầu');
$s['weather']='mist';$s['goals']=['watch','net','oil'];
turn($s,'watch',1);turn($s,'oil');turn($s,'net');
ok($s['stranded'] && $s['winners']===[] && $s['score']===[13,11,6] && $s['food']===7,'Thiếu dầu, thưởng nhiệm vụ không cứu được');
invalid(fn()=>B::act($s,2,['type'=>'seal','card'=>'net']),'Đã kết thúc');
$s=B::init(4,['days'=>6]);
turn($s,'wreck');turn($s,'watch',0);
depart($s,0);depart($s,3);
invalid(fn()=>B::act($s,2,['type'=>'seal','card'=>'watch','target'=>3]),'Không canh người đã rời');
turn($s,'net');
ok($s['score']===[0,1,2,0] && $s['turn']===1 && $s['target']===16 && $s['last']['picks'][0]===null,'Rút lá trước lật, mất mục tiêu, đổi ghế đầu');
$s=B::init(3,['days'=>4]);$s['goals']=['oil','oil','watch'];
for($day=1;$day<=4;$day++){
    turn($s,'oil');turn($s,'oil');
    if($day===4)depart($s,2);else turn($s,'net');
}
ok($s['winners']===[0,1] && !$s['stranded'] && $s['target']===13 && $s['score']===[11,11,6],'Rời ở lượt cuối và đồng điểm');
$s=B::init(2,['days'=>4]);$s['day']=4;$s['weather']='sun';$s['food']=0;$s['oil']=6;
turn($s,'oil');turn($s,'oil');
ok($s['oil']===10 && !$s['stranded'],'Vừa đủ dầu sau khi mất bốn dầu');
$s=B::init(2,['days'=>6]);$s['day']=6;$s['weather']='moon';$s['food']=2;$s['oil']=15;
$s['goals']=['watch','watch'];$s['score']=[4,7];
$a=B::expert($s);
ok($a['card']==='watch' || $a['card']==='oil','Máy ưu tiên bật đèn khi thiếu đúng một dầu');
// Canh bắt được thợ săn mang về 2 dầu. Cả bốn câu trả lời đều cứu được đèn,
// còn ép dầu sẽ hụt nếu đối thủ bỏ bữa đi săn.
$s['food']=0;
ok(B::expert($s)===['type'=>'seal','card'=>'watch','target'=>1],'Canh bù dầu cho bữa cuối');
$s['food']=2;$s['oil']=13;
ok(B::expert($s)['card']==='oil','Ép dầu bảo đảm sáng đèn, canh thì chưa chắc');
$s['oil']=16;$s['score']=[4,6];$s['counts'][1]['net']=5;
ok(B::expert($s)['card']==='wreck','Kho an toàn, đi săn để vượt điểm');
$s['turn']=1;$s['oil']=13;$s['sealed'][0]='watch';$s['targets'][0]=1;
$x=B::expert(decode(encode($s)));
$s['sealed'][0]='net';$s['targets'][0]=null;$s['goals'][0]='oil';
ok($x===B::expert(decode(encode($s))) && $x['card']==='oil','Không đọc lá đã úp để trông chờ đối thủ góp dầu');
echo "Đạt • $checks kiểm tra luật, bài kín, thiếu cá, đầu hàng và đích dầu.\n";

// Đối chiếu độc lập bằng chính sách cố định, mỗi ván nhiều bộ thời tiết.
// Lưu và đọc lại trạng thái sau từng hành động như MySQL.
$rng=new Randomizer(new Mt19937(412508));
$trials=0;$actions=0;$nights=0;
foreach([4=>5,6=>8,8=>10] as $limit=>$cost)foreach(range(2,6) as $n)for($trial=0;$trial<40;$trial++){
    $s=B::init($n,['days'=>$limit]);$trials++;
    $food=$n;$oil=0;$points=array_fill(0,$n,0);
    $progress=array_fill(0,$n,0);
    $seen=[];
    for($day=1;$day<=$limit;$day++){
        $sky=$s['weather'];
        if(($day-1)%4===0)$seen=[];
        ok(!in_array($sky,$seen,true),'Bộ thời tiết không trùng');
        $seen[]=$sky;
        $who=[];$targets=[];$trapped=[];
        for($i=0;$i<$n;$i++){
            ok($s['turn']===$i && $s['day']===$day,'Thứ tự úp bài');
            $a=match($trial){
                0=>B::timeout($s),
                1=>B::bot($s),
                2=>B::expert($s),
                default=>['card'=>['net','oil','watch','wreck'][$rng->getInt(0,3)],'target'=>($i+$rng->getInt(1,$n-1))%$n]
            };
            $who[$i]=$a['card'];$targets[$i]=$a['target']??null;
            turn($s,$who[$i],$targets[$i]);$actions++;
            if($i<$n-1)ok(!isset($s['winners']) && $s['oil']===$oil && $s['food']===$food,'Không đổi kho trước lúc lật');
            if($s['goals'][$i]===$who[$i])$progress[$i]++;
        }
        $hunters=array_keys($who,'wreck',true);
        foreach(array_keys($who,'watch',true) as $guard)if(in_array($targets[$guard],$hunters,true))$trapped[]=$targets[$guard];
        $free=array_diff($hunters,$trapped);
        $oil+=2*count(array_unique($trapped));
        foreach($who as $j=>$card){
            switch($card){
                case 'net':$food+=($sky==='shoal'?4:3);$points[$j]+=2;break;
                case 'oil':$oil+=($sky==='sun'?4:3);$points[$j]+=2;break;
                case 'wreck':if(in_array($j,$free,true))$points[$j]+=(int)floor(($sky==='moon'?8:6)/count($free));break;
                case 'watch':$food+=($sky==='mist'?2:1);$oil++;$points[$j]+=in_array($targets[$j],$trapped,true)?5:1;break;
            }
            if($day===$limit && $progress[$j]*2>=$limit)$points[$j]+=3;
        }
        for($person=0;$person<$n;$person++)if($food>0)$food--;else $oil=max(0,$oil-2);
        ok($s['food']===$food && $s['oil']===$oil && $s['score']===$points,'Khớp sổ kho và điểm cuối ngày');
        $nights++;
    }
    $wins=$oil>=$cost*$n?array_keys($points,max($points),true):[];
    ok($s['winners']===$wins && $s['stranded']===!$wins,'Khớp kết quả');
}
echo "Đạt • $trials ván, $actions lượt, $nights lần lật bài đối chiếu với sổ tính độc lập.\n";
