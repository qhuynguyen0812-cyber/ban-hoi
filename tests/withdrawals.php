<?php
declare(strict_types=1);
// Không mở kết nối MySQL. Dùng bộ sinh xác định trong tiến trình PHP CLI để chạy lại cùng kịch bản.
namespace BanHoi\Games {
    function random_int(int $min,int $max): int {return $GLOBALS['rng']->getInt($min,$max);}
}
namespace BanHoi {
use BanHoi\Games\{Colors,Town,Ludo,Pearls};
use Random\Randomizer;
use Random\Engine\Mt19937;
if(PHP_SAPI!=='cli')exit(40);
require __DIR__.'/../src/bootstrap.php';
if(config('db')['port']!==33367 || config('url')!=='http://127.0.0.1:8795' || config('mail')['mode']!=='preview')exit(41);
function ensure(bool $ok,string $what): void {
    if(!$ok)throw new \RuntimeException($GLOBALS['game'].' / '.$GLOBALS['seed'].' / '.$GLOBALS['seq'].' · '.$what);
}
function deck(array $s): array {
    $d=array_count_values(array_merge($s['deck'],$s['discard'],...$s['hands']));
    ksort($d);
    return $d;
}
function verifyState(array $s,string $game,array $pack): void {
    $alive=array_values(array_diff(range(0,$s['n']-1),$s['out']));
    ensure($alive && count(array_unique($s['out']))===count($s['out']),'Danh sách loại');
    if(isset($s['winners']))ensure(!array_diff($s['winners'],$alive) && !empty($s['reason']),'Kết quả');
    else ensure(in_array($s['turn'],$alive,true),'Lượt của ghế đã rời');
    if($game==='sac'){
        ensure(deck($s)===$pack && array_sum($pack)===105 && $s['discard'],'Bảo toàn từng lá');
        $guest=Colors::view($s,null);
        ensure(!array_intersect(['hands','deck','discard'],array_keys($guest)) && !$guest['hand'] && !$guest['legal'],'Khán giả');
        foreach($s['out'] as $i)ensure(empty($s['hands'][$i]),'Thu hồi bài');
        foreach($alive as $i){
            $v=Colors::view($s,$i);
            ensure($v['hand']===$s['hands'][$i] && ($s['turn']===$i || !$v['legal']),'Lượt và bài trên tay');
        }
    }elseif($game==='ludo'){
        $occupied=[];
        foreach($s['horses'] as $i=>$group){
            ensure(count($group)===4 && ($s['score'][$i]??0)===count(array_keys($group,57,true)),'Số ngựa về đích');
            foreach($group as $x){
                ensure($x>=-1 && $x<=57 && ($x===-1 || in_array($i,$alive,true)),'Vị trí ngựa');
                if($x<0 || $x===57)continue;
                $pos=$x>=52?"$i/$x":($x+$s['starts'][$i])%52;
                ensure(!isset($occupied[$pos]),'Chồng quân');
                $occupied[$pos]=true;
            }
        }
        ensure(!$s['die'] || Ludo::legal($s)!==[],'Đợi chọn khi không còn nước');
    }elseif($game==='pho'){
        $worth=$s['coins'];$worth[$s['turn']]-=$s['debt'];
        ensure(min($s['coins'])>=0 && ($s['debt']>0)===($s['phase']==='debt'),'Tiền và nợ');
        ensure($s['creditor']===null || in_array($s['creditor'],$alive,true),'Chủ nợ đã rời');
        foreach(Town::map() as $j=>$tile){
            $owner=$s['owner'][$j];$floors=$s['level'][$j];
            if($owner===null){ensure($floors===0,'Tầng trên đất trống');continue;}
            ensure($tile['cost']>0 && in_array($owner,$alive,true) && $floors>=0 && $floors<=3,'Quyền sở hữu');
            $worth[$owner]+=intdiv($tile['cost']*7,10)+$floors*intdiv($tile['build']*7,10);
        }
        ensure(Town::worth($s)===$worth && min($worth)>=0,'Giá trị tài sản');
        if(isset($s['score']))ensure($s['score']===$worth,'Điểm Phố hội');
    }elseif($game==='den-bien'){
        $public=Games\Beacon::view($s,null);
        ensure($s['food']>=0 && $s['oil']>=0 && $s['target']>0,'Kho và đích dầu');
        ensure($public['crew']===count($alive) && !array_intersect(['sealed','targets','goals','forecast'],array_keys($public)),'Ghế và bài kín');
        foreach($s['out'] as $i)ensure(!$public['ready'][$i] && $s['targets'][$i]===null,'Thu hồi lá chưa lật');
        if(isset($s['winners'])){
            $eligible=array_intersect_key($s['score'],array_flip($alive));
            $expected=$s['oil']<$s['target']?[]:array_keys($eligible,max($eligible),true);
            ensure($s['day']===$s['days'] && $s['winners']===$expected && !array_filter($s['sealed']),'Kết quả đêm cuối');
        }else ensure(!$public['ready'][$s['turn']],'Không được úp hai lần');
    }else{
        ensure(min($s['score'])>=0 && min($s['cargo'])>=0,'Kho âm');
        foreach($s['out'] as $i)ensure(!$s['cargo'][$i] && !array_sum($s['gems'][$i]),'Ngọc của ghế đã rời');
        if(isset($s['winners'])){
            $eligible=array_intersect_key($s['score'],array_flip($alive));
            ensure(array_sum($s['cargo'])===0 && $s['winners']===array_keys($eligible,max($eligible),true),'Xếp hạng đảo');
        }
    }
}
$all=[];
foreach(['sac'=>6,'ludo'=>4,'pho'=>4,'dao-ngoc'=>6,'den-bien'=>6] as $game=>$max){
    $class=Play::engine($game);
    $moves=$leaves=$other=$full=$decisions=0;
    for($k=0;$k<240;$k++){
        $seed=512190+$k;$seq=0;
        $rng=new Randomizer(new Mt19937($seed));
        $n=3+$k%($max-2);
        $rules=match($game){
            'sac'=>['hand'=>4+intdiv($k,4)%6],
            'ludo'=>['safe'=>boolval(intdiv($k,2)%2)],
            'pho'=>['rounds'=>[8,12,18,25,40][intdiv($k,2)%5]],
            'den-bien'=>['days'=>[4,6,8][intdiv($k,4)%3]],
            'dao-ngoc'=>['voyages'=>[6,9,12][intdiv($k,4)%3]]
        };
        $s=$class::init($n,$rules)+['botLevel'=>'expert'];
        $pack=$game==='sac'?deck($s):[];
        $next=$rng->getInt(0,9);
        while(!isset($s['winners'])){
            ensure(++$seq<4200,'Ván bị kẹt');
            $i=$s['turn'];$alive=array_values(array_diff(range(0,$n-1),$s['out']));
            if(count($alive)>2 && $seq>=$next){
                $who=$k%3===0?$i:$alive[$rng->getInt(0,count($alive)-1)];
                $s['out'][]=$who;
                $class::withdraw($s,$who);
                $leaves++;$other+=(int)($i!==$who);
                $next=$seq+$rng->getInt(1,15);
            }else{
                $strong=($seq+$k)%11===0;
                $action=$strong?$class::expert($s):$class::bot($s);
                $decisions+=(int)$strong;
                $class::act($s,$i,$action);
                $moves++;
            }
            // Qua cùng dạng JSON với log trạng thái trên máy chủ.
            $s=decode(encode($s));
            verifyState($s,$game,$pack);
        }
        $full++;
    }
    $all[$game]=compact('full','moves','leaves','other','decisions');
    echo $game.' '.encode($all[$game]).PHP_EOL;
}
$dest=ROOT.'/output/checks';
if(!is_dir($dest))mkdir($dest,0777,true);
file_put_contents($dest.'/withdrawals.json',encode($all).PHP_EOL);
}
