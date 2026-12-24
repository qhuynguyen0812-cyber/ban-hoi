<?php
declare(strict_types=1);
namespace BanHoi\Games;
use function BanHoi\{choice,demand,num};

// Đảo Ngọc. Ba bãi lặn dùng chung, kho trên thuyền và điểm đã cất tính riêng từng ghế.
final class Pearls {
    private const REEFS=[
        ['name'=>'Bãi Cạn','gem'=>'ngọc trai','value'=>2,'risk'=>0],
        ['name'=>'Rạn Hồng','gem'=>'hồng ngọc','value'=>4,'risk'=>15],
        ['name'=>'Vực Sâu','gem'=>'lam ngọc','value'=>7,'risk'=>35]
    ];
    public static function init(int $n,array $rules): array {
        demand($n>=2 && $n<=6);
        $limit=choice($rules['voyages'],[6,9,12]);
        return ['n'=>$n,'turn'=>0,'round'=>1,'limit'=>$limit,'out'=>[],
            'depth'=>[0,0,0],'cargo'=>array_fill(0,$n,0),'gems'=>array_fill(0,$n,[0,0,0]),
            'score'=>array_fill(0,$n,0),'last'=>null];
    }
    private static function reefs(array $s): array {
        $result=[];
        foreach(self::REEFS as $k=>$base){
            $level=$s['depth'][$k];
            $base['value']+=$level;
            $base['risk']=min(80,$base['risk']+15*$level);
            $result[]=$base;
        }
        return $result;
    }
    private static function emptyHold(array &$s,int $i): void {
        $s['cargo'][$i]=0;
        $s['gems'][$i]=[0,0,0];
    }
    private static function bank(array &$s,int $i,int $bonus=0): int {
        $points=$s['cargo'][$i]+$bonus;
        $s['score'][$i]+=$points;
        self::emptyHold($s,$i);
        return $points;
    }
    private static function advance(array &$s): void {
        $i=$s['turn'];
        do{
            $i=($i+1)%$s['n'];
            if($i===0){
                if($s['round']===$s['limit']){
                    $eligible=array_diff_key($s['score'],array_flip($s['out']));
                    $s['winners']=array_keys($eligible,max($eligible),true);
                    $s['reason']='Hết '.$s['limit'].' vòng · '.(count($s['winners'])>1?'Đồng điểm cao nhất':'Nhiều ngọc nhất trong kho');
                    return;
                }
                $s['round']++;
            }
        }while(in_array($i,$s['out'],true));
        $s['turn']=$i;
    }
    public static function withdraw(array &$s,int $i): void {
        self::emptyHold($s,$i);
        $s['last']=['by'=>$i,'type'=>'resign'];
        if(!isset($s['winners']) && $s['turn']===$i)self::advance($s);
    }

    public static function act(array &$s,int $i,array $a): void {
        demand(!isset($s['winners']) && $s['turn']===$i && !in_array($i,$s['out'],true),'Chưa đến lượt của bạn.',409);
        $type=choice($a['type']??null,['dive','bank']);
        $event=['by'=>$i,'type'=>$type,'round'=>$s['round']];
        if($type==='bank'){
            demand($s['cargo'][$i]>0,'Thuyền chưa có ngọc để cất.');
            $points=self::moor($s,$i);
            $s['note']="Về bến · Cất $points điểm · Biển dịu 1 bậc";
        }else{
            $k=num($a['reef']??null,0,2);
            $site=self::reefs($s)[$k];
            // Chỉ gieo sau khi xác nhận nước đi. Mỗi mặt xúc xắc tương ứng 5%.
            $roll=random_int(1,20);
            $hit=$roll*5<=$site['risk'];
            $event+=['reef'=>$k,'risk'=>$site['risk'],'roll'=>$roll,'hit'=>$hit];
            $s['note']=$site['name'].' · ';
            if($hit){
                $event['lost']=$s['cargo'][$i];
                $s['note'].='Gặp xoáy'.($event['lost']?' · Mất '.$event['lost'].' điểm trên thuyền':' · Trượt chuyến này');
                self::lose($s,$i,$k);
            }else{
                $event+=self::collect($s,$i,$k,$site['value']);
                $s['note'].='+'.$event['gain'].' điểm trên thuyền';
                if(isset($event['banked'])){
                    $s['note'].=($event['bonus']?' · Đủ bộ +5':' · Vòng cuối').' · Cất '.$event['banked'].' điểm';
                }
            }
        }
        $s['last']=$event;
        self::advance($s);
    }
    public static function view(array $s,?int $i): array {
        $s['reefs']=self::reefs($s);
        return $s;
    }
    public static function timeout(array $s): array {
        if($s['cargo'][$s['turn']])return ['type'=>'bank'];
        $risk=array_column(self::reefs($s),'risk');
        return ['type'=>'dive','reef'=>array_search(min($risk),$risk,true)];
    }
    // Dùng chung hai phép chuyển trạng thái cho bàn thật và bàn giả định.
    // Chỉ act() được gieo xúc xắc sau khi PHP xác nhận hành động.
    private static function moor(array &$s,int $i): int {
        $points=self::bank($s,$i);
        $s['depth']=array_map(static fn($d)=>max(0,$d-1),$s['depth']);
        return $points;
    }
    private static function collect(array &$s,int $i,int $k,int $gain): array {
        $s['depth'][$k]=min(4,$s['depth'][$k]+1);
        $s['cargo'][$i]+=$gain;
        $s['gems'][$i][$k]++;
        $set=min($s['gems'][$i])>0;
        if(!$set && $s['round']!==$s['limit'])return ['gain'=>$gain];
        $bonus=$set?5:0;
        return ['gain'=>$gain,'bonus'=>$bonus,'banked'=>self::bank($s,$i,$bonus)];
    }
    private static function lose(array &$s,int $i,int $k): void {
        self::emptyHold($s,$i);
        $s['depth'][$k]=0;
    }
    // Mỗi đối thủ tự tối đa hóa cơ hội của chính họ, kể cả bàn nhiều hơn hai người.
    private static function values(array $s): array {
        $standing=[];
        foreach($s['score'] as $p=>$score){
            if(in_array($p,$s['out'],true))continue;
            $hold=$s['cargo'][$p];
            $part=$score+.91*$hold;
            if(!isset($s['winners'])){
                // Điểm trên thuyền còn rủi ro. Tính thêm lợi thế của ghế chưa đi trong vòng này.
                if($p>=$s['turn'])$part+=2.4;
                $gems=$s['gems'][$p];
                if($hold && count(array_filter($gems))===2){
                    $k=array_search(0,$gems,true);
                    $part+=max(0,2.8-.6*$s['depth'][$k]-.04*self::REEFS[$k]['risk']);
                }
            }
            $standing[$p]=$part;
        }
        $result=[];
        $scale=4+2*sqrt($s['limit']-$s['round']);
        foreach($standing as $p=>$points){
            $others=$standing;unset($others[$p]);
            $lead=$points-max($others);
            // Khi thấy hết ván, ưu tiên thắng rồi hòa. Chênh điểm chỉ dùng để phá thế ngang nhau.
            $result[$p]=isset($s['winners'])?1000*($lead<=>0)+.001*$lead:tanh($lead/$scale);
        }
        return $result;
    }
    private static function forecast(array $s,int $horizon,?array &$choice=null): array {
        if(!$horizon || isset($s['winners']))return self::values($s);
        $i=$s['turn'];
        $best=[$i=>-INF];
        if($s['cargo'][$i]){
            $bank=$s;
            self::moor($bank,$i);
            self::advance($bank);
            $best=self::forecast($bank,$horizon-1);
            $choice=['type'=>'bank'];
        }
        foreach(self::reefs($s) as $k=>$r){
            $win=$s;
            self::collect($win,$i,$k,$r['value']);
            self::advance($win);
            $value=self::forecast($win,$horizon-1);
            if($r['risk']){
                $risk=$r['risk']/100;
                $lose=$s;
                self::lose($lose,$i,$k);
                self::advance($lose);
                $bad=self::forecast($lose,$horizon-1);
                foreach($value as $p=>$v)$value[$p]=(1-$risk)*$v+$risk*$bad[$p];
            }
            if($value[$i]>$best[$i]){
                $best=$value;
                $choice=['type'=>'dive','reef'=>$k];
            }
        }
        return $best;
    }
    public static function expert(array $s): array {
        $action=null;
        self::forecast($s,4,$action);
        return $action;
    }
    public static function bot(array $s): array {
        $i=$s['turn'];
        $hold=$s['cargo'][$i];
        $last=$s['round']===$s['limit'];
        $rivals=array_diff_key($s['score'],array_flip([...$s['out'],$i]));
        $need=max($rivals)-$s['score'][$i];
        // Chỉ so sánh điểm kỳ vọng từ dữ liệu công khai, không biết trước mặt xúc xắc.
        $best=$hold>0?$hold:-INF;
        $action=['type'=>'bank'];
        foreach(self::reefs($s) as $k=>$site){
            $gems=$s['gems'][$i];
            $new=$gems[$k]++===0;
            $set=min($gems)>0;
            $reward=$hold+$site['value']+($set?5:0);
            $win=1-$site['risk']/100;
            $expected=$win*$reward;
            if(!$last && !$set){
                $expected+=$win*($new?1.25:0)-.65;
            }
            // Vòng chót ưu tiên vượt người dẫn đầu, hoặc giữ chắc vị trí thứ nhất.
            if($last && $need<$hold && $hold>0 && $site['risk']>0)continue;
            if($last && $need>=$hold && $reward>=$need)$expected+=($reward>$need?100:50)*$win;
            if($expected>$best){$best=$expected;$action=['type'=>'dive','reef'=>$k];}
        }
        return $action;
    }
}
