<?php
declare(strict_types=1);
namespace BanHoi\Games;
use function BanHoi\{choice,demand,num};

// Cầu Mây. Ô A1 là 0, F6 là 35. Nước đi chỉ gửi ô đích, máy chủ tính đường và điểm.
final class Skyways {
    // Cứ bốn cờ mới, gió đổi chiều. Hai dấu ở nhà không tính vào bộ đếm.
    private const GUST = 4;
    public static function init(int $n,array $rules): array {
        demand($n===2);
        $wind=choice($rules['wind'],[1,2,3]);
        $owner=array_fill(0,36,null);
        $owner[0]=0;
        $owner[35]=1;
        $tiles=array_fill(0,36,'cloud');
        $tiles[0]=$tiles[35]='home';
        // Ghép các cặp đối xứng qua tâm để hai bên có cơ hội mở đường như nhau.
        $groups=[
            ['gold',1,[2,3,4,5]], ['gold',1,[11,12,17]],
            ['gold',2,[8,9,13,14,15]], ['wind',1,[1,6,7]], ['wind',1,[10,16]]
        ];
        foreach($groups as [$kind,$count,$spots]){
            for($j=0;$j<$count;$j++){
                $k=random_int(0,count($spots)-1);
                $p=array_splice($spots,$k,1)[0];
                $tiles[$p]=$tiles[35-$p]=$kind;
            }
        }
        return ['n'=>2,'turn'=>0,'tiles'=>$tiles,'owner'=>$owner,'wind'=>[$wind,$wind],
            'out'=>[],'score'=>[0,0],'last'=>null,'steps'=>0];
    }

    private static function routes(): array {
        static $routes=[];
        if($routes)return $routes;
        for($p=0;$p<36;$p++){
            $x=$p%6;
            $y=intdiv($p,6);
            $normal=$jump=$pairs=[];
            foreach([[-1,$x],[1,5-$x],[-6,$y],[6,5-$y]] as [$step,$space]){
                if($space>=1)$normal[]=$p+$step;
                if($space>=2)$jump[]=$p+2*$step;
            }
            if($x>0 && $x<5)$pairs[]=[$p-1,$p+1];
            if($y>0 && $y<5)$pairs[]=[$p-6,$p+6];
            $routes[]=[$normal,$jump,$pairs];
        }
        return $routes;
    }

    // Ưu tiên đường ngắn miễn phí. Không trừ gió khi bên cạnh đã có cờ của mình.
    private static function moves(array $s,int $i): array {
        $owner=$s['owner'];
        $list=[];
        foreach(self::routes() as $p=>[$normal,$jump,$pairs]){
            if($owner[$p]!==null)continue;
            $from=null;
            foreach($normal as $q)if($owner[$q]===$i){$from=$q;break;}
            $far=($from===null);
            if($far && $s['wind'][$i]>0){
                foreach($jump as $q)if($owner[$q]===$i){$from=$q;break;}
            }
            if($from===null)continue;
            $points=$s['tiles'][$p]==='gold'?4:1;
            $bonus=0;
            foreach($pairs as [$left,$right])if($owner[$left]===$i && $owner[$right]===$i)$bonus+=2;
            $points+=$bonus;
            $list[$p]=compact('from','far','points','bonus');
        }
        return $list;
    }
    public static function legal(array $s): array {
        return isset($s['winners'])?[]:self::moves($s,$s['turn']);
    }
    private static function place(array &$s,int $p,array $move): void {
        $i=$s['turn'];
        $s['owner'][$p]=$i;
        $s['score'][$i]+=$move['points'];
        $s['wind'][$i]+=(int)($s['tiles'][$p]==='wind')-(int)$move['far'];
        $s['steps']++;
        $s['turn']=$s['steps']%self::GUST===0?$i:1-$i;
    }
    public static function act(array &$s,int $i,array $a): void {
        demand(!isset($s['winners']) && $s['turn']===$i,'Chưa đến lượt của bạn.',409);
        choice($a['type']??null,['bridge']);
        $p=num($a['cell']??null,0,35);
        $move=self::legal($s)[$p]??null;
        demand($move,'Chọn một đảo trống có thể nối từ cờ của bạn.');
        self::place($s,$p,$move);
        $s['last']=$move+['cell'=>$p,'by'=>$i];
        $name='ABCDEF'[$p%6].(intdiv($p,6)+1);
        $s['note']=($move['far']?'Bay đến ':'Nối tới ').$name.' · +'.$move['points'].' điểm'
            .($move['bonus']?' (có '.$move['bonus'].' điểm nối cầu)':'')
            .($s['tiles'][$p]==='wind'?' · Nhận 1 gió':'');
        if(!self::legal($s)){
            $s['turn']=1-$s['turn'];
            if(self::legal($s)){
                $s['note'].=$s['turn']===$i?' · Đối thủ hết đường, thêm lượt':' · Hết đường, nhường lượt thưởng';
            }else{
                $s['winners']=array_keys($s['score'],max($s['score']),true);
                $s['reason']=count($s['winners'])===2?'Hòa điểm khi hết đường':'Hết đường, bên nhiều điểm hơn thắng';
            }
        }elseif($s['turn']===$i){
            $s['note'].=' · Đổi gió, thêm lượt';
        }
    }

    public static function view(array $s,?int $i): array {
        $s['legal']=self::legal($s);
        $s['nextGust']=isset($s['winners'])?null:self::GUST-($s['steps']%self::GUST);
        if($s['steps']+$s['nextGust']>34)$s['nextGust']=null;
        return $s;
    }

    // Ước lượng lợi thế sau khi đối thủ đáp trả. Giữ gió, chặn đảo đắt và tránh tự vây.
    private static function position(array $s,int $i): float {
        $our=self::moves($s,$i);
        $their=self::moves($s,1-$i);
        $delta=$s['score'][$i]-$s['score'][1-$i];
        if(!$our && !$their)return 100*($delta<=>0)+$delta;
        $potential=static function(array $moves): float {
            if(!$moves)return -3;
            $points=array_column($moves,'points');
            rsort($points);
            return .7*$points[0]+.19*($points[1]??0)+.14*min(8,count($moves));
        };
        return $delta+$potential($our)-.7*$potential($their)
            +.34*(min(2,$s['wind'][$i])-min(2,$s['wind'][1-$i]));
    }
    // Tìm kiếm alpha-beta. Đổi gió có thể cho cùng bên đặt hai cờ liên tiếp,
    // vì thế xét người đang đi ở từng nút thay vì đổi dấu sau mọi nước.
    private static function search(array $s,int $me,int $depth,float $alpha,float $beta,int &$budget,?int &$chosen): float {
        $i=$s['turn'];
        $moves=self::moves($s,$i);
        if(!$moves){
            $i=$s['turn']=1-$i;
            $moves=self::moves($s,$i);
            if(!$moves){
                $diff=$s['score'][$me]-$s['score'][1-$me];
                return 100*($diff<=>0)+$diff;
            }
        }
        $max=$i===$me;
        if($depth<=0 || $budget--<=0){
            $rival=self::moves($s,1-$i);
            $best=$other=$shared=0;
            foreach($moves as $cell=>$route){
                $v=$route['points']+($s['tiles'][$cell]==='wind'?.8:0)-($route['far']?.36:0);
                $best=max($best,$v);
                if(isset($rival[$cell]))$shared=max($shared,$v+.5*$rival[$cell]['points']);
            }
            foreach($rival as $cell=>$route)$other=max($other,$route['points']+($s['tiles'][$cell]==='wind'?.8:0));
            $diff=$s['score'][$i]-$s['score'][1-$i];
            $tempo=$s['steps']%self::GUST===self::GUST-1;
            $potential=($tempo?1.1:.67)*$best+($tempo?.42:.18)*$shared-($tempo?.22:.55)*$other;
            $space=.22*(min(10,count($moves))-min(10,count($rival)));
            $fuel=.68*(min(2,$s['wind'][$i])-min(2,$s['wind'][1-$i]));
            return ($max?1:-1)*($diff+$potential+$space+$fuel);
        }
        $order=[];
        foreach($moves as $p=>$move){
            $center=5-abs($p%6-2.5)-abs(intdiv($p,6)-2.5);
            $order[$p]=$move['points']+($s['tiles'][$p]==='wind'?1.2:0)+.15*$center-($move['far']?.32:0);
        }
        arsort($order);
        $best=$max?-INF:INF;
        foreach($order as $p=>$_){
            $child=$s;
            self::place($child,$p,$moves[$p]);
            $unused=null;
            $val=self::search($child,$me,$depth-1,$alpha,$beta,$budget,$unused);
            if($max?$val>$best:$val<$best){$best=$val;$chosen=$p;}
            if($max)$alpha=max($alpha,$val);
            else $beta=min($beta,$val);
            if($alpha>=$beta || $budget<0)break;
        }
        return $best;
    }
    public static function expert(array $s): array {
        $budget=950;
        $choice=null;
        $remaining=34-$s['steps'];
        // Tìm tới cuối khi ít đảo. Chỉ dùng kết quả của độ sâu đã duyệt trọn vẹn.
        foreach([min($remaining,3),4,5,6,7,8,9] as $depth){
            $candidate=null;
            self::search($s,$s['turn'],$depth,-INF,INF,$budget,$candidate);
            if($budget<0 || $candidate===null)break;
            $choice=$candidate;
            if($depth>=$remaining || $budget<100)break;
        }
        return $choice===null?self::bot($s):['type'=>'bridge','cell'=>$choice];
    }
    public static function bot(array $s): array {
        $i=$s['turn'];
        $best=-INF;
        $choices=[];
        foreach(self::legal($s) as $p=>$move){
            $next=$s;
            self::place($next,$p,$move);
            $again=$next['turn']===$i;
            $replies=self::moves($next,$next['turn']);
            $value=$again?-INF:INF;
            foreach($replies as $k=>$reply){
                $after=$next;
                self::place($after,$k,$reply);
                $worth=self::position($after,$i);
                $value=$again?max($value,$worth):min($value,$worth);
                if(!$again && $value<$best-.001)break;
            }
            if(!$replies)$value=self::position($next,$i);
            if($value>$best+.001){$best=$value;$choices=[];}
            if(abs($value-$best)<.001)$choices[]=$p;
        }
        return ['type'=>'bridge','cell'=>$choices[random_int(0,count($choices)-1)]];
    }
}
