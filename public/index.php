<?php
declare(strict_types=1);
namespace BanHoi;
require __DIR__.'/../src/bootstrap.php';
$origin=config('url');$ws=str_replace(['https://','http://'],['wss://','ws://'],config('originSocket'));
// Bản đồ nhập mô-đun giữ cùng một bản ui.js cho cả mã chính và các import tương đối.
// Đổi nội dung tệp nào thì URL của tệp đó tự đổi. Không đặt dữ liệu phiên vào đây.
function assetUrl(string $path): string {
    return $path.'?v='.substr(hash_file('sha256',__DIR__.'/'.$path),0,16);
}
// Giữ các nét dùng lại ngay trong tài liệu. Một số trình duyệt vẽ <use>
// trỏ tới tệp ngoài trễ một khung khi đổi ô, kể cả khi tệp đã được tải.
// Chỉ lấy định nghĩa từ bộ SVG cố định của dự án, bỏ hình bìa và tiêu đề.
function boardSymbols(): string {
    $result='';
    foreach(['pieces','co-tuong','pony','sky-tokens','jewels'] as $sheet){
        $svg=file_get_contents(__DIR__.'/assets/'.$sheet.'.svg');
        preg_match_all('~<(defs|symbol)\b[^>]*>.*?</\1>~s',$svg,$parts);
        // Các tệp khác nhau có thể dùng cùng id cho màu hoặc đường nét.
        $prefix='bh-'.$sheet.'-';
        $result.=strtr(implode("\n",$parts[0]),[
            ' id="'=>' id="'.$prefix, 'href="#'=>'href="#'.$prefix,
            'url(#'=>'url(#'.$prefix, 'url(/assets/'.$sheet.'.svg#'=>'url(#'.$prefix,
            'url(/assets/'.$sheet.'.svg?v=2#'=>'url(#'.$prefix,
        ]);
    }
    return $result;
}
// Dùng tệp do bin/assets.mjs tạo. Safari có thể vẽ chậm biểu tượng
// trong tệp ngoài khi đổi lượt, kể cả khi ảnh bàn đã có sẵn.
function uiSymbols(): string {
    $sheet=__DIR__.'/lib/icons.svg';
    if(!is_file($sheet))return '';
    preg_match_all('~<symbol\b[^>]*>.*?</symbol>~s',file_get_contents($sheet),$parts);
    return str_replace(' id="',' id="bh-ui-',implode("\n",$parts[0]));
}
$imports=[];
foreach(['ui','browse','account','room','boards','islands','beacon','motion','admin'] as $module){
    $path='assets/'.$module.'.js';
    $imports['./'.$path]='./'.assetUrl($path);
}
// Cổng chia sẻ đang chạy bản cũ chưa có các tệp mới trong danh sách cho phép.
$studio=!(config()['friendsOnly']??false) || ($_SERVER['HTTP_X_BANHOI_ART']??'')==='1';
if($studio){
    $art=[
        'poster'=>'assets/ban-hoi.webp','scene'=>'lib/tableau.js',
        'lobby'=>'assets/doi-ban.webp','trophy'=>'assets/cup-vang.webp'
    ];
    foreach(['cau-may','dao-ngoc','chess','sac','ludo','pho'] as $slug){
        $art[$slug]='assets/box-'.$slug.'.webp';
    }
    // Bìa mới là tùy chọn. Nếu tệp chưa sẵn sàng, thẻ sẽ dùng SVG của trò.
    if(is_file(__DIR__.'/assets/box-co-tuong.webp'))$art['co-tuong']='assets/box-co-tuong.webp';
    if(is_file(__DIR__.'/assets/box-den-bien.webp'))$art['den-bien']='assets/box-den-bien.webp';
    // Khi chép dở một bản cập nhật, dùng sảnh cũ cho tới khi đủ tệp.
    foreach([...array_values($art),'assets/landing.js','assets/landing.css'] as $path){
        if(!is_file(__DIR__.'/'.$path)){$studio=false;break;}
    }
}
if($studio){
    foreach($art as $name=>$path)$art[$name]=assetUrl($path);
    $imports['./assets/landing.js']='./'.assetUrl('assets/landing.js');
}
$map=encode(['imports'=>$imports]);
$mapHash=base64_encode(hash('sha256',$map,true));
header("Content-Security-Policy: default-src 'self'; script-src 'self' 'sha256-$mapHash'; worker-src 'self'; object-src 'none'; base-uri 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' $ws; frame-ancestors 'none'; form-action 'self'");
header('Referrer-Policy: no-referrer');
header('X-Content-Type-Options: nosniff');
header('Permissions-Policy: microphone=(), camera=(), geolocation=()');
header('Cache-Control: no-store');
$title='Bàn Hội · Chơi boardgame trực tuyến';
$desc='Chơi Đèn Biển, Cờ tướng, Cầu Mây và các boardgame khác cùng bạn bè hoặc thử sức với máy.';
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
<script type="importmap"><?=$map?></script>
<?php foreach(['lib/bootstrap.min.css','assets/style.css','assets/play.css','assets/islands.css','assets/beacon.css','assets/people.css'] as $sheet): ?>
<link rel="stylesheet" href="<?=html(assetUrl($sheet))?>">
<?php endforeach ?>
<?php foreach(['be-vietnam-pro-latin-400','be-vietnam-pro-vietnamese-400','baloo-2-latin-wght','baloo-2-vietnamese-wght'] as $font): ?>
<link rel="preload" href="lib/<?=$font?>-normal.woff2" as="font" type="font/woff2" crossorigin>
<?php endforeach ?>
<?php if($studio): ?>
<link rel="stylesheet" id="landing-style" href="<?=html(assetUrl('assets/landing.css'))?>" data-art="<?=html(encode($art))?>">
<?php endif ?>
<?php foreach($imports as $path): ?>
<link rel="modulepreload" href="<?=html($path)?>">
<?php endforeach ?>
<script src="<?=html(assetUrl('lib/socket.io.min.js'))?>" defer></script>
<script type="module" src="<?=html(assetUrl('assets/app.js'))?>"></script>
<?php if(!$studio && !isset($_GET['room']) && !isset($_GET['result']) && !isset($_GET['profile'])): ?>
<link rel="preload" href="assets/hero.svg" as="image" fetchpriority="low">
<?php endif ?>
</head>
<body>
<a class="visually-hidden-focusable" href="#main" id="skip" tabindex="0">Bỏ qua trình đơn</a>
<header id="header"></header>
<div id="livebar"></div>
<main id="main" class="wrap" tabindex="-1"><div class="welcome"><img src="assets/logo.svg" width="60" alt=""><strong>Đang mở Bàn Hội…</strong></div></main>
<footer id="footer"></footer>
<dialog id="modal" aria-labelledby="dialog-title"></dialog>
<div id="alerts" role="status" aria-live="polite"></div>
<svg id="board-symbols" aria-hidden="true" focusable="false" width="0" height="0" style="position:absolute;top:0;left:0;pointer-events:none"><?=boardSymbols()?></svg>
<?php if($icons=uiSymbols()): ?>
<svg id="ui-symbols" aria-hidden="true" focusable="false" width="0" height="0" style="position:absolute;top:0;left:0;pointer-events:none"><?=$icons?></svg>
<?php endif ?>
<noscript>Bật JavaScript để tham gia Bàn Hội.</noscript>
</body></html>
