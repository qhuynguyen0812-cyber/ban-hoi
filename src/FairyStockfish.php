<?php
declare(strict_types=1);
namespace BanHoi;
use BanHoi\Games\Xiangqi;

final class FairyStockfish {
    use UciProcess;
    private const EXE=ROOT.'/.local/fairy-stockfish-14-lb.exe';
    private const SHA='2fe12ff0fcad0295482cab7660e1fcc24259cebc4ef164839fb16c9f9cabfc99';
    private const SIZE=1930240;
    private const ENGINE='fairy-stockfish';
    private const VARIANT="setoption name UCI_Variant value xiangqi\n";
    private const BEST_MOVE='/^bestmove ([a-i])(10|[1-9])([a-i])(10|[1-9])(?: |\r?\n)/m';

    // Fairy-Stockfish dùng hàng 1…10, bàn và nhật ký Bàn Hội dùng 0…9.
    private static function coordinate(array $m): string {
        return $m[1].((int)$m[2]-1).$m[3].((int)$m[4]-1);
    }
    private static function search(array $s,string $level): string {
        $fen=$s['uciPosition']??Xiangqi::fen($s);
        if(!preg_match('~^[rnbakcpRNBAKCP1-9/]+ [wb] - - \d+ \d+(?: moves(?: [a-i](?:10|[1-9])[a-i](?:10|[1-9]))+)?$~D',$fen))return '';
        return "ucinewgame\nposition fen $fen\ngo nodes 180000 movetime 300\n";
    }
}
