"""Hai phiên độc lập thực hiện nước đặc biệt trên giao diện, so bàn với PHP sau từng chuỗi."""
import json,sys
from layout import URL,ART,sync_playwright,launch,view
from multiplayer import action,click,fill,submitted,ready,move,end_dialog,expect
from full_games import read

def run(engine):
    checks,issues=[],[]
    with sync_playwright() as pw:
        br=launch(pw,engine)
        a=br.new_page(locale='vi-VN',viewport={'width':1366,'height':820})
        b=br.new_page(locale='vi-VN',viewport={'width':360,'height':740},has_touch=True)
        for p in (a,b):
            p.set_default_timeout(12000)
            p.on('pageerror',lambda e:issues.append(str(e)))
            p.on('response',lambda r:issues.append(r.status) if r.status>=400 and not (r.status in (403,404) and 'op=room&' in r.url) else None)
            p.goto(URL)
            p.wait_for_selector('.hero')
        try:
            click(a,'#home-games [data-game=chess]')
            click(a,'[name=mode][value=quick]')
            submitted(a,'play-options')
            a.wait_for_selector('.waiting-panel')
            rid=int(a.url.rsplit('/',1)[1])
            code=a.locator('.code').inner_text().strip()
            b.goto(URL+'#rooms')
            action(b,'code')
            fill(b,'code',code)
            submitted(b,'join')
            b.wait_for_selector('[data-action=ready]')
            def line(label,moves,expected,reason=None):
                ready(a,b)
                for ix,uci in enumerate(moves.split()):
                    page=(a,b)[ix%2]
                    move(page,uci[:4])  # Ký tự thứ năm dành cho hộp thoại phong tốt.
                    if len(uci)==5:
                        expect(page.locator('#modal [data-action=promote]')).to_have_count(4)
                        click(page,'#modal [data-move="'+uci+'"]')
                    if not reason or ix+1<len(moves.split()):
                        for p in (a,b):
                            p.wait_for_selector('.board-label[data-version="'+str(ix+1)+'"]')
                if reason:
                    for p in (a,b):expect(p.locator('#modal[open] .final-box')).to_contain_text(reason)
                else:
                    for p in (a,b):
                        m=read(p,rid)
                        s=m['state']
                        assert s['last']==moves.split()[-1] and s['ply']==len(moves.split())
                        for coord,piece in expected.items():
                            assert s['board'][(8-int(coord[1]))*8+ord(coord[0])-97]==piece
                            square=p.locator('[data-square="'+coord+'"]')
                            if piece=='.':
                                expect(square.locator('svg')).to_have_count(0)
                            else:
                                expect(square.locator('use')).to_have_attribute('href','#bh-pieces-'+piece.lower())
                                assert square.locator('use').evaluate('el=>el.getBBox().width>0')
                                expect(square.locator('svg.'+('white' if piece.isupper() else 'black'))).to_have_count(1)
                    info=view(b,'.play-panel',360,740,name='chess-'+engine+'-'+moves.split()[-1])
                    assert not any(v for k,v in info.items() if k!='board'),info
                    click(b,'[data-type=resign]')
                    click(b,'#confirm-ok')
                for p in (a,b):end_dialog(p)
                checks.append(label)
                print('Đạt ·',label,flush=True)
            line('Bắt tốt qua đường và xóa đúng tốt đối thủ','e2e4 a7a6 e4e5 d7d5 e5d6',{'d6':'P','d5':'.','e5':'.'})
            line('Nhập thành đưa đồng thời cả vua và xe tới ô mới','e2e4 e7e5 g1f3 b8c6 f1c4 g8f6 e1g1',{'e1':'.','h1':'.','g1':'K','f1':'R'})
            line('Phong mã khi bắt xe, chọn một trong bốn quân','a2a4 h7h5 a4a5 h5h4 a5a6 h4h3 a6b7 h3g2 b7a8n',{'b7':'.','a8':'N'})
            line('Tự hòa khi cùng thế cờ xuất hiện lần thứ ba','g1f3 g8f6 f3g1 f6g8 g1f3 g8f6 f3g1 f6g8',{},'Lặp thế ba lần')
            action(a,'close-room')
            click(a,'#confirm-ok')
            for p in (a,b):p.wait_for_url('**/#rooms')
        finally:
            br.close()
        report=dict(engine=engine,version=br.version,checks=checks,issues=issues)
        (ART/('chess-ui-'+engine+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        assert not issues,issues

if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'chrome')
