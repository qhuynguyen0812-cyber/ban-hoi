"""Đối chiếu nước hợp lệ và tàn cuộc với python-chess. Không dùng cơ sở dữ liệu."""
import collections, json, random, subprocess
from pathlib import Path
import chess
ROOT=Path(__file__).resolve().parents[1]
randomizer=random.Random(17122026)
php=ROOT/'.local/php/php.exe'
worker=subprocess.Popen([str(php) if php.exists() else 'php','-r',r'''
require 'src/bootstrap.php';
use BanHoi\Games\Chess;
while($line=fgets(STDIN)){
    [$board,$turn,$rights,$ep]=json_decode($line,true);
    $s=Chess::position($board,$turn,$rights,$ep);
    echo json_encode([$s['legal'],$s['check'],Chess::noForce($board),Chess::noForce($board,0),Chess::noForce($board,1)]),"\n";
}
'''],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf8')
mismatches=collections.Counter()
cases=collections.Counter()
examples={}
def verify(b,stage):
    squares=''.join(str(b.piece_at(i) or '.') for i in chess.SQUARES_180)
    rights=b.castling_xfen().replace('-','')
    ep=-1 if b.ep_square is None else b.ep_square^56
    print(json.dumps([squares,int(not b.turn),rights,ep]),file=worker.stdin,flush=True)
    actual=json.loads(worker.stdout.readline())
    expected=[sorted(m.uci() for m in b.legal_moves),b.is_check(),b.is_insufficient_material(),
              b.has_insufficient_material(chess.WHITE),b.has_insufficient_material(chess.BLACK)]
    actual[0].sort()
    cases[stage]+=1
    for k,got,want in zip(('legal','check','material','white','black'),actual,expected):
        if got!=want:
            mismatches[k]+=1
            examples.setdefault(k,(b.fen(),got,want))
try:
    for fen in ('7k/8/8/8/8/8/8/K1B3r1 w - -','7k/8/8/8/8/8/4Q3/K1b5 b - -','r3k2r/8/8/8/8/8/8/R3K2R w KQkq -',
                '7k/P7/8/8/8/8/8/2K5 w - -','8/8/8/r4pPK/8/8/8/k7 w - f6','8/8/8/3pP3/8/8/K7/7k w - d6'):
        b=chess.Board(fen)
        assert b.is_valid(),fen
        verify(b,'special')
    for _ in range(120):
        b=chess.Board()
        for n in range(160):
            verify(b,'random')
            legal=list(b.legal_moves)
            if not legal or b.is_insufficient_material():break
            b.push(randomizer.choice(legal))
    for _ in range(4200):
        b=chess.Board.empty()
        pieces='Kk'+''.join(randomizer.choices('BNQRPbnqrp',k=randomizer.randint(1,4)))
        for i,p in zip(randomizer.sample(range(64),len(pieces)),pieces):
            b.set_piece_at(i,chess.Piece.from_symbol(p))
        b.turn=randomizer.choice([True,False])
        if b.is_valid():verify(b,'endgame')
finally:
    worker.stdin.close()
    assert worker.wait(timeout=8)==0
report={'oracle':chess.__version__,'cases':dict(cases),'positions':sum(cases.values()),'mismatches':dict(mismatches),'examples':examples}
print(json.dumps(report,ensure_ascii=False))
assert not mismatches
