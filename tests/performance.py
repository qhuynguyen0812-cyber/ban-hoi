"""Tải từ đầu trong từng ngữ cảnh Chrome độc lập. Chỉ dùng dữ liệu QA."""
import json, math, statistics, sys, time
from urllib.parse import urlsplit
from datetime import datetime, timezone
from layout import ROOT, URL, launch, sync_playwright

RUNS = 2 if '--smoke' in sys.argv else 30
NETWORK = dict(offline=False, latency=50, downloadThroughput=1_250_000, uploadThroughput=250_000)
ROUTES = {
    'home':'#home-games .game-card:nth-child(4)', 'games':'.gamegrid .game-card:nth-child(4)',
    'rooms':'#main section.panel .room-line','ranking':'.ranking','game/chess':'.detail-head',
    'lobby':'.waiting-panel',
}
DEVICES = {'desktop':(1366,768), 'mobile':(390,844)}
ART = ROOT/'output/performance'
ART.mkdir(parents=True,exist_ok=True)
START = datetime.now(timezone.utc)
prefix = ('smoke-' if RUNS<30 else 'full-')+START.strftime('%Y%m%dT%H%M%SZ')
folder = ART/prefix
folder.mkdir()
samples = []
errors = []

def get(api,op):
    r=api.get(URL+'api.php?op='+op)
    assert r.ok,(op,r.status)
    return r.json()['data']

def post(api,csrf,op,data):
    r=api.post(URL+'api.php?op='+op,data=data,headers={'X-CSRF':csrf,'Origin':URL.rstrip('/')})
    assert r.ok,(op,r.status)
    return r.json()['data']

def measure(browser,device,route,iteration,rid,cookies):
    w,h=DEVICES[device]
    ctx=browser.new_context(viewport={'width':w,'height':h},locale='vi-VN',
        is_mobile=device=='mobile',has_touch=device=='mobile',device_scale_factor=2 if device=='mobile' else 1,
        reduced_motion='no-preference', service_workers='block')
    stage='context'
    waiting={}
    started=time.monotonic()
    def mark(request):
        # Bỏ chuỗi truy vấn và mã phòng. Chỉ cần biết tài nguyên nào còn đang tải.
        path=urlsplit(request.url).path
        waiting[request]=(path if request.url.startswith(URL) else 'external')
    def done(request):
        waiting.pop(request,None)
    try:
        if route=='lobby':ctx.add_cookies(cookies)
        p=ctx.new_page()
        p.set_default_timeout(12000)
        p.on('request',mark)
        p.on('requestfinished',done)
        p.on('requestfailed',done)
        p.on('pageerror',lambda err:errors.append([device,route,iteration,str(err)[:100]]))
        p.on('response',lambda r:errors.append([device,route,iteration,r.status,r.url.split('?')[0]]) if r.status>=400 else None)
        cdp=ctx.new_cdp_session(p)
        cdp.send('Network.enable')
        cdp.send('Network.setCacheDisabled',{'cacheDisabled':True})
        cdp.send('Network.emulateNetworkConditions',NETWORK)
        stage='navigation'
        started=time.monotonic()
        p.goto(URL+'#'+('room/'+str(rid) if route=='lobby' else route),wait_until='domcontentloaded')
        stage='content'
        p.locator(ROUTES[route]).first.wait_for(state='visible')
        stage='socket'
        if route=='lobby':p.locator('.connection.ok').first.wait_for()
        stage='render'
        info=p.evaluate("""async()=>{
          const content=performance.now()
          await Promise.all([...document.images].map(i=>i.decode()))
          await document.fonts.ready
          await new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(ok)))
          const nav=performance.getEntriesByType('navigation')[0]
          const resources=performance.getEntriesByType('resource')
          const rendered=Math.round(performance.now())
          // Chỉ lưu mốc kết thúc từng loại tài nguyên, không ghi URL chứa tham số.
          const end=predicate=>Math.round(Math.max(0,...resources.filter(predicate).map(r=>r.responseEnd)))
          return {ms:rendered, contentMs:Math.round(content),
            apiEndMs:end(r=>new URL(r.name).pathname.endsWith('/api.php')),
            scriptEndMs:end(r=>r.initiatorType==='script'),
            fontEndMs:end(r=>r.name.endsWith('.woff2')),
            ttfb:Math.round(nav.responseStart),dom:Math.round(nav.domContentLoadedEventEnd),
            fcp:Math.round(performance.getEntriesByName('first-contentful-paint')[0]?.startTime||0),
            transferred:resources.reduce((s,r)=>s+r.transferSize,nav.transferSize),
            resources:resources.length,overflow:Math.max(0,document.documentElement.scrollWidth-document.documentElement.clientWidth)}
        }""")
        if info['overflow']>0:errors.append([device,route,iteration,'overflow',info['overflow']])
        return {'device':device,'page':route,'trial':iteration,**info}
    except Exception as exc:
        errors.append([device,route,iteration,type(exc).__name__,stage,
            round(1000*(time.monotonic()-started)),sorted(waiting.values())])
        raise
    finally:
        ctx.close()

def stats(dev,route):
    ms=sorted(x['ms'] for x in samples if x['device']==dev and x['page']==route)
    if not ms:return {'ok':False,'count':0}
    p95=ms[math.ceil(len(ms)*.95)-1]
    return {'count':len(ms),'p50':statistics.median(ms),'p95':p95,'max':max(ms),
            'under3000':sum(x<3000 for x in ms),'ok':len(ms)==RUNS and p95<3000}

with sync_playwright() as pw:
    b=launch(pw,'chrome')
    version=b.version
    api=pw.request.new_context()
    csrf=get(api,'boot')['csrf']
    u=post(api,csrf,'guest',{'name':'Thử tốc độ'})
    room=post(api,csrf,'quick',{'game':'sac','capacity':6,'seconds':120})
    check=api.get(URL+'api.php?op=room&id='+str(room['id'])).json()['data']
    assert check['host_id']==u['id'] and len(check['seats'])==1
    cookies=api.storage_state()['cookies']
    print(folder.name,version,flush=True)
    try:
        with (folder/'trials.jsonl').open('w',encoding='utf-8') as log:
            for trial in range(1,RUNS+1):
                # Giới hạn một tiến trình Chrome ở 60 ngữ cảnh. Vẫn đo riêng từng lần
                # mở trang, giữ đủ mọi mẫu và không chạy bù khi một lượt quá hạn.
                if trial>1 and (trial-1)%5==0:
                    b.close()
                    b=launch(pw,'chrome')
                    assert b.version==version
                for dev in DEVICES:
                    get(api,'pulse')
                    for route in ROUTES:
                        sample=measure(b,dev,route,trial,room['id'],cookies)
                        samples.append(sample)
                        print(json.dumps(sample),file=log,flush=True)
                if trial==1 or trial%5==0:
                    print('Lần',trial,'Số mẫu',len(samples),'Lâu nhất',max(s['ms'] for s in samples),'ms',flush=True)
    finally:
        post(api,csrf,'close',room)
        api.dispose()
        b.close()
        results={d:{r:stats(d,r) for r in ROUTES} for d in DEVICES}
        ok=not errors and all(s['ok'] for dd in results.values() for s in dd.values())
        report={'ok':ok,'started':START.isoformat(),'ended':datetime.now(timezone.utc).isoformat(),
              'smoke':RUNS<30,'target':URL,'browser':'Chrome '+version,'network':NETWORK,
              'contextsPerBrowser':60,'timeoutMs':12000,
              'cache':False,'cpuThrottle':False,'viewports':DEVICES,'samples':len(samples),
              'definition':'navigationStart đến sau khi có nội dung, ảnh giải mã, font sẵn sàng và 2 khung hình. Phòng chờ cần kết nối Socket.IO.',
              'results':results,'errors':errors}
        (folder/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print('Đạt',ok,'Lỗi',errors[:2],results)
    # Giữ nguyên ngoại lệ gốc nếu lượt đo bị gián đoạn.
    assert ok
