"""Đọc lại trang qua cổng thử. Không mở Internet và không sử dụng hồ sơ thật."""
import json, subprocess, time
from layout import ROOT, URL, ART, sync_playwright
from urllib.parse import urlsplit

def direct(page,timeout=10):
    # Playwright 1.40 có thể trả về sớm khi điều kiện chờ là một Promise.
    # Đọc giá trị đã giải quyết ở từng lần thăm dò, tôn trọng CSP của trang.
    end=time.monotonic()+timeout
    while True:
        ready=page.evaluate("""async()=>{
            const s=(await import('./assets/ui.js')).state
            return s.live===true && s.socket?.connected===true &&
                s.socket.io.engine.readyState==='open' && s.socket.io.engine.transport.name==='websocket'
        }""")
        if ready is True:return True
        left=end-time.monotonic()
        if left<=0:return False
        page.wait_for_timeout(min(50,left*1000))

def run():
    errors=[];reads=[]
    proc=subprocess.Popen(['node','tests/gateway.mjs','--browser'],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        port=int(proc.stdout.readline())
        assert 1024<port<65536
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel='chrome',args=[
                '--host-resolver-rules=MAP 127.0.0.1:8795 127.0.0.1:'+str(port)])
            page=browser.new_page(viewport={'width':390,'height':844},locale='vi-VN',is_mobile=True,has_touch=True)
            page.on('pageerror',lambda e:errors.append(type(e).__name__))
            page.on('response',lambda r:errors.append([r.status,urlsplit(r.url).path]) if r.status>=400 else None)
            page.on('console',lambda m:errors.append(m.type) if m.type=='error' or 'preloaded' in m.text else None)
            for turn in range(2):
                doc=page.goto(URL,wait_until='domcontentloaded')
                assert doc.headers.get('x-banhoi-qa')=='gateway' and doc.headers['cache-control']=='no-store'
                page.wait_for_selector('#home-games .game-card:nth-child(8)')
                assert direct(page),'Kênh WebSocket chưa sẵn sàng sau 10 giây'
                page.evaluate('document.fonts.ready')
                page.wait_for_selector('#tableau[data-stage=ready]',timeout=16000)
                page.locator('img').evaluate_all('(els)=>Promise.all(els.map(e=>e.decode()))')
                data=page.evaluate("""async()=>{
                   const map=JSON.parse(document.querySelector('script[type=importmap]').textContent).imports;
                   const a=await import('./assets/ui.js'),b=await import(map['./assets/ui.js']);
                   const files=performance.getEntriesByType('resource');
                   const socket=a.state.socket
                   const art=JSON.parse(document.querySelector('#landing-style').dataset.art)
                   const expected=['poster',...a.state.games.map(g=>g.slug)]
                   if(!document.querySelector('#home-rooms .room-line'))expected.push('lobby')
                   if(!document.querySelector('#home-rank .rank-line'))expected.push('trophy')
                   return {same:a.state===b.state && a.state.games.length===8,
                     live:a.state.live && socket?.connected && socket.io.engine.readyState==='open',
                     transport:socket?.io.engine.transport.name,
                     art:expected.map(key=>new URL(art[key],document.baseURI).pathname),
                     requests:files.map(r=>[new URL(r.name).pathname,r.transferSize,r.decodedBodySize]),
                     api:files.filter(r=>r.name.includes('api.php')).map(r=>new URL(r.name).searchParams.get('op')),
                     bytes:files.reduce((sum,r)=>sum+r.transferSize,0)}
                }""")
                assert data['same'] and data['api']==['boot']
                assert data['live'] is True and data['transport']=='websocket'
                names=[r[0] for r in data['requests']]
                assert names.count('/assets/ui.js')==names.count('/assets/ban-hoi.webp')==names.count('/lib/tableau.js')==1,names
                # Hai hình phòng trống và bảng hạng trống chỉ xuất hiện khi chưa có dữ liệu.
                assert len(set(data['art']))==len(data['art']) and 9<=len(data['art'])<=11
                assert sorted(n for n in names if n.endswith('.webp'))==sorted(data['art'])
                assert '/assets/hero.svg' not in names
                assert all(names.count(n)==1 for n in names if n.endswith(('.js','.css','.woff2','.webp')))
                cached=[n for n,size,body in data['requests'] if size==0 and body>0]
                assert '/api.php' not in cached
                if turn:
                    assert len(cached)>=35 and data['bytes']<reads[0]['bytes']*.2
                    assert all(n in cached for n in names if n.endswith(('.js','.css','.woff2','.webp')))
                data['cached']=len(cached)
                print('Lượt',turn+1,'·',data['bytes'],'byte,',len(cached),'tài nguyên từ bộ nhớ đệm',flush=True)
                reads.append(data)
                page.goto('about:blank')
            browser.close()
    finally:
        proc.stdin.close()
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=6)
        assert proc.returncode==0,proc.returncode
    assert not errors,errors
    (ART/'gateway-cache.json').write_text(json.dumps(reads,indent=2),'utf8')
if __name__=='__main__':run()
