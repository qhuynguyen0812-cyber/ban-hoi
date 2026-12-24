<?php
declare(strict_types=1);
// CLI. Đổi ghế trên cùng thế mở đầu, tách luồng may rủi của trò khỏi lựa chọn của máy.
namespace BanHoi\Games {
    function random_int(int $min,int $max): int {
        return $GLOBALS[$GLOBALS['stream']]->getInt($min,$max);
    }
}
namespace BanHoi {
use BanHoi\Games\{Chess,Colors,Skyways,Pearls,Ludo,Town};
use Random\Randomizer;
use Random\Engine\Mt19937;
require __DIR__.'/../src/bootstrap.php';
if(PHP_SAPI!=='cli' || config('db')['port']!==33367 || config('url')!=='http://127.0.0.1:8795')exit(40);
$slug=$argv[1]??'chess';
$engine=Play::engine($slug);
$pairs=num($argv[2]??10,1,3000);
$seed=num($argv[3]??51912,1,2000000000);
$uci=$slug==='chess' && !in_array('--php',$argv,true);
if($uci && !Stockfish::installed())throw new \RuntimeException('Cần cài Stockfish cho loạt đấu này.');
$openings=[
    '', 'e2e4 e7e5', 'd2d4 d7d5', 'e2e4 c7c5', 'c2c4 e7e5', 'g1f3 d7d5',
    'e2e4 e7e6 d2d4 d7d5', 'd2d4 g8f6 c2c4 g7g6', 'e2e4 c7c6 d2d4 d7d5',
    'd2d4 d7d5 c2c4 e7e6', 'e2e4 e7e5 g1f3 b8c6 f1b5 a7a6','e2e4 d7d6 d2d4 g8f6'
];
$results=[0,0,0];$details=[];$times=[];$moves=0;
for($pair=0;$pair<$pairs;$pair++){
    $rules=match($slug){
        'chess'=>['clock'=>600],
        'cau-may'=>['wind'=>[2,1,3][$pair%3]],
        'dao-ngoc'=>['voyages'=>[9,6,12][$pair%3]],
        'ludo'=>['safe'=>(bool)($pair%2)],
        'sac'=>['hand'=>4+$pair%6],
        'pho'=>['rounds'=>[8,12,18,25,40][$pair%5]]
    };
    $row=[];
    foreach([0,1] as $pro){
        $random=new Randomizer(new Mt19937($seed+$pair));
        $noise=new Randomizer(new Mt19937($seed+31000+$pair));
        $stream='random';
        $s=$engine::init(2,$rules)+['n'=>2,'out'=>[],'botLevel'=>'expert'];
        if($slug==='chess'){
            $book=$openings[$pair%count($openings)];
            if($book)foreach(explode(' ',$book) as $move)Chess::act($s,$s['turn'],['type'=>'move','move'=>$move]);
        }
        $position=hash('sha256',serialize($s));
        if($pro===0)$opening=$position;
        if($opening!==$position)throw new \RuntimeException('Hai bên không cùng thế xuất phát');
        $n=0;
        while(!isset($s['winners'])){
            $i=$s['turn'];
            $before=hrtime(true);
            $stream='noise';
            if($i!==$pro)$a=$engine::bot($s);
            elseif($uci){
                do{
                    Stockfish::tick();
                    $move=Stockfish::request("duel-$pair-$pro-$n",$s,'expert');
                    if($move===null)usleep(5000);
                }while($move===null && hrtime(true)-$before<6000000000);
                if(!$move || !in_array($move,$s['legal'],true))throw new \RuntimeException('Stockfish không trả nước hợp lệ');
                $a=['type'=>'move','move'=>$move];
            }else $a=$engine::expert($s);
            if($i===$pro)$times[]=round((hrtime(true)-$before)/1000000,3);
            $stream='random';
            $engine::act($s,$i,$a);
            $moves++;
            if(++$n>4000)throw new \RuntimeException('Ván không kết thúc');
        }
        $r=count($s['winners'])===1?($s['winners'][0]===$pro?0:2):1;
        $results[$r]++;
        $row[]=[['win','draw','loss'][$r],$n,$s['reason']];
    }
    $details[]=['setup'=>$slug==='chess'?$book:$rules,'first'=>$row[0],'second'=>$row[1]];
    if($slug==='chess' || ($pair+1)%50===0)echo ($pair+1)." cặp $slug ".encode($results)."\n";
}
sort($times);
$label=$uci?'Stockfish 19':'PHP';
$summary=['game'=>$slug,'engine'=>$label,'seed'=>$seed,'games'=>2*$pairs,'win'=>$results[0],'draw'=>$results[1],'loss'=>$results[2],
    'scorePct'=>round(($results[0]+$results[1]/2)*100/(2*$pairs),2),'moves'=>$moves,
    'expertMoves'=>count($times),'p95ms'=>$times[(int)ceil(count($times)*.95)-1],'maxMs'=>max($times)];
echo encode($summary)."\n";
$path=ROOT.'/output/strength';
if(!is_dir($path))mkdir($path,0777,true);
file_put_contents($path.'/'.$slug.($slug==='chess'&&!$uci?'-php':'').'.json',encode($summary+['pairs'=>$details])."\n");
if($uci && $pairs>=10 && $summary['scorePct']<=70)exit(2);
}
