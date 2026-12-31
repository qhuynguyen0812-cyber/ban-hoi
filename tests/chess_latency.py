"""Giữ lệnh Cờ vua trên đường truyền để kiểm tra phản hồi tại chỗ và đối soát với PHP."""
import sys
from layout import URL, ART, sync_playwright, launch
from multiplayer import action, click, fill, submitted, ready, end_dialog, expect
from full_games import read

PLAY='**/api.php?op=play'
ROOM='**/api.php?op=room&*'
WATCH="""()=>{
    window.slides=[]
    const animate=Element.prototype.animate
    Element.prototype.animate=function(...args){
        if(this.matches('.chess-board .chessman'))slides.push(this.parentElement.dataset.square)
        return animate.apply(this,args)
    }
}"""
SNAP="""async()=>{
    const {state}=await import('./assets/ui.js')
    const {id,version,state:s,deadline,log}=state.table.match
    return {id,version,s,deadline,log,
      until:document.querySelector('.turn-clock').dataset.until,
      clocks:[...document.querySelectorAll('.chess-time')].map(t=>[t.dataset.clock,t.dataset.clockStart])}
}"""

def run(engine):
    errors,posts,held=[],[],[]
    with sync_playwright() as pw:
        br=launch(pw,engine)
        a=br.new_page(locale='vi-VN',viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
        b=br.new_page(locale='vi-VN',viewport={'width':1280,'height':800},reduced_motion='reduce')
        def track(req):
            if req.method=='POST' and req.url==URL+'api.php?op=play':
                posts.append(req.post_data_json['action'])
        def same(version):
            for p in (a,b):
                expect(p.locator('.board-label')).to_have_attribute('data-version',str(version))
                expect(p.locator('.chess-board[data-sending]')).to_have_count(0)
            server=read(a,room)
            assert server['version']==version
            for p in (a,b):
                assert p.evaluate(SNAP)['s']['board']==server['state']['board']
        def press(p,uci):
            expect(p.locator('.turn-label.mine')).to_be_visible()
            for sel in ('[data-square='+uci[:2]+']','.legal[data-square='+uci[2:]+']'):
                if p==a:p.locator(sel).tap()
                else:click(p,sel)
        def hold(p,uci):
            before=p.evaluate(SNAP)
            count=len(posts)
            p.route(PLAY,lambda r:held.append(r),times=1)
            p.evaluate('slides.length=0')
            press(p,uci)
            board=p.locator('.chess-board')
            expect(board).to_have_attribute('data-sending',uci)
            expect(board).to_have_attribute('aria-busy','true')
            expect(board.locator('button:disabled')).to_have_count(64)
            expect(board.locator('.moving')).to_have_count(0)
            src,dest=uci[:2],uci[2:]
            expect(board.locator('[data-square='+src+'] svg')).to_have_count(0)
            expect(board.locator('[data-square='+dest+'] svg')).to_have_count(1)
            assert p.evaluate(SNAP)==before and read(p,room)['version']==before['version']
            assert p.evaluate('slides')==([dest] if p==a else [])
            assert len(held)==1 and held[0].request.post_data_json['withView'] is True
            # Bấm lặp vào ô đích và ô khác khi máy chủ chưa nhận lệnh.
            p.evaluate("document.querySelectorAll('.square-cell').forEach(el=>el.click())")
            assert len(posts)==count+1 and p.evaluate(SNAP)==before
            return held.pop()
        try:
            for p in (a,b):
                p.set_default_timeout(12000)
                p.on('pageerror',lambda e:errors.append(str(e)))
                p.on('request',track)
                p.goto(URL)
                p.evaluate(WATCH)
            click(a,'#home-games [data-game=chess]')
            click(a,'[name=mode][value=quick]')
            submitted(a,'play-options')
            a.wait_for_selector('.waiting-panel')
            room=int(a.url.rsplit('/',1)[1])
            code=a.locator('.code').inner_text().strip()
            b.goto(URL+'#rooms')
            action(b,'code')
            fill(b,'code',code)
            submitted(b,'join')
            ready(a,b)
            for p in (a,b):p.wait_for_selector('.connection.ok')
            same(0)
            rejected=hold(a,'e2e4')
            action(a,'flip')
            expect(a.locator('.square-cell').first).to_have_attribute('data-square','h1')
            assert a.evaluate('document.documentElement.scrollWidth<=innerWidth')
            a.screenshot(path=str(ART/('sending-'+engine+'.png')))
            rejected.fulfill(status=422,json={'error':'Nước cờ không hợp lệ.'})
            expect(a.locator('.notice.bad')).to_contain_text('không hợp lệ')
            same(0)
            expect(a.locator('[data-square=e2] .white')).to_be_visible()
            expect(a.locator('[data-square=e4] svg')).to_have_count(0)
            action(a,'flip')
            print('Đạt · Hiển thị trước khi gửi, không sửa giờ, xoay bàn và hoàn tác khi bị từ chối.')
            accepted=hold(a,'e2e4')
            accepted.continue_()
            same(1)
            assert a.evaluate('slides')==['e4'] and b.evaluate('slides')==[]
            print('Đạt · Một hiệu ứng cho một nước, tôn trọng tùy chọn giảm chuyển động.')
            delayed=hold(b,'e7e5')
            response=delayed.fetch()
            assert response.ok and response.json()['data']['view']['version']==2
            same(2)  # Tín hiệu Socket.IO đã tới, xác nhận HTTP vẫn bị giữ.
            press(a,'g1f3')
            same(3)
            delayed.fulfill(response=response)
            b.wait_for_timeout(200)
            same(3)
            assert b.evaluate('slides')==[]
            print('Đạt · Phản hồi cũ đến sau nước kế tiếp không làm lùi phiên bản.')
            # PHP đã ghi nhưng mất phản hồi. Biên nhận tới trong lúc GET room bị lỗi.
            def lose_response(r):
                assert r.fetch().ok
                r.abort('connectionreset')
            def unavailable(r):
                r.fulfill(status=503,json={'error':'Chưa đọc được bàn.'})
            b.route(ROOM,unavailable)
            b.route(PLAY,lose_response,times=1)
            press(b,'b8c6')
            expect(b.locator('.turn-label')).to_contain_text('Đang đồng bộ')
            expect(b.locator('.chess-board button:disabled')).to_have_count(64)
            expect(b.locator('[data-square=c6] .black')).to_be_visible()
            assert read(a,room)['version']==4 and b.evaluate(SNAP)['version']==3
            b.unroute(ROOM,unavailable)
            b.evaluate("window.dispatchEvent(new Event('online'))")
            same(4)
            assert [x['move'] for x in posts]==['e2e4','e2e4','e7e5','g1f3','b8c6']
            print('Đạt · Biên nhận giữ bàn khóa khi lỗi đọc, nối lại đúng nước và không gửi trùng.')
            press(a,'f1c4')
            same(5)
            assert len(posts)==6 and not errors,errors
            # Cùng nút ở lượt mới vẫn dùng được khi HTTP của lượt trước chưa tới.
            late=hold(b,'g8f6')
            response=late.fetch()
            try:
                assert response.ok and response.json()['data']['view']['version']==6
                same(6)
                press(a,'d2d3')
                same(7)
                click(b,'[data-square=f6]')
                assert b.locator('[data-square=f6].selected').count()==1,'Ô đích bị khóa sang lượt mới'
                expect(b.locator('[data-square=d5].legal')).to_have_count(1)
            finally:
                late.fulfill(response=response)
            same(7)
            click(b,'[data-square=d5].legal')
            same(8)
            assert [x['move'] for x in posts[6:]]==['g8f6','d2d3','f6d5'] and not errors,errors
            print('Đạt · Chọn lại quân vừa đi trong lúc biên nhận HTTP cũ đến chậm.')
        finally:
            for p in (a,b):
                p.unroute(PLAY)
                p.unroute(ROOM)
            for r in held:r.abort()
            try:
                if a.locator('button[data-type=resign]').count():
                    click(a,'[data-type=resign]')
                    click(a,'#confirm-ok')
                    end_dialog(a)
                if a.locator('.waiting-panel [data-action=close-room]').count():
                    action(a,'close-room')
                    click(a,'#confirm-ok')
                    a.wait_for_url('**/#rooms')
            finally:br.close()

if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'chrome')
