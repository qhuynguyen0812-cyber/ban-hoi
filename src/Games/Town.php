<?php
declare(strict_types=1);
namespace BanHoi\Games;
use function BanHoi\{choice,demand,num};

final class Town {
    // Bản đồ Phố hội. Mỗi quận có chi phí mở hàng và xây riêng.
    private const PLACES=[
        'Bến Gió','Chợ Gốm','Hẻm Me','Quà phố','Bến Trúc','Vườn Sen','Phí cầu','Dốc Mơ','Tin chợ','Phố Tre',
        'Trạm gác','Ngõ Giấy','Đồi Trà','Bến Mực','Quà phố','Dải Cát','Làng Đèn','Sửa đường','Phố Mây','Bờ Lau',
        'Sân hội','Suối Ngọc','Tin chợ','Đồi Sim','Cầu Sậy','Ngõ Nhạc','Tạm giữ','Bến Ngói','Quà phố','Phố Lụa',
        'Ga Nắng','Bờ Dừa','Phí chợ','Làng Hoa','Tin chợ','Vịnh Sao','Đảo Mây','Phố Bạc','Quà phố','Tháp Ngọc'
    ];
    private const SPECIAL=[0=>'start',3=>'gift',6=>'fee',8=>'news',10=>'station',14=>'gift',17=>'fee',
        20=>'fair',22=>'news',26=>'jail',28=>'gift',30=>'train',32=>'fee',34=>'news',38=>'gift'];
    public static function map(): array {
        $places=[];
        foreach(self::PLACES as $i=>$name){
            $type=self::SPECIAL[$i]??'lot';
            $district=intdiv($i,5);
            $cost=$type==='lot'?100+$district*35+($i%3)*10:0;
            $build=$cost?50+15*$district:0;
            $places[]=compact('name','type','district','cost','build')+['rent'=>array_map(fn($pct)=>intdiv($pct*$cost,100),[22,40,70,105])];
        }
        return $places;
    }
    public static function init(int $n,array $rules): array {
        $zeros=array_fill(0,$n,0);
        return ['n'=>$n,'turn'=>0,'phase'=>'roll','round'=>1,'limit'=>$rules['rounds'],'coins'=>array_fill(0,$n,1500),
            'pos'=>$zeros,'jail'=>$zeros,'owner'=>array_fill(0,40,null),'level'=>array_fill(0,40,0),
            'dice'=>null,'out'=>[],'card'=>null,'debt'=>0,'creditor'=>null,'actions'=>0];
    }
    public static function resale(array $s,int $j): int {
        $place=self::map()[$j];
        return intdiv(($s['level'][$j]?$place['build']:$place['cost'])*7,10);
    }
    public static function worth(array $s): array {
        $map=self::map();
        $result=$s['coins'];
        $result[$s['turn']]-=$s['debt'];
        foreach($s['owner'] as $j=>$owner)if($owner!==null)
            $result[$owner]+=intdiv(7*$map[$j]['cost'],10)+$s['level'][$j]*intdiv(7*$map[$j]['build'],10);
        return $result;
    }
    private static function next(array &$s): void {
        do{
            $s['turn']=($s['turn']+1)%$s['n'];
            if(!$s['turn'])++$s['round'];
        }while(in_array($s['turn'],$s['out'],true));
        $s['phase']='roll';$s['actions']=0;
        if($s['round']>$s['limit']){
            $s['round']=$s['limit'];
            $s['score']=self::worth($s);
            $best=array_diff_key($s['score'],array_flip($s['out']));
            $s['winners']=array_keys($best,max($best),true);
            $s['reason']='Hết '.$s['limit'].' vòng · so tổng tài sản';
        }
    }
    public static function withdraw(array &$s,int $i): void {
        foreach($s['owner'] as $j=>$p)if($p===$i){$s['owner'][$j]=null;$s['level'][$j]=0;}
        $s['coins'][$i]=0;
        if($s['creditor']===$i)$s['creditor']=null;
        if($s['turn']===$i){$s['debt']=0;$s['creditor']=null;self::next($s);}
    }
    private static function settle(array &$s): void {
        $i=$s['turn']; $to=$s['creditor'];
        $pay=min($s['coins'][$i],$s['debt']);
        $s['coins'][$i]-=$pay;
        $s['debt']-=$pay;
        if($to!==null)$s['coins'][$to]+=$pay;
        if(!$s['debt']){$s['creditor']=null;$s['phase']='manage';return;}
        $s['phase']='debt';
        if(self::worth($s)[$i]<0){
            if($to!==null)$s['coins'][$to]+=max(0,self::worth($s)[$i]+$s['debt']);
            $s['note'].=' · Phá sản';
            $s['out'][]=$i;
            self::withdraw($s,$i);
            $active=array_values(array_diff(range(0,$s['n']-1),$s['out']));
            if(count($active)===1){$s['winners']=$active;$s['reason']='Chỉ còn một người chưa phá sản';}
        }
    }
    private static function pay(array &$s,int $money,?int $to=null): void {
        $s['debt']=$money;$s['creditor']=$to;
        self::settle($s);
    }
    public static function land(array &$s): void {
        $i=$s['turn']; $j=$s['pos'][$i];$p=self::map()[$j];
        $s['phase']='manage';
        $s['note']='Đến '.$p['name'];
        switch($p['type']){
            case 'lot':
                $owner=$s['owner'][$j];
                if($owner===null)$s['phase']='buy';
                elseif($owner!==$i){
                    $fee=$p['rent'][$s['level'][$j]];
                    $s['note'].=" · Thuê $fee xu";
                    self::pay($s,$fee,$owner);
                }else $s['note'].=' · Đất của bạn';
                break;
            case 'jail':
                $s['jail'][$i]=2;$s['pos'][$i]=10;
                $s['note']='Vào trạm gác, tạm giữ tối đa hai lượt';
                break;
            case 'fee':
                $fee=$j===6?45:($j===17?75:115);
                $s['note'].=" · Trả $fee xu";
                self::pay($s,$fee);
                break;
            case 'gift':
            case 'news':
                $gifts=[['Bán được gốm mới',110],['Phần thưởng hội hoa',90],['Khách đoàn ghé thăm',65],['Được hỗ trợ tiền hàng',130],['Góp đèn cho lễ hội',-35]];
                $news=[['Gió lớn, sửa mái hiên',-75],['Hàng về trễ',-50],['Phố đi bộ đông khách',95],['Mất mùa sen',-90],['Đơn hàng mới',125]];
                $deck=$p['type']==='gift'?$gifts:$news;
                [$label,$amount]=$deck[random_int(0,count($deck)-1)];
                $s['card']=$label.' · '.sprintf('%+d',$amount).' xu';
                $s['note'].=' · '.$s['card'];
                if($amount<0)self::pay($s,-$amount);
                else $s['coins'][$i]+=$amount;
                break;
            case 'fair':$s['coins'][$i]+=100;$s['note'].=' · Nhận 100 xu';break;
            case 'train':$s['coins'][$i]+=50;$s['note'].=' · Nhận 50 xu';break;
        }
    }
    public static function act(array &$s,int $i,array $a): void {
        demand($s['turn']===$i,'Chưa đến lượt của bạn.',409);
        $type=choice($a['type']??null,['roll','bail','buy','sell','build','end']);
        $map=self::map();
        $phase=$s['phase'];
        if($type==='roll'){
            demand($phase==='roll','Bạn đã tung xúc xắc.');
            $s['card']=null;
            $s['dice']=[random_int(1,6),random_int(1,6)];
            if($s['jail'][$i]){
                if($s['dice'][0]!==$s['dice'][1]){
                    $s['jail'][$i]--;
                    $s['note']=$s['jail'][$i]?'Chưa ra đôi, còn bị tạm giữ':'Rời trạm gác ở lượt kế tiếp';
                    self::next($s);
                    return;
                }
                $s['jail'][$i]=0;
            }
            $to=$s['pos'][$i]+array_sum($s['dice']);
            if($to>=40)$s['coins'][$i]+=180;
            $s['pos'][$i]=$to%40;
            self::land($s);
            if($to>=40)$s['note'].=' · Qua bến +180';
        }elseif($type==='bail'){
            demand($phase==='roll' && $s['jail'][$i] && $s['coins'][$i]>=60,'Không thể nộp phí ra trạm.');
            $s['jail'][$i]=0;$s['coins'][$i]-=60;$s['note']='Nộp 60 xu để ra trạm';
        }elseif($type==='end'){
            demand(in_array($phase,['buy','manage'],true),'Hãy tung xúc xắc hoặc thanh toán khoản nợ trước.');
            $s['note']=$phase==='buy'?'Bỏ qua lô đất':'Kết thúc lượt';
            self::next($s);
        }elseif($type==='buy'){
            $j=$s['pos'][$i];
            $price=$map[$j]['cost'];
            demand($phase==='buy' && $price && $s['owner'][$j]===null && $s['coins'][$i]>=$price,'Chưa đủ xu hoặc đất đã có chủ.');
            $s['coins'][$i]-=$price;$s['owner'][$j]=$i;
            $s['phase']='manage';$s['note']='Mua '.$map[$j]['name'].' · '.$price.' xu';
        }else{
            $j=num($a['lot']??null,0,39);
            demand($s['owner'][$j]===$i,'Lô này không thuộc về bạn.');
            if($type==='build'){
                $price=$map[$j]['build'];
                demand($phase!=='debt' && $s['level'][$j]<3 && $s['coins'][$i]>=$price && $s['actions']<6,'Không thể xây thêm tại đây.');
                $s['coins'][$i]-=$price;$s['level'][$j]++;$s['actions']++;
                $s['note']='Xây tầng '.$s['level'][$j].' · '.$map[$j]['name'];
            }else{
                $refund=self::resale($s,$j);
                $s['note']=($s['level'][$j]?'Bán một tầng':'Bán đất').' · '.$map[$j]['name'].' +'.$refund.' xu';
                if($s['level'][$j]>0)$s['level'][$j]--;
                else $s['owner'][$j]=null;
                $s['coins'][$i]+=$refund;
                if($phase==='debt')self::settle($s);
            }
        }
        if(isset($s['winners']))$s['score']=self::worth($s);
    }
    public static function view(array $s,?int $i): array {
        return $s+['worth'=>self::worth($s),'map'=>self::map()];
    }
    // Phân bố tổng hai xúc xắc qua các lượt còn lại. Ô tạm giữ đưa người chơi về trạm.
    private static function visits(int $pos,int $turns): array {
        static $memo=[];
        if(isset($memo[$pos][$turns]))return $memo[$pos][$turns];
        $count=array_fill(0,40,0.0);
        if($turns>0){
            if($turns>1)$count=self::visits($pos,$turns-1);
            $dist=$turns===1?[$pos=>1.0]:$memo[$pos]['at'][$turns-1];
            $next=[];
            foreach($dist as $from=>$chance)foreach([1,2,3,4,5,6,5,4,3,2,1] as $k=>$ways){
                $spot=($from+2+$k)%40;
                if($spot===26)$spot=10;
                $next[$spot]=($next[$spot]??0)+$chance*$ways/36;
            }
            $memo[$pos]['at'][$turns]=$next;
            foreach($next as $spot=>$p)$count[$spot]+=$p;
        }
        return $memo[$pos][$turns]=$count;
    }
    public static function expert(array $s): array {
        $i=$s['turn'];$cash=$s['coins'][$i];$left=$s['limit']-$s['round'];
        $map=self::map();
        // Giữ tiền và tránh trả phí khi gần hết ván. Không biết trước kết quả tung.
        if($s['phase']==='roll')return ['type'=>'roll'];
        $visits=array_fill(0,40,0.0);
        foreach($s['pos'] as $p=>$pos){
            if($p===$i || in_array($p,$s['out'],true))continue;
            $remaining=max(0,$left+(int)($p>$i)-(int)($s['jail'][$p]>0));
            foreach(self::visits($pos,$remaining) as $j=>$n)$visits[$j]+=$n;
        }
        $best=-INF;$sale=INF;$build=$sell=null;$want=false;
        foreach($s['owner'] as $j=>$owner){
            $offer=$owner===null && $j===$s['pos'][$i] && $s['phase']==='buy';
            if(!$offer && $owner!==$i)continue;
            $level=$s['level'][$j];$lot=$map[$j];$rent=$lot['rent'];$fee=$lot['build'];
            $price=$offer?$lot['cost']:0;
            if($s['phase']==='debt'){
                $lost=$rent[$level]-($level?$rent[$level-1]:0);
                $impact=$lost*$visits[$j]/max(1,self::resale($s,$j));
                if($impact<$sale){$sale=$impact;$sell=$j;}
                continue;
            }
            // Chỉ đầu tư khi tiền thuê dự kiến bù được phần mất khi bán lại.
            $base=$offer?0:$rent[$level];
            $reserve=$left>2?125:0;
            for($to=$level+($offer?0:1);$to<=3;$to++){
                $expense=$price+($to-$level)*$fee;
                if($expense+$reserve>$cash || $s['actions']+$to-$level>6)break;
                $gain=($rent[$to]-$base)*$visits[$j];
                $net=1.8*$gain-.31*$expense;
                $utility=$net/sqrt($expense);
                if($net>0 && $offer)$want=true;
                if(!$offer && $utility>$best){$best=$utility;$build=$j;}
            }
        }
        if($s['phase']==='debt')return ['type'=>'sell','lot'=>$sell];
        if($want)return ['type'=>'buy'];
        if($best>0 && $build!==null)return ['type'=>'build','lot'=>$build];
        return ['type'=>'end'];
    }
    public static function bot(array $s): array {
        $i=$s['turn'];$map=self::map();$available=$s['coins'][$i];
        if($s['phase']==='roll')return ['type'=>$s['jail'][$i] && $available>350?'bail':'roll'];
        if($s['phase']==='debt'){
            $lots=array_keys($s['owner'],$i,true);
            usort($lots,fn($a,$b)=>self::resale($s,$a)<=>self::resale($s,$b));
            return ['type'=>'sell','lot'=>$lots[0]];
        }
        if($s['phase']==='buy' && $available>$map[$s['pos'][$i]]['cost']+90 && $s['round']<$s['limit'])return ['type'=>'buy'];
        if(!$s['actions'] && $available>390 && $s['round']<$s['limit']-1)
            foreach($s['owner'] as $lot=>$owner)if($owner===$i && $s['level'][$lot]<3)return compact('lot')+['type'=>'build'];
        return ['type'=>'end'];
    }
}
