<?php
declare(strict_types=1);
namespace BanHoi\Games;
use function BanHoi\{choice,demand,num};

final class Ludo {
    // -1 ở sân, 0..51 trên đường chung, 52..57 ở đường về. Người thứ hai đối diện nếu chơi hai người.
    public static function init(int $n,array $rules): array {
        return ['n'=>$n,'turn'=>0,'horses'=>array_fill(0,$n,[-1,-1,-1,-1]),'safe'=>$rules['safe'],
            'starts'=>$n===2?[0,26]:array_slice([0,13,26,39],0,$n),'die'=>0,'lastDie'=>null,'out'=>[],'steps'=>0];
    }
    private static function next(array $s): int {
        $j=$s['turn'];
        do{$j=($j+1)%$s['n'];}while(in_array($j,$s['out'],true));
        return $j;
    }
    private static function targets(array $s,int $i,int $destination): array {
        if($destination>51)return [];
        $square=($s['starts'][$i]+$destination)%52;
        foreach($s['horses'] as $p=>$horses){
            if($p===$i)continue;
            foreach($horses as $k=>$at)
                if($at>=0 && $at<52 && ($at+$s['starts'][$p])%52===$square)return [$p,$k];
        }
        return [];
    }
    public static function legal(array $s): array {
        $i=$s['turn'];
        $moves=[];
        if(!$s['die'])return [];
        foreach($s['horses'][$i] as $k=>$p){
            if($p===-1 && $s['die']!==6)continue;
            $dest=$p===-1?0:$p+$s['die'];
            if($dest>57 || ($dest!==57 && in_array($dest,$s['horses'][$i],true)))continue;
            if($s['safe'] && $dest<52 && $dest%13===0 && self::targets($s,$i,$dest))continue;
            $moves[$k]=$dest;
        }
        return $moves;
    }
    public static function act(array &$s,int $i,array $a): void {
        demand($s['turn']===$i,'Chưa đến lượt của bạn.',409);
        $type=choice($a['type']??null,['roll','horse']);
        if($type==='roll'){
            demand($s['die']===0,'Hãy chọn một ngựa để đi.');
            $s['lastDie']=$s['die']=random_int(1,6);
            $s['note']='Đổ được '.$s['die'];
            $s['steps']++;
            if(self::legal($s))return;
            $s['note'].=' · Không có ngựa đi được';
        }else{
            $k=num($a['horse']??null,0,3);
            $moves=self::legal($s);
            demand(isset($moves[$k]),'Ngựa này không đi được.');
            $to=$moves[$k]; $from=$s['horses'][$i][$k];
            $s['horses'][$i][$k]=$to;
            $s['note']='Ngựa '.($k+1).($from===-1?' xuất quân':($to===57?' về đích':' đi '.$s['die'].' ô'));
            if($target=self::targets($s,$i,$to)){
                [$p,$j]=$target;
                $s['horses'][$p][$j]=-1;
                $s['note'].=' · Đá ngựa đối thủ';
            }
            $s['score']=array_map(fn($horses)=>count(array_keys($horses,57,true)),$s['horses']);
            if($s['score'][$i]===4){$s['winners']=[$i];$s['reason']='Đưa đủ bốn ngựa về đích';}
        }
        if($s['die']!==6)$s['turn']=self::next($s);
        elseif(!isset($s['winners']))$s['note'].=' · Thêm lượt';
        $s['die']=0;
        if($s['steps']>=1800 && !isset($s['winners'])){$s['winners']=[];$s['reason']='Hòa sau 1.800 lần đổ';}
    }
    public static function withdraw(array &$s,int $i): void {
        $s['horses'][$i]=[-1,-1,-1,-1];
        if(isset($s['score']))$s['score'][$i]=0;
        if($s['turn']===$i){$s['turn']=self::next($s);$s['die']=0;}
    }
    public static function view(array $s,?int $i): array {
        $s['legal']=self::legal($s);
        return $s;
    }
    public static function bot(array $s): array {
        if(!$s['die'])return ['type'=>'roll'];
        $best=-1;$horse=0;
        foreach(self::legal($s) as $k=>$dest){
            $weight=match(true){
                $dest===57=>140,
                (bool)self::targets($s,$s['turn'],$dest)=>115,
                $dest===0=>75,
                default=>$dest
            };
            if($weight>$best){$horse=$k;$best=$weight;}
        }
        return compact('horse')+['type'=>'horse'];
    }
}
