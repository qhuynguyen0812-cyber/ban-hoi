<?php
declare(strict_types=1);
namespace BanHoi\Games;
use function BanHoi\demand;

// Chuỗi 90 giao điểm từ a9 đến i0. Đỏ viết hoa, ở dưới và đi trước.
// Máy chủ giữ danh sách nước hợp lệ cho đúng phiên bản của ván.
final class Xiangqi {
    private const HOME='rnbakabnr.........'.'.c.....c.'.'p.p.p.p.p';
    private const NAME=['k'=>'Tướng','a'=>'Sĩ','b'=>'Tượng','n'=>'Mã','r'=>'Xe','c'=>'Pháo','p'=>'Tốt'];
    private const STRAIGHT=[[0,-1],[0,1],[-1,0],[1,0]];
    private const DIAGONAL=[[-1,-1],[1,-1],[-1,1],[1,1]];
    private const HORSE=[[-2,-1],[-2,1],[2,-1],[2,1],[-1,-2],[1,-2],[-1,2],[1,2]];
    private static array $rays=[], $horses=[], $attackers=[], $names=[];

    public static function init(int $n,array $rules): array {
        demand($n===2,'Cờ tướng cần đúng hai người.');
        return self::position(self::HOME.str_repeat('.',18).strtoupper(strrev(self::HOME)),0,$rules['clock']??600);
    }
    public static function position(string $board,int $turn=0,int $clock=600): array {
        demand(strlen($board)===90 && substr_count($board,'K')===1 && substr_count($board,'k')===1);
        $s=compact('board','turn')+['clocks'=>[$clock*1000,$clock*1000],'ply'=>0,'half'=>0,'offer'=>null,'last'=>null];
        $s['legal']=self::legal($s);
        $s['check']=self::check($board,$turn);
        $s['trail']=[[self::key($s),false]];
        return $s;
    }
    private static function key(array $s): string {
        return hash('xxh128',$s['board'].$s['turn']);
    }
    private static function index(string $m,int $at=0): int {
        return (9-(int)$m[$at+1])*9+ord($m[$at])-97;
    }
    private static function inside(int $x,int $y): bool {
        return $x>=0 && $x<9 && $y>=0 && $y<10;
    }
    // Các đường thẳng và chân Mã chỉ phụ thuộc tọa độ. Dùng cùng một
    // bảng cho cả khâu đi quân và khâu phát hiện Tướng bị tấn công.
    private static function geometry(): void {
        for($i=0;$i<90;$i++){
            $x=$i%9;$y=intdiv($i,9);
            self::$names[$i]=chr(97+$x).(9-$y);
            foreach(self::STRAIGHT as $dir=>[$dx,$dy]){
                $ray=[];
                for($u=$x+$dx,$v=$y+$dy;self::inside($u,$v);$u+=$dx,$v+=$dy)$ray[]=$v*9+$u;
                self::$rays[$i][$dir]=$ray;
            }
            foreach(self::HORSE as [$dx,$dy]){
                if(!self::inside($x+$dx,$y+$dy))continue;
                $to=$i+$dy*9+$dx;
                $leg=$i+intdiv($dx,2)+9*intdiv($dy,2);
                self::$horses[$i][]=[$to,$leg];
                self::$attackers[$to][]=[$i,$leg];
            }
        }
    }
    public static function check(string $b,int $side): bool {
        if(!self::$rays)self::geometry();
        $at=strpos($b,$side?'k':'K');
        // Sĩ và Tượng không thể sang cung bên kia. Tốt đã đến cung
        // đối phương luôn có quyền đi ngang, kể cả ở hàng cuối.
        $pawn=$side?'P':'p';
        if($b[$at-1]===$pawn || $b[$at+1]===$pawn || $b[$at+($side?9:-9)]===$pawn)return true;
        $horse=$side?'N':'n';
        foreach(self::$attackers[$at] as [$from,$leg])if($b[$from]===$horse && $b[$leg]==='.')return true;
        $rook=$side?'R':'r';$king=$side?'K':'k';$cannon=$side?'C':'c';
        foreach(self::$rays[$at] as $dir=>$ray){
            $screen=false;
            foreach($ray as $to){
                $p=$b[$to];
                if($p==='.')continue;
                if($screen){
                    if($p===$cannon)return true;
                    break;
                }
                if($p===$rook || ($dir<2 && $p===$king))return true;
                $screen=true;
            }
        }
        return false;
    }
    private static function targets(string $b,int $from,int $side): array {
        $x=$from%9;$y=intdiv($from,9);
        $type=strtolower($b[$from]);$to=[];
        switch($type){
            case 'r': case 'c':
                foreach(self::$rays[$from] as $ray){
                    $screen=false;
                    foreach($ray as $j){
                        if($b[$j]==='.'){
                            if(!$screen)$to[]=$j;
                        }elseif($type==='r' || $screen){
                            $to[]=$j;
                            break;
                        }else $screen=true;
                    }
                }
                break;
            case 'n':
                foreach(self::$horses[$from] as [$j,$leg])if($b[$leg]==='.')$to[]=$j;
                break;
            case 'a': case 'k':
                foreach($type==='a'?self::DIAGONAL:self::STRAIGHT as [$dx,$dy]){
                    $u=$x+$dx;$v=$y+$dy;
                    if($u>=3 && $u<=5 && abs($v-($side?1:8))<=1)$to[]=$v*9+$u;
                }
                break;
            case 'b':
                foreach(self::DIAGONAL as [$dx,$dy]){
                    $u=$x+2*$dx;$v=$y+2*$dy;
                    if(self::inside($u,$v) && ($side?$v<5:$v>=5) && $b[$from+9*$dy+$dx]==='.')$to[]=$v*9+$u;
                }
                break;
            case 'p':
                if($side?$y<9:$y>0)$to[]=$from+($side?9:-9);
                if($side?$y>=5:$y<5){
                    if($x>0)$to[]=$from-1;
                    if($x<8)$to[]=$from+1;
                }
                break;
        }
        return $to;
    }
    public static function legal(array $s): array {
        if(!self::$rays)self::geometry();
        $side=$s['turn'];$b=$s['board'];$moves=[];
        $king=$side?'K':'k';
        for($i=0;$i<90;$i++){
            $p=$b[$i];
            if($p==='.' || (int)(ord($p)>=97)!==$side)continue;
            foreach(self::targets($b,$i,$side) as $j){
                $taken=$b[$j];
                if($taken===$king || ($taken!=='.' && (int)(ord($taken)>=97)===$side))continue;
                $b[$i]='.';$b[$j]=$p;
                if(!self::check($b,$side))$moves[]=self::$names[$i].self::$names[$j];
                $b[$j]=$taken;$b[$i]=$p;
            }
        }
        return $moves;
    }
    // Chỉ gọi cho nước đã nằm trong legal. Không dùng dữ liệu bàn do trình duyệt cung cấp.
    public static function step(array $s,string $move): array {
        $i=self::index($move);$j=self::index($move,2);
        $s['half']=$s['board'][$j]==='.'?$s['half']+1:0;
        $s['board'][$j]=$s['board'][$i];$s['board'][$i]='.';
        $s['turn']=1-$s['turn'];$s['last']=$move;$s['ply']++;
        return $s;
    }
    public static function fen(array $s): string {
        $rows=array_map(static fn($r)=>preg_replace_callback('/\.+/',static fn($m)=>(string)strlen($m[0]),$r),str_split($s['board'],9));
        return implode('/',$rows).' '.($s['turn']?'b':'w').' - - '.$s['half'].' '.(intdiv($s['ply'],2)+1);
    }
    private static function repeat(array &$s): void {
        // Không thể lặp lại thế trước khi bắt quân. Chỉ lưu tối đa 120 nửa nước.
        if(!$s['half'])$s['trail']=[];
        $key=self::key($s);$hits=[];
        foreach($s['trail'] as $idx=>[$hash])if($hash===$key)$hits[]=$idx;
        $s['trail'][]=[$key,$s['check']];
        if(count($hits)<2)return;
        $checks=[true,true];$mover=$s['turn'];
        for($j=$hits[0]+1;$j<count($s['trail']);$j++){
            if(!$s['trail'][$j][1])$checks[$mover]=false;
            $mover=1-$mover;
        }
        $perpetual=$checks[0]!==$checks[1];
        $s['winners']=$perpetual?[$checks[0]?1:0]:[];
        $s['reason']=$perpetual?($checks[0]?'Đỏ':'Đen').' chiếu dai':'Lặp thế ba lần';
    }
    public static function act(array &$s,int $i,array $a): void {
        $type=$a['type']??'';
        if($type==='offer'){
            demand($i===$s['turn'] && $s['offer']===null && ($s['offeredAt']??-1)!==$s['ply'],'Chỉ mời hòa một lần trong lượt mình.');
            $s['offer']=$i;$s['offeredAt']=$s['ply'];$s['note']='Đề nghị hòa cờ';
            return;
        }
        if($type==='accept' || $type==='decline'){
            demand($s['offer']===1-$i,'Không có lời mời hòa.');
            $s['offer']=null;
            $s['note']=$type==='accept'?'Đồng ý hòa':'Tiếp tục ván đấu';
            if($type==='accept'){$s['winners']=[];$s['reason']='Hai bên đồng ý hòa';}
            return;
        }
        $move=$a['move']??null;
        demand($i===$s['turn'] && $type==='move' && in_array($move,$s['legal'],true),'Nước cờ không hợp lệ.');
        if($s['offer']!==$i)$s['offer']=null;
        $name=self::NAME[strtolower($s['board'][self::index($move)])];
        $taken=$s['board'][self::index($move,2)];
        if(($s['botLevel']??'practice')==='expert'){
            $pos=$s['uciPosition']??self::fen($s);
            $uci=$move[0].((int)$move[1]+1).$move[2].((int)$move[3]+1);
            $s['uciPosition']=$pos.(str_contains($pos,' moves ')?' ':' moves ').$uci;
        }
        $s=self::step($s,$move);
        if(!$s['half'])unset($s['uciPosition']);
        $s['legal']=self::legal($s);
        $s['check']=self::check($s['board'],$s['turn']);
        $s['note']=$name.' '.substr($move,0,2).' → '.substr($move,2).
            ($taken==='.'?'':' · Bắt '.self::NAME[strtolower($taken)]).($s['check']?' · Chiếu':'');
        if(!$s['legal']){
            $s['winners']=[$i];$s['reason']=$s['check']?'Chiếu bí':'Hết nước đi hợp lệ';
        }elseif(strpbrk($s['board'],'rncpRNCP')===false){
            $s['winners']=[];$s['reason']='Hai bên chỉ còn quân phòng thủ';
        }else{
            self::repeat($s);
            if(!isset($s['winners']) && $s['half']>=120){
                $s['winners']=[];$s['reason']='60 lượt mỗi bên không bắt quân';
            }
        }
    }
    public static function view(array $s,?int $i): array {
        $s['canOffer']=!isset($s['winners']) && $s['turn']===$i && $s['offer']===null && ($s['offeredAt']??-1)!==$s['ply'];
        unset($s['trail'],$s['offeredAt'],$s['uciPosition']);
        return $s;
    }
    public static function bot(array $s): array {
        return ['type'=>'move','move'=>XiangqiBot::practice($s)];
    }
    public static function expert(array $s): array {
        return ['type'=>'move','move'=>XiangqiBot::choose($s)];
    }
}
