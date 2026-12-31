"""Bắt nhấp nháy ở khung giữa hai thao tác. Chỉ dùng hai khách riêng trên QA."""
import sys
import time
from contextlib import suppress
from playwright.sync_api import Error
from layout import URL, launch, sync_playwright, expect
from multiplayer import action, click, fill, submitted, ready, move, end_dialog, say

# Giữ nguyên vị trí chuột sát mép, theo dõi cả lúc hiệu ứng hover đang chạy.
def edges(p):
    for selector in ('#home-games .box-start', '#home-games .box', '#home-games .box-rules',
                     '.welcome-table .button.sun', '.gamegrid .game-actions .button'):
        if selector.startswith('.gamegrid'):
            p.goto(URL+'#games')
        p.mouse.move(3,3)
        el=p.locator(selector).first
        el.evaluate("n=>n.scrollIntoView({block:'center',behavior:'instant'})")
        box=el.bounding_box()
        x=int(box['x']+box['width']/2)
        y=int(box['y']+box['height'])-1
        hit="(el,[x,y])=>el.contains(document.elementFromPoint(x,y))"
        assert el.evaluate(hit,[x,y]),selector
        p.mouse.move(x,y)
        assert el.evaluate("""(el,[x,y])=>new Promise(resolve=>{
          const start=performance.now()
          function check(){
            if(!el.contains(document.elementFromPoint(x,y)))return resolve(false)
            if(performance.now()-start>=500)return resolve(true)
            requestAnimationFrame(check)
          }
          check()
        })""",[x,y]),selector

# Ghi từng khung mà trình duyệt cho phép đọc. Không coi đây là kiểm tra pixel.
WATCH="""()=>{
 const one=q=>document.querySelector(q)
 const header=one('#header .logo')
 const modal=one('#modal')
 const problems=window.problems=[]
 let board=null,controls=null,rook=null,first=true
 const frame=()=>{
   const grid=one('.chess-board')
   if(!grid){
     if(board)return
     if(one('.waiting-panel')){
       if(scrollY!==0)problems.push('Mở phòng ở '+scrollY)
       return
     }
     if(!modal.open||one('#livebar .return-bar'))problems.push('Lộ lại sảnh')
   }else{
     if(first){
       if(scrollY!==0)problems.push('Mở bàn ở '+scrollY)
       board=grid
       rook=one('[data-square=a1] use')
       controls=one('.table-controls')
       first=false
     }
     if(grid!==board||one('[data-square=a1] use')!==rook||one('.table-controls')!==controls)
        problems.push('Dựng lại bàn')
     if(window.playing){
       const pieces=[...grid.querySelectorAll('.chessman')].filter(el=>
          getComputedStyle(el).visibility!=='hidden'&&el.querySelector('use').getBBox().width>0)
       if(pieces.length!==32)problems.push(pieces.length+' hình quân')
       if(scrollY!==window.playY)problems.push('Nhảy trang')
     }
   }
   if(header!==one('#header .logo'))problems.push('Thay logo')
   if(!problems.length)window.scan=requestAnimationFrame(frame)
 }
 frame()
}"""

def wait_value(p,expression):
    # Đọc trực tiếp, không dùng chuỗi eval trong trang có CSP.
    end=time.monotonic()+8
    while time.monotonic()<end:
        if p.evaluate(expression):return
        p.wait_for_timeout(20)
    raise AssertionError(expression)

def hold_entry(p):
    p.evaluate("""()=>{
      const read=window.fetch
      window.fetch=async(...args)=>{
        const response=await read(...args)
        if(new URL(args[0],location.href).searchParams.get('op')==='room'&&!window.held){
          window.held=true
          await new Promise(r=>window.resumeRoom=r)
        }
        return response
      }
    }""")

def run(engine):
    assert __debug__ and URL=='http://127.0.0.1:8795/'
    errors,posts=[],[]
    with sync_playwright() as pw:
        br=launch(pw,engine)
        a=br.new_page(locale='vi-VN',viewport={'width':390,'height':844},has_touch=True,
                      **({} if engine=='firefox' else {'is_mobile':True}))
        b=br.new_page(locale='vi-VN',viewport={'width':1366,'height':900})
        for p in (a,b):
            p.set_default_timeout(10000)
            p.on('pageerror',lambda e:errors.append(str(e)[:140]))
            p.goto(URL)
            p.wait_for_selector('#home-games')
            p.evaluate('document.fonts.ready')
        a.on('request',lambda r:posts.append(r.post_data_json['action']['type']) if r.url==URL+'api.php?op=play' else None)
        try:
            edges(b)
            hold_entry(a)
            a.locator('#home-games [data-game=chess]').tap()
            a.locator('[name=mode][value=quick]').tap()
            a.evaluate(WATCH)
            submit=a.locator('[data-form=play-options] [type=submit]')
            submit.tap()
            wait_value(a,'window.held===true')
            expect(submit).to_be_disabled()
            expect(a.locator('#modal')).to_be_visible()
            expect(a.locator('#livebar .return-bar')).to_have_count(0)
            a.evaluate('window.resumeRoom()')
            a.wait_for_selector('.waiting-panel')
            # Phòng chờ là đích hợp lệ của ghép nhanh.
            a.evaluate('cancelAnimationFrame(window.scan)')
            assert not a.evaluate('window.problems'),a.evaluate('problems')
            assert a.evaluate('scrollY===0')
            code=a.locator('.code').inner_text().strip()
            b.goto(URL+'#rooms')
            b.wait_for_selector('form.filters')
            action(b,'code')
            fill(b,'code',code)
            submitted(b,'join')
            ready(a,b)
            say(b,'Thử giữ khung trò chuyện')
            a.wait_for_selector('#messages .msg')
            a.evaluate('window.firstMessage=document.querySelector("#messages .msg")')
            assert a.evaluate('scrollY===0')
            assert a.evaluate("getComputedStyle(document.documentElement).scrollBehavior==='auto'")
            a.locator('[data-action=to-chat]').tap()
            expect(a.locator('#chat')).to_be_in_viewport()
            draft=a.locator('#chat input[name=body]')
            draft.fill('Để em suy nghĩ một chút')
            draft.evaluate('n=>n.setSelectionRange(3,5)')
            say(b,'Kiểm tra tin thứ hai')
            expect(a.locator('#messages .msg')).to_have_count(2)
            assert a.evaluate('firstMessage===document.querySelector("#messages .msg")')
            assert draft.evaluate('n=>n===document.activeElement&&n.selectionStart===3&&n.selectionEnd===5')
            expect(draft).to_have_value('Để em suy nghĩ một chút')
            # Khi đã quay về bàn, biên nhận gửi tin muộn không được mở lại bàn phím.
            a.evaluate("""()=>{
              const send=window.fetch
              window.fetch=async(...args)=>{
                const response=await send(...args)
                if(new URL(args[0],location.href).searchParams.get('op')==='message')
                  await new Promise(resolve=>window.chatAck=resolve)
                return response
              }
            }""")
            a.locator('.message-form button').tap()
            wait_value(a,'!!window.chatAck')
            a.locator('[data-action=to-board]').tap()
            expect(a.locator('#board-zone')).to_be_focused()
            expect(a.locator('.chess-board')).to_be_in_viewport(ratio=1)
            chat_y=a.evaluate('scrollY')
            a.evaluate('window.chatAck()')
            expect(a.locator('.message-form button')).to_be_enabled()
            expect(draft).to_have_value('')
            assert a.evaluate('scrollY')==chat_y
            expect(a.locator('#board-zone')).to_be_focused()
            a.evaluate("window.scrollTo({top:0,behavior:'instant'})")
            wait_value(a,"[...document.querySelectorAll('.chessman use')].every(el=>el.getBBox().width>0)")
            a.evaluate(WATCH)
            a.locator('[data-square=e2]').tap()
            a.evaluate('window.playY=scrollY;window.playing=true')
            a.locator('[data-square=e4].legal').tap()
            b.wait_for_selector('.turn-label.mine')
            a.wait_for_selector('.board-label[data-version="1"]')
            expect(a.locator('.moving')).to_have_count(0)
            a.evaluate('window.playing=false')
            a.locator('[data-type=resign]').tap()
            expect(a.locator('#confirm-ok')).to_be_visible()
            move(b,'e7e5')
            a.wait_for_selector('.board-label[data-version="2"]')
            expect(a.locator('.moving')).to_have_count(0)
            assert not a.evaluate('window.problems'),a.evaluate('problems')
            a.locator('#confirm-ok').tap()
            end_dialog(a)
            end_dialog(b)
            assert posts==['move','resign'],posts
            replay=a.locator('.last-game').get_attribute('href')
            # Khi người kia kết thúc ván, không chuyển lệnh xác nhận sang ván mới.
            ready(a,b)
            click(a,'[data-type=resign]')
            expect(a.locator('#confirm-ok')).to_be_visible()
            click(b,'[data-type=resign]')
            click(b,'#confirm-ok')
            end_dialog(a)
            end_dialog(b)
            assert posts==['move','resign'],posts
            action(a,'close-room')
            click(a,'#confirm-ok')
            a.wait_for_selector('form.filters')
            a.goto(URL+replay)
            a.wait_for_selector('#time-control')
            a.evaluate("""()=>{window.slider=document.querySelector('#time-control')
              window.grid=document.querySelector('.chess-board')
              slider.focus({preventScroll:true})
              window.missing=[]
              function scanReplay(){
                const pieces=[...grid.querySelectorAll('.chessman use')]
                if(pieces.length!==32||pieces.some(el=>!el.getBBox().width))missing.push(pieces.length)
                window.replayScan=requestAnimationFrame(scanReplay)
              }
              scanReplay()
            }""")
            a.locator('.play-log summary').click()
            expect(a.locator('.play-log[open]')).to_have_count(0)
            a.evaluate('slider.focus({preventScroll:true})')
            a.keyboard.press('ArrowRight')
            a.wait_for_selector('.board-label[data-version="1"]')
            expect(a.locator('[data-square=e4] .white')).to_have_count(1)
            assert a.evaluate("slider===document.activeElement&&slider.value==='1'")
            expect(a.locator('.play-log[open]')).to_have_count(0)
            a.keyboard.press('End')
            expect(a.locator('.board-label')).to_have_attribute('data-version',a.locator('#time-control').get_attribute('max'))
            assert a.evaluate("slider===document.activeElement&&grid===document.querySelector('.chess-board')")
            a.keyboard.press('Home')
            a.wait_for_selector('.board-label[data-version="0"]')
            assert a.evaluate("slider===document.activeElement&&slider.value==='0'")
            expect(a.locator('[data-square=e2] .white')).to_have_count(1)
            a.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
            assert not a.evaluate('cancelAnimationFrame(replayScan);missing')
            assert not errors,errors
            print('Đạt',engine,'· rê chuột, chạm, vào phòng chậm, chat, đổi lượt, xác nhận và xem lại')
        finally:
            with suppress(Error):
                if a.evaluate('!!window.resumeRoom') and a.locator('#modal[open] [data-form=play-options]').count():
                    a.evaluate('window.resumeRoom()')
                    a.wait_for_selector('.waiting-panel')
                if a.locator('#modal[open]').count():a.keyboard.press('Escape')
                if a.locator('button[data-type=resign]').count():
                    click(a,'[data-type=resign]')
                    click(a,'#confirm-ok')
                    end_dialog(a)
                if a.locator('[data-action=close-room]').count():
                    action(a,'close-room')
                    click(a,'#confirm-ok')
                    a.wait_for_selector('form.filters')
            br.close()

if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'chrome')
