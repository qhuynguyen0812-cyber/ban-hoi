<?php
declare(strict_types=1);
namespace BanHoi;
require __DIR__.'/../src/bootstrap.php';
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
try{
    demand(val('SELECT COUNT(*) FROM games')>0);
    echo '{"ok":true}';
}catch(\Throwable $e){http_response_code(503);echo '{"ok":false}';}
