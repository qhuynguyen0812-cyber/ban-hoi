"""Kiểm toán số liệu sáu trò từ bản bàn giao. Không kết nối mạng hay cơ sở dữ liệu."""
import csv,hashlib,json,math,statistics
from collections import Counter
from pathlib import Path
from verify_games import check_games,FILES
from verify_load import rows_digest
ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'docs'
ART=DOC/'sau-tro'
SLUGS=('chess','chess-php','cau-may','dao-ngoc','sac','ludo','pho')
def read(name,folder=ART):
    return json.loads((folder/(name+'.json')).read_bytes())
def duels(folder=ART,games=SLUGS):
    results={}
    for slug in games:
        d=read(slug,folder)
        assert d['game']==slug.split('-php')[0]
        assert d['engine']==('Stockfish 19' if slug=='chess' else 'PHP')
        pairs=d['pairs']
        size=d['games']
        assert len(pairs)*2==size>=20 and all('setup' in pair for pair in pairs)
        flat=[p[side] for p in pairs for side in ('first','second')]
        wins=Counter(row[0] for row in flat)
        assert set(wins)<={'win','draw','loss'}
        assert all(d[k]==wins[k] for k in ('win','draw','loss'))
        assert all(row[1]>0 and row[2] for row in flat)
        assert sum(row[1] for row in flat)==d['moves']
        assert round((d['win']+.5*d['draw'])*100/size,2)==d['scorePct']
        assert d['scorePct']>(70 if slug.startswith('chess') else 50)
        if slug=='chess':assert len({p['setup'] for p in pairs})>=10
        results[slug]={k:v for k,v in d.items() if k!='pairs'}
    return results
def percentile(values):
    return sorted(values)[math.ceil(len(values)*.95)-1]
def check_load(folder=ART):
    report=read('tai',folder)
    mysql=read('mysql',folder)
    assert report['ok'] and not report['smoke'] and not report['errors'] and not report['signalErrors']
    assert report['durationMs']>=600000 and report['seats']==report['minimum']==100
    assert [report['members'],report['guests']]==[10,90]
    assert len(report['tables'])==35 and {row['game'] for row in report['tables']}==set(SLUGS)-{'chess-php'}
    assert report['started']==mysql['started'] and report['stopped']==mysql['stopped']
    path=folder/'lenh.csv'
    assert hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==mysql['csvSHA256']
    with path.open(encoding='utf8',newline='') as f:rows=list(csv.DictReader(f))
    events=[(int(r['match']),int(r['version']),r['action']) for r in rows]
    assert rows_digest(events)==mysql['eventsSHA256']
    assert len({m for m,v,k in events})==mysql['matches']
    assert len({(m,v) for m,v,k in events})==len(rows)==mysql['total']==mysql['playerActions']==mysql['uniqueCommands']
    for key,col in [('play','ackMs'),('lastSignal','signalMs'),('everyoneRead','allReadMs')]:
        values=[float(row[col]) for row in rows]
        group=report['metrics'][key]
        assert len(values)==group['n'] and percentile(values)==group['p95'] and max(values)==group['max']
        assert group['under500']==sum(x<500 for x in values)
    assert report['metrics']['play']['p95']<500
    return report
def speed(folder=ART):
    report=read('trang',folder)
    assert report['ok'] and not report['smoke'] and not report['errors'] and not report['cache']
    data=[json.loads(line) for line in (folder/'luot-tai.jsonl').read_text('utf8').splitlines()]
    assert len(data)==report['samples']==360 and not any(row['overflow'] for row in data)
    assert len({(r['device'],r['page'],r['trial']) for r in data})==360
    for device,byPage in report['results'].items():
        assert len(byPage)==6
        for page,s in byPage.items():
            values=[r['ms'] for r in data if r['device']==device and r['page']==page]
            assert len(values)==s['count']==30 and percentile(values)==s['p95']<3000 and max(values)==s['max']
            assert statistics.median(values)==s['p50'] and sum(x<3000 for x in values)==s['under3000']
    return report
def validate():
    scores=duels()
    api=read('api')
    assert api['ok'] and len(api['checks'])>=14 and all(c['ok'] for c in api['checks'])
    cases=next(c['results'] for c in api['checks'] if c['file']=='tactics.php')
    assert len(cases)>=20 and read('oracle')['positions']>=21000 and not read('oracle')['mismatches']
    assert len(read('doi-chieu')['checks'])==16 and not read('doi-chieu')['issues']
    tables=read('tables')
    assert tables['tables']==12 and tables['cancelled']==2 and len(tables['replies'])==10
    assert {r['table'] for r in tables['replies']}==set(range(1,11))
    assert [r['version'] for r in tables['human']]==[1,2,3,4]
    ui=read('giaodien')
    records=ui['doi-soat-van']
    check_games([ui[name] for name in FILES],records,11)
    views=0
    for name in ('chrome','msedge','firefox','webkit'):
        meta=ui['layout-'+name]
        assert not meta['issues'] and meta['boards']==6
        views+=(meta['boards']+meta['pages'])*len(meta['widths'])
    assert views==768
    for name in ('chrome','webkit'):
        touch=ui['touch-'+name]
        assert not touch['issues'] and len(touch['checks'])==6
        assert all(c['chat'] and c['reload'] and c['closed'] for c in touch['checks'])
    for name in ('private-cau-may','private-dao-ngoc'):
        data=ui[name]
        assert not data['errors'] and data['pdf'] and data['replay'] and data['chat'] and data['reload']
        assert data['commands']==data['watchChecks']
    for name in ('edges-chrome','invite-socket','multiplayer','navigation-chrome','resilience'):
        assert not ui[name]['issues']
    assert all(not test['issues'] for test in ui['bot-choices'])
    assert len(ui['accessibility'])==34 and all(not c['issues'] for c in ui['accessibility'])
    solid=[c for checks in ui['board-contrast'].values() for c in checks]
    assert len(solid)==48 and all(item['ok'] for item in solid)
    review={(c['page'],c['mode']) for c in ui['accessibility'] if c['review']}
    background=ui['backgrounds']
    assert review=={(c['page'],c['mode']) for c in background}
    assert background and all(c['status']=='ok' and c['samples']>0 for c in background)
    upgrade=read('nang-cap')
    assert upgrade['identical'] and upgrade['idempotent'] and upgrade['installBeforeAndAfter']
    assert (upgrade['from'],upgrade['to'],upgrade['oldGames'],upgrade['newGames'])==(5,6,4,6)
    assert upgrade['oldRows']['match_events']==4
    load=check_load()
    perf=speed()
    return dict(duels=sum(d['games'] for d in scores.values()),tactics=len(cases),syntax=api['syntax'],
                layouts=views,backgrounds=len(background),views=len(records),events=sum(r['total'] for r in records),
                bots=sum(t['n'] for r in records for t in r['types'] if t['source']=='bot'),
                players=load['minimum'],commands=load['metrics']['play']['n'],pages=perf['samples'])
if __name__=='__main__':
    if not __debug__:raise SystemExit('Cần bật assert.')
    print('Đạt · Bàn Hội · Lần 4',json.dumps(validate(),ensure_ascii=False))
