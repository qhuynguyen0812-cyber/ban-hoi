<?php
declare(strict_types=1);
namespace BanHoi;

use BanHoi\Games\Chess;

// Một tiến trình UCI cho mỗi worker. Không giữ khóa MySQL trong lúc máy suy nghĩ.
// Mỗi đề nghị gắn với đúng ván và phiên bản. Mọi nước đều phải qua Chess::act.
final class Stockfish {
    private const EXE=ROOT.'/.local/stockfish-19/stockfish.exe';
    private const SHA='45bc8e4969147db9c2eb533810637994619bff0eacc81ccfd9854394901bcbd0';
    use UciProcess;
    private const SIZE=103046300;
    private const ENGINE='stockfish';
    private const VARIANT='';
    private const BEST_MOVE='/^bestmove ([a-h][1-8][a-h][1-8][qrbn]?)(?: |\r?\n)/m';

    private static function coordinate(array $match): string {return $match[1];}
    private static function search(array $s,string $level): string {
        $elo=match($level){'club'=>1600,'strong'=>2200,default=>null};
        $options=$elo?"setoption name UCI_LimitStrength value true\nsetoption name UCI_Elo value $elo\n"
            :"setoption name UCI_LimitStrength value false\nsetoption name Skill Level value 20\n";
        $position=$s['uciPosition']??Chess::fen($s);
        if(!preg_match('~^[rnbqkpRNBQKP1-8/]+ [wb] [-KQkq]+ (?:-|[a-h][36]) \d+ \d+(?: moves(?: [a-h][1-8][a-h][1-8][qrbn]?)+)?$~D',$position))return '';
        $go=$elo?'go nodes 40000 movetime 100':'go nodes 110000 movetime 180';
        return $options."ucinewgame\nposition fen $position\n$go\n";
    }
}
