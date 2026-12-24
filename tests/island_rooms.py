"""Mời vào bàn riêng, xem trên điện thoại và đối chiếu phát lại ở QA."""
import collections, json, secrets
from layout import URL, ART, launch, sync_playwright, view
from multiplayer import login, action, fill, submitted, click, expect, say
from full_games import read, act


def ticket(host, player, observer=False):
    action(host,'invite')
    expect(host.locator('[data-action=invite-link]')).to_have_attribute('data-watch',str(int(observer)))
    action(host,'invite-link')
    url=host.locator('#modal input[name=url]').input_value()
    assert url.startswith(URL+'?room=') and ('/watch/' in url)==observer
    host.keyboard.press('Escape')
    player.goto(url)
    player.wait_for_selector('[data-form=join]')
    assert not player.locator('input[name=pin]').count()
    if observer:expect(player.locator('[name=watch]')).to_have_attribute('type','hidden')
    fill(player,'name','Khán giả' if observer else 'Hải')
    submitted(player,'join')
    player.wait_for_selector('.waiting-panel')


def run(slug):
    sky=slug=='cau-may'
    key,val=('wind','3') if sky else ('voyages','6')
    count=34 if sky else 12
    errors=[]
    with sync_playwright() as pw:
        browsers=[launch(pw,n) for n in ['chrome','msedge','firefox']]
        pages=[]
        for br,width in zip(browsers,[1366,320,768]):
            p=br.new_page(viewport={'width':width,'height':820},locale='vi-VN',has_touch=width<=400)
            p.set_default_timeout(12000)
            p.on('pageerror',lambda exc:errors.append(type(exc).__name__))
            p.on('response',lambda r:errors.append(r.status) if r.status>=500 else None)
            pages.append(p)
        host,peer,watch=pages
        try:
            login(host,'daoq'+secrets.token_hex(4),secrets.token_hex(12),True)
            host.goto(URL+'#game/'+slug)
            pdf=host.locator('.prose a[href*="ban-choi.pdf"]')
            if not pdf.count():pdf=host.locator('a[href*="ban-choi.pdf"]')
            expect(pdf).to_have_attribute('href','assets/ban-choi.pdf#page='+('1' if sky else '2'))
            data=host.request.get(URL+'assets/ban-choi.pdf')
            assert data.status==200 and data.body().startswith(b'%PDF-')
            action(host,'create')
            host.locator('#modal [name=game]').select_option(slug)
            host.locator('#modal [name=capacity]').select_option('2')
            host.locator(f'#modal [name={key}]').select_option(val)
            host.locator('#modal [name=access]').select_option('invite')
            fill(host,'pin','053180')
            host.locator('#modal [name=seconds]').select_option('90')
            submitted(host,'room-options')
            host.wait_for_selector('.waiting-panel')
            room=int(host.url.split('/')[-1])
            ticket(host,peer)
            expect(host.locator('.table-heading [data-action=invite]')).to_contain_text('Mời xem')
            ticket(host,watch,True)
            assert not watch.locator('.message-form,[data-action=ready],[data-action=start]').count()
            action(peer,'ready')
            host.locator('[data-action=start]:enabled').wait_for()
            action(host,'start')
            for p in pages:
                p.wait_for_selector('.play-panel.'+slug)
                p.wait_for_selector('.connection.ok')
            m=read(host,room)
            mid=m['id']
            assert (m['state']['wind']==[3,3] if sky else m['state']['limit']==6)
            action(peer,'rules')
            expect(peer.locator('#modal[open] .prose')).to_contain_text('4 cờ' if sky else 'ba màu')
            expect(peer.locator('#modal[open] a[href*="ban-choi.pdf"]')).to_have_attribute('href','assets/ban-choi.pdf#page='+('1' if sky else '2'))
            peer.keyboard.press('Escape')
            if sky:
                host.locator('.sky-tile[data-cell="1"]').focus()
                host.keyboard.press('ArrowRight')
                expect(host.locator('.sky-tile:focus')).to_have_attribute('data-cell','2')
                expect(host.locator('.route-origin')).to_have_attribute('data-cell','0')
                host.keyboard.press('ArrowLeft')
                expect(host.locator('.sky-tile:focus')).to_have_attribute('data-cell','1')
            else:
                host.locator('.reef-0').focus()
                host.keyboard.press('ArrowRight')
                expect(host.locator('.reef:focus')).to_have_attribute('data-reef','1')
                expect(host.locator('.reef:focus')).to_have_attribute('title','Trên thuyền sẽ có 4 điểm · Gieo 1–3 gặp xoáy')
            action(peer,'to-chat')
            say(peer,'Bắt đầu nhé!')
            for p in (watch,host):expect(p.locator('#messages')).to_contain_text('Bắt đầu nhé!')
            action(peer,'to-board')
            counters=[collections.Counter() for _ in range(2)]
            for i in range(count):
                assert m and m['version']==i
                turn=m['state']['turn']
                for ix,p in enumerate(pages):
                    if i==3 and ix in [1,2]:p.reload()
                    p.wait_for_selector(f'.board-label[data-version="{i}"]')
                    assert bool(p.locator('.sky-tile:enabled,.reef:enabled').count())==(ix==turn)
                    if ix==2:assert not p.locator('[data-type=resign],[data-type=bank],.message-form').count()
                    if i==3:
                        expect(p.locator('#messages')).to_contain_text('Bắt đầu nhé!')
                        info=view(p,'.play-panel',p.viewport_size['width'],820,f'private-{slug}-{ix}')
                        assert not any(v for k,v in info.items() if k!='board'),info
                spectator=read(watch,room)
                assert spectator['me'] is None and m['state']==spectator['state']
                actual=read(pages[turn],room)
                command=act(pages[turn],slug,actual,counters[turn])
                counters[turn][command]+=1
                host.locator(f'.board-label:not([data-version="{i}"]), #modal[open] .final-box').first.wait_for()
                m=read(host,room)
            assert m is None
            for ix,p in enumerate(pages):
                p.wait_for_selector('#modal[open] .final-box')
                expect(p.locator('#modal a[href^="#replay/"]')).to_have_count(int(ix!=2))
                p.keyboard.press('Escape')
                p.wait_for_selector('.waiting-panel')
            action(host,'close-room')
            click(host,'#confirm-ok')
            for p in pages:p.wait_for_url('**/#rooms')
            peer.goto(URL+f'#replay/{mid}')
            peer.wait_for_selector('#time-control')
            click(peer,'[data-action=seek][title="Cuối ván"]')
            peer.wait_for_selector(f'.board-label[data-version="{count}"]')
            assert not peer.locator('.sky-tile:enabled,.reef:enabled,[data-type=bank]').count()
            assert not errors,errors
            result=dict(slug=slug,rules={key:int(val)},commands=count,watchChecks=count,chat=True,replay=True,
                        reload=True,pdf=True,match=mid,errors=errors)
            (ART/f'private-{slug}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
            print('Đạt',result,flush=True)
        except Exception:
            for ix,p in enumerate(pages):
                if not p.locator('#modal input[name=url],[name=token]').count():
                    p.screenshot(path=str(ART/f'private-error-{slug}-{ix}.png'),animations='disabled')
            raise
        finally:
            for br in browsers:br.close()


if __name__=='__main__':
    for game in ('cau-may','dao-ngoc'):run(game)
