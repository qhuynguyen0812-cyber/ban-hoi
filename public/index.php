<?php
declare(strict_types=1);
namespace BanHoi;
require __DIR__.'/../src/bootstrap.php';
$origin=config('url');$ws=str_replace(['https://','http://'],['wss://','ws://'],config('originSocket'));
header("Content-Security-Policy: default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' $ws; frame-ancestors 'none'; form-action 'self'");
header('Referrer-Policy: no-referrer');
header('X-Content-Type-Options: nosniff');
header('Permissions-Policy: microphone=(), camera=(), geolocation=()');
header('Cache-Control: no-store');
$title='Bàn Hội · Chơi boardgame trực tuyến';
$desc='Chọn một trong bốn trò, rủ bạn vào bàn hoặc thử sức với máy.';
$url=$origin.'/';
if(is_string($_GET['room']??null) && preg_match('/^\d{6}$/D',$_GET['room'])){
    $title='Một lời mời từ Bàn Hội';
    $desc='Cùng vào bàn chơi một ván nhé. Mở đường dẫn để nhận lời mời.';
    $url.='?room='.$_GET['room'];
}
if(is_string($_GET['result']??null) && ctype_digit($_GET['result'])){
    $title='Kết quả ván đấu · Bàn Hội';$desc='Xem kết quả và cùng thử sức ở ván tiếp theo.';
    $url=$origin.'/?result='.(int)$_GET['result'];
}
if(is_string($_GET['profile']??null) && ctype_digit($_GET['profile'])){
    $title='Góc thành tích · Bàn Hội';$desc='Khám phá huy hiệu và những trò chơi yêu thích của bạn bè.';
    $url=$origin.'/?profile='.(int)$_GET['profile'];
}
?>
<!doctype html>
<html lang="vi" data-bs-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title><?=html($title)?></title>
<meta name="description" content="<?=html($desc)?>">
<meta name="theme-color" content="#09553d">
<meta property="og:type" content="website">
<meta property="og:locale" content="vi_VN">
<meta property="og:site_name" content="Bàn Hội">
<meta property="og:title" content="<?=html($title)?>">
<meta property="og:description" content="<?=html($desc)?>">
<meta property="og:url" content="<?=html($url)?>">
<meta property="og:image" content="<?=html($origin)?>/assets/share.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Gấu trúc đỏ và bàn cờ Bàn Hội">
<link rel="icon" type="image/svg+xml" href="assets/logo.svg">
<link rel="stylesheet" href="lib/bootstrap.min.css">
<link rel="stylesheet" href="assets/style.css">
<link rel="stylesheet" href="assets/play.css">
<link rel="stylesheet" href="assets/people.css">
<link rel="preload" href="lib/be-vietnam-pro-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<?php // Tải song song các mô-đun luôn dùng, kể cả khi mở phòng qua đường truyền chậm. ?>
<?php foreach(['ui','browse','account','room','boards','motion','admin'] as $module): ?>
<link rel="modulepreload" href="assets/<?=$module?>.js">
<?php endforeach ?>
<script src="lib/socket.io.min.js" defer></script>
<script type="module" src="assets/app.js"></script>
</head>
<body>
<a class="visually-hidden-focusable" href="#main" id="skip">Bỏ qua trình đơn</a>
<header id="header"></header>
<div id="livebar"></div>
<main id="main" class="wrap" tabindex="-1"><div class="welcome"><img src="assets/logo.svg" width="60" alt=""><strong>Đang mở Bàn Hội…</strong></div></main>
<footer id="footer"></footer>
<dialog id="modal" aria-labelledby="dialog-title"></dialog>
<div id="alerts" role="status" aria-live="polite"></div>
<noscript>Bật JavaScript để tham gia Bàn Hội.</noscript>
</body></html>
