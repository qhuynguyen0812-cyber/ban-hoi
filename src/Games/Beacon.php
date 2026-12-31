<?php
declare(strict_types=1);
namespace BanHoi\Games;
use function BanHoi\{choice,demand,num};

// Đèn Biển. Mỗi ngày một lá úp cho mỗi ghế. Không ghi tên lá vào loại sự kiện
// hoặc lời kể trước khi lật vì cả hai phần đó đều có trong nhật ký công khai.
final class Beacon {
    private const CARDS=['net','oil','wreck','watch'];
    private const SKY=['shoal','sun','moon','mist'];
    private const PLEDGES=['net','oil','watch'];
    public static function init(int $n,array $rules): array {
        demand($n>=2 && $n<=6);
        $days=choice(num($rules['days']??6),[4,6,8]);
        // Mỗi bộ bốn ngày có đủ bốn thời tiết. Không trùng ở chỗ nối.
        $sky=[];
        while(count($sky)<$days){
            $deck=self::SKY;
            do{shuffle($deck);}while($sky && $deck[0]===end($sky));
            array_push($sky,...$deck);
        }
        $goals=[];
        for($i=0;$i<$n;$i++)$goals[]=self::PLEDGES[random_int(0,2)];
        return ['n'=>$n,'out'=>[],'turn'=>0,'day'=>1,'days'=>$days,'target'=>self::cost($days)*$n,
            'food'=>$n,'oil'=>0,'weather'=>array_shift($sky),'forecast'=>$sky,'goals'=>$goals,
            'score'=>array_fill(0,$n,0),'counts'=>array_fill(0,$n,array_fill_keys(self::CARDS,0)),
            'targets'=>array_fill(0,$n,null),'sealed'=>array_fill(0,$n,null),'last'=>null,'note'=>'Ngày 1 · Chọn một lá để úp'];
    }
    private static function cost(int $days): int {
        return $days+intdiv($days,3);
    }
    private static function active(array $s): array {
        return array_values(array_diff(range(0,$s['n']-1),$s['out']));
    }
    // Dùng một bảng giá cho API, máy và tính kết quả.
    private static function rates(string $sky): array {
        return ['net'=>3+($sky==='shoal'?1:0),'oil'=>3+($sky==='sun'?1:0),
                'wreck'=>6+($sky==='moon'?2:0),'watch'=>1+($sky==='mist'?1:0)];
    }
    private static function tally(array $cards,array $targets,array $rates,int $food,int $oil): array {
        $count=array_count_values($cards);
        $wrecks=$count['wreck']??0;
        $guards=$count['watch']??0;
        $caught=[];
        foreach($cards as $j=>$card)if($card==='watch' && ($cards[$targets[$j]]??null)==='wreck')$caught[$targets[$j]]=true;
        $share=intdiv($rates['wreck'],max(1,$wrecks-count($caught)));
        $earned=[];
        foreach($cards as $j=>$card)$earned[$j]=match($card){
            'wreck'=>isset($caught[$j])?0:$share,
            'watch'=>isset($caught[$targets[$j]])?5:1,
            default=>2
        };
        $fish=($count['net']??0)*$rates['net']+$guards*$rates['watch'];
        $fuel=($count['oil']??0)*$rates['oil']+$guards+2*count($caught);
        $balance=$food+$fish-count($cards);
        $burn=min($oil+$fuel,2*max(0,-$balance));
        return ['food'=>max(0,$balance),'oil'=>$oil+$fuel-$burn,'fish'=>$fish,'fuel'=>$fuel,
            'burn'=>$burn,'short'=>max(0,-$balance),'caught'=>count($caught),'wrecks'=>$wrecks,'earned'=>$earned];
    }
    private static function reveal(array &$s,array $active): void {
        $cards=array_filter($s['sealed'],static fn($v)=>$v!==null);
        $day=$s['day'];
        $t=self::tally($cards,$s['targets'],self::rates($s['weather']),$s['food'],$s['oil']);
        $s['food']=$t['food'];
        $s['oil']=$t['oil'];
        $final=$day===$s['days'];
        $picks=array_fill(0,$s['n'],null);
        foreach($active as $i){
            $card=$cards[$i];
            $s['counts'][$i][$card]++;
            $points=$t['earned'][$i];
            $bonus=$final && $s['counts'][$i][$s['goals'][$i]]>=intdiv($s['days'],2)?3:0;
            $s['score'][$i]+=$points+$bonus;
            $picks[$i]=['card'=>$card,'points'=>$points,'bonus'=>$bonus];
            if($card==='watch')$picks[$i]['target']=$s['targets'][$i];
            if($final)$picks[$i]['goal']=$s['goals'][$i];
        }
        $s['last']=['day'=>$day,'weather'=>$s['weather'],'picks'=>$picks,'fish'=>$t['fish'],'fuel'=>$t['fuel'],
            'ate'=>count($active)-$t['short'],'short'=>$t['short'],'burn'=>$t['burn'],'caught'=>$t['caught'],'wrecks'=>$t['wrecks']];
        $s['sealed']=$s['targets']=array_fill(0,$s['n'],null);
        $s['note']="Ngày $day · +{$t['fish']} cá, +{$t['fuel']} dầu";
        if($t['caught'])$s['note'].=' · Bắt được người săn kho báu';
        elseif($t['wrecks']>1)$s['note'].=' · Chia kho báu';
        if($t['short'])$s['note'].=" · Thiếu {$t['short']} cá, mất {$t['burn']} dầu";
        if($final){
            $s['stranded']=$s['oil']<$s['target'];
            $score=array_intersect_key($s['score'],array_flip($active));
            $s['winners']=$s['stranded']?[]:array_keys($score,max($score),true);
            $s['reason']=($s['stranded']?'Đèn tắt, cả nhóm mắc kẹt':(count($s['winners'])>1?'Tàu đến, đồng điểm cao nhất':'Tàu cứu hộ đã tới'))." · {$s['oil']}/{$s['target']} dầu";
            return;
        }
        $s['day']++;
        $s['weather']=array_shift($s['forecast']);
    }
    // Khi có người rời, chỉ các ghế còn lại mới phải hoàn tất ngày.
    private static function advance(array &$s): void {
        $active=self::active($s);
        foreach($active as $i)if($s['sealed'][$i]===null){
            $s['turn']=$i;
            return;
        }
        self::reveal($s,$active);
        if(!isset($s['winners']))$s['turn']=$active[0];
    }
    public static function act(array &$s,int $i,array $a): void {
        demand(!isset($s['winners']) && $s['turn']===$i && !in_array($i,$s['out'],true) && $s['sealed'][$i]===null,
            'Chưa đến lượt bạn úp bài.',409);
        choice($a['type']??null,['seal']);
        $card=choice($a['card']??null,self::CARDS);
        if($card==='watch'){
            $target=num($a['target']??null,0,$s['n']-1);
            demand($target!==$i && !in_array($target,$s['out'],true),'Chọn một người khác còn trên đảo.');
            $s['targets'][$i]=$target;
        }
        $s['sealed'][$i]=$card;
        $s['note']='Ngày '.$s['day'].' · Đã úp bài';
        self::advance($s);
    }
    public static function withdraw(array &$s,int $i): void {
        $s['sealed'][$i]=$s['targets'][$i]=null;
        // Giữ phần dầu đã góp và chi phí các ngày trước. Hạ đích cho các ngày chưa lật.
        $s['target']-=(int)ceil(self::cost($s['days'])*($s['days']-$s['day']+1)/$s['days']);
        if(!isset($s['winners']) && $s['turn']===$i)self::advance($s);
    }
    public static function view(array $s,?int $i): array {
        $s['ready']=array_map(static fn($c)=>$c!==null,$s['sealed']);
        $s['rates']=self::rates($s['weather']);
        $s['crew']=count(self::active($s));
        if($i!==null && !in_array($i,$s['out'],true)){
            $s['myCard']=$s['sealed'][$i];
            $s['myTarget']=$s['targets'][$i];
            $s['goal']=$s['goals'][$i];
            $s['progress']=$s['counts'][$i][$s['goal']];
        }
        unset($s['targets'],$s['forecast'],$s['sealed'],$s['goals']);
        return $s;
    }
    public static function timeout(array $s): array {
        $n=count(self::active($s));
        $card=$s['food']<$n?'net':'oil';
        return ['type'=>'seal','card'=>$card];
    }
    // Máy không được biết bài đã úp hoặc thời tiết tương lai.
    public static function bot(array $s): array {
        $v=self::view($s,$s['turn']);
        $roll=random_int(1,100);
        $card=match(true){
            $roll<=18=>'wreck',
            $roll<=32=>'watch',
            $roll<=54=>$v['goal'],
            $v['weather']==='shoal' || $v['food']<$v['crew']=>'net',
            default=>'oil'
        };
        $rivals=array_diff(self::active($v),[$s['turn']]);
        return ['type'=>'seal','card'=>$card]+($card==='watch'?['target'=>$rivals[array_rand($rivals)]]:[]);
    }
    // Mức dầu thấp nhất nếu mọi người chỉ lo săn kho báu. Khi canh, thử cả
    // bốn cách đối thủ né hoặc bị bắt. Các ghế khác không thể làm kho thấp hơn.
    private static function guarantees(array $v,array $active,array $option): bool {
        $i=$v['turn'];
        $cards=array_fill_keys($active,'wreck');
        $cards[$i]=$option['card'];
        $targets=[];
        $j=$option['target']??null;
        if($j!==null)$targets=[$i=>$j,$j=>$i];
        foreach($j===null?[null]:self::CARDS as $reply){
            if($j!==null)$cards[$j]=$reply;
            $t=self::tally($cards,$targets,$v['rates'],$v['food'],$v['oil']);
            if($t['oil']<$v['target'])return false;
        }
        return true;
    }
    // Mọi lá và từng mục tiêu canh đều được so trên cùng các kịch bản.
    // Mô phỏng theo hành vi công khai, không đọc bài hoặc nhiệm vụ của đối thủ.
    public static function expert(array $s): array {
        $i=$s['turn'];
        $v=self::view($s,$i);
        $active=self::active($v);
        $n=count($active);
        $remaining=$v['days']-$v['day'];
        $need=$v['target']-$v['oil'];
        $goalLeft=intdiv($v['days'],2)-$v['progress'];
        $r=$v['rates'];
        $weights=[];
        foreach($active as $j)if($j!==$i){
            $w=[
                'net'=>($v['food']<$n?6:2)+($r['net']-3)*3,
                'oil'=>($need>$remaining*$n*1.25?6:2)+($r['oil']-3)*3,
                'watch'=>($n>3?1:2)+($r['watch']-1),
                'wreck'=>($n>3?3:2)+($r['wreck']-6)
            ];
            foreach($w as $k=>$val)$w[$k]+=$v['counts'][$j][$k]*2;
            $weights[$j]=[$w,array_sum($w)];
        }
        $options=[['card'=>'net'],['card'=>'oil'],['card'=>'wreck']];
        foreach(array_keys($weights) as $j)$options[]=['card'=>'watch','target'=>$j];
        if(!$remaining){
            $safe=array_filter($options,static fn($o)=>self::guarantees($v,$active,$o));
            if($safe)$options=$safe;
        }
        $value=array_fill_keys(array_keys($options),0.0);
        // Đấu tay đôi chỉ có bốn câu trả lời. Tính đúng trọng số, không bốc mẫu.
        for($trial=0;$trial<($n===2?4:60);$trial++){
            $weighting=1;
            $cards=$targets=[];
            foreach($weights as $j=>[$w,$total]){
                if($n===2){
                    $cards[$j]=self::CARDS[$trial];
                    $weighting=$w[$cards[$j]];
                }else{
                    $p=random_int(1,$total);
                    foreach($w as $k=>$weight)if(($p-=$weight)<=0){$cards[$j]=$k;break;}
                }
                if($cards[$j]==='watch'){
                    $rivals=array_diff($active,[$j]);
                    $targets[$j]=$rivals[array_rand($rivals)];
                }
            }
            foreach($options as $key=>$option){
                $c=$cards[$i]=$option['card'];
                $targets[$i]=$option['target']??null;
                $t=self::tally($cards,$targets,$r,$v['food'],$v['oil']);
                $rivals=[];
                foreach($cards as $j=>$k)if($j!==$i)$rivals[]=$v['score'][$j]+$t['earned'][$j];
                $points=$v['score'][$i]+$t['earned'][$i];
                if($goalLeft<=0 || ($c===$v['goal'] && $goalLeft===1))$points+=3;
                elseif($c===$v['goal'] && $goalLeft<=$remaining+1)$points+=3/$goalLeft;
                $lead=$points-max($rivals);
                if(!$remaining){
                    $value[$key]+=$weighting*($t['oil']<$v['target']?-24:9*($lead<=>0)+.25*$lead);
                }else{
                    $gap=max(0,$v['target']-$t['oil']);
                    $work=$gap+max(0,$remaining*$n-$t['food']);
                    $pace=$work/($remaining*$n);
                    $value[$key]+=$weighting*($lead-(.7+.16*max(0,$n-3))*max(0,$pace-1.95)*$n-5.5*max(0,$pace-2.37)*$n
                        -.55*$t['burn']+.24*min($n,$t['food'])+.28*min($v['target'],$t['oil']));
                }
            }
        }
        $best=array_keys($value,max($value),true);
        return ['type'=>'seal']+$options[$best[array_rand($best)]];
    }
}
