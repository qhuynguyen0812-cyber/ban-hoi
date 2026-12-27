<?php
declare(strict_types=1);
namespace BanHoi\Games;

// Máy PHP hoạt động cả khi máy chủ không cài Fairy-Stockfish.
// Tìm trước các nước bắt quân và dừng ở độ sâu đã duyệt trọn vẹn.
final class XiangqiBot {
    private const VALUE=['.'=>0,'p'=>100,'a'=>205,'b'=>210,'n'=>415,'c'=>455,'r'=>960,'k'=>10000];
    private const MATE=100000;
    private int $limit;
    private bool $expired=false;

    private static function cost(string $p,int $square): int {
        $kind=strtolower($p);
        $rank=intdiv($square,9);
        $advance=ord($p)<97?9-$rank:$rank;
        $center=4-abs(4-$square%9);
        return self::VALUE[$kind]+match($kind){
            'p'=>$advance<5?$advance*5:55+13*$center+($advance===9?-28:0),
            'n'=>8*$center+6*min(5,$advance),
            'c','r'=>4*$center+3*min(5,$advance),
            default=>0
        };
    }
    private static function priority(string $b,string $move): int {
        $from=(9-(int)$move[1])*9+ord($move[0])-97;
        $to=(9-(int)$move[3])*9+ord($move[2])-97;
        $v=self::cost($b[$from],$to)-self::cost($b[$from],$from);
        if($b[$to]!=='.')$v+=self::cost($b[$to],$to)*10-self::VALUE[strtolower($b[$from])];
        return $v;
    }
    public static function practice(array $s): string {
        $score=[];
        foreach($s['legal'] as $m)$score[$m]=self::priority($s['board'],$m)+random_int(0,85);
        arsort($score);
        $top=array_slice(array_keys($score),0,4);
        return $top[array_rand($top)];
    }
    private function evaluate(array $s): int {
        $total=0;
        for($i=0;$i<90;$i++){
            $p=$s['board'][$i];
            if($p!=='.')$total+=(ord($p)<97?1:-1)*self::cost($p,$i);
        }
        return $s['turn']?-$total:$total;
    }
    private function search(array $s,int $depth,int $alpha,int $beta): int {
        if(hrtime(true)>=$this->limit){$this->expired=true;return 0;}
        if(!$depth)return $this->evaluate($s);
        $moves=Xiangqi::legal($s);
        if(!$moves)return -self::MATE-$depth;
        $ordered=[];
        foreach($moves as $m)$ordered[$m]=self::priority($s['board'],$m);
        arsort($ordered);
        foreach($ordered as $move=>$_){
            $score=-$this->search(Xiangqi::step($s,$move),$depth-1,-$beta,-$alpha);
            if($this->expired)return 0;
            $alpha=max($score,$alpha);
            if($alpha>=$beta)break;
        }
        return $alpha;
    }
    public static function choose(array $s): string {
        $bot=new self();
        $bot->limit=hrtime(true)+65000000;
        $lines=[];
        // Kiểm tra thắng ngay cả khi chỉ còn một nước, bao gồm cả vây hết đường.
        foreach($s['legal'] as $m){
            $next=$s;
            Xiangqi::act($next,$s['turn'],['type'=>'move','move'=>$m]);
            if(($next['winners']??null)===[$s['turn']])return $m;
            $lines[$m]=[$next,isset($next['winners'])?($next['winners']?-self::MATE:0):null];
            $priorities[$m]=self::priority($s['board'],$m);
        }
        arsort($priorities);
        $pick=array_key_first($priorities);
        for($d=1;$d<=3;$d++){
            $best=-self::MATE*2;$candidate=$pick;
            foreach($priorities as $move=>$_){
                [$next,$result]=$lines[$move];
                $score=$result??-$bot->search($next,$d,-self::MATE*2,-$best);
                if($bot->expired)return $pick;
                if($score>$best){$best=$score;$candidate=$move;}
            }
            $pick=$candidate;
            $priorities[$pick]=self::MATE;
            arsort($priorities);
        }
        return $pick;
    }
}
