<?php
declare(strict_types=1);
namespace BanHoi;
require __DIR__.'/../src/bootstrap.php';
header('Cache-Control: no-store');
header('Referrer-Policy: no-referrer');
header("Content-Security-Policy: default-src 'none'; frame-ancestors 'none'");
try{
    demand($_SERVER['REQUEST_METHOD']==='GET');
    $page=(new Social(config('oauth')))->complete($_GET,Auth::current(false));
}catch(\Throwable){
    // Không ghi URL, mã cấp quyền, hay phản hồi của nhà cung cấp vào nhật ký.
    $page='?oauth_error=1#home';
}
header('Location: '.config('url').'/'.$page,true,303);
exit;
