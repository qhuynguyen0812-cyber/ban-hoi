"""Kết xuất tài liệu HTML và kiểm tra lại số liệu thô. Chỉ nhận tên tệp đã liệt kê."""
from pathlib import Path
from hashlib import sha256
from verify_load import rows_digest
from verify_games import check_games
import csv, json, math, re, shutil, statistics, sys
from datetime import datetime, timedelta, timezone
from html import escape
from string import Template
import markdown

ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'docs'
ART=DOC/'minh-chung'
OUT=ROOT/'output'
ART.mkdir(parents=True,exist_ok=True)
names={'chess':'Cờ vua','sac':'Sắc màu','ludo':'Cờ cá ngựa','pho':'Phố hội'}
engines={'chess':'firefox','sac':'webkit','ludo':'chrome','pho':'msedge'}
labels={'chrome':'Chrome','firefox':'Firefox','webkit':'WebKit','msedge':'Edge'}
pages={'home':'Trang chủ','games':'Bốn trò','rooms':'Tìm phòng','ranking':'Xếp hạng','game/chess':'Chi tiết Cờ vua','lobby':'Phòng chờ'}
photos={'chess':'ui-before-mate-mobile','sac':'players-sac-6-1-12','ludo':'players-ludo-4-1-12','pho':'players-pho-4-1-12'}
tables={'sac':6,'ludo':4,'pho':4}

def read(file):
    return json.loads((ART/file).read_text('utf-8'))

def copy_public(file,dst=None):
    if file.suffix!='.png':
        content=file.read_text('utf-8')
        if re.search(r'(?i)(?:password|access_token|refresh_token|csrf|secret|cookie|ticket)"\s*:|#(?:invite/\d{6}|reset|verify|unsubscribe)/[\w-]{40,}|eyJ[\w-]{15,}\.[\w-]{15,}\.',content):
            raise ValueError('Cần kiểm tra tệp riêng tư '+file.name)
    shutil.copyfile(file,ART/(dst or file.name))

def collect():
    prior=read('lan-truoc.json') if (ART/'lan-truoc.json').is_file() else []
    old=read('tai.json') if (ART/'tai.json').is_file() else {}
    def latest(group,pat):
        candidates=sorted(p for p in (OUT/group).glob(pat) if (p/'report.json').is_file())
        assert candidates,group
        folder=candidates[-1]
        report=json.loads((folder/'report.json').read_text('utf-8'))
        assert report['ok'] and not report.get('smoke'),folder
        return folder
    load=latest('load','full-*')
    perf=latest('performance','full-*')
    checks=latest('checks','20*')
    if not json.loads((load/'report.json').read_text('utf-8')).get('members'):
        raise ValueError('Hãy đo lại bằng npm run load -- --mixed')
    for p,name in [(load/'report.json','tai.json'),(load/'commands.csv','lenh.csv'),(load/'mysql.json','doi-soat-tai.json'),(perf/'report.json','trang.json'),(perf/'trials.jsonl','luot-tai.jsonl'),(checks/'report.json','may-chu.json')]:
        copy_public(p,name)
    for f in ['multiplayer','resilience','doi-soat-van',*['layout-'+e for e in labels],
              *['full-'+g+'-'+engines[g] for g in names],*['players-'+g+'-'+str(n) for g,n in tables.items()]]:
        copy_public(OUT/'playwright'/(f+'.json'))
    for game,source in photos.items():
        copy_public(OUT/'playwright'/(source+'.png'),game+'.png')
    copy_public(OUT/'installation'/'qa.json','cai-dat.json')
    for fn in ['doi-chieu.json','tim-phong-1366.png','tim-phong-390.png','trang-chu-co-phong.png','day-phong-320.png']:
        copy_public(OUT/'specification'/fn)
    # Giữ kết quả ban đầu lẫn lần đo dừng sớm. Không chép nhật ký dịch vụ hay mã phiên.
    by_time={r['started']:r for r in prior}
    for d in [old,*[json.loads(p.read_text('utf-8')) for p in sorted((OUT/'load').glob('full-*/report.json')) if p.parent!=load]]:
        if d and d.get('started') and d.get('metrics',{}).get('play'):
            by_time[d['started']]={k:d[k] for k in ('started','stopped','durationMs','minimum','seats','ok')}|{
                'members':d.get('members',0),'play':d['metrics'].get('play'),'failed':bool(d['errors'])}
            # Biên bản cũ làm căn cứ cho phần mô tả sự cố. Giữ đúng lần đo này cả khi chạy lại.
            if d['started']=='2026-12-17T06:48:43.645Z':
                assert not d['ok'] and d['metrics']['play']['n']==5334 and d['metrics']['lastSignal']['n']==5333
                (ART/'lan-dung.json').write_text(json.dumps({k:d[k] for k in ('started','stopped','durationMs','minimum','renewals','errors','metrics')},indent=2,ensure_ascii=False)+'\n','utf-8')
    # Kết quả bổ sung chỉ dùng để xem lại lịch sử. Không gộp một lần đo ngắt quãng với lần đầy đủ.
    history_path=ART/'lich-su-tai-trang.json'
    history={r['started']:r for r in read(history_path.name)} if history_path.is_file() else {}
    latest_page=read('trang.json')['started']
    for directory in sorted((OUT/'performance').glob('full-*')):
        file=directory/'report.json'
        if not file.is_file() or directory==perf:continue
        d=json.loads(file.read_text('utf-8'))
        if d.get('smoke') or d['started']>=latest_page:continue
        records=[json.loads(line) for line in (directory/'trials.jsonl').read_text('utf-8').splitlines()]
        assert d['samples']==len(records)
        item={k:d[k] for k in ('started','ended','samples','ok','browser')}
        item.update(worstMs=max((x['ms'] for x in records),default=None),
                    under3000=sum(x['ms']<3000 for x in records))
        if d['started']=='2026-12-17T13:00:05.985918+00:00':
            # Ở phiên bản đầu, ngoại lệ chỉ hiện trong đầu ra Playwright, chưa ghi vào JSON.
            assert not d['ok'] and len(records)==15 and records[-1]['page']=='rooms' and records[-1]['trial']==2
            item['interruption']={'route':'ranking','device':'desktop','trial':2,'stage':'navigation',
                'exception':'TimeoutError','limitMs':12000,'source':'Playwright, đầu ra dòng lệnh'}
        elif d.get('errors'):
            item['errors']=d['errors']
        history[d['started']]=item
    history_path.write_text(json.dumps([v for k,v in sorted(history.items()) if k<latest_page],ensure_ascii=False,indent=2)+'\n','utf-8')
    # Hai đợt chẩn đoán ngắn dùng cùng trình duyệt và mạng với phép đo đầy đủ.
    # Không cộng số mẫu thử nghiệm vào các mốc nghiệm thu.
    short_path=ART/'thu-tai-som.json'
    diagnostics=read(short_path.name) if short_path.is_file() else []
    runs=[('smoke-20261217T131319Z','Trang gốc'),('smoke-20261217T131448Z','Thử tải sớm JavaScript và phông chữ')]
    if all((OUT/'performance'/name/'report.json').exists() for name,_ in runs):
        diagnostics=[]
        for name,kind in runs:
            root=OUT/'performance'/name
            d=json.loads((root/'report.json').read_text('utf-8'))
            rows=[json.loads(x) for x in (root/'trials.jsonl').read_text('utf-8').splitlines()]
            assert d['smoke'] and d['samples']==len(rows)==24
            assert set(x['trial'] for x in rows)=={1,2}
            vals=[x['ms'] for x in rows]
            diagnostics.append(dict(variant=kind,started=d['started'],samples=len(rows),under3000=sum(t<3000 for t in vals),
                medianMs=statistics.median(vals),p95Ms=q95(vals),maxMs=max(vals),slow=[{k:x[k] for k in
                ('page','device','trial','ms','ttfb','dom','contentMs')} for x in rows if x['ms']>=3000]))
        short_path.write_text(json.dumps(diagnostics,ensure_ascii=False,indent=2)+'\n','utf-8')
    records=[d for key,d in sorted(by_time.items()) if key<read('tai.json')['started']]
    (ART/'lan-truoc.json').write_text(json.dumps(records,indent=2)+'\n','utf-8')

def fmt(v,d=0):
    return f'{v:,.{d}f}'.replace(',','_').replace('.',',').replace('_','.')

def pct(v,n):
    return '100%' if v==n else fmt(100*v/n,2)+'%'

def q95(values):
    return sorted(values)[math.ceil(.95*len(values))-1]

def assert_data():
    prior=read('lan-truoc.json')
    stopped=read('lan-dung.json')
    assert stopped['metrics']['play']['n']==5334 and stopped['metrics']['lastSignal']['n']==5333
    assert any(r['started']==stopped['started'] and not r['ok'] and r['failed'] for r in prior)
    assert len(stopped['errors'])==1 and 'lượt 152' in stopped['errors'][0]['error']
    assert round(stopped['errors'][0]['elapsed']/1000)==306
    assert all(r['started']<L['started'] for r in prior)
    assert len({r['started'] for r in prior})==len(prior)
    reads=read('lan-doc.json')
    with (ART/'doi-soat-lenh.csv').open(encoding='utf-8',newline='') as f:
        stored=list(csv.DictReader(f))
    metrics=reads['metrics']
    assert reads['mysql']['total']==reads['mysql']['uniqueCommands']==len(stored)==5213
    assert metrics['lastSignal']['n']==metrics['play']['n']==len(stored)
    assert len(set((r['match'],r['version']) for r in stored))==len(stored)
    assert len({r['match'] for r in stored})==reads['mysql']['matches']==58
    assert sum(int(r['allRead']) for r in stored)==metrics['everyoneRead']['n']==5206
    gaps={(int(r['table']),int(r['match']),int(r['version']),r['action']) for r in stored if r['allRead']=='0'}
    assert len(gaps)==7 and gaps=={(r['table'],r['match'],r['version'],r['action']) for r in reads['missingReads']}
    assert all(r['cause']=='UND_ERR_SOCKET' for r in reads['errors']) and len(reads['errors'])==7
    assert any(r['started']==reads['started'] and not r['ok'] for r in prior)
    signals=read('lan-tin-hieu.json')
    assert signals['durationMs']==74907 and signals['minimum']==100 and len(signals['errors'])==13
    assert signals['metrics']['lastSignal']['n']==signals['metrics']['everyoneRead']['n']==1053
    assert any(d['started']==signals['started'] and not d['ok'] for d in prior)
    with (ART/'doi-soat-tin-hieu.csv').open(encoding='utf-8',newline='') as f:
        rows=list(csv.DictReader(f))
    assert signals['mysql']['total']==signals['mysql']['uniqueCommands']==signals['metrics']['play']['n']==len(rows)==1066
    assert len({(x['match'],x['version']) for x in rows})==1066
    assert len({x['match'] for x in rows})==signals['mysql']['matches']==37
    flags={(int(x['table']),int(x['match']),int(x['version']),x['action']) for x in rows if x['confirmed']=='0'}
    assert len(flags)==13 and flags=={(x['table'],x['match'],x['version'],x['action']) for x in signals['unconfirmed']}
    assert {t for t,*_ in flags}=={int(e['context'].split()[-1]) for e in signals['errors']}
    assert sum(int(x['confirmed']) for x in rows)==1053
    assert R['httpAttempts']=={'room':2,'replay':2,'summary':2,'denied':1,'write':1}
    assert L['testLoop']['maxMs']>=L['testLoop']['p95Ms']>0
    assert not L['signalErrors'] and len(L['sampleLog'])==len(L['availableMiB']) and min(L['availableMiB'])>=0
    assert L['ok'] and L['minimum']==L['seats']==100 and L['members']==10 and L['guests']==90
    assert L['durationMs']>=600000 and len(L['tables'])==35 and not L['errors'] and L['renewals']==10
    assert len(L['sampleLog'])>=570 and min(r[1] for r in L['sampleLog'])==100
    assert sum(t['actions'] for t in L['tables'])==len(cmds)
    assert len({(r['match'],r['version']) for r in cmds})==len(cmds)
    proof=read('doi-soat-tai.json')
    assert proof['started']==L['started'] and proof['stopped']==L['stopped']
    assert proof['total']==proof['uniqueCommands']==proof['playerActions']==len(cmds)
    assert proof['matches']==len({r['match'] for r in cmds})
    assert proof['eventsSHA256']==rows_digest((int(r['match']),int(r['version']),r['action']) for r in cmds)
    assert proof['csvSHA256']==sha256((ART/'lenh.csv').read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    for key,col in [('play','ackMs'),('lastSignal','signalMs'),('everyoneRead','allReadMs')]:
        values=[float(row[col]) for row in cmds]
        metric=M[key]
        assert len(values)==metric['n'] and abs(q95(values)-metric['p95'])<.011
        ordered=sorted(values)
        assert all(abs(ordered[math.ceil(p*len(values)/100)-1]-metric['p'+str(p)])<.011 for p in (50,99))
        assert all(0<=v<=L['durationMs'] for v in ordered)
        assert abs(max(values)-metric['max'])<.011 and sum(v<500 for v in values)==metric['under500']
    for idx,t in enumerate(L['tables']):
        rows=[r for r in cmds if int(r['table'])==idx]
        assert len(rows)==t['actions'] and len(rows)>0
        assert len(set(r['match'] for r in rows)) in (t['completed'],t['completed']+1)
    for g in names:
        game_times=[float(r['ackMs']) for r in cmds if L['tables'][int(r['table'])]['game']==g]
        assert len(game_times)==M['play.'+g]['n'] and abs(q95(game_times)-M['play.'+g]['p95'])<.011
    assert M['play']['under500']>=.95*len(cmds)
    experiments=read('thu-tai-som.json')
    assert len(experiments)==2 and [(r['samples'],r['under3000']) for r in experiments]==[(24,24),(24,22)]
    assert experiments[1]['maxMs']==16273
    prior_pages=read('lich-su-tai-trang.json')
    assert any(d['samples']==280 and d['under3000']==278 and d['worstMs']==5046 and not d['ok']
               and d['errors'][0][:5]==['desktop','game/chess',24,'TimeoutError','navigation'] for d in prior_pages)
    assert any(not d['ok'] and d.get('interruption',{}).get('limitMs')==12000 and d['samples']==15 for d in prior_pages)
    assert all(d['started']<P['started'] for d in prior_pages)
    assert P['ok'] and P['samples']==len(samples)==360 and not P['errors']
    assert P['network']['latency']==50 and P['network']['downloadThroughput']==1250000 and not P['cache']
    assert P['network']['uploadThroughput']==250000 and not P['cpuThrottle']
    assert P['timeoutMs']==12000 and P['contextsPerBrowser']==60
    assert all(all(0<=s[k]<=s['ms'] for k in ('apiEndMs','scriptEndMs','fontEndMs')) for s in samples)
    assert P['viewports']=={'desktop':[1366,768],'mobile':[390,844]}
    assert all(s['ms']>0 and not s['overflow'] for s in samples)
    for device,groups in P['results'].items():
        for page,meta in groups.items():
            rows=[s for s in samples if s['device']==device and s['page']==page]
            assert set(s['trial'] for s in rows)==set(range(1,31))
            times=[s['ms'] for s in rows]
            assert meta['count']==len(times)==30 and meta['p95']==q95(times)<3000
            assert statistics.median(times)==meta['p50'] and max(times)==meta['max']
            assert meta['under3000']==sum(ms<3000 for ms in times)
    assert C['ok'] and C['mail']=='preview' and all(c['ok'] for c in C['checks'])
    assert C['syntax']>0 and all(c['results'] for c in C['checks'])
    assert any('11 bàn trên hai trang' in line for c in C['checks'] for line in c['results'])
    assert any('120 lần đọc trang chủ' in line for c in C['checks'] for line in c['results'])
    assert len(C['checks'])==10 and all(not x['issues'] for x in [D,R,*bots.values(),*plays.values(),*layouts.values()])
    assert not R['externalRequests'] and len(D['checks'])>=8 and len(R['checks'])>=6
    inst,spec=read('cai-dat.json'),read('doi-chieu.json')
    assert len(inst['checks'])==5 and not inst['issues'] and not inst['externalRequests'] and inst['mail']=='preview'
    assert len(spec['checks'])==16 and not spec['issues']
    assert spec['observations']['openLudo']==[0,1,0,1,0]
    obs=spec['observations']
    assert obs['createIfEmpty']==obs['createIfWaiting']==1 and 'free' in obs['activeFilters']
    assert 1775<=obs['resetRemainingSeconds']<=1800 and 875<=obs['inviteRemainingSeconds']<=900
    assert len(L['renewalLog'])==10 and M['lastSignal']['max']<=4500
    assert len({(r['table'],r['seat']) for r in L['renewalLog']})==10
    assert all(300000<=r['started']<=r['connected']<=L['durationMs'] for r in L['renewalLog'])
    assert all(float(r['allReadMs'])>=max(float(r['ackMs']),float(r['signalMs'])) for r in cmds)
    for mid in {r['match'] for r in cmds}:
        seqs=[int(r['version']) for r in cmds if r['match']==mid]
        assert seqs==list(range(1,len(seqs)+1)),mid
    for g,p in plays.items():
        assert p['size']==tables[g] and p['commands']*p['size']==p['syncChecks']
        assert len(p['actions'])==len(p['outcomes'])==p['size']
        assert p['reason']
    check_games([*bots.values(),*plays.values()],read('doi-soat-van.json'))
    assert plays['sac']['privacyChecks']==plays['sac']['syncChecks']
    assert all(x['commands']>0 and x['reason'] and x['result'] in ('loss','draw','win') for x in bots.values())
    assert all(x['widths']==layouts['chrome']['widths'] and x['pages']==8 and x['boards']==4 for x in layouts.values())
    assert combos==576 and all(d['navChecks']==38 for d in layouts.values())

def document(file,title,body,report=False):
    # Giữ nguyên liên kết khi dựng lại bản báo cáo lưu trữ.
    report_link='Bao-cao' if file=='Bao-cao' else ('Ra-soat' if report else ('Sau-tro' if file=='Sau-tro' else 'Kiem-chung'))
    nav=[('Bat-dau','Cách chơi'),(report_link,'Kiểm thử'),('Doi-chieu','Đặc tả'),('Van-hanh','Cài đặt'),('API','API')]
    anchors=''.join('<a href="'+key+'.html"'+(' aria-current="page"' if key==file else '')+'>'+label+'</a>' for key,label in nav)
    if not report:
        content=markdown.markdown(body,extensions=['tables','fenced_code','toc','sane_lists'])
        content=content.replace('<table>','<div class="tab" tabindex="0"><table>').replace('</table>','</table></div>')
        body='<article class="sheet"><span class="part">Nhóm 5 · Bàn Hội</span>'+content+'</article>'
    page=f'''<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer"><title>{escape(title)} · Bàn Hội</title>
<link rel="icon" href="../public/assets/logo.svg"><link rel="stylesheet" href="doc.css"></head>
<body id="dau"><header><div class="frame"><a class="brand" href="../Doc-truoc.html"><img src="../public/assets/logo.svg" alt="">Bàn Hội</a>
<nav aria-label="Tài liệu">{anchors}<a class="play" href="http://127.0.0.1:8785/">Mở bàn chơi ↗</a></nav></div></header>
<main class="{'report' if report else 'manual'}">{body}</main>
<footer class="row"><span>Bàn Hội · Nhóm 5 · Tài liệu ngoại tuyến</span><a href="#dau">Về đầu trang ↑</a></footer></body></html>'''
    (DOC/(file+'.html')).write_text(page+'\n',encoding='utf-8',newline='\n')

def table(columns,rows):
    return '<div class="tab" tabindex="0"><table><thead><tr>'+''.join('<th scope="col">'+h+'</th>' for h in columns)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(t)+'</td>' for t in row)+'</tr>' for row in rows)+'</tbody></table></div>'

def link(file,title):
    return f'<a href="minh-chung/{file}">{escape(title)}</a>'

def listing(items):
    return '<ul>'+''.join('<li>'+escape(x)+'</li>' for x in items)+'</ul>'

def chart():
    series=[]
    for key in ['ackMs','allReadMs']:
        series.append([q95([float(r[key]) for r in cmds if min(19,int(r['ms'])//30000)==i]) for i in range(20)])
    ceiling=max(250,math.ceil(max(map(max,series))/50)*50)
    bits=['<svg viewBox="0 0 950 242" role="img" aria-label="Thời gian phản hồi p95 tính theo từng khoảng 30 giây, đơn vị mili giây">']
    for n in range(6):
        y=202-36*n
        bits.append(f'<text x="48" y="{y+4}" font-size="13" fill="#3e5c52" text-anchor="end">{round(ceiling*n/5)}</text><path d="M62 {y}H932" stroke="#dbe5d9"/>')
    for m in range(11):
        x=62+87*m
        bits.append(f'<text x="{x}" y="226" text-anchor="middle" font-size="13" fill="#3e5c52">{m}</text>')
    for values,color in zip(series,['#087354','#ce7522']):
        pts=[(62+43.5*(n+.5),202-v/ceiling*180) for n,v in enumerate(values)]
        points=' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)
        bits.append(f'<polyline fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round" points="{points}"/>')
        for (x,y),v in zip(pts,values):
            bits.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4" fill="{color}"><title>{fmt(v,2)} ms</title></circle>')
    return ''.join(bits)+'</svg>'

def render():
    for file,label,src in [('Bat-dau','Cách chơi','Choi-va-trinh-bay'),('Van-hanh','Cài đặt và vận hành','Van-hanh'),('API','API và sự kiện','API'),('Sau-tro','Sáu trò và sức máy','Sau-tro')]:
        document(file,label,(DOC/(src+'.md')).read_text('utf-8'))
    good=sum(s['ms']<3000 for s in samples)
    worst=max(s['ms'] for s in samples)
    past_pages=read('lich-su-tai-trang.json')
    pagehistory=table(['Lần đo trước','Đã đo','Dưới 3 giây','Chậm nhất (ms)','Kết quả'],[
        [i+1,d['samples'],d['under3000'],d['worstMs'] or '–','Đạt' if d['ok'] else 'Dừng sớm' if d['samples']<360 else 'Chưa đạt']
        for i,d in enumerate(past_pages)])
    slowest=max(stats['p95'] for dev in P['results'].values() for stats in dev.values())
    timings=table(['Phép đo','Mẫu','p50','p95','p99','Cao nhất','Dưới 500 ms'],[
       [label,fmt(M[key]['n']),*[fmt(M[key][k],2) for k in ('p50','p95','p99','max')],pct(M[key]['under500'],M[key]['n'])]
       for key,label in [('play','Xác nhận lệnh'),('lastSignal','Tín hiệu tới ghế cuối'),('everyoneRead','Đọc lại trạng thái'),('message','Gửi tin nhắn')]])
    bygame=table(['Trò chơi','Bàn','Lệnh','p95 (ms)','Ván kết thúc'],[
       [name,sum(t['game']==g for t in L['tables']),fmt(M['play.'+g]['n']),fmt(M['play.'+g]['p95'],2),sum(t['completed'] for t in L['tables'] if t['game']==g)]
       for g,name in names.items()])
    bypage=table(['Trang','Máy tính p50','Máy tính p95','Di động p50','Di động p95','Cao nhất'],[
       [label,*[fmt(P['results'][d][k][metric],1 if metric=='p50' else 0) for d in ('desktop','mobile') for metric in ('p50','p95')],max(d[k]['max'] for d in P['results'].values())]
       for k,label in pages.items()])
    shots='<div class="grid">'+''.join(f'<a class="shot" href="minh-chung/{g}.png"><img src="minh-chung/{g}.png" alt="Bàn {n} trên màn hình hẹp"><span>{n}<small>{tables.get(g,2)} phiên<em class="screen"> · mở ảnh gốc ↗</em></small></span></a>' for g,n in names.items())+'</div>'
    botrows=table(['Trò chơi','Trình duyệt','Rộng','Số lệnh','Kết thúc'],[
        [link('full-'+g+'-'+engines[g]+'.json',names[g]),labels[v['browser']],str(v['width'])+' px',v['commands'],escape(v['reason'])] for g,v in bots.items()])
    live=table(['Trò chơi','Số phiên','Kết quả','Lần đối chiếu'],[[link('multiplayer.json','Cờ vua'),2,'Chiếu hết, chơi lại và đồng ý hòa','Theo luồng giao diện']]+[
        [link(f'players-{g}-{v["size"]}.json',names[g]),v['size'],f'{v["commands"]} lệnh · {escape(v["reason"])}',fmt(v['syncChecks'])] for g,v in plays.items()])
    tests=''.join('<details><summary>'+c['file']+' · '+str(len(c['results']))+' mục</summary>'+listing(c['results'])+'</details>' for c in C['checks'])
    versions=' · '.join(link('layout-'+e+'.json',labels[e]+' '+d['version']) for e,d in layouts.items())
    earlier=''
    if (ART/'lan-truoc.json').is_file():
        prev=read('lan-truoc.json')
        comparison=table(['Lần đo','Số thành viên','Giây','Số lệnh','p95 (ms)','Dưới 500 ms','Kết quả'],[
            [i+1,d.get('members',0),fmt(d['durationMs']/1000,1),fmt(d['play']['n']),fmt(d['play']['p95'],2),
             pct(d['play']['under500'],d['play']['n']),'Đạt' if d['ok'] else 'Dừng sớm' if d['durationMs']<600000 else 'Chưa đạt']
             for i,d in enumerate([*prev,{'play':M['play'],'members':L['members'],'durationMs':L['durationMs'],'ok':L['ok']}]) if d['play']])
        earlier=(
            '<details><summary>Lịch sử đo tải</summary>'
            '<p>Ba lần dừng trên bản kiểm tra riêng. Một lần thiếu 1 tín hiệu, một lần ngắt 7 lượt đọc và một lần có 13 lỗi kiểm tra tín hiệu. '
            'Hai lần sau, MySQL ghi đủ 5.213 và 1.066 lệnh riêng biệt. Bộ đo không tự thử lại.</p>'
            '<div class="screen">'+comparison+
            '<p>Mỗi lần có 100 phiên. Các ghế ngoài số thành viên là khách. Hàng cuối là lần đo đang hiển thị. '
            'Lần đo đầu trên bản cũ thiếu luồng HTTP. Sau đó nhóm điều chỉnh Apache và MySQL. '
            'Đã tái hiện việc mất tín hiệu khi công cụ đóng kết nối sớm, chưa đủ nhật ký để xác định nguyên nhân lần dừng đó. Hạn chờ vẫn là 4,5 giây.</p>'
            '<p>Ở lần lỗi đọc, các dòng có allRead bằng 0 là những lệnh đã lưu nhưng thiếu xác nhận đọc ở tất cả các ghế. '
            'Đã tìm thấy năm nước cờ và hai lần đổ xúc xắc khi đối chiếu lịch sử 58 ván. '
            'Phép thử trên Chrome ngắt kết nối có chủ đích để kiểm tra khả năng đọc lại và chặn tự gửi lại lệnh.</p>'
            '<p>Ở lần dừng sau 74,907 giây, có 1.066 xác nhận lệnh và 1.053 lượt kiểm tra tín hiệu đạt. '
            '13 bàn còn lại gặp lỗi kiểm tra thời gian hoặc trạng thái kết thúc. Không thể tách hai nguyên nhân từ nhật ký này. '
            'Các dòng có confirmed bằng 0 là lệnh đã lưu nhưng chưa qua bước kiểm tra tín hiệu. '
            'Đối soát chỉ kiểm tra việc ghi lệnh. Lần đo sau đã tách riêng thời gian và trạng thái.</p>'
            '<p>Ở lần đo chính, độ trễ lớn nhất của vòng lặp phát tải là '+fmt(L['testLoop']['maxMs'],2)+' ms. '
            'Số đo phản hồi vẫn bao gồm thời gian chờ này.</p></div><p>'+
            ' · '.join(link(p,title) for p,title in [('lan-truoc.json','Các lần đo trước'),('lan-dung.json','Lần thiếu tín hiệu'),
              ('lan-doc.json','Lần lỗi đọc'),('doi-soat-lenh.csv','5.213 lệnh trong MySQL'),('lan-tin-hieu.json','13 lỗi kiểm tra tín hiệu'),
              ('doi-soat-tin-hieu.csv','1.066 lệnh trong MySQL'),('resilience.json','Thử ngắt kết nối')])+
            '</p></details>')
    when=datetime.fromisoformat(L['started'].replace('Z','+00:00')).astimezone(timezone(timedelta(hours=7))).strftime('%d/%m/%Y')
    duration=fmt(L['durationMs']/1000,3)
    m=M['play']
    coverage={
        'chess.php':'Cây nước đi, chiếu hết, hòa, nhập thành, bắt qua đường và phong cấp',
        'games.php':'Luật bài, xúc xắc, tài sản, rút khỏi bàn và 60 ván máy mỗi trò',
        'auth.mjs':'Khách, tài khoản, CSRF, mật khẩu, thông tin cá nhân và giới hạn thử',
        'rooms.mjs':'Tìm có dấu, phân trang, chỗ trống, mời, tranh ghế và ghép nhanh',
        'play.mjs':'Lượt, lệnh lặp, tín hiệu, bài kín, xếp hạng, tự đi và phát lại',
        'renewal.mjs':'Đổi kết nối khi tín hiệu đến muộn, kiểm tra cả nước cuối và kết quả',
        'presence.mjs':'Vào lại, máy thay người, trả ghế và thua khi rớt mạng trong trận hạng',
        'mail.mjs':'Đổi email, liên kết một lần, mời bạn, hủy nhận và thu hồi phiên',
        'community.mjs':'Bạn bè, chat, bình luận, hỗ trợ, xử lý vi phạm và phân quyền',
        'oauth.php':'Mô phỏng Google và Facebook, xác thực, liên kết và gỡ liên kết',
    }
    checktable=table(['Tệp kiểm tra','Nội dung chính','Kết quả'],[
       [escape(c['file']),coverage[c['file']],'Đạt' if c['ok'] else 'Lỗi'] for c in C['checks']])
    loadtitle=('Cả '+fmt(m['n'])+' lệnh đều được xác nhận dưới 500 ms' if m['n']==m['under500']
               else fmt(m['under500'])+' trong '+fmt(m['n'])+' lệnh được xác nhận dưới 500 ms')
    slow=[names[g] for g in names if M['play.'+g]['p95']>=500]
    report=Template((ROOT/'tests'/'report.tpl').read_text('utf-8')).substitute(
        when=when,loadtitle=loadtitle,checktable=checktable,duration=duration,percent=pct(m['under500'],m['n']),total=fmt(m['n']),p95=fmt(m['p95'],2),
        good=good,worst=worst,matches=fmt(read('doi-soat-tai.json')['matches']),slowest=slowest,pagehistory=pagehistory,timings=timings,bygame=bygame,chart=chart(),earlier=earlier,
        bypage=bypage,shots=shots,bots=botrows,live=live,versions=versions,layout=combos,tests=tests,
        threads=L['runtime']['threads'],ram=fmt(L['runtime']['ramGiB'],2),cpu=escape(L['runtime']['cpu']),node=L['runtime']['node'],
        hands=fmt(L['checkedHands']),renew=L['renewals'],samples=len(L['sampleLog']),privacy=plays['sac']['privacyChecks'],syntax=C['syntax'],
        recorded=fmt(sum(x['total'] for x in read('doi-soat-van.json'))),
        slowgames=('Trò có p95 từ 500 ms trở lên gồm '+', '.join(slow)+'.' if slow else 'Cả bốn trò có p95 dưới 500 ms.'),
        extras=sum(s.get('wild',0)+s.get('announce',0) for s in plays['sac']['actions']),
        flows=listing(D['checks']),recover=listing(R['checks']),recovery=fmt(R['recoveryMs']/1000,3),widths=', '.join(map(str,layouts['chrome']['widths'])))
    document('Bao-cao','Kết quả kiểm thử',report,True)
    specification()
    print('Đã đối chiếu',len(cmds),'lệnh,',len(samples),'lượt tải,',combos,'tổ hợp và',len(C['checks']),'nhóm máy chủ.')

def specification():
    # Bảng đối chiếu hiện hành lấy số đo trực tiếp từ hồ sơ sáu trò.
    from verify_round5 import verify,read as read_round
    summary=verify()
    assert summary==read_round('tong-hop')
    start=read_round('tai')['started']
    when=datetime.fromisoformat(start.replace('Z','+00:00')).astimezone(timezone(timedelta(hours=7))).strftime('%d/%m/%Y')
    worst=max(row['max'] for group in read_round('trang')['results'].values() for row in group.values())
    spec=Template((ROOT/'tests'/'specification.tpl').read_text('utf-8')).substitute(
        when=when,good=summary['under3s'],worst=fmt(worst),total=fmt(summary['commands']),p95=fmt(summary['p95ms'],2))
    assert spec.count('<article id="m')==27 and summary['layouts']==768 and summary['api']==19
    assert 'bốn trò cố định' not in spec and 'Sáu trang trò chơi' in spec
    (DOC/'Doi-chieu.html').write_text(spec,encoding='utf-8',newline='\n')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Cần bật assert khi đối chiếu số liệu.')
    if sys.argv[1:]==['--manuals']:
        for file,label,src in [('Bat-dau','Cách chơi','Choi-va-trinh-bay'),('Van-hanh','Cài đặt và vận hành','Van-hanh'),
                                ('API','API và sự kiện','API'),('Kiem-chung','Kiểm chứng lần 5','Kiem-chung')]:
            document(file,label,(DOC/(src+'.md')).read_text('utf-8'))
        specification()
        print('Đã dựng năm tài liệu hiện hành, giữ nguyên báo cáo các lần trước.')
        raise SystemExit(0)
    if '--collect' in sys.argv:collect()
    L=read('tai.json')
    P=read('trang.json')
    C=read('may-chu.json')
    D=read('multiplayer.json')
    R=read('resilience.json')
    M=L['metrics']
    with (ART/'lenh.csv').open(encoding='utf-8',newline='') as f:cmds=list(csv.DictReader(f))
    samples=[json.loads(line) for line in (ART/'luot-tai.jsonl').read_text('utf-8').splitlines()]
    bots={g:read('full-'+g+'-'+engines[g]+'.json') for g in names}
    plays={g:read(f'players-{g}-{n}.json') for g,n in tables.items()}
    layouts={e:read('layout-'+e+'.json') for e in labels}
    combos=sum((d['pages']+d['boards'])*len(d['widths']) for d in layouts.values())
    assert_data()
    render()
