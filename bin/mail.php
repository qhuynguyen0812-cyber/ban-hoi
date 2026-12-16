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
        error_log(get_class($e).' '.$e->getMessage());
        sleep(3);
    }
}while(!in_array('--once',$argv,true));
