"""Đối chiếu hồ sơ lần 5 không cần mở máy chủ, đọc dữ liệu riêng hoặc kết nối Internet."""
from pathlib import Path
import csv,json,hashlib,math
from verify_games import ALL_TABLES,check_games
from verify_six import check_load,speed,duels,SLUGS

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'docs/kiem-chung'
BROWSERS=('chrome','msedge','firefox','webkit')
def read(name):
    return json.loads((ART/(name+'.json')).read_bytes())

def check_sources():
    actual={}
    # Chỉ so cây triển khai. Bỏ qua tài nguyên do trình cài sinh, cấu hình và dữ liệu.
    for parent in ('bin','public','src','database'):
        for p in (ROOT/parent).rglob('*'):
            if not p.is_file() or p.is_relative_to(ROOT/'public/lib'):continue
            data=p.read_bytes()
            if p.suffix not in ('.png','.zip','.jpg','.webp','.woff2','.pdf'):data=data.replace(b'\r\n',b'\n')
            actual[p.relative_to(ROOT).as_posix()]=hashlib.sha256(data).hexdigest()
    for name in ('composer.json','composer.lock','package.json','package-lock.json'):
        actual[name]=hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    expected=read('ma-nguon')
    # Mốc lần 5 là bất biến. Lần 6 chỉ chấp nhận đúng cặp tệp đã đo.
    patch=ROOT/'docs/webkit/phien-ban.json'
    if patch.exists():
        data=patch.read_bytes().replace(b'\r\n',b'\n')
        assert hashlib.sha256(data).hexdigest()=='20b0b7bd27fc84fa0bb2a94f6b4174554f007a892d9928e654216079f8234bbc','Hồ sơ bản sửa WebKit đã thay đổi'
        entry=json.loads(data)
        old=(ART/'ma-nguon.json').read_bytes().replace(b'\r\n',b'\n')
        assert hashlib.sha256(old).hexdigest()==entry['referenceSHA256']
        assert set(entry['change'])=={'public/assets/ui.js','public/assets/app.js'}
        for path,item in entry['change'].items():
            assert expected[path]==item['before']!=item['after']
            expected[path]=item['after']
    # Lần 7 thay đúng ui.js. Hồ sơ cũ, hồ sơ Safari và giá trị trước phải khớp.
    safari=ROOT/'docs/safari/phien-ban.json'
    content=safari.read_bytes().replace(b'\r\n',b'\n')
    assert hashlib.sha256(content).hexdigest()=='1a1f71494ff10814f6533fc9d005261e3af64efeed2e12af5a193c686bf7b961','Hồ sơ Safari đã thay đổi'
    latest=json.loads(content)
    assert patch.is_file() and hashlib.sha256(data).hexdigest()==latest['referenceSHA256']
    assert expected['public/assets/ui.js']==latest['before']!=latest['after']
    expected['public/assets/ui.js']=latest['after']
    assert actual==expected,'Tệp triển khai đã thay đổi kể từ lúc kiểm tra'
    return len(actual)

def verify():
    nfiles=check_sources()
    api=read('api')
    assert api['ok'] and api['mail']=='preview' and api['target']=='http://127.0.0.1:8795'
    checks={x['file']:x for x in api['checks']}
    assert len(checks)==len(api['checks'])==19 and all(x['ok'] for x in checks.values())
    assert {'standings.php','gateway.mjs','withdrawals.php','engine_start.mjs','room_lifecycle.mjs'}<=checks.keys()
    assert len(checks['standings.php']['results'])>=19
    groups=read('nhom-thu')
    runs={row['name'] for group in groups.values() for row in group}
    assert all(group and all(row['exit']==0 and row['ms']>0 for row in group) for group in groups.values())
    assert {'node api','node load --mixed','verify_load','performance','verify_games --all',
            'node bot_tables','node room_lifecycle','tables cau-may 2 --long','tables chess 2','cache',
            'specification','accessibility','backgrounds','multiplayer','island_rooms'}<=runs
    for e in BROWSERS:
        assert {tag+' '+e for tag in ('theme','session_tabs','presence_ui','weak_network','connection_loss','town_layout','layout')}<=runs
    recovery=read('phuc-hoi')
    assert recovery['profile']=='qa' and recovery['stopped']==['worker','mail']
    assert recovery['unchanged']==['db','web','socket','config'] and len(recovery['messages'])==2
    oracle=read('oracle')
    assert sum(oracle['cases'].values())==oracle['positions']>=21000 and not oracle['mismatches']
    assert not read('doi-chieu')['issues'] and len(read('doi-chieu')['checks'])==16
    assert read('doi-chieu')['observations']['openLudo']==[0,1,0,1,0]
    lifecycle=read('phong')
    assert len(lifecycle['checks'])==4 and not lifecycle['problems']
    cases=[c['details'] for c in lifecycle['checks']]
    assert cases[1]==dict(commands=27,stored=3,rematch=True)
    assert cases[2]['seats']==[1,3,4] and cases[2]['next']==[3,4] and cases[2]['viewer']
    assert not cases[3]['online'] and cases[3]['foundWhenBack']
    data=read('roi-ghe')
    assert set(data)=={'ludo','sac','pho','dao-ngoc'}
    assert all(row['full']==240 and row['moves']>0 and row['leaves']>=240 and row['other']>0 for row in data.values())
    islands=read('hai-tro')
    assert islands['cau-may']['moves']==islands['cau-may']['games']*34==40800
    assert sum(islands['cau-may']['results'])==islands['cau-may']['games']
    assert islands['dao-ngoc']['games']==3000 and islands['dao-ngoc']['moves']==108000 and islands['dice']==300
    matches=read('van-choi')
    db=read('nhat-ky')
    assert set(matches)==set(ALL_TABLES)
    check_games([matches[k] for k in ALL_TABLES],db,12)
    assert not any(x['issues'] for x in matches.values())
    for role in ('players-','full-'):
        assert {x['game'] for k,x in matches.items() if k.startswith(role)}==set(SLUGS)-{'chess-php'}
    multi=[m for m in matches.values() if 'size' in m]
    for m in multi:
        assert m['syncChecks']==m['commands']*m['size']
        if m['game']=='sac':assert m['privacyChecks']==m['syncChecks']
    long=matches['players-cau-may-2']
    assert long['endurance'] and long['seconds']>=960 and len(long['renewals'])==2
    assert all(len(group)==1 and group[0][0]<900 and group[0][1]==200 for group in long['renewals'])
    before=read('truoc-sua')
    assert before['long']['commands']==before['db']['total']==722 and before['long']['issues'][0][1]==401
    assert before['long']['match']==before['db']['id']==before['session']['event']['id']
    assert before['presence']['dbBack'] and not before['presence']['uiBack']
    assert before['ratingErrors']>=7
    assert {(q['page'],q['mode'],q['issues']) for q in before['theme']}=={('ranking','dark',18),('ranking','light',18),('sac','dark',3)}
    assert any(q['sample'][0]!=q['sample'][-1] for q in before['themeProbe'])
    ui=read('giao-dien')
    count=0
    for engine in BROWSERS:
        layout=ui['layout-'+engine]
        assert not layout['issues'] and layout['engine']==engine
        assert layout['boards']==6 and layout['pages']==10 and len(set(layout['widths']))==12 and layout['navChecks']==38
        changes=ui['theme-'+engine]
        assert changes['engine']==engine and not changes['errors'] and changes['switches']==len(changes['data'])==32
        assert {(t['width'],t['mode'],t['motion']) for t in changes['data']}=={
            (w,c,p) for w in (360,1366) for c in ('light','dark') for p in ('reduce','no-preference')}
        for t in changes['data']:
            assert t['names']>0 and t['links']>=3 and len(t['frames'])==3
            assert all(f['mismatch']==0 and f['minRatio']>=4.5 for f in t['frames'])
        if engine in ('chrome','msedge','firefox'):
            assert 'keyboard '+engine in runs
            keys=ui['keys-'+engine]
            assert keys['engine']==engine and len(keys['steps'])==8 and keys['actions']==[200,200]
            assert keys['closed'] and keys['reduced'] and keys['move']=='e2e4' and keys['afterBot']==2 and not keys['issues']
        tabs=ui['tabs-'+engine]
        assert tabs['engine']==engine and tabs['tabs']==3 and not tabs['errors']
        assert tabs['refresh']==[200] and tabs['play']==[200]*4 and tabs['offlineVersion']==2 and tabs['final']==4
        count+=len(layout['widths'])*(layout['pages']+layout['boards'])
        assert not ui['lot-'+engine]['issues']
        drop=ui['loss-'+engine]
        assert not (drop['errors'] or drop['issues'] or drop['notices'])
        assert len(drop['checks'])==7 and drop['posts']==5
        weak=ui['fallback-'+engine]
        assert weak['socketDown'] and weak['restoredHTTP'] and weak['posts']==3
        assert weak['delayedMs']>=2350 and abs(weak['driftMs'])<250
        assert max(weak[k+'Ms'] for k in ('move','result','chat'))<3500
        back=ui['presence-'+engine]
        assert all(back[x] for x in ('dbBack','uiBack','played','noNewMove')) and not back['errors']
    assert count==768
    for engine in ('chrome','webkit'):
        touch=ui['touch-'+engine]
        assert len(touch['checks'])==6 and not touch['issues'] and touch['profile']=='qa'
        assert all(x['chat'] and x['reload'] and x['closed'] and len(x['sizes'])==5 for x in touch['checks'])
    for name in ('resilience','navigation-chrome','invite-socket','invite-race-chrome','chess-ui-chrome','edges-chrome','multiplayer'):
        assert not ui[name]['issues']
    for name in ('private-cau-may','private-dao-ngoc'):
        room=ui[name]
        assert room['pdf'] and room['reload']
        assert not room['errors'] and room['commands']==room['watchChecks'] and room['replay'] and room['chat']
    assert {(e['level'],e['source']) for e in ui['bot-choices']}=={('expert','stockfish'),('practice','basic')}
    assert not any(e['issues'] for e in ui['bot-choices'])
    access=read('tiep-can')
    assert len(access['axe'])==34 and all(not a['issues'] for a in access['axe'])
    contrast=sum(access['contrast'].values(),[])
    assert len(contrast)==48 and all(i['ok'] for i in contrast)
    assert len(access['other'])>=175 and all(v['status']=='ok' for v in access['other'])
    assert {(a['page'],a['mode']) for a in access['axe'] if a['review']}=={(a['page'],a['mode']) for a in access['other']}
    assert all(a['samples']>0 for a in access['other'])
    gateway=read('bo-nho-dem')
    assert len(gateway)==2 and all(x['same'] and x['api']==['boot'] for x in gateway)
    assert all(x['live'] is True and x['transport']=='websocket' for x in gateway)
    assert gateway[1]['cached']>=30 and gateway[1]['bytes']<gateway[0]['bytes']/5
    machines=duels(ART)
    assert all(b['seed']==51219 for b in machines.values())
    hot=read('khoi-dong')
    assert hot['cold']['slow'] and [hot['cold'][k]['engine'] for k in ('initial','second')]==['php','stockfish']
    assert len(hot['cold']['signals'])==10 and hot['cold']['initial']['ms']<7000
    assert all(hot['normal'][k]['engine']=='stockfish' for k in ('initial','second'))
    parallel=hot['parallel']
    assert parallel['tables']==12 and parallel['cancelled']==2 and len(parallel['replies'])==10
    assert all(r['engine']=='stockfish' for r in parallel['replies'])
    assert {r['table'] for r in parallel['replies']}==set(range(1,11))
    assert [r['version'] for r in parallel['human']]==[1,2,3,4]
    load=check_load(ART)
    assert len(load['sampleLog'])>=570 and min(row[1] for row in load['sampleLog'])==100
    assert load['renewals']==10 and load['checkedHands']>0
    assert len(load['renewalLog'])==10 and all(x[1]==100 for x in load['sampleLog'])
    assert sum(t['actions'] for t in load['tables'])==load['metrics']['play']['n']
    with (ART/'lenh.csv').open(encoding='utf8',newline='') as source:
        rows=list(csv.DictReader(source))
    for key,col in [('play','ackMs'),('lastSignal','signalMs'),('everyoneRead','allReadMs')]:
        values=sorted(float(t[col]) for t in rows)
        assert min(values)>=0 and all(math.isfinite(v) for v in values)
        for p in (50,95,99):
            assert values[math.ceil(len(values)*(p/100))-1]==load['metrics'][key]['p'+str(p)]
    assert all(float(t['allReadMs'])>=max(float(t['ackMs']),float(t['signalMs'])) for t in rows)
    page=speed(ART)
    assert page['network']==dict(offline=False,latency=50,downloadThroughput=1250000,uploadThroughput=250000)
    assert page['viewports']==dict(desktop=[1366,768],mobile=[390,844]) and not page['cpuThrottle']
    result=dict(files=nfiles,syntax=api['syntax'],api=len(checks),ranking=len(checks['standings.php']['results']),
      spec=len(read('doi-chieu')['checks']),positions=oracle['positions'],duels=sum(m['games'] for m in machines.values()),
      simulated=sum(m['full'] for m in data.values()),withdrawals=sum(m['leaves'] for m in data.values()),
      matches=len(matches),moves=sum(m['total'] for m in db),bots=sum(e['n'] for row in db for e in row['types'] if e['source']=='bot'),
      sync=sum(x['syncChecks'] for x in multi),privacy=matches['players-sac-6']['privacyChecks'],
      themeChanges=sum(ui['theme-'+e]['switches'] for e in BROWSERS),keyboard=3,
      layouts=count,axe=len(access['axe']),contrast=len(contrast),backgrounds=len(access['other']),
      sessions=load['minimum'],commands=load['metrics']['play']['n'],p95ms=load['metrics']['play']['p95'],pages=page['samples'],
      under3s=sum(t['under3000'] for d in page['results'].values() for t in d.values()))
    return result
if __name__=='__main__':
    if not __debug__:raise SystemExit('Hãy chạy Python có bật assert.')
    summary=verify()
    assert summary==read('tong-hop')
    print('Đạt · Hồ sơ lần 5 và đối chiếu mã triển khai',json.dumps(summary,ensure_ascii=False))
