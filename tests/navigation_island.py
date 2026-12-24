"""Đảo Ngọc. Để lượt máy thực sự tới sau khi bắt đầu tải và trước khi tháo trang cũ."""
import sys,time
from playwright.sync_api import expect,sync_playwright
from browser_log import Journal
from touch import target,ART
from navigation_poll import OBSERVE

def run(profile,engine,rounds=3):
    base=target(profile,engine)
    assert 1<=rounds<=20
    with sync_playwright() as pw:
        br=pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(channel='chrome')
        log=Journal(ART/f'navigation-island-{engine}.json',profile,engine,br.version)
        try:
            for n in range(rounds):
                p=br.new_page(locale='vi-VN',viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
                p.set_default_timeout(14000)
                log.watch(p,'dao-ngoc',base)
                p.add_init_script(OBSERVE)
                marks=[]
                moves=[]
                def note(m):
                    if m.text.startswith('bh-test ') and m.text[8:] in ('leaving','tick','room','pulse','messages','other','hide','match','show'):
                        marks.append(m.text[8:])
                def delay(r):
                    assert r.request.is_navigation_request() and r.request.method=='GET'
                    time.sleep(2.1)
                    r.continue_()
                p.on('console',note)
                p.on('request',lambda r:moves.append(1) if r.method=='POST' and r.url==base+'api.php?op=play' else None)
                p.goto(base)
                p.locator('#home-games button[data-game=dao-ngoc]').tap()
                p.locator('[data-form=play-options] [type=submit]').tap()
                p.wait_for_selector('.connection.ok')
                p.wait_for_selector('.turn-label.mine')
                match=p.locator('.board-label').get_attribute('data-match')
                p.locator('.message-form input').fill('Chờ về bến')
                p.locator('.message-form button').tap()
                expect(p.locator('#messages .own p')).to_have_text('Chờ về bến')
                log.step='bot-reload-'+str(n+1)
                p.route(base,delay,times=1)
                p.locator('.reef[data-reef="0"]:enabled').tap()
                p.wait_for_selector('.board-label[data-version="1"]')
                p.evaluate("""async()=>{
                    const {state}=await import('./assets/ui.js')
                    state.socket.on('match',()=>console.debug('bh-test match'))
                }""")
                p.wait_for_timeout(250)
                marks.clear()
                p.reload()
                p.wait_for_selector('.connection.ok')
                p.wait_for_selector('.board-label[data-version="2"]')
                expect(p.locator('.board-label')).to_have_attribute('data-match',match)
                expect(p.locator('#messages .own p')).to_have_text('Chờ về bến')
                expect(p.locator('.dock')).to_contain_text('Cất 2 điểm')
                assert len(moves)==1
                assert 'leaving' in marks and 'show' in marks and 'match' in marks,marks
                assert marks.index('leaving')<marks.index('match')<marks.index('show'),marks
                if engine=='webkit':
                    assert marks.index('match')<marks.index('hide')
                    if {'pulse','room','messages','other'}.intersection(marks):log.issue('late-read')
                print(engine,log.step,marks,flush=True)
                p.locator('.dock:enabled').tap()
                p.wait_for_selector('.board-label[data-version="4"]')
                expect(p.locator('.dock')).to_be_disabled()
                p.locator('button[data-type=resign]').tap()
                p.locator('#confirm-ok').tap()
                p.wait_for_selector('#modal[open] .final-box')
                p.locator('#modal[open] [data-action=dismiss]').first.tap()
                p.wait_for_selector('.waiting-panel')
                data=p.request.get(base+'api.php?op=replay&id='+match+'&seq=5').json()['data']
                assert data['version']==len(data['log'])==5 and len(moves)==3
                p.locator('[data-action=close-room]').tap()
                p.locator('#confirm-ok').tap()
                p.wait_for_url('**/#rooms')
                p.wait_for_selector('form.filters')
                p.close()
                log.data['checks'].append(dict(step=log.step,posts=len(moves),events=list(marks),sameMatch=True,
                                             chat=True,version=2,docked=True,replay=5,closed=True))
                log.save()
        except Exception as exc:
            log.issue('test',name=type(exc).__name__)
            raise
        finally:br.close()
        log.finish()

if __name__=='__main__':run(sys.argv[1],sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 3)
