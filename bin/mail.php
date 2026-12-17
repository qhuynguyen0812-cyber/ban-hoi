<?php
declare(strict_types=1);
namespace BanHoi;
require __DIR__.'/../src/bootstrap.php';
$next=0;
do {
    try {
        if(time()>=$next){ Mail::digestWeek(); $next=time()+300; }
        if(!Mail::process())usleep(900000);
    }catch(\Throwable $e){
        if($e instanceof \PDOException)Database::forget();
        error_log(get_class($e).' '.$e->getCode().' '.$e->getFile().'#'.$e->getLine());
        sleep(3);
    }
}while(!in_array('--once',$argv,true) && !workerStopping());
