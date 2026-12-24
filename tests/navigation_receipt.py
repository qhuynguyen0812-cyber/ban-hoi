"""Hủy điều hướng khi mất phản hồi. Phân biệt nước đã lưu với lệnh chưa đến máy chủ."""
import sys,time
from playwright.sync_api import sync_playwright,expect
from browser_log import Journal
from navigation_return import interrupt,cancel,release
from touch import target,ART

def scenario(br,base,log,saved,step):
    a=br.new_page(locale='vi-VN',is_mobile=True,has_touch=True,viewport={'width':390,'height':844})
    a.set_default_timeout(14000)
    log.watch(a,'chess',base)
    log.step=('saved-' if saved else 'unsent-')+step
    posts=[]
    receipts=[]
    held=[]
    def on_response(r):
        if r.url.startswith(base+'api.php?op=receipt&'):receipts.append(r)
    a.on('response',on_response)
    def on_request(r):
        if r.method=='POST' and r.url==base+'api.php?op=play':posts.append(1)
    a.on('request',on_request)
    def play(route):
        if saved:
            # Đúng một lần gửi đến PHP. Giữ phản hồi, chỉ cho tín hiệu bàn đi qua.
            response=route.fetch()
            assert response.ok and response.json()['data']['version']==1
        if step=='play':held.append(route)
        else:route.abort('connectionreset')
    def move():
        a.locator('[data-square=e2]').tap()
        a.locator('.legal[data-square=e4]').tap()
    a.goto(base)
    a.locator('#home-games [data-game=chess]').tap()
    a.locator('[data-form=play-options] [type=submit]').tap()
    a.wait_for_selector('.turn-label.mine')
    a.wait_for_selector('.connection.ok')
    match=a.locator('.board-label').get_attribute('data-match')
    a.evaluate("""()=>{
       window.warnings=[]
       new MutationObserver(list=>{
         for(const change of list)for(const el of change.addedNodes){
           if(el.matches?.('.notice.bad'))warnings.push(el.textContent.startsWith('Chưa xác nhận')?'uncertain':'other')
         }
       }).observe(document.querySelector('#alerts'),{childList:true})
    }""")
    # Giữ chế độ bắt yêu cầu đến khi đã trả lời cả hai route đang treo.
    a.route('**/api.php*',lambda r:r.continue_())
    a.route('**/api.php?op=play',play,times=1)
    if step=='receipt':a.route('**/api.php?op=receipt&*',lambda r:held.append(r),times=1)
    move()
    deadline=time.monotonic()+8
    while not held and time.monotonic()<deadline:a.wait_for_timeout(25)
    assert len(held)==1
    assert held[0].request.url.startswith(base+'api.php?op='+step)
    if saved:a.wait_for_selector('.board-label:not([data-version="0"])')
    pending,old=interrupt(a,base)
    a.wait_for_timeout(250)
    cancel(a,pending,old)
    release(held[0])
    deadline=time.monotonic()+4
    while not receipts and time.monotonic()<deadline:a.wait_for_timeout(40)
    if len(receipts)!=1 or receipts[0].status!=200:
        log.issue('missing-receipt',count=len(receipts))
    else:
        ack=receipts[0].json()['data']
        assert (ack and ack['match']==int(match) and ack['version']==1) if saved else ack is None
    if saved:a.wait_for_selector('.board-label[data-version="2"]')
    else:
        until=time.monotonic()+3
        while not a.evaluate('window.warnings.length') and time.monotonic()<until:a.wait_for_timeout(40)
    a.wait_for_timeout(180)
    notices=a.evaluate('window.warnings')
    if notices!=([] if saved else ['uncertain']):log.issue('notice',warnings=notices)
    assert len(posts)==1
    if not saved:
        expect(a.locator('.board-label')).to_have_attribute('data-version','0')
        expect(a.locator('.turn-label.mine')).to_be_visible()
        # Người chơi tự đi lại sau khi đã kiểm tra bàn. Ứng dụng chưa phát lệnh lần hai.
        move()
        a.wait_for_selector('.board-label[data-version="2"]')
    a.locator('[data-type=resign]').tap()
    a.locator('#confirm-ok').tap()
    a.wait_for_selector('#modal[open] .final-box')
    a.locator('#modal[open] [data-action=dismiss]').first.tap()
    replay=a.request.get(base+'api.php?op=replay&id='+match+'&seq=3').json()['data']
    assert replay['version']==len(replay['log'])==3
    assert len(posts)==(2 if saved else 3)
    a.locator('.waiting-panel [data-action=close-room]').tap()
    a.locator('#confirm-ok').tap()
    a.wait_for_url('**/#rooms')
    a.wait_for_selector('form.filters')
    a.close()
    log.data['checks'].append(dict(step=log.step,saved=saved,posts=len(posts),manualRetry=not saved,
                                  receipts=len(receipts),warnings=notices,replay=3,closed=True))
    log.save()
    print(log.step,len(posts),'lần bấm, lịch sử 3 lệnh,',len(receipts),'biên nhận HTTP, cảnh báo',notices,flush=True)

def run(profile,engine):
    base=target(profile,engine)
    with sync_playwright() as pw:
        br=pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(channel='chrome')
        log=Journal(ART/f'navigation-receipt-{engine}.json',profile,engine,br.version)
        try:
            for saved in [True,False]:
                for step in ['play','receipt']:scenario(br,base,log,saved,step)
        except Exception as exc:
            log.issue('test',name=type(exc).__name__)
            raise
        finally:br.close()
        log.finish()

if __name__=='__main__':run(sys.argv[1],sys.argv[2])
