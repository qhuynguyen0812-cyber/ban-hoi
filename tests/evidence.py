"""Kết xuất tài liệu HTML và kiểm tra lại số liệu thô. Chỉ nhận tên tệp đã liệt kê."""
from pathlib import Path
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
    for p,name in [(load/'report.json','tai.json'),(load/'commands.csv','lenh.csv'),(perf/'report.json','trang.json'),(perf/'trials.jsonl','luot-tai.jsonl'),(checks/'report.json','may-chu.json')]:
        copy_public(p,name)
    for f in ['multiplayer','resilience',*['layout-'+e for e in labels],
              *['full-'+g+'-'+engines[g] for g in names],*['players-'+g+'-'+str(n) for g,n in tables.items()]]:
        copy_public(OUT/'playwright'/(f+'.json'))
    for game,source in photos.items():
        copy_public(OUT/'playwright'/(source+'.png'),game+'.png')
    # Giữ dấu vết ở mốc trước tối ưu mà không đưa nhật ký nội bộ vào tài liệu.
    first=OUT/'load/full-2026-12-17T01-44-01-345Z/report.json'
    fixed=OUT/'load/full-2026-12-17T02-57-49-039Z/report.json'
    if first.is_file() and fixed.is_file():
        records=[]
        earlier=sorted(p/'report.json' for p in (OUT/'load').glob('full-*') if fixed.parent<p<load and (p/'report.json').is_file())
        for source in [first,fixed,*earlier]:
            d=json.loads(source.read_text('utf-8'))
            records.append({k:d[k] for k in ('started','stopped','durationMs','minimum','seats','ok')}|{
                'members':d.get('members',0),'play':d['metrics'].get('play'),'failed':bool(d['errors'])})
        (ART/'lan-truoc.json').write_text(json.dumps(records,indent=2)+'\n','utf-8')

def fmt(v,d=0):
    return f'{v:,.{d}f}'.replace(',','_').replace('.',',').replace('_','.')

def pct(v,n):
    return '100%' if v==n else fmt(100*v/n,2)+'%'

def q95(values):
    return sorted(values)[math.ceil(.95*len(values))-1]

def assert_data():
    assert L['ok'] and L['minimum']==L['seats']==100 and L['members']==10 and L['guests']==90
    assert L['durationMs']>=600000 and len(L['tables'])==35 and not L['errors'] and L['renewals']==10
    assert len(L['sampleLog'])>=570 and min(r[1] for r in L['sampleLog'])==100
    assert sum(t['actions'] for t in L['tables'])==len(cmds)
    assert len({(r['match'],r['version']) for r in cmds})==len(cmds)
    for key,col in [('play','ackMs'),('lastSignal','signalMs'),('everyoneRead','allReadMs')]:
        values=[float(row[col]) for row in cmds]
        metric=M[key]
        assert len(values)==metric['n'] and abs(q95(values)-metric['p95'])<.011
        assert abs(max(values)-metric['max'])<.011 and sum(v<500 for v in values)==metric['under500']
    for idx,t in enumerate(L['tables']):
        rows=[r for r in cmds if int(r['table'])==idx]
        assert len(rows)==t['actions'] and len(rows)>0
        assert len(set(r['match'] for r in rows)) in (t['completed'],t['completed']+1)
    for g in names:
        game_times=[float(r['ackMs']) for r in cmds if L['tables'][int(r['table'])]['game']==g]
        assert len(game_times)==M['play.'+g]['n'] and abs(q95(game_times)-M['play.'+g]['p95'])<.011
    assert M['play']['under500']>=.95*len(cmds)
    assert P['ok'] and P['samples']==len(samples)==360 and not P['errors']
    assert P['network']['latency']==50 and P['network']['downloadThroughput']==1250000 and not P['cache']
    assert P['network']['uploadThroughput']==250000 and not P['cpuThrottle']
    assert P['viewports']=={'desktop':[1366,768],'mobile':[390,844]}
    assert all(s['ms']>0 and not s['overflow'] for s in samples)
    for device,groups in P['results'].items():
        for page,meta in groups.items():
            rows=[s for s in samples if s['device']==device and s['page']==page]
            assert set(s['trial'] for s in rows)==set(range(1,31))
            times=[s['ms'] for s in rows]
            assert meta['count']==len(times)==30 and meta['p95']==q95(times)<3000
            assert statistics.median(times)==meta['p50'] and max(times)==meta['max']
    assert C['ok'] and C['mail']=='preview' and all(c['ok'] for c in C['checks'])
    assert len(C['checks'])==9 and all(not x['issues'] for x in [D,R,*bots.values(),*plays.values(),*layouts.values()])
    assert not R['externalRequests'] and len(D['checks'])>=8 and len(R['checks'])>=5
    for g,p in plays.items():
        assert p['size']==tables[g] and p['commands']*p['size']==p['syncChecks']
    assert plays['sac']['privacyChecks']==plays['sac']['syncChecks']
    assert all(x['commands']>0 and x['reason'] and x['result'] in ('loss','draw','win') for x in bots.values())
    assert all(x['widths']==layouts['chrome']['widths'] and x['pages']==8 and x['boards']==4 for x in layouts.values())
    assert combos==576

def document(file,title,body,report=False):
    nav=[('Bat-dau','Cách chơi'),('Bao-cao','Kiểm thử'),('Van-hanh','Cài đặt'),('API','API')]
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
    for file,label,src in [('Bat-dau','Cách chơi','Choi-va-trinh-bay'),('Van-hanh','Cài đặt và vận hành','Van-hanh'),('API','API và sự kiện','API')]:
        document(file,label,(DOC/(src+'.md')).read_text('utf-8'))
    good=sum(s['ms']<3000 for s in samples)
    worst=max(s['ms'] for s in samples)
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
             pct(d['play']['under500'],d['play']['n']),'Đạt' if d['ok'] else 'Dừng sớm']
             for i,d in enumerate([*prev,{'play':M['play'],'members':L['members'],'durationMs':L['durationMs'],'ok':L['ok']}]) if d['play']])
        earlier='<details><summary>Đợt thử ban đầu gặp lỗi gì?</summary><p>Đợt đầu dừng sau '+fmt(prev[0]['durationMs']/1000,1)+' giây do thiếu luồng xử lý HTTP. Sau khi tăng Apache từ 140 lên 256 luồng, điều chỉnh KeepAlive, đặt MySQL ở 280 kết nối và tái sử dụng kết nối PHP, lượt đo toàn khách chạy đủ 10 phút với p95 '+fmt(prev[1]['play']['p95'],2)+' ms. Kết quả trên là lần đo hỗn hợp trên bản bàn giao.</p><div class="screen">'+comparison+'<p>Mỗi lần có 100 phiên. Các ghế còn lại là khách. Hàng cuối là lần đo đang hiển thị trên trang.</p></div><p>'+link('lan-truoc.json','Dữ liệu tóm tắt những lần đo trước')+'</p></details>'
    when=datetime.fromisoformat(L['started'].replace('Z','+00:00')).astimezone(timezone(timedelta(hours=7))).strftime('%d/%m/%Y')
    duration=fmt(L['durationMs']/1000,3)
    m=M['play']
    coverage={
        'chess.php':'Cây nước đi, chiếu hết, hòa, nhập thành, bắt qua đường và phong cấp',
        'games.php':'Luật bài, xúc xắc, tài sản, rút khỏi bàn và 60 ván máy mỗi trò',
        'auth.mjs':'Khách, tài khoản, CSRF, mật khẩu, thông tin cá nhân và giới hạn thử',
        'rooms.mjs':'Tranh ghế cuối, mã phòng, lời mời, khán giả và ghép đồng thời',
        'play.mjs':'Lượt, lệnh lặp, tín hiệu, bài kín, xếp hạng, tự đi và phát lại',
        'presence.mjs':'Vào lại, máy thay người, trả ghế và thua khi rớt mạng trong trận hạng',
        'mail.mjs':'Đổi email, liên kết một lần, mời bạn, hủy nhận và thu hồi phiên',
        'community.mjs':'Bạn bè, chat, bình luận, hỗ trợ, xử lý vi phạm và phân quyền',
        'oauth.php':'Mô phỏng Google và Facebook, xác thực, liên kết và gỡ liên kết',
    }
    checktable=table(['Tệp kiểm tra','Nội dung chính','Kết quả'],[
       [escape(c['file']),coverage[c['file']],'Đạt' if c['ok'] else 'Lỗi'] for c in C['checks']])
    loadtitle=('Cả '+fmt(m['n'])+' lệnh đều được xác nhận dưới 500 ms' if m['n']==m['under500']
               else fmt(m['under500'])+' trong '+fmt(m['n'])+' lệnh được xác nhận dưới 500 ms')
    report=Template((ROOT/'tests'/'report.tpl').read_text('utf-8')).substitute(
        when=when,loadtitle=loadtitle,checktable=checktable,duration=duration,percent=pct(m['under500'],m['n']),total=fmt(m['n']),p95=fmt(m['p95'],2),
        good=good,worst=worst,slowest=slowest,timings=timings,bygame=bygame,chart=chart(),earlier=earlier,
        bypage=bypage,shots=shots,bots=botrows,live=live,versions=versions,layout=combos,tests=tests,
        threads=L['runtime']['threads'],ram=fmt(L['runtime']['ramGiB'],2),cpu=escape(L['runtime']['cpu']),node=L['runtime']['node'],
        hands=fmt(L['checkedHands']),renew=L['renewals'],samples=len(L['sampleLog']),privacy=plays['sac']['privacyChecks'],syntax=C['syntax'],
        flows=listing(D['checks']),recover=listing(R['checks']),recovery=fmt(R['recoveryMs']/1000,3),widths=', '.join(map(str,layouts['chrome']['widths'])))
    document('Bao-cao','Kết quả kiểm thử',report,True)
    print('Đã đối chiếu',len(cmds),'lệnh,',len(samples),'lượt tải,',combos,'tổ hợp và',len(C['checks']),'nhóm máy chủ.')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Cần bật assert khi đối chiếu số liệu.')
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
