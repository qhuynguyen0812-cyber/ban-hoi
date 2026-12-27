<?php
declare(strict_types=1);
namespace BanHoi;
require __DIR__.'/../src/bootstrap.php';
$lastMatch=$lastPair=$lastClean=$lastPresence=0;
do {
    $time=nowMs();
    try{
        Relay::send();
        // Đọc ngay nước vừa có để bàn kế tiếp không phải chờ thêm một chu kỳ quét.
        $chess=Stockfish::tick();
        $xiangqi=FairyStockfish::tick();
        if(($chess || $xiangqi || $time-$lastMatch>=150) && class_exists(Play::class)){
            $lastMatch=$time;
            Play::due();
        }
        if($time-$lastPresence>=2000 && class_exists(Play::class)){
            $lastPresence=$time;
            Play::presence();
        }
        if($time-$lastPair>=2000){$lastPair=$time;Rooms::pairQueues();}
        if($time-$lastClean>=30000){$lastClean=$time;Relay::clean();}
    }catch(\Throwable $e){
        if($e instanceof \PDOException)Database::forget();
        error_log(get_class($e).' '.$e->getCode().' '.$e->getFile().'#'.$e->getLine());
        usleep(300000);
    }
    usleep((Stockfish::checking() || FairyStockfish::checking())?20000:65000);
}while(!in_array('--once',$argv,true) && !workerStopping());
