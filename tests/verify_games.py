"""Đối chiếu số lệnh từng ghế trong các ván Playwright với nhật ký sự kiện QA."""
from pathlib import Path
import json,os,subprocess,sys

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'output/playwright'
FILES=['full-chess-firefox','full-sac-webkit','full-ludo-chrome','full-pho-msedge',
       'players-sac-6','players-pho-4','players-ludo-4',
       'full-cau-may-chrome','full-dao-ngoc-webkit','players-cau-may-2','players-dao-ngoc-6']

ALL_TABLES=FILES+['players-chess-2']

def check_games(reports,db,expected=7):
    # Báo cáo từng đợt giữ số ván gốc. --all kiểm cả sáu trò, mỗi trò hai kiểu bàn.
    assert len(reports)==len(db)==len({p['match'] for p in reports})==expected
    stored={row['id']:row for row in db}
    for game in reports:
        row=stored[game['match']]
        assert game['game']==row['slug'] and row['state']=='finished'
        assert row['version']==row['total']==game['commands']
        assert row['first']==1 and row['last']==row['sequences']==row['total']
        solo='size' not in game
        # Bản đối chiếu cũ chỉ có số đếm. Bản mới còn lưu lý do và kết quả từng ghế.
        if 'outcomes' in row:
            assert row['reason']==game['reason']
            assert len(row['outcomes'])==(2 if solo else game['size'])
            assert all(o in ('win','loss','draw') for o in row['outcomes'])
            if solo:assert row['outcomes'][0]==game['result']
            else:assert row['outcomes']==game['outcomes']
        seats=[game['actions']] if solo else game['actions']
        actual=[{} for _ in seats]
        bots=0
        for e in row['types']:
            idx=e['seat_no']-1
            if e['source']=='bot':
                assert solo and idx>=1
                bots+=e['n']
            else:
                assert e['source']=='player' and 0<=idx<len(seats)
                assert e['event_type'] not in actual[idx]
                actual[idx][e['event_type']]=e['n']
        for events,clicks in zip(actual,seats):
            expected=clicks.copy()
            if game['game']=='sac':
                # Báo lá cuối và chọn màu là tùy chọn trong cùng lệnh đánh một lá.
                for key in ('wild','announce'):
                    assert 0<=expected.pop(key,0)<=expected.get('card',0)
            assert events==expected,(game['game'],game['match'],events,expected)
        assert sum(sum(seat.values()) for seat in actual)+bots==game['commands']
        assert bool(bots)==solo

if __name__=='__main__':
    if not __debug__:raise SystemExit('Cần bật assert.')
    if '--all' in sys.argv:FILES=ALL_TABLES
    reports=[json.loads((DIR/(name+'.json')).read_text('utf8')) for name in FILES]
    ids=[row['match'] for row in reports]
    assert len(set(ids))==len(FILES) and all(type(i)==int and i>0 for i in ids)
    php=r"""namespace BanHoi;
    require 'src/bootstrap.php';
    if(config('db')['host']!=='127.0.0.1'||config('db')['port']!==33367||
       config('url')!=='http://127.0.0.1:8795'||config('mail')['mode']!=='preview')exit(41);
    $ids=decode(stream_get_contents(STDIN));
    db()->exec('SET TRANSACTION READ ONLY');
    echo encode(tx(static function()use($ids){
        $data=[];
        foreach($ids as $id){
            $m=row("SELECT m.id,m.state,m.version,g.slug,JSON_UNQUOTE(JSON_EXTRACT(m.server_state,'$.reason')) AS reason
                FROM matches m JOIN games g ON g.id=m.game_id WHERE m.id=?",[$id]);
            $m['outcomes']=array_column(rows("SELECT outcome FROM match_players WHERE match_id=? ORDER BY seat_no",[$id]),'outcome');
            $totals=row("SELECT MIN(seq) AS first,MAX(seq) AS last,COUNT(DISTINCT seq) AS sequences,COUNT(*) AS total FROM match_events WHERE match_id=?",[$id]);
            $m['types']=rows("SELECT seat_no,source,event_type,COUNT(*) AS n FROM match_events WHERE match_id=?
                GROUP BY seat_no,source,event_type ORDER BY seat_no,source,event_type",[$id]);
            $data[]=$m+$totals;
        }
        return $data;
    }));"""
    output=subprocess.check_output([str(ROOT/'.local/php/php.exe'),'-r',php],input=json.dumps(ids).encode(),
        cwd=ROOT,env={**os.environ,'BANHOI_DATA':str(ROOT/'.local/qa')})
    db=json.loads(output)
    check_games(reports,db,len(FILES))
    (DIR/'doi-soat-van.json').write_text(json.dumps(db,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    print('Khớp từng ghế trong',len(reports),'ván với',sum(x['total'] for x in db),'lệnh, gồm',
          sum(e['n'] for x in db for e in x['types'] if e['source']=='bot'),'lệnh của máy.')
