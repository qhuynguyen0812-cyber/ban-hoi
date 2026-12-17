"""Chơi trọn ván qua các trình duyệt độc lập. Không dùng ghế máy hay can thiệp dữ liệu."""
from layout import URL, ART, launch, view, sync_playwright
from multiplayer import action, fill, click, submitted
from full_games import act, read
import collections, json, sys, time

PLAYERS = [('chrome',1366,'Trúc'),('webkit',390,'Sơn'),('firefox',820,'Chi'),
           ('msedge',412,'Nam'),('firefox',360,'An'),('chrome',1280,'Mai')]

def run(game,count):
    with sync_playwright() as pw:
        issues=[]
        browsers={}
        pages=[]
        started=time.monotonic()
        label='players-'+game+'-'+str(count)
        counts=[collections.Counter() for _ in range(count)]
        privacy=0
        checks=0
        try:
            for i,(engine,width,name) in enumerate(PLAYERS[:count]):
                if engine not in browsers:browsers[engine]=launch(pw,engine)
                ctx=browsers[engine].new_context(viewport={'width':width,'height':844 if width<650 else 900},locale='vi-VN',
                    color_scheme='light' if i%2==0 else 'dark',has_touch=width<650)
                p=ctx.new_page()
                p.set_default_timeout(11000)
                p.on('pageerror',lambda e,i=i:issues.append([i,str(e)]))
                def response(r,i=i):
                    if r.status<400 or (r.status in (403,404) and 'op=room&' in r.url):return
                    issues.append([i,r.status,r.url.split('?')[0]])
                p.on('response',response)
                pages.append(p)
                if i==0:
                    p.goto(URL)
                    click(p,'#home-games [data-game="'+game+'"]')
                    click(p,'[name=mode][value=quick]')
                    p.locator('#modal select[name=capacity]').select_option(str(count))
                    fill(p,'name',name)
                    submitted(p,'play-options')
                    p.wait_for_selector('.waiting-panel')
                    code=p.locator('.code').first.inner_text().strip()
                    room=int(p.url.split('/')[-1])
                else:
                    p.goto(URL+'#rooms')
                    action(p,'code')
                    fill(p,'name',name)
                    fill(p,'code',code)
                    submitted(p,'join')
                    p.wait_for_selector('.waiting-panel')
                    action(p,'ready')
                    p.locator('[data-action=ready].soft').wait_for()
                p.wait_for_selector('.connection.ok')
            host=pages[0]
            host.locator('[data-action=start]:enabled').wait_for()
            action(host,'start')
            for page in pages:page.locator('.play-panel.'+game).wait_for()
            current=read(host,room)
            mid=current['id']
            assert len(current['people'])==count and len({p['user_id'] for p in current['people']})==count
            assert all(p['user_id'] and p['controller']=='human' for p in current['people'])
            last=-1
            while current:
                assert current['version']==last+1 and last<3600
                last=current['version']
                assert not current['log'] or current['log'][0]['source']=='player'
                seat=current['state']['turn']
                player=pages[seat]
                for i,page in enumerate(pages):
                    page.locator('.board-label[data-version="'+str(last)+'"]').wait_for()
                    assert page.locator('.turn-label.mine').count()==int(seat==i)
                    if game=='sac':
                        m=read(page,room)
                        assert m['me']==i and m['version']==last
                        state=m['state']
                        assert not any(k in state for k in ('hands','deck','discard'))
                        assert state['counts']==current['state']['counts']
                        assert len(state['hand'])==state['counts'][i]==page.locator('.hand button').count()
                        assert i==seat or not state['legal']
                        privacy+=1
                    checks+=1
                if last in [0,12]:
                    for idx in [0,1]:
                        p=pages[idx]
                        tv=view(p,'.play-panel',p.viewport_size['width'],p.viewport_size['height'],label+'-'+str(idx)+'-'+str(last))
                        if tv['overflow'] or tv['broken'] or tv['clipped']:issues.append([idx,last,tv])
                m=read(player,room) if seat else current
                cmd=act(player,game,m,counts[seat])
                counts[seat][cmd]+=1
                host.locator('.board-label:not([data-version="'+str(last)+'"]),#modal[open] .final-box,.notice.bad').first.wait_for()
                assert not host.locator('.notice.bad').count(),host.locator('.notice.bad').all_inner_texts()
                current=read(host,room)
                if (last+1)%30==0:print(game,last+1,'lệnh',flush=True)
            results=[]
            for i,page in enumerate(pages):
                page.wait_for_selector('#modal[open] .final-box')
                if i==1:page.screenshot(path=str(ART/(label+'-result.png')),animations='disabled')
                final=page.request.get(URL+f'api.php?op=replay&id={mid}&seq={last+1}').json()['data']
                assert final['state']=='finished' and final['version']==last+1 and final['me']==i
                assert all(t['controller']=='human' for t in final['people'])
                assert all(x not in final['reason'] for x in ['Đầu hàng','Mất kết nối','Quản trị viên'])
                assert all(x['source']=='player' for x in final['log'])
                results.append(final['people'][i]['outcome'])
                if game=='sac':assert 'hands' not in final['snapshot'] and 'deck' not in final['snapshot']
                if game=='ludo':assert 4 in final['snapshot']['score']
                page.keyboard.press('Escape')
                page.wait_for_selector('.waiting-panel')
            action(host,'close-room')
            click(host,'#confirm-ok')
            for page in pages:page.wait_for_url('**/#rooms')
            report={'game':game,'size':count,'match':mid,'commands':last+1,'actions':counts,'outcomes':results,
                'reason':final['reason'],'versions':{key:b.version for key,b in browsers.items()},
                'widths':[w for _,w,_ in PLAYERS[:count]],'privacyChecks':privacy,'syncChecks':checks,
                'seconds':round(time.monotonic()-started,2),'issues':issues}
            print(report,flush=True)
            (ART/(label+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
            assert not issues
        except Exception:
            print('Chưa đạt',label,counts,issues[:3],flush=True)
            for i,page in enumerate(pages):
                print(i,page.locator('.notice.bad,.form-error').all_inner_texts()[:3])
                page.screenshot(path=str(ART/(label+'-error-'+str(i)+'.png')),animations='disabled')
            raise
        finally:
            for browser in browsers.values():browser.close()
if __name__=='__main__':
    run(sys.argv[1],int(sys.argv[2]))
