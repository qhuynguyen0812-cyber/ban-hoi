<?php
declare(strict_types=1);
namespace BanHoi;

// Tiến trình CLI riêng. Trên Windows, lần đầu mở tệp thực thi lớn có thể chậm vài giây.
// Tách bước xác minh và nạp máy cờ khỏi vòng gửi tín hiệu, đồng hồ của mọi bàn.
if(PHP_SAPI!=='cli')exit(40);
require __DIR__.'/../src/bootstrap.php';
exit(match($argv[1]??'stockfish'){
    'stockfish'=>Stockfish::runEngine(),
    'fairy-stockfish'=>FairyStockfish::runEngine(),
    default=>40
});
