"""Tái hiện hai lượt đọc trùng điều hướng trên bản cài thử. Không thay câu trả lời API."""
import sys,time
from playwright.sync_api import expect,sync_playwright
from browser_log import Journal
from touch import target,ART

# Chỉ quan sát nhịp có thật. Không chạy thêm callback, không chặn fetch, không chặn lỗi.
OBSERVE="""(() => {
 let leaving=false
 const note=text=>console.debug('bh-test '+text)
 addEventListener('beforeunload',()=>{leaving=true;note('leaving')})
 addEventListener('pagehide',()=>note('hide'))
 addEventListener('pageshow',e=>{leaving=false;note(e.persisted?'restored':'show')})
 const schedule=window.setInterval
 window.setInterval=function(fn,delay,...args){
  if(delay!==500)return schedule.call(this,fn,delay,...args)
  window.pollStart=performance.now()
  return schedule.call(this,function(...a){
    if(leaving)note('tick')
    return fn.apply(this,a)
  },delay,...args)
 }
 const read=window.fetch
 window.fetch=function(input,options){
  if(leaving && options?.method==='GET'){
   const op=new URL(input,location.href).searchParams.get('op')
   note(['room','pulse','messages'].includes(op)?op:'other')
  }
  return read.call(this,input,options)
 }
})()"""

def run(profile,engine,rounds=3):
    base=target(profile,engine)
    assert 1<=rounds<=30
    with sync_playwright() as pw:
        br=pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(channel=engine)
        log=Journal(ART/f'navigation-poll-{engine}.json',profile,engine,br.version)
        page=br.new_page(is_mobile=True,has_touch=True,locale='vi-VN',viewport={'width':390,'height':844})
        page.set_default_timeout(14000)
        log.watch(page,'chess',base)
        page.add_init_script(OBSERVE)
        marks=[]
        def message(m):
            if m.text.startswith('bh-test ') and m.text[8:] in ('leaving','tick','room','pulse','messages','other','hide','restored','show'):
                marks.append(m.text[8:])
        page.on('console',message)
        sent=[]
        page.on('request',lambda r:sent.append(1) if r.method=='POST' and r.url==base+'api.php?op=play' else None)
        def delay(route):
            assert route.request.is_navigation_request() and route.request.method=='GET'
            time.sleep(1.15)
            route.continue_()
        board=page.locator('.board-label')
        chat=page.locator('#messages .own p')
        def same(version):
            page.wait_for_selector('.connection.ok')
            expect(board).to_have_attribute('data-match',match)
            expect(board).to_have_attribute('data-version',str(version))
            expect(chat).to_have_count(1)
            expect(chat).to_have_text('Vẫn ở cùng bàn')
        try:
            log.step='open'
            page.goto(base)
            page.locator('#home-games [data-game=chess]').tap()
            page.locator('[data-form=play-options] [type=submit]').tap()
            page.wait_for_selector('.turn-label.mine')
            match=board.get_attribute('data-match')
            assert match and match.isdigit()
            page.locator('.message-form input').fill('Vẫn ở cùng bàn')
            page.locator('.message-form button').tap()
            same(0)
            # Khởi động đồng hồ khi đã ở trang bàn cờ và có WebSocket.
            page.reload()
            same(0)
            # Ở lại trang phải tiếp tục đọc cả hai API. Không được tắt luôn đồng bộ.
            log.step='poll-active'
            page.wait_for_timeout(450)
            with page.expect_response('**/api.php?op=pulse*',timeout=10500) as pulse, \
                 page.expect_response('**/api.php?op=room&*',timeout=10500) as room:
                pass
            assert pulse.value.status==room.value.status==200
            log.data['checks'].append(dict(step=log.step,pulse=200,room=200))
            page.reload()
            same(0)
            for k in range(rounds):
                log.step=f'poll-reload-{k+1}'
                marks.clear()
                page.route(base,delay,times=1)
                # Nhịp kiểm tra 500 ms. Lần đọc đầu tiên khi WebSocket tốt ở mốc 6,5 giây.
                with page.expect_navigation(timeout=18000):
                    page.evaluate("""()=>{
                        if(!Number.isFinite(window.pollStart))throw Error('Missing poll clock')
                        setTimeout(()=>location.reload(),Math.max(0,window.pollStart+6050-performance.now()))
                    }""")
                same(0)
                assert 'leaving' in marks and 'tick' in marks and 'show' in marks,marks
                assert marks.index('leaving')<marks.index('tick')<marks.index('show'),marks
                log.data['checks'].append(dict(step=log.step,events=list(marks),sameMatch=True,chat=True))
                if engine=='webkit' and {'room','pulse','messages','other'}.intersection(marks):
                    log.issue('late-read')
                log.save()
                print(engine,log.step,marks,flush=True)
            log.step='move'
            page.locator('[data-square=e2]').tap()
            page.locator('[data-square=e4]').tap()
            page.wait_for_selector('.board-label[data-version="1"]')
            log.step='bot-reload'
            marks.clear()
            page.route(base,delay,times=1)
            page.wait_for_timeout(450)
            page.reload()
            page.wait_for_selector('.board-label[data-version="2"]')
            same(2)
            assert len(sent)==1
            log.data['checks'].append(dict(step=log.step,version=2,posts=len(sent),sameMatch=True,chat=True,events=list(marks)))
            log.step='close'
            page.locator('button[data-type=resign]').tap()
            page.locator('#confirm-ok').tap()
            page.wait_for_selector('#modal[open] .final-box')
            page.locator('#modal[open] [data-action=dismiss]').first.tap()
            page.locator('.waiting-panel [data-action=close-room]').tap()
            page.locator('#confirm-ok').tap()
            page.wait_for_url('**/#rooms')
            page.wait_for_selector('form.filters')
            assert len(sent)==2
            log.data['checks'].append(dict(step=log.step,posts=len(sent),closed=True))
        except Exception as exc:
            log.issue('test',name=type(exc).__name__)
            raise
        finally:
            br.close()
        log.finish()
        print(engine,'Đạt',rounds,'lần tải trùng nhịp đọc và một lần trùng lượt máy.',flush=True)

if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 3)
