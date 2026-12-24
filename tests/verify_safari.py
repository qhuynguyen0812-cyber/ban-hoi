"""Đối chiếu ngoại tuyến bằng chứng Safari lần 7 và các mốc đã khóa ở lần 5, 6."""
from collections import Counter
from pathlib import Path
import json, hashlib, re
from verify_round5 import ROOT,check_sources

DIR=ROOT/'docs/safari'
def data(name):
    return json.loads((DIR/(name+'.json')).read_bytes())

def evidence():
    assert check_sources()==73
    version=data('phien-ban')
    assert version['previousZip']=='811f8f53ac9aec7e92b1b2ef8b0dfd0165fef283486f1602295e711a55500d13'
    assert set(version['files'])=={'tests/navigation_mobile.py','tests/navigation_render.py',
        'tests/navigation_return.py','tests/verify_safari.py','docs/safari/iphone.json',
        'docs/safari/kiem-tra.json','docs/safari/bo-sung.json','tests/navigation_abort.py','docs/safari/ban-cuoi.json'}
    for name,digest in version['files'].items():
        content=(ROOT/name).read_bytes().replace(b'\r\n',b'\n')
        assert hashlib.sha256(content).hexdigest()==digest,name
        if name.endswith('.json'):
            assert not re.search(rb'(?i)(?:https?://|\.ts\.net|[?&](?:ticket|token|id|secret)=|127\.0\.0\.1|@example|sessionid|x-csrf|udid)',content)
    return version

def labels(events):
    assert all(len(item)==3 and isinstance(item[1],(int,float)) for item in events)
    assert events[0][1]==0 and [e[1] for e in events]==sorted(e[1] for e in events)
    return [e[0] for e in events]

def actual(d,version):
    assert d['ios']=='27.2.1' and d['input']=='DOM click'
    assert [b['ui.js'] for b in d['builds']]==[version[k] for k in ('before','intermediate','phoneHash')]
    assert len({b['app.js'] for b in d['builds']})==1
    before=d['baseline']
    assert before['device']['ui']==version['before'][:16]
    assert before['closed'] and not before['passed'] and not before['errors']
    assert Counter(m['op'] for m in before['console'])=={'room':7,'pulse':1}
    assert all(m['source']=='javascript' and m['reason']=='access-control' for m in before['console'])
    assert sum(labels(w).count('get') for w in before['windows'])==8
    assert d['interim'][0]['windows'][-2]['mode']=='cancel'
    assert not d['interim'][0]['passed'] and d['interim'][1]['passed']
    assert all(g['closed'] and not g['console'] for g in d['interim'])
    first,last,cancel,timing=(d[k] for k in ('firstExternal','lastExternal','cancelExternal','timing'))
    assert all(x['delays']==[1700] for x in (first,last,cancel))
    old=labels(first['events'])
    assert 'nav' not in old and 'beforeunload' not in old and old.count('failure')==old.count('get')==3 and first['console']
    for stage,count in [(last,3),(timing,2)]:
        events=labels(stage['events'])
        assert 'get' not in events and not stage['console'] and 'pagehide' in events
        assert events.count('blocked')==events.count('probe')==count
    assert labels(timing['events']).count('tick')>=2
    c=labels(cancel['events'])
    assert not cancel['console'] and c.index('get')>c.index('stop') and c.count('get')==c.count('loaded')==3
    assert [w[2] for w in cancel['events'] if w[0]=='loaded']==['six']*3
    assert len(d['database'])==5
    for row in d['database']:
        assert row['version']==row['commands']==3 and row['guests']==row['bots']==1
        assert row['status']=='finished' and row['room']=='closed' and row['sources']=='player,bot,player'
        assert row['elo']==row['ranked']==0
    assert [r['game'] for r in d['database']]==[r['game'] for r in [before,*d['interim'],*d['final']]]
    assert [g['game'] for g in d['final']]==['chess','dao-ngoc']
    assert d['observations']['unclassifiedHomeCheck']==1
    results=[]
    for g in d['final']:
        chess=g['game']=='chess'
        dev=g['device']
        assert dev['iphone'] and dev['safari'] and dev['correct'] and dev['https'] and dev['games']==6
        assert dev['ui']==version['phoneHash'][:16] and dev['app']==d['builds'][-1]['app.js'][:16]
        assert g['sameMatch'] and g['currentVersion']==2 and g['closed'] and not g['errors'] and not g['console']
        assert g['touches']==0 and g['playRequests']==2 and g['posts']==['guest','quick','play','play','close']
        assert g['delays']==[w['ms'] for w in g['windows']]
        assert len(g['screens'])==len(g['windows'])+1
        for snap in g['screens']:
            assert snap['secure'] and snap['socket'] and snap['visible'] and snap['overflow']==0
            assert [snap['width'],snap['height']]==[375,679] and snap['js']==sorted([dev['ui'],dev['app']])
        assert Counter(w['mode'] for w in g['windows'])=={'external':1,'plain':1,'poll':2 if chess else 1,'cancel':1,'bot':1}
        # Ở Cờ vua, đồng hồ ở tài liệu đầu chạy trước khi gắn bộ quan sát.
        assert g['passed']==(not chess)
        assert [w['mode'] for w in g['windows'] if not w['passed']]==(['external'] if chess else [])
        if not chess:assert g['dock']
        for w in g['windows']:
            mode=w['mode']
            assert w['sameMatch'] and not w['late']
            events=w['events']
            keys=labels(events)
            end=keys.index('stop' if mode=='cancel' else 'pagehide')
            assert not {'get','post','failure','unexpected','error','rejection','asset-error'}.intersection(keys[:end])
            assert events[end][1]>=w['ms'] or mode=='cancel'
            if mode=='external':
                assert keys.count('probe')==keys.count('blocked')==2
                if chess:assert w['doc']==1 and not g['clockBeforeFirstReload'] and 'tick' not in keys
                else:assert keys.count('tick')>=2
            else:
                assert keys.index('nav')<end
            if mode=='poll':assert keys[:end].count('tick')>=2
            if mode=='bot':
                assert keys.index('nav')<keys.index('match')<end and w['version']==2
            if mode=='cancel':
                assert keys.index('probe')<keys.index('blocked')<end<keys.index('reads-resumed')<keys.index('get')
                assert 'pagehide' not in keys and {'pulse','room','messages'}<=set(w['resumed'])
            results.append(mode)
    return dict(reloads=len(results)-results.count('cancel'),cancelled=results.count('cancel'),
        oldConsole=len(before['console']),newConsole=sum(len(g['console']) for g in d['final']),
        late=sum(len(w['late']) for g in d['final'] for w in g['windows']),
        closed=len(d['database']),unobservedTimer=1)

def database(item):
    assert set(item['errors'])=={'open','live','seated','watching','badseq','outcome','players','elo','pending','queue'}
    assert not any(item['errors'].values())
    assert sum(x['games'] for x in item['counts'])==item['total']
    assert sum(int(x['events']) for x in item['counts'])==item['events']
    assert all(x['state']=='finished' for x in item['counts']) and item['seats']==item['total']*2

def check_run(t):
    assert t['profile']=='qa' and t['passed'] and t['complete'] and not t['issues']
    assert t['version'] in ('17.4','27.2','159.0.8154.110')
    assert t['engine']==('chrome' if t['version'].startswith('159.') else 'webkit')
    steps=t['checks']
    assert steps
    name=t['name']
    if name=='navigation_mobile':
        assert steps==[dict(hash='ok',download='ok',prevented='ok',before=3,start='AbortError',frame='AbortError',
            departing=0,after='ok',resumed=1,hidden='AbortError',restored='ok',overlap='AbortError',last='ok')]
    elif name=='navigation_render':
        assert steps==[dict(afterOne=0,during=0,cancel='ok',sent=1,leaving='AbortError',hidden=1,back='ok',total=2)]
    elif name=='navigation_abort':
        assert steps==[dict(inFlight='AbortError',afterHide='AbortError',late=0,restored='ok')]
    elif name=='navigation_return':
        assert [r['step'] for r in steps]==['cancel-boot','join','cancel-during-chat','cancel-during-reply','back','cached-events','retry','finish']
        assert steps[0]['recovered'] and steps[1]['connected'] and steps[2]['draft'] and steps[2]['chat']
        assert steps[3]['sameMatch'] and steps[4]['sameMatch'] and steps[4]['chat']
        assert steps[5]['blocked']=='AbortError' and steps[5]['restoredVersion']==steps[6]['tries']==2
        assert steps[-1]['closed'] and steps[-1]['replay']==steps[-1]['posts']==4
    elif name in ('navigation_poll','navigation_island'):
        island=name.endswith('island')
        checks=steps if island else steps[1:-1]
        assert len(checks) in ((3,4) if island else (4,5))
        if not island:
            assert steps[0]['room']==steps[0]['pulse']==200 and steps[-1]['closed'] and steps[-1]['posts']==2
            assert steps[-2]['version']==2 and steps[-2]['posts']==1
        for step in checks:
            assert step['sameMatch'] and step['chat']
            events=step['events']
            assert events.index('leaving')<events.index('show')
            if t['engine']=='webkit':
                assert not set(events).intersection(('room','pulse','messages','other'))
                assert 'hide' in events
            if island:
                assert events.index('leaving')<events.index('match')<events.index('show')
                assert step['closed'] and step['docked'] and step['version']==2 and step['replay']==5
    elif name=='navigation_receipt':
        assert len(steps)==4
        for row in steps:
            assert row['closed'] and row['receipts']==1 and row['replay']==3
            assert row['posts']==(2 if row['saved'] else 3)
            assert row['manualRetry']!=row['saved'] and row['warnings']==([] if row['saved'] else ['uncertain'])
    elif name=='navigation_retry':
        assert len(steps)==3 and steps[-1]['closed']
        assert all(r['sameMatch'] and r['sameDocument'] and not r['posts'] for r in steps[:2])
    elif name=='navigation_session':
        assert steps[0]['refresh']==[200] and steps[0]['sameMatch'] and steps[-1]['closed']
    elif name=='navigation_finish':
        assert steps[0]['closed'] and steps[0]['shown'] and steps[0]['boxes']==1 and steps[0]['replay']==2
    elif name=='touch':
        assert len(steps)==6 and {x['slug'] for x in steps}=={'chess','sac','ludo','pho','cau-may','dao-ngoc'}
        assert all(x['chat'] and x['closed'] and x['reload'] and len(x['sizes'])==5 for x in steps)
        assert sum(x['taps'] for x in steps)==77
    else:raise AssertionError(name)

def tests(s,t):
    for key in ('redNavigate','redRender'):
        assert len(s[key])==2 and {r['engine'] for r in s[key]}=={'webkit','chrome'}
        for run in s[key]:
            assert run['complete'] and run['issues'] and not run['passed']
            x=run['checks'][0]
            if key=='redNavigate':assert x['departing']==2 and not x['resumed']
            else:assert x['during']==1 and x['total']==3
    assert [len(x) for x in s['regular']]==[12,10,10]
    assert [len(x) for x in t['forced']]==[10,10,10]
    assert len(t['timing'])==5 and all(row['early'] for row in t['timing'])
    assert [len(x) for x in t['recheck']]==[3,3,3,1,2]
    failures=[]
    notices=[]
    done=[]
    for group in s['regular']+t['forced']+t['recheck']:
        for task in group:
            if 'notice' in task:
                notices.append(task)
            elif 'setupError' in task:
                failures.append(task)
            else:
                check_run(task)
                done.append(task)
    assert failures==[dict(name='navigation_return',engine='webkit',setupError='assert held')]*2
    assert all(x['name']=='navigation_return' for g in t['recheck'] for x in g)
    assert notices==[dict(name='navigation_return',engine='webkit',notice='cancel-during-reply')]
    assert len(done)==71
    touch=[x for task in done if task['name']=='touch' for x in task['checks']]
    assert len(touch)==54
    for db in [s['first'],s['afterRegular'],t['beforeRepeat'],t['mid']]:database(db)
    assert [x['total'] for x in [s['first'],s['afterRegular'],t['beforeRepeat'],t['mid']]]==[54,108,181,193]
    return dict(completed=len(done),setupErrors=len(failures),warnings=len(notices),rechecks=11,touchGames=len(touch),
        touches=sum(x['taps'] for x in touch),matches=t['mid']['total']-s['first']['total'],
        events=t['mid']['events']-s['first']['events'])


def fixed(t,results,v):
    assert results['source']['ui.js']==v['after']!=v['phoneHash']
    assert len(t['noticeRuns'])==2 and [len(a) for a in t['noticeRuns']]==[7,2]
    assert all(not row[-1][1] for row in t['noticeRuns'])
    assert t['noticeRuns'][1][-1][2][0][2]=='undefined is not an object evaluating e.name'
    names=[row[1] for row in t['lastNotice']]
    assert names[0]=='beforeunload' and 'notice' in names and names[-1]=='reads-resumed' and 'request' not in names
    assert {r['engine'] for r in t['redReason']}=={'webkit','chrome'}
    for r in t['redReason']:
        assert r['complete'] and not r['passed'] and r['issues']
        assert r['checks']==[dict(inFlight='missing',afterHide='missing',late=0,restored='ok')]
    for item in ('start','afterStandard','finish'):database(results[item])
    assert results['start']['total']==202
    assert [len(g) for g in results['standard']]==[16,11,11]
    assert [len(g) for g in results['missingReason']]==[6,5,5]
    for groups in (results['standard'],results['missingReason']):
        for group in groups:
            for test in group:check_run(test)
    tasks=[r for batch in results['standard']+results['missingReason'] for r in batch]
    runs=Counter(x['name'] for x in tasks)
    assert runs['navigation_receipt']==6 and runs['navigation_return']==15
    assert runs['navigation_abort']==3
    assert all(len(set((g['version'],g['engine']) for g in group))==1 for group in results['standard'])
    assert {g[0]['version'] for g in results['standard']}=={'17.4','27.2','159.0.8154.110'}
    assert all(r['passed'] for r in tasks)
    assert all(not r['issues'] for r in tasks)
    touches=[r for task in tasks if task['name']=='touch' for r in task['checks']]
    return dict(runs=len(tasks),matches=results['finish']['total']-results['start']['total'],
                events=results['finish']['events']-results['start']['events'],receiptScenarios=runs['navigation_receipt']*4,
                returns=runs['navigation_return'],touchGames=len(touches),touches=sum(r['taps'] for r in touches))

def verify():
    if not __debug__:raise RuntimeError('Cần chạy Python có bật assert.')
    v=evidence()
    extra=data('bo-sung')
    return dict(iphone=actual(data('iphone'),v),priorQA=tests(data('kiem-tra'),extra),
                lastQA=fixed(extra,data('ban-cuoi'),v))

if __name__=='__main__':
    print('Đạt · Bàn Hội · Safari lần 7',json.dumps(verify(),ensure_ascii=False))
