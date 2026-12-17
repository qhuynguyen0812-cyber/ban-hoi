<?php
declare(strict_types=1);
namespace BanHoi\Games;
use function BanHoi\demand;

final class Chess {
    private const KNIGHT=[[-2,-1],[-1,-2],[1,-2],[2,-1],[2,1],[1,2],[-1,2],[-2,1]];
    private const RAYS=[[-1,0],[1,0],[0,-1],[0,1],[-1,-1],[-1,1],[1,-1],[1,1]];
    private const WEIGHT=['.'=>0,'p'=>100,'n'=>305,'b'=>320,'r'=>500,'q'=>900,'k'=>20000];

    public static function init(int $n,array $rules): array {
        return self::position('rnbqkbnrpppppppp'.str_repeat('.',32).'PPPPPPPPRNBQKBNR',0,'KQkq',-1,$rules['clock']);
    }
    public static function position(string $board,int $turn=0,string $rights='',int $ep=-1,int $clock=600): array {
        $s=compact('board','turn','rights','ep')+['half'=>0,'clocks'=>[$clock*1000,$clock*1000],'offer'=>null,'last'=>null,'ply'=>0];
        $s['legal']=self::legal($s);
        $s['check']=self::check($board,$turn);
        $s['seen']=[self::key($s)=>1];
        return $s;
    }
    private static function side(string $piece): int { return $piece==='.'?-1:(ord($piece)<97?0:1); }
    private static function square(int $i): string { return chr(97+$i%8).(8-intdiv($i,8)); }
    private static function idx(string $move,int $pos=0): int { return (8-(int)$move[$pos+1])*8+ord($move[$pos])-97; }
    private static function key(array $s): string {
        // Quyền bắt qua đường chỉ phân biệt hai thế khi có nước bắt hợp lệ.
        $ep=-1;
        if($s['ep']>=0)foreach($s['legal'] as $m)
            if(self::idx($m,2)===$s['ep'] && strtolower($s['board'][self::idx($m)])==='p'){$ep=$s['ep'];break;}
        return hash('sha256',$s['board'].$s['turn'].$s['rights'].'/'.$ep);
    }
    public static function check(string $board,int $side): bool {
        return self::attacked($board,strpos($board,$side?'k':'K'),1-$side);
    }
    private static function attacked(string $b,int $i,int $enemy): bool {
        $x=$i%8; $y=intdiv($i,8);
        foreach(self::KNIGHT as [$dx,$dy]){
            $u=$x+$dx; $v=$y+$dy;
            if($u>=0 && $u<8 && $v>=0 && $v<8 && $b[$v*8+$u]===($enemy?'n':'N'))return true;
        }
        foreach(self::RAYS as $j=>[$dx,$dy]){
            for($d=1,$u=$x+$dx,$v=$y+$dy;$u>=0 && $u<8 && $v>=0 && $v<8;$u+=$dx,$v+=$dy,$d++){
                $p=$b[$v*8+$u];
                if($p==='.')continue;
                if(self::side($p)===$enemy){
                    $piece=strtolower($p);
                    if($piece==='q' || $piece===($j<4?'r':'b') || ($d===1 && $piece==='k'))return true;
                    if($piece==='p' && $j>=4 && $d===1 && $dy===($enemy?-1:1))return true;
                }
                break;
            }
        }
        return false;
    }
    private static function targets(array $s,int $i): array {
        $b=$s['board'];$us=$s['turn'];$type=strtolower($b[$i]);
        $x=$i%8; $y=intdiv($i,8); $to=[];
        if($type==='p'){
            $d=$us?8:-8;
            if(($b[$i+$d]??null)==='.'){
                $to[]=$i+$d;
                if($y===($us?1:6) && $b[$i+$d*2]==='.')$to[]=$i+2*$d;
            }
            foreach([-1,1] as $dx){
                if($x+$dx<0 || $x+$dx>7)continue;
                $j=$i+$d+$dx;
                if(self::side($b[$j])===1-$us || ($s['ep']===$j && $b[$j-$d]===($us?'P':'p')))$to[]=$j;
            }
        }else{
            foreach($type==='n'?self::KNIGHT:self::RAYS as $k=>[$dx,$dy]){
                if(($type==='b' && $k<4)||($type==='r' && $k>=4))continue;
                for($u=$x+$dx,$v=$y+$dy;$u>=0&&$u<8&&$v>=0&&$v<8;$u+=$dx,$v+=$dy){
                    $j=$v*8+$u;
                    if(self::side($b[$j])!==$us)$to[]=$j;
                    if($b[$j]!=='.'||$type==='k'||$type==='n')break;
                }
            }
            if($type==='k' && $i===($us?4:60) && !self::attacked($b,$i,1-$us)){
                foreach([1,-1] as $d){
                    $flag=$d===1?'K':'Q';
                    if(!str_contains($s['rights'],$us?strtolower($flag):$flag))continue;
                    if($b[$i+($d===1?3:-4)]!==($us?'r':'R') || $b[$i+$d]!=='.'||$b[$i+2*$d]!=='.'||($d===-1&&$b[$i-3]!=='.'))continue;
                    $cross=$b; $cross[$i]='.'; $cross[$i+$d]=$b[$i];
                    if(!self::attacked($cross,$i+$d,1-$us))$to[]=$i+2*$d;
                }
            }
        }
        return $to;
    }
    private static function boardAfter(array $s,int $from,int $to,string $promotion='q'): string {
        $b=$s['board']; $p=$b[$from]; $b[$from]='.';
        if(strtolower($p)==='p'){
            if($to===$s['ep'])$b[$to+($s['turn']?-8:8)]='.';
            if($to<8 || $to>=56)$p=$s['turn']?$promotion:strtoupper($promotion);
        }
        if(strtolower($p)==='k' && abs($from-$to)===2){
            $rook=$from+($to>$from?3:-4);
            $b[intdiv($to+$from,2)]=$b[$rook];
            $b[$rook]='.';
        }
        $b[$to]=$p;
        return $b;
    }
    public static function legal(array $s): array {
        $moves=[];
        for($i=0;$i<64;$i++){
            $piece=$s['board'][$i];
            if(self::side($piece)!==$s['turn'])continue;
            foreach(self::targets($s,$i) as $j){
                if(strtolower($s['board'][$j])==='k')continue;
                if(self::check(self::boardAfter($s,$i,$j),$s['turn']))continue;
                $uci=self::square($i).self::square($j);
                if(strtolower($piece)==='p' && ($j<8 || $j>=56)){
                    foreach(['q','r','b','n'] as $new)$moves[]=$uci.$new;
                }else $moves[]=$uci;
            }
        }
        return $moves;
    }
    // Dùng chung cho kiểm thử cây nước đi và xử lý ván thật.
    public static function step(array $s,string $move): array {
        $i=self::idx($move);$j=self::idx($move,2);
        $pawn=strtolower($s['board'][$i])==='p';
        $s['half']=$pawn||$s['board'][$j]!=='.'?0:$s['half']+1;
        foreach([0=>'q',4=>'kq',7=>'k',56=>'Q',60=>'KQ',63=>'K'] as $pos=>$flag)
            if($i===$pos||$j===$pos)$s['rights']=str_replace(str_split($flag),'',$s['rights']);
        $s['board']=self::boardAfter($s,$i,$j,$move[4]??'q');
        $s['ep']=$pawn && abs($i-$j)===16?intdiv($i+$j,2):-1;
        $s['turn']=1-$s['turn'];
        $s['last']=$move;
        $s['ply']++;
        return $s;
    }
    public static function noForce(string $b,?int $side=null): bool {
        $bishops=[];$pieces=[];
        for($i=0;$i<64;$i++){
            $p=strtolower($b[$i]);
            if($p==='.'||$p==='k')continue;
            $pieces[self::side($b[$i])][]=$p;
            if($p==='b')$bishops[]=($i%8+intdiv($i,8))%2;
        }
        $all=array_merge($pieces[0]??[],$pieces[1]??[]);
        if($side!==null){
            if(empty($pieces[$side]))return true;
            // Khi bên kia hết giờ, chỉ xét khả năng chiếu hết của bên còn giờ.
            // Tượng cùng màu ô không thể chiếu hết nếu chỉ còn vua, xe, hậu và các tượng cùng màu ô.
            if(!array_diff($pieces[$side],['b']) && count(array_unique($bishops))===1
                && !array_intersect($all,['p','n']))return true;
            if($pieces[$side]===['n'] && !array_diff($pieces[1-$side]??[],['q']))return true;
        }
        return !$all || ($all===['n']) || (count($bishops)===count($all) && count(array_unique($bishops))===1);
    }
    public static function act(array &$s,int $i,array $a): void {
        $type=$a['type']??'';
        if($type==='offer'){
            demand($s['offer']===null && $i===$s['turn'] && ($s['offeredAt']??-1)!==$s['ply'],'Chỉ mời hòa một lần trong lượt mình.');
            $s['offer']=$i;$s['offeredAt']=$s['ply'];$s['note']='Đề nghị hòa cờ';
            return;
        }
        if($type==='accept'||$type==='decline'){
            demand($s['offer']===1-$i,'Không có lời mời hòa.');
            $s['offer']=null;
            $s['note']=$type==='accept'?'Đồng ý hòa':'Tiếp tục ván đấu';
            if($type==='accept'){$s['winners']=[];$s['reason']='Hai bên đồng ý hòa';}
            return;
        }
        $move=$a['move']??null;
        demand($i===$s['turn'] && $type==='move' && in_array($move,$s['legal'],true),'Nước cờ không hợp lệ.');
        if($s['offer']!==$i)$s['offer']=null;
        $s=self::step($s,$move);
        $s['legal']=self::legal($s);
        $s['check']=self::check($s['board'],$s['turn']);
        if($s['half']===0)$s['seen']=[];
        $key=self::key($s);
        $count=$s['seen'][$key]=($s['seen'][$key]??0)+1;
        $s['note']=substr($move,0,2).' → '.substr($move,2,2).(isset($move[4])?' = '.strtoupper($move[4]):'').($s['check']?' · Chiếu':'');
        if(!$s['legal']){
            $s['winners']=$s['check']?[$i]:[];
            $s['reason']=$s['check']?'Chiếu hết':'Hết nước đi hợp lệ';
        }elseif(self::noForce($s['board']) || $count>=3 || $s['half']>=100){
            $s['winners']=[];
            $s['reason']=$count>=3?'Lặp thế ba lần':($s['half']>=100?'Luật 50 nước':'Không đủ lực chiếu hết');
        }
    }
    public static function view(array $s,?int $i): array {
        $s['canOffer']=$s['turn']===$i && $s['offer']===null && ($s['offeredAt']??-1)!==$s['ply'];
        unset($s['seen'],$s['offeredAt']);
        return $s;
    }
    public static function bot(array $s): array {
        $best=-INF; $choice=null;
        foreach($s['legal'] as $uci){
            $i=self::idx($uci);$j=self::idx($uci,2);
            $to=self::boardAfter($s,$i,$j,$uci[4]??'q');
            $rank=intdiv($j,8);$file=$j%8;
            $score=self::WEIGHT[strtolower($s['board'][$j])]+random_int(0,18)-abs(3.5-$rank)-abs(3.5-$file);
            if(isset($uci[4]))$score+=self::WEIGHT[$uci[4]];
            if(strtolower($to[$j])==='k' && abs($j-$i)===2)$score+=50;
            if(self::attacked($to,$j,1-$s['turn']))$score-=self::WEIGHT[strtolower($to[$j])]*0.8;
            if(self::check($to,1-$s['turn'])){
                $score+=10;
                if(!self::legal(self::step($s,$uci)))$score+=100000;
            }
            if($score>$best){$choice=$uci;$best=$score;}
        }
        return ['type'=>'move','move'=>$choice];
    }
}
