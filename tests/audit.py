"""Đối chiếu ngoại tuyến bản rà soát trực tuyến của Nhóm 5. Ghi HTML khi có --html."""
import csv,hashlib,json,math,sys
from pathlib import Path
from zipfile import ZipFile
from datetime import datetime,timedelta,timezone
from html import escape
from string import Template
from verify_games import check_games
from verify_load import rows_digest

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'docs'/'ra-soat'
ENGINES={'chrome':'Chrome','msedge':'Edge','firefox':'Firefox','webkit':'WebKit'}
GAMES={'chess':'Cờ vua','sac':'Sắc màu','ludo':'Cờ cá ngựa','pho':'Phố hội'}
PAGES={'home':'Trang chủ','games':'Trò chơi','rooms':'Tìm phòng','ranking':'Xếp hạng','game/chess':'Chi tiết Cờ vua','lobby':'Phòng chờ'}
def read(name):
    return json.loads((EVIDENCE/(name+'.json')).read_text('utf8'))
def fmt(n,d=0):
    return format(n,',.'+str(d)+'f').replace(',','_').replace('.',',').replace('_','.')
def q95(values):
    return sorted(values)[math.ceil(len(values)*.95)-1]
def moment(s):
    return datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(timezone(timedelta(hours=7))).strftime('%H:%M · %d/%m/%Y')
def tab(cols,rows):
    def tr(row,tag):
        opening='<th scope="col">' if tag=='th' else '<td>'
        return '<tr>'+''.join(opening+escape(str(v))+'</'+tag+'>' for v in row)+'</tr>'
    return '<div class="tab" tabindex="0"><table><thead>'+tr(cols,'th')+'</thead><tbody>'+''.join(tr(row,'td') for row in rows)+'</tbody></table></div>'
def performance(name,raw,complete):
    report=read(name)
    assert report['ok']==complete and not report['smoke'] and not report['cache']
    assert report['network']==dict(offline=False,latency=50,downloadThroughput=1250000,uploadThroughput=250000)
    assert report['viewports']=={'desktop':[1366,768],'mobile':[390,844]}
    assert report['target']=='http://127.0.0.1:8795/' and report['timeoutMs']==12000
    samples=[json.loads(x) for x in (EVIDENCE/(raw+'.jsonl')).read_text('utf8').splitlines()]
    assert report['samples']==len(samples)==(360 if complete else 292)
    assert all(x['ms']>0 and x['overflow']==0 for x in samples)
    order=[(d,p,i) for i in range(1,31) for d in ['desktop','mobile'] for p in PAGES]
    assert [(s['device'],s['page'],s['trial']) for s in samples]==order[:len(samples)]
    if complete:
        assert not report['errors']
    else:
        assert len(report['errors'])==1
        failure=report['errors'][0]
        assert tuple(failure[:3])==order[len(samples)]==('desktop','game/chess',25)
        assert failure[3:5]==['TimeoutError','navigation'] and failure[5]>=report['timeoutMs']
        assert len(failure[6])==15 and max(x['ms'] for x in samples)<3000
    times=[]
    for page,label in PAGES.items():
        data=[label]
        for device in ['desktop','mobile']:
            values=[x['ms'] for x in samples if x['device']==device and x['page']==page]
            stats=report['results'][device][page]
            assert stats['count']==len(values) and max(values)==stats['max']
            assert stats['p95']==q95(values) and stats['under3000']==sum(x<3000 for x in values)
            if complete:assert len(values)==30 and stats['ok'] and stats['p95']<3000
            data.extend([fmt(stats['p95']),fmt(max(values))])
        times.append(data)
    return report,samples,times

def check_load(suffix=''):
    load=read('tai'+suffix)
    db=read('mysql-tai'+suffix)
    assert load['ok'] and not load['smoke'] and not load['errors'] and not load['signalErrors']
    assert len(load['tables'])==35 and load['durationMs']>=600000
    assert load['seats']==load['minimum']==100 and load['members']==10 and load['guests']==90
    assert len(load['sampleLog'])>=570 and all(s[1]==100 for s in load['sampleLog'])
    assert load['renewals']==len(load['renewalLog'])==10 and load['checkedHands']>0
    assert db['matches']>0 and {r['game'] for r in load['tables']}==set(GAMES)
    assert all(r['actions']>0 for r in load['tables'])
    assert db['started']==load['started'] and db['stopped']==load['stopped']
    csvfile=EVIDENCE/('lenh'+suffix+'.csv')
    assert db['csvSHA256']==hashlib.sha256(csvfile.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    with csvfile.open('r',encoding='utf8',newline='') as f:
        rows=list(csv.DictReader(f))
    commands=[(int(r['match']),int(r['version']),r['action']) for r in rows]
    count=len(commands)
    assert count==sum(t['actions'] for t in load['tables'])==db['total']==db['uniqueCommands']==db['playerActions']
    assert len({(m,v) for m,v,_ in commands})==count
    assert db['matches']==len({m for m,_,_ in commands})
    assert db['eventsSHA256']==rows_digest(commands)
    metrics=load['metrics']
    assert sum(r['actions'] for r in load['tables'])==len(rows)
    for index,room in enumerate(load['tables']):
        assert room['actions']==sum(int(row['table'])==index for row in rows)
    timers=[]
    for key,field,label in [('play','ackMs','PHP xác nhận lệnh'),('lastSignal','signalMs','Ghế cuối nhận tín hiệu'),('everyoneRead','allReadMs','Đọc lại hoặc nhận kết quả')]:
        t=metrics[key]
        values=[float(row[field]) for row in rows]
        assert t['n']==count and q95(values)==t['p95'] and max(values)==t['max']
        # CSV làm tròn đến 0,01 ms. Chỉ xét sai số ở các mẫu nằm đúng biên.
        assert sum(v<500 for v in values)<=t['under500']<=sum(v<=500 for v in values)
        timers.append([label,fmt(t['p50'],2),fmt(t['p95'],2),fmt(t['max'],2),fmt(t['under500']*100/count,2)+'%'])
    assert metrics['play']['p95']<500
    return load,db,metrics,count,timers

def check_socket(online,edge):
    test=read('ket-noi-cham')
    before,after=test['before'],test['after']
    assert before['appSHA256']==read('mang-sau-ve')['assetSHA256']['/assets/app.js']
    assert after['appSHA256']==online['assetSHA256']['/assets/app.js']
    assert after['version']==edge==online['clients'][1]['version']
    assert after['minimumDelayMs']==1300 and not after['issues'] and len(after['checks'])==4
    assert set(after['scenarios'])==set(before['scenarios'])=={'guest','member','cancel','home'}
    assert before['issues']==[[name,'closed before opening'] for name in ('guest','member','home')]
    for name,steps in after['scenarios'].items():
        old=[op for ms,op in before['scenarios'][name]]
        ops=[op for ms,op in steps]
        assert [ms for ms,op in steps]==sorted(ms for ms,op in steps)
        assert ops.count('open')==ops.count('welcome')==1 and 'error' not in ops
        assert steps[ops.index('welcome')][0]-steps[ops.index('open')][0]>=after['minimumDelayMs']-200
        if name=='cancel':
            assert 'home' in ops and 'error' not in old
        else:
            op='login' if name=='member' else 'guest'
            assert ops.index('open')<ops.index(op)<ops.index('welcome')
            assert old.count('open')==2 and old.index(op)<old.index('error')<old.index('welcome')
        if name=='guest':assert ops.index('chatStored')<ops.index('welcome')<ops.index('match')
        if name=='member':assert 'chat' in ops

def verify():
    server=read('may-chu')
    assert server['ok'] and len(server['checks'])==10
    assert all(s['ok'] and s['results'] for s in server['checks'])
    games=read('van')
    saved=read('mysql-van')
    assert all('outcomes' in r and 'reason' in r for r in saved)
    check_games(games,saved)
    assert not any(g['issues'] for g in games)
    rules=read('luat')
    assert not rules['mismatches'] and rules['positions']==sum(rules['cases'].values())>20000
    ui=read('giao-dien')
    layouts=nav=lots=0
    engines=[]
    for name,label in ENGINES.items():
        b=ui['engines'][name]
        layout=b['layout']
        invites=b['invites']
        assert invites['engine']==name and invites['version']==layout['version']
        assert invites['full']==409 and invites['freed']==200 and invites['onlyWatch'] and invites['empty']==1
        assert not any(section['issues'] for section in b.values())
        assert len(b['chess']['checks'])==4 and b['chess']['version']==layout['version']
        assert b['navigation']['legal']==1 and len(b['edges']['checks'])>=14
        assert layout['engine']==name and layout['boards']==4 and layout['pages']==8
        layouts+=len(layout['widths'])*(layout['boards']+layout['pages'])
        nav+=layout['navChecks']
        lots+=b['lot']['checks']
        engines.append(label+' '+layout['version'])
    assert layouts==576 and nav==152 and lots==6400
    taps=0
    assert set(ui['touch'])=={'chrome','webkit'}
    for name,session in ui['touch'].items():
        assert session['profile']=='qa' and session['engine']==name and not session['issues']
        assert session['version']==ui['engines'][name]['layout']['version']
        assert [c['slug'] for c in session['checks']]==list(GAMES)
        for c in session['checks']:
            assert c['first']==1 and c['last']>1 and c['reload'] and c['closed'] and c['chat']
            assert c['sizes']==[[360,800],[800,360],[320,568],[568,320],[390,844]]
            assert c['taps']>=10
            taps+=c['taps']
    assert len(ui['spec']['checks'])==16 and not ui['spec']['issues']
    for key in ['multi','network','install']:assert not ui[key]['issues']
    assert len(ui['multi']['checks'])==8 and len(ui['network']['checks'])>=8
    assert len(ui['install']['checks'])==5 and not ui['install']['externalRequests'] and not ui['network']['externalRequests']
    scans=ui['scans']
    assert len(scans)==30 and not any(c['issues'] for c in scans)
    contrast=[v for mode in ui['contrast'].values() for v in mode]
    assert len(contrast)==48 and all(c['ok'] and c['ratio']>=4.5 for c in contrast)
    bg=read('nen-chu')
    review={(s['page'],s['mode']) for s in scans if any(r['id']=='color-contrast' for r in s['review'])}
    assert len(review)==20 and {(r['page'],r['mode']) for r in bg}==review and len(bg)==154
    for r in bg:
        assert r['status']=='ok' and r['samples']>=3 and r['ratio']>=(3 if r['big'] else 4.5)
    for mode in ('light','dark'):
        assert {r['style'] for r in bg if r['mode']==mode and r.get('style')}=={'suit-'+c for c in ['g','b','r','y','wild']}
    online=read('mang')
    assert online['https'] and online['wss'] and online['games']==4 and online['assets']==5
    assert online['players']==2 and online['checkmate'] and online['oneUse'] and online['reconnect']
    assert not online['issues'] and online['watch'] and online['seatChange'] and online['physicalDevices']==1
    assert online['versions']==[1,2,3,4] and len(online['assetSHA256'])==5
    # Đối chiếu đúng 5 tệp đã phát hành lần 3. Không sử dụng ảnh chụp mạng cũ để chứng minh bản sáu trò.
    with ZipFile(EVIDENCE/'tai-nguyen-lan-3.zip') as legacy:
        assert set(legacy.namelist())=={name.lstrip('/') for name in online['assetSHA256']}
        for name,digest in online['assetSHA256'].items():
            assert name.startswith('/assets/')
            assert hashlib.sha256(legacy.read(name.lstrip('/')).replace(b'\r\n',b'\n')).hexdigest()==digest
    previousOnline=read('mang-truoc')
    assert not previousOnline['ok'] and previousOnline['checkmate'] and previousOnline['closed']
    assert previousOnline['issues']==[dict(client='Edge',message='WebSocket is closed before the connection is established.')]
    between=read('mang-sau-ve')
    assert previousOnline['trial']<between['at']<online['at']
    assert between['checkmate'] and between['watch'] and not between['issues']
    check_socket(online,ui['engines']['msedge']['layout']['version'])
    timeline=read('moc-ket-noi')
    assert [e[0] for e in timeline]==sorted(e[0] for e in timeline)
    for i in range(2):
        events=[action for _,client,action in timeline if client==i]
        starts=[e.split()[0] for e in events if e.endswith(' open')]
        assert starts and starts==[e.split()[0] for e in events if e.endswith(' welcome')]
        assert events.index('1 welcome')<events.index('live')
        if i==1:assert events.index('guest submit')<events.index('navigate room')
        assert online['events'][i]>1 and online['clients'][i]['seconds']>0
    assert not any(action.endswith(' failed') for _,_,action in timeline)
    load,db,metrics,count,timers=check_load()
    past,past_db,past_metrics,past_count,_=check_load('-truoc')
    assert past['stopped']<load['started']
    perf,lines,times=performance('trang','luot-tai',True)
    failed,partial,_=performance('gian-doan','mau-gian-doan',False)
    prior,older,_=performance('trang-truoc','mau-truoc',True)
    interim,middle,_=performance('trang-sau-ve','mau-sau-ve',True)
    assert failed['ended']<prior['started']<prior['ended']<interim['started']<interim['ended']<perf['started']
    assert perf['ended']<load['started']
    slowest=max(older,key=lambda r:r['ms'])
    assert (slowest['page'],slowest['device'])==('home','mobile')
    bots=sum(e['n'] for g in saved for e in g['types'] if e['source']=='bot')
    gametable=[]
    for g in games:
        human=g.get('size')
        who=str(human)+' phiên' if human else ENGINES[g['browser']]+' + máy'
        gametable.append([GAMES[g['game']],who,'#'+str(g['match']),fmt(g['commands']),g['reason']])
    return dict(taps=fmt(taps),count=fmt(count),matchCount=fmt(db['matches']),rate=fmt(100*metrics['play']['under500']/count,2),
        p95=fmt(metrics['play']['p95'],2),fast=fmt(sum(s['ms']<3000 for s in lines)),worst=fmt(max(s['ms'] for s in lines)),
        failMs=fmt(failed['errors'][0][5]),pending=fmt(len(failed['errors'][0][6])),previous=moment(failed['started']),
        priorFast=fmt(sum(s['ms']<3000 for s in older)),priorMax=fmt(slowest['ms']),previousMax=fmt(max(x['ms'] for x in partial)),
        middleFast=fmt(sum(s['ms']<3000 for s in middle)),middleMax=fmt(max(s['ms'] for s in middle)),
        pastCount=fmt(past_count),pastP95=fmt(past_metrics['play']['p95'],2),pastMatches=fmt(past_db['matches']),
        first=moment(perf['started']),second=moment(load['started']),views=fmt(layouts),nav=fmt(nav),lots=fmt(lots),
        bots=fmt(bots),events=fmt(sum(x['commands'] for x in games)),oracle=fmt(rules['positions']),engines=' · '.join(engines),
        secret=fmt(sum(x.get('privacyChecks',0) for x in games)),contrast=fmt(min(c['ratio'] for c in contrast),2),
        backgrounds=fmt(len(bg)),small=fmt(min(r['ratio'] for r in bg if not r['big']),2),
        axe=escape(scans[0]['version']),reviews=sum(bool(s['review']) for s in scans),measured=fmt(load['checkedHands']),
        network=fmt(ui['network']['recoveryMs']),
        chrome=fmt(online['clients'][0]['seconds'],2),edge=fmt(online['clients'][1]['seconds'],2),
        games=tab(['Trò','Phiên thử','Ván','Lệnh','Kết thúc'],gametable),
        timings=tab(['Thời điểm','Trung vị','p95','Cao nhất','Dưới 500 ms'],timers),
        loads=tab(['Trang','Máy tính p95','Cao nhất','Di động p95','Cao nhất'],times))

if __name__=='__main__':
    if not __debug__:raise SystemExit('Cần bật assert để kiểm tra số liệu.')
    values=verify()
    if '--html' in sys.argv:
        from evidence import document
        content=Template((ROOT/'tests/audit.tpl').read_text('utf8')).substitute(values)
        document('Ra-soat','Rà soát bản chơi trực tuyến',content,True)
    print('Đã kiểm tra',values['events'],'lệnh của bảy ván,',values['pastCount'],'và',values['count'],'lệnh của hai lần thử tải, ba đợt đủ 360 mẫu và 292 mẫu trước lần gián đoạn.')
