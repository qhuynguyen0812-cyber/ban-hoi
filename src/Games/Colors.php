<?php
declare(strict_types=1);
namespace BanHoi\Games;
use function BanHoi\{choice,demand,flag,num};

final class Colors {
    public const SUITS=['g'=>'Lá','y'=>'Nắng','b'=>'Sóng','r'=>'Đào'];
    private static function pack(): array {
        $deck=[];
        foreach(self::SUITS as $color=>$name){
            foreach([...range(1,9),'s','r','2+'] as $label)
                for($i=0;$i<2;$i++)$deck[]=$color.$label;
        }
        for($i=0;$i<6;$i++)$deck[]='*w';
        for($i=0;$i<3;$i++)$deck[]='*4+';
        return $deck;
    }
    public static function init(int $n,array $rules): array {
        $deck=self::pack();
        self::mix($deck);
        $hands=[];
        for($j=0;$j<$n;$j++)$hands[]=array_splice($deck,0,$rules['hand']);
        foreach($deck as $i=>$card)if(ctype_digit(substr($card,1)))break;
        $discard=array_splice($deck,$i,1);
        return compact('n','deck','hands','discard')+['suit'=>$card[0],'turn'=>0,'dir'=>1,'out'=>[],'stuck'=>0,'steps'=>0];
    }
    private static function mix(array &$a): void {
        for($i=count($a)-1;$i>0;--$i){
            $j=random_int(0,$i);
            [$a[$i],$a[$j]]=[$a[$j],$a[$i]];
        }
    }
    private static function draw(array &$s,int $i,int $count): int {
        for($k=0;$k<$count;$k++){
            if(!$s['deck']){
                $last=array_pop($s['discard']);
                $s['deck']=$s['discard'];
                $s['discard']=[$last];
                self::mix($s['deck']);
            }
            if(!$s['deck'])break;
            $s['hands'][$i][]=array_pop($s['deck']);
        }
        return $k;
    }
    private static function top(array $s): string {return $s['discard'][array_key_last($s['discard'])];}
    private static function next(array $s,int $i): int {
        do {$i=($i+$s['n']+$s['dir'])%$s['n'];}while(in_array($i,$s['out'],true));
        return $i;
    }
    public static function legal(array $s,int $i): array {
        $top=self::top($s);
        $hasColor=false;
        foreach($s['hands'][$i] as $c)if($c[0]===$s['suit'])$hasColor=true;
        $allowed=[];
        foreach($s['hands'][$i] as $k=>$c){
            if($c==='*4+' && $hasColor)continue;
            if($c[0]==='*'||$c[0]===$s['suit']||substr($c,1)===substr($top,1))$allowed[]=$k;
        }
        return $allowed;
    }
    private static function value(string $c): int {
        return match(substr($c,1)){'w'=>25,'4+'=>35,'s','r','2+'=>15,default=>(int)$c[1]};
    }
    public static function act(array &$s,int $i,array $a): void {
        demand($s['turn']===$i,'Chưa đến lượt của bạn.',409);
        $type=choice($a['type']??null,['draw','card']);
        ++$s['steps'];
        $s['announced']=false;
        if($type==='draw'){
            // Chỉ ghi nhớ màu công khai lúc đối phương rút, không đọc lá vừa rút.
            if(($s['botLevel']??'practice')!=='practice')$s['lastDraw'][$i]=[$s['suit'],substr(self::top($s),1)];
            $drawn=self::draw($s,$i,1);
            $s['note']=$drawn?'Rút một lá':'Hết bài để rút, qua lượt';
            $s['turn']=self::next($s,$i);
            $s['stuck']=$drawn?0:$s['stuck']+1;
        }else{
            $k=num($a['index']??null,0,1000);
            demand(in_array($k,self::legal($s,$i),true),'Lá này không đánh được. Bão cần hết lá cùng màu.');
            $c=$s['hands'][$i][$k];
            $face=substr($c,1);
            $suit=$c[0]==='*'?choice($a['suit']??null,array_keys(self::SUITS)):$c[0];
            $double=ctype_digit($face) && self::top($s)===$c;
            unset($s['lastDraw'][$i]);
            $s['suit']=$suit;
            $s['discard'][]=$c;
            array_splice($s['hands'][$i],$k,1);
            $s['stuck']=0;
            $s['note']=match($face){
                's'=>'Dừng · bỏ một lượt','r'=>'Xoay · đảo chiều','2+'=>'Mưa +2',
                'w'=>'Cầu vồng','4+'=>'Bão +4',default=>'Số '.$face
            }.' · '.self::SUITS[$suit];
            if(count($s['hands'][$i])===1){
                if(flag($a['declare']??false)){
                    $s['announced']=true;
                    $s['note'].=' · Còn một!';
                }else{
                    $s['note'].=' · Quên báo, rút '.self::draw($s,$i,2);
                }
            }
            if($face==='r')$s['dir']*=-1;
            $next=self::next($s,$i);
            if(in_array($face,['2+','4+'],true))self::draw($s,$next,(int)$face[0]);
            if(in_array($face,['s','2+','4+'],true))$next=self::next($s,$next);
            if($double || ($face==='r' && $s['n']-count($s['out'])===2)){
                $next=$i;
                $s['note'].=' · Thêm lượt';
            }
            $s['turn']=$next;
            if(!$s['hands'][$i]){
                $s['winners']=[$i]; $s['reason']='Đánh hết bài';
                $score=0;
                foreach($s['hands'] as $hand)foreach($hand as $card)$score+=self::value($card);
                $s['score']=array_fill(0,$s['n'],0); $s['score'][$i]=$score;
            }
        }
        if(!isset($s['winners']) && ($s['stuck']>=$s['n']-count($s['out']) || $s['steps']>=1200)){
            $s['winners']=[]; $s['reason']='Ván bài bế tắc';
        }
    }
    public static function withdraw(array &$s,int $i): void {
        $s['deck']=array_merge($s['deck'],$s['hands'][$i]);
        $s['hands'][$i]=[];
        self::mix($s['deck']);
        if($s['turn']===$i)$s['turn']=self::next($s,$i);
    }
    public static function view(array $s,?int $i): array {
        $s['hand']=$i!==null?$s['hands'][$i]:[];
        $s['counts']=array_map('count',$s['hands']);
        $s['top']=self::top($s);
        $s['remaining']=count($s['deck']);
        $s['legal']=$i===$s['turn']?self::legal($s,$i):[];
        unset($s['hands'],$s['discard'],$s['deck']);
        return $s;
    }
    // Tìm chuỗi đánh hết bài trước khi nhường lượt. Chỉ dùng bài trên tay máy và lá trên cùng.
    private static function finishLine(array $hand,string $top,string $suit,bool $two,int &$budget): ?array {
        if(--$budget<0)return null;
        $has=false;
        foreach($hand as $c)if($c[0]===$suit)$has=true;
        foreach(array_unique($hand) as $k=>$c){
            $face=substr($c,1);
            if($c==='*4+' && $has)continue;
            if($c[0]!=='*' && $c[0]!==$suit && $face!==substr($top,1))continue;
            $again=($two && in_array($face,['s','r','2+','4+'],true)) || ($c===$top && ctype_digit($face));
            if(count($hand)>1 && !$again)continue;
            $left=$hand;unset($left[$k]);
            foreach($c[0]==='*'?array_keys(self::SUITS):[$c[0]] as $color){
                if(!$left || self::finishLine($left,$c,$color,$two,$budget))
                    return ['type'=>'card','index'=>$k,'declare'=>true,'suit'=>$color];
            }
        }
        return null;
    }
    public static function expert(array $s): array {
        $i=$s['turn'];
        // Không có tay bài đối thủ hay chồng rút thật trong dữ liệu dùng để quyết định.
        $s=self::view($s,$i);
        if(!$s['legal'])return ['type'=>'draw'];
        $two=$s['n']-count($s['out'])===2;
        $budget=200;
        if(count($s['hand'])<=8 && ($out=self::finishLine($s['hand'],$s['top'],$s['suit'],$two,$budget)))return $out;
        $options=$tried=[];
        $plain=false;
        foreach($s['legal'] as $key)if($s['hand'][$key][0]!=='*')$plain=true;
        foreach($s['legal'] as $k){
            $c=$s['hand'][$k];
            if(isset($tried[$c]))continue;
            if($plain && $c[0]==='*' && $s['counts'][self::next($s,$i)]>1)continue;
            $tried[$c]=true;
            foreach($c[0]==='*'?array_keys(self::SUITS):[$c[0]] as $suit)
                $options[]=['type'=>'card','index'=>$k,'declare'=>true,'suit'=>$suit];
        }
        if(count($options)===1)return $options[0];

        // Cùng một tập bài giả định cho mọi cách đi. Tách hẳn bộ sinh số khỏi bộ bài thật.
        $pool=self::pack();
        foreach([...$s['hand'],$s['top']] as $c){
            $key=array_search($c,$pool,true);
            if($key!==false)unset($pool[$key]);
        }
        $rng=new \Random\Randomizer(new \Random\Engine\Mt19937(crc32(serialize([$i,$s['hand'],$s['top'],$s['suit'],$s['counts'],$s['steps']]))));
        $values=array_fill(0,count($options),0);
        // Giới hạn số ván giả lập khi có nhiều lá và nhiều màu để chọn.
        $samples=min(40,max(12,intdiv(160,count($options))));
        for($j=0;$j<$samples;$j++){
            $deck=$rng->shuffleArray($pool);
            $hands=[];
            foreach($s['counts'] as $p=>$size){
                if($p===$i){$hands[]=$s['hand'];continue;}
                $cards=[];
                for($b=0;$b<$size;$b++){
                    $c=array_pop($deck);
                    // Màu đối thủ vừa rút là một dấu hiệu, vẫn có thể họ đang giữ màu này.
                    if(isset($s['lastDraw'][$p]) && $b>0){
                        [$color,$face]=$s['lastDraw'][$p];
                        for($tries=0;$tries<16 && $deck && ($c[0]==='*'||$c[0]===$color||substr($c,1)===$face);$tries++){
                            array_unshift($deck,$c);
                            $c=array_pop($deck);
                        }
                    }
                    $cards[]=$c;
                }
                $hands[]=$cards;
            }
            $sample=['n'=>$s['n'],'turn'=>$i,'suit'=>$s['suit'],'dir'=>$s['dir'],'out'=>$s['out'],
                'discard'=>[$s['top']],'hands'=>$hands,'deck'=>$deck,'steps'=>$s['steps'],'stuck'=>$s['stuck']];
            foreach($options as $k=>$a){
                $line=$sample;
                for($t=0;$t<32 && count($line['deck'])>=4;$t++){
                    self::act($line,$line['turn'],$t?self::bot($line):$a);
                    if(isset($line['winners']))break;
                }
                if(isset($line['winners']))$points=$line['winners']?($line['winners'][0]===$i?1:0):.5;
                else{
                    $mine=count($line['hands'][$i]);
                    $nearest=100;
                    foreach($line['hands'] as $p=>$cards)if($p!==$i && $cards)$nearest=min($nearest,count($cards));
                    $points=$nearest/($mine+$nearest);
                }
                $values[$k]+=$points;
            }
        }
        return $options[array_search(max($values),$values,true)];
    }
    public static function bot(array $s): array {
        $i=$s['turn'];
        $allowed=self::legal($s,$i);
        if(!$allowed)return ['type'=>'draw'];
        $suits=array_fill_keys(array_keys(self::SUITS),0);
        foreach($s['hands'][$i] as $c)if($c[0]!=='*')$suits[$c[0]]++;
        arsort($suits);
        $move=['type'=>'card','index'=>$allowed[0],'declare'=>true,'suit'=>array_key_first($suits)];
        $best=-1;
        foreach($allowed as $index){
            $card=$s['hands'][$i][$index];
            $v=($card[0]==='*'?0:self::value($card))+(self::top($s)===$card?18:0);
            if($v>$best){$move['index']=$index;$best=$v;}
        }
        return $move;
    }
}
