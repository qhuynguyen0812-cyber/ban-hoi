"""Kiểm chứng ngoại tuyến lần 6. Chạy từ BanHoi bằng python -X utf8 tests/verify_webkit.py."""
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import hashlib,json
from browser_log import Journal,describe
from verify_round5 import ROOT,check_sources

DATA=ROOT/'docs/webkit'
W1,W2,CH='17.4','27.2','159.0.8154.110'
VERSIONS={W1:'webkit',W2:'webkit',CH:'chrome'}
TAPS={'chess':14,'sac':12,'ludo':12,'pho':14,'cau-may':12,'dao-ngoc':13}
SIZES=[[360,800],[800,360],[320,568],[568,320],[390,844]]
def read(key):
    return json.loads((DATA/(key+'.json')).read_bytes())

def check_journal():
    # Lỗi tách tên và thông báo trên WebKit. Chỉ giữ vị trí, tên hàm đã biết và mã API.
    private='SAMPLE_NEVER_COPY'
    x=SimpleNamespace(name='Fetch API cannot load https',message='//example.invalid/api.php?op=room&id=123&ticket='+private+' due to access control checks.',
        stack='Fetch API cannot load https://example.invalid/api.php?op=room&id=123 due to access control checks.\n'
              '    at syncTable (https://example.invalid/assets/app.js?v=f00a:177:12)\n'
              '    at '+private+' (https://example.invalid/assets/'+private+'.js:1:2)')
    one=describe(x)
    assert one['op']=='room' and one['reason']=='access-control'
    assert one['stack']==[dict(file='app.js',function='syncTable',line=177,column=12)]
    y=describe(SimpleNamespace(name='TypeError',message='Cannot read properties of null '+private,stack=''))
    assert y==dict(name='TypeError',reason='null',op=None,stack=[])
    with TemporaryDirectory() as d:
        path=Path(d)/'test.json'
        log=Journal(path,'qa','webkit',W1)
        log.issue('pageerror',**one)
        assert not json.loads(path.read_bytes())['complete']
        try:log.finish()
        except AssertionError:pass
        else:raise AssertionError('Đã bỏ qua lỗi trang')
        raw=path.read_text('utf8')
        assert not any(v in raw for v in (private,'example.invalid','id=123','ticket=','https://'))
        assert json.loads(raw)['complete'] and not json.loads(raw)['passed']

def check_build():
    assert check_sources()==73
    manifest=read('phien-ban')
    assert manifest['zipSHA256']=='8b7e978e94411daca4dc86dcee509b7a5542fcc8ac51025e89ecd60e3189918f'
    assert len(manifest['tests'])==9
    for path,value in manifest['tests'].items():
        assert path.startswith('tests/') and path.endswith('.py')
        if path=='tests/navigation_return.py':
            # Lần 7 đợi cả callback giữ yêu cầu. Mã băm trước và sau đều được khóa.
            upgrade=json.loads((ROOT/'docs/safari/phien-ban.json').read_bytes())
            assert value==upgrade['previousReturn']
            value=upgrade['files'][path]
        assert hashlib.sha256((ROOT/path).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==value,path

def original():
    source=read('truy-vet')
    assert source['legacy']==dict(step='touch',pageerror=['Error','Error'],detailAvailable=False)
    hit=source['touch']
    assert hit['runs']==54 and hit['game']=='dao-ngoc' and hit['op']=='room' and hit['step']=='reload'
    assert hit['function']=='syncTable' and hit['reason']=='access-control'
    assert 0<hit['millisecondsFromReload']['match']<hit['millisecondsFromReload']['pageerror']
    for key,count,ops in [('poll',3,['pulse','room']),('connect',2,['pulse','room','messages'])]:
        assert len(source[key])==count
        for case in source[key]:
            line=case['msFromBeforeUnload']
            assert [row['op'] for row in line]==ops
            assert 0<=case.get('tickMs',0)<line[0]['ms']<=line[1]['ms']<=line[-1]['ms']<case['hideMs']
    before=read('nguyen-ban')
    assert len(before)==6
    hits={}
    for kind,total,errors in [('poll',6,10),('island',3,12),('receipt',4,10)]:
        for engine,version in [('webkit',W1),('chrome',CH)]:
            d=before['navigation-'+kind+'-'+engine]
            assert d['profile']=='trial' and d['complete'] and d['version']==version and d['engine']==engine
            assert len(d['checks'])==total and d['passed']==(not d['issues'])
            issues=[v for v in d['issues'] if v['kind']=='pageerror']
            assert len(issues)==(errors if engine=='webkit' else 0)
            for err in issues:
                assert err['reason']=='access-control' and err['op'] in {'pulse','room','receipt'}
                assert err['message']=='Fetch API cannot load /api.php?op='+err['op']+' due to access control checks.'
                # Ở lượt thử lại sau 100 ms WebKit chỉ còn vị trí gọi fetch.
                assert err['stack'][0]==dict(file='ui.js',line=108,column=21)
                if len(err['stack'])==1:assert err['op']=='room'
                else:assert any(frame.get('function')=='request' for frame in err['stack'])
            if engine=='webkit':
                hits[kind]=len(issues)
                if kind=='poll':
                    assert Counter(x['op'] for x in issues)==dict(room=7,pulse=3)
                    assert all(c['events'].count('room')==2 and c['events'].count('pulse')==1 for c in d['checks'][1:4])
                if kind=='island':
                    assert all(c['events'].index('leaving')<c['events'].index('match')<c['events'].index('hide') for c in d['checks'])
            if kind=='receipt':
                assert sum(v['kind']=='notice' for v in d['issues'])==(2 if engine=='webkit' else 1)
                assert all(c['replay']==3 for c in d['checks'])
            elif engine=='chrome':assert d['passed']
    stages=read('trung-gian')
    assert len(stages['retry'])==2 and len(stages['session'])==9
    failed=Counter()
    for stage in stages.values():
        for run in stage:
            d=run['report']
            assert run['exit']==1 and d['complete'] and not d['passed']
            assert all(x['kind'] in {'not-restored','missing-result','lost-session'} for x in d['issues'])
            failed.update(x['kind'] for x in d['issues'])
    assert failed==dict.fromkeys(['not-restored','lost-session'],3)|{'missing-result':6}
    return hits

def checked(row):
    assert row['exit']==0 and row['seconds']>0 and row['engine']==VERSIONS[row['version']]
    d=row['report']
    assert d['engine']==row['engine'] and d['version']==row['version'] and d['profile']=='qa'
    assert d['complete'] and d['passed'] and not d['issues']
    return d['checks']

def navigation():
    rows=read('dieu-huong')
    freq={'retry':2,'session':2,'finish':2,'return':3,'island':1,'poll':1,'receipt':1}
    expected={(ver,'navigation_'+case,idx+1) for ver in VERSIONS for case,n in freq.items() for idx in range(n)}
    assert len(rows)==len(expected)==36
    assert {(r['version'],r['case'],r['run']) for r in rows}==expected
    back=Counter()
    checks=0
    for r in rows:
        items=checked(r)
        checks+=len(items)
        case=r['case'].removeprefix('navigation_')
        steps={x['step']:x for x in items}
        assert len(steps)==len(items)
        if case in ('poll','island'):
            if case=='poll':
                assert len(items)==6 and steps['poll-active']==dict(step='poll-active',pulse=200,room=200)
                assert steps['bot-reload']['posts']==1 and steps['bot-reload']['version']==2
                assert steps['close']==dict(step='close',posts=2,closed=True)
                overlaps=items[1:-1]
            else:
                assert len(items)==3 and all(c['posts']==3 and c['version']==2 and c['replay']==5 and c['closed'] and c['docked'] for c in items)
                overlaps=items
            for x in overlaps:
                e=x['events']
                assert x['chat'] and x['sameMatch']
                trigger='match' if case=='island' else 'tick'
                assert e.index('leaving')<e.index(trigger)<e.index('show')
                if r['engine']=='webkit':
                    assert e.index(trigger)<e.index('hide')
                    assert not set(e)&{'pulse','room','messages','other'}
        elif case=='receipt':
            assert set(steps)=={'saved-play','saved-receipt','unsent-play','unsent-receipt'}
            for name,c in steps.items():
                saved=name.startswith('saved')
                assert c['closed'] and c['receipts']==1 and c['replay']==3
                assert c['saved']==saved and c['manualRetry']!=saved
                assert c['posts']==(2 if saved else 3) and c['warnings']==([] if saved else ['uncertain'])
        elif case=='retry':
            assert len(items)==3 and steps['close']['closed'] and steps['close']['posts']==1
            for key in ('cancel-early','cancel-late'):
                c=steps[key]
                assert c['sameDocument'] and c['sameMatch'] and c['posts']==0
                order=[v[0] for v in c['events']]
                assert order[:2]==['wait','leaving'] and 'retry' in order and 'resume' in order
                if key=='cancel-early':assert order.index('frame')<order.index('retry')
        elif case=='session':
            assert len(items)==2 and steps['close']['closed'] and steps['close']['posts']==1
            c=steps['cancel-after-renewal']
            assert c['sameDocument'] and c['sameMatch'] and c['posts']==0 and c['refresh']==[200]
        elif case=='finish':
            assert len(items)==1
            c=steps['cancel-summary']
            assert c['shown'] and c['closed'] and c['boxes']==1 and c['posts']==c['replay']==2
            assert c['outcomes']==['win','loss']
        elif case=='return':
            assert len(items)==8 and steps['cancel-boot']['recovered'] and steps['join']['connected']
            assert steps['cancel-during-chat']['chat'] and steps['cancel-during-chat']['draft']
            assert steps['cancel-during-reply']['version']==steps['cancel-during-reply']['posts']==2
            assert steps['back']['chat'] and steps['back']['sameMatch']
            back['same' if steps['back']['sameDocument'] else 'new']+=1
            cached=steps['cached-events']
            assert cached['simulated'] and cached['blocked']=='AbortError' and cached['restoredVersion']==2
            assert steps['retry']['tries']==2 and steps['retry']['version']==2
            assert steps['finish']['replay']==steps['finish']['posts']==4 and steps['finish']['closed']
    return dict(runs=len(rows),checks=checks,back=dict(back),pageerrors=0)

def touch():
    rows=read('cam-ung')
    totals={W1:12,W2:6,CH:6}
    assert Counter(x['version'] for x in rows)==totals
    assert {(x['version'],x['run']) for x in rows}=={(k,i+1) for k,n in totals.items() for i in range(n)}
    taps=0
    counts=Counter()
    sizes=0
    for run in rows:
        items=checked(run)
        assert run['case']=='touch' and [c['slug'] for c in items]==list(TAPS)
        for c in items:
            assert c['chat'] and c['reload'] and c['closed']
            assert c['sizes']==SIZES and c['first']==1<c['last'] and c['taps']==TAPS[c['slug']]
            if c['slug']=='dao-ngoc':assert c['last']==5
            taps+=c['taps']
            counts[run['version']]+=1
            sizes+=len(c['sizes'])
    assert sum(counts.values())==144 and taps==1848 and sizes==720
    return dict(rounds=len(rows),games=sum(counts.values()),byVersion=dict(counts),taps=taps,sizes=sizes,pageerrors=0)

def network():
    rows=read('ket-noi')
    keys={(r['case'],r['engine']):r['report'] for r in rows}
    expected={(test,br) for br in ('webkit','chrome') for test in
              ('connection_loss','session_tabs','presence_ui','navigation','layout','town_layout','weak_network')}
    assert len(keys)==len(rows)==15 and set(keys)==expected|{('cache','chrome')}
    assert all(r['run']==1 and r['exit']==0 and r['seconds']>0 for r in rows)
    worst=0
    layouts=0
    for engine in ('webkit','chrome'):
        drop=keys['connection_loss',engine]
        assert not (drop['errors'] or drop['issues'] or drop['notices'])
        assert len(drop['checks'])==7 and drop['posts']==5
        assert drop['transfers']==[dict(state='saved',version=1),dict(state='not-sent'),dict(state='saved',version=4)]
        weak=keys['weak_network',engine]
        assert weak['socketDown'] and weak['restoredHTTP'] and weak['posts']==3
        assert weak['delayedMs']>=2350 and abs(weak['driftMs'])<250
        for op in ('move','result','chat'):
            assert 0<=weak[op+'Ms']<3500
            worst=max(worst,weak[op+'Ms'])
        tabs=keys['session_tabs',engine]
        assert tabs['tabs']==3 and tabs['refresh']==[200] and tabs['play']==[200]*4
        assert tabs['offlineVersion']==2 and tabs['final']==4 and not tabs['errors']
        p=keys['presence_ui',engine]
        assert all(p[k] for k in ('dbBack','uiBack','noNewMove','played')) and not p['errors']
        n=keys['navigation',engine]
        assert n['legal']==1 and n['browser']==engine and not n['issues']
        layout=keys['layout',engine]
        assert not layout['issues'] and layout['navChecks']==38
        assert layout['widths']==[320,360,390,412,620,768,800,851,980,1024,1200,1440]
        assert layout['pages']==10 and layout['boards']==6
        layouts+=len(layout['widths'])*(layout['pages']+layout['boards'])
        lot=keys['town_layout',engine]
        assert not lot['issues'] and lot['checks']==1600
    cache=keys['cache','chrome']
    assert len(cache)==2 and all(row['same'] and row['api']==['boot'] for row in cache)
    assert all(row['live'] and row['transport']=='websocket' for row in cache)
    assert cache[1]['cached']>=25 and cache[1]['bytes']<cache[0]['bytes']/5
    return dict(runs=len(rows),layouts=layouts,slowestFallbackMs=worst)

def stress():
    data=read('tai-lai')
    checks={c['mode']:c for c in data}
    assert set(checks)=={'race','interval','stop','next'} and len(data)==4
    assert all(d['late']==d['errors']==0 and d['closed'] and d['seconds']>0 for d in data)
    assert checks['race']['reloads']==100 and checks['interval']['reloads']==20
    assert checks['interval']['tickOverlap']>=3
    assert checks['stop']['resumed'] and checks['stop']['delayMs']==checks['next']['delayMs']==2450
    assert checks['next']['shown']==1 and checks['next']['hidden']==1
    return dict(reloads=sum(row['reloads'] for row in data),overlaps=checks['interval']['tickOverlap'],
                cancelledRequests=sum(row['cancelled'] for row in data),pageerrors=0)

def database():
    result=read('du-lieu')
    assert result['initial']['total']==result['initial']['events']==result['initial']['seats']==0
    final=result['final']
    assert set(final['errors'])=={'open','live','seated','watching','badseq','outcome','players','elo','pending','queue'}
    assert not any(final['errors'].values())
    assert {r['slug'] for r in final['counts']}==set(TAPS)
    assert sum(r['games'] for r in final['counts'])==final['total']>=195
    assert sum(int(r['events']) for r in final['counts'])==final['events']
    assert final['seats']>=2*final['total'] and all(x['state']=='finished' for x in final['counts'])
    assert all(sum(r['games'] for r in final['counts'] if r['slug']==slug)>=24 for slug in TAPS)
    return dict(matches=final['total'],events=final['events'],seats=final['seats'],errors=sum(final['errors'].values()))

def verify():
    if not __debug__:raise RuntimeError('Cần bật assert để đối chiếu hồ sơ.')
    check_build()
    check_journal()
    return dict(before=original(),navigation=navigation(),touch=touch(),network=network(),stress=stress(),database=database())

if __name__=='__main__':
    summary=verify()
    assert summary==read('tong-hop')
    print('Đạt · Bàn Hội · WebKit lần 6',json.dumps(summary,ensure_ascii=False))
