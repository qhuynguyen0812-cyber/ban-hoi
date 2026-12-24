"""Đi trọn ván với bot qua nút thật. Chỉ đọc trạng thái mà người chơi được phép xem."""
import collections
import json
import os
from pathlib import Path
import random
import sys
import time
from layout import ROOT, ART, URL, launch, solo, view, sync_playwright

def button(page,typ):
    return page.locator('button[data-type="'+typ+'"]:enabled').first

def wait_turn(page):
    page.locator('.turn-label.mine, #modal[open] .final-box, #main > .empty, .notice.bad').first.wait_for(timeout=52000)
    if page.locator('#modal[open] .final-box').count():return False
    assert page.locator('.turn-label.mine').count(), page.locator('main').inner_text()[:450]
    return True

def read(page,room):
    res=page.request.get(URL+'api.php?op=room&id='+str(room))
    assert res.ok, res.status
    return res.json()['data']['match']

def act(page,slug,m,counts):
    s=m['state']
    me=m['me']
    assert me==s['turn']
    if slug=='cau-may':
        legal=dict(enumerate(s['legal'])) if isinstance(s['legal'],list) else s['legal']
        assert len(legal)==page.locator('.sky-tile:enabled').count()
        cell=max(legal,key=lambda k: (legal[k]['points'],s['tiles'][int(k)]=='wind',not legal[k]['far']))
        tile=page.locator(f'.sky-tile[data-cell="{cell}"]')
        assert tile.is_enabled() and '+'+str(legal[cell]['points']) in tile.inner_text()
        tile.click()
        return 'bridge'
    if slug=='dao-ngoc':
        assert page.locator('.reef:enabled').count()==3
        if s['cargo'][me] and (not counts['bank'] or s['cargo'][me]>=9):
            button(page,'bank').click()
            return 'bank'
        # Thử cả ba bãi, ưu tiên chắc chắn có ngọc trong lượt đầu.
        k=counts['dive']%3
        reef=page.locator(f'.reef[data-reef="{k}"]')
        assert str(s['reefs'][k]['risk'])+'%' in reef.get_attribute('aria-label')
        reef.click()
        return 'dive'
    if slug=='chess':
        # Ưu tiên bắt quân, phong hậu và nhập thành. Chỉ dùng các nước hợp lệ của bên đang đi.
        idx=lambda a: (8-int(a[1]))*8+ord(a[0])-97
        def score(move):
            cell=idx(move[2:])
            captured=s['board'][cell].lower()
            bonus=950 if move.endswith('q') else 90 if move in ('e1g1','e1c1') else 0
            values={'.':0,'p':100,'b':320,'n':310,'r':500,'q':900}
            return values.get(captured,0)+bonus+random.random()*19-abs(cell%8-3.5)
        move=max(s['legal'],key=score)
        page.locator('[data-square="'+move[:2]+'"]').click()
        page.locator('.legal[data-square="'+move[2:4]+'"]').click()
        if len(move)>4:page.locator('[data-move="'+move+'"]').click()
        return 'move'
    if slug=='sac':
        assert all(key not in s for key in ('deck','hands','discard'))
        if not s['legal']:
            page.locator('.deck').click()
            return 'draw'
        if len(s['hand'])==2:
            page.locator('[data-action=declare]').click()
            assert page.locator('[data-action=declare]').get_attribute('aria-pressed')=='true'
            counts['announce']+=1
        k=max(s['legal'],key=lambda j: (s['hand'][j]==s['top'],s['hand'][j][0]!='*',not s['hand'][j][1:].isdigit()))
        page.locator('.playable[data-index="'+str(k)+'"]').click()
        if s['hand'][k][0]=='*':
            suit=max('rbgy',key=lambda sym:sum(c.startswith(sym) for c in s['hand']))
            page.locator('#modal [data-suit="'+suit+'"]').click()
            counts['wild']+=1
        return 'card'
    if slug=='ludo':
        if s['die']:
            moves=dict(enumerate(s['legal'])) if isinstance(s['legal'],list) else s['legal']
            k=max(moves,key=lambda idx: 70 if moves[idx]==57 else 58 if moves[idx]==0 else moves[idx])
            page.locator('.board-actions [data-horse="'+str(k)+'"]').click()
            return 'horse'
        button(page,'roll').click()
        return 'roll'
    if slug=='pho':
        owned=[j for j,owner in enumerate(s['owner']) if owner==me]
        cash=s['coins'][me]
        phase=s['phase']
        if phase=='roll':
            if s['jail'][me] and cash>300:
                button(page,'bail').click()
                return 'bail'
            button(page,'roll').click()
            return 'roll'
        if phase=='buy' and cash>s['map'][s['pos'][me]]['cost']+110 and s['round']<s['limit']:
            button(page,'buy').click()
            return 'buy'
        if phase=='debt' or owned and counts['build'] and not counts['sell']:
            page.locator('[data-action=properties]').click()
            page.locator('#modal [data-type=sell]').first.click()
            return 'sell'
        upgrades=[j for j in owned if s['level'][j]<3 and s['map'][j]['build']<=cash]
        if upgrades and not s['actions'] and cash>450 and s['round']<s['limit']-1:
            lot=upgrades[0]
            page.locator('[data-action=lot][data-lot="'+str(lot)+'"]').click()
            page.locator('#modal [data-type=build]').click()
            return 'build'
        button(page,'end').click()
        return 'end'
    raise AssertionError(slug)

def run(slug,engine,width):
    issues=[]
    counts=collections.Counter()
    timer=time.monotonic()
    stem='full-'+slug+'-'+engine
    with sync_playwright() as p:
        browser=launch(p,engine)
        c=browser.new_context(viewport={'width':width,'height':900 if width>620 else 844},locale='vi-VN',color_scheme='dark' if slug in ('sac','pho') else 'light')
        page=c.new_page()
        page.set_default_timeout(9000)
        page.on('pageerror',lambda e:issues.append(str(e)))
        page.on('response',lambda r:issues.append([r.status,r.url.split('?')[0]]) if r.status>=400 else None)
        try:
            solo(page,slug)
            room=int(page.url.rsplit('/',1)[1])
            mid=int(page.locator('.board-label').get_attribute('data-match'))
            n=0
            while wait_turn(page):
                m=read(page,room)
                assert m and m['id']==mid
                version=m['version']
                assert int(page.locator('.board-label').get_attribute('data-version'))==version
                if n in (0,8):
                    page.screenshot(path=str(ART/(stem+'-'+str(n)+'.png')),animations='disabled')
                if n==0 and slug=='chess':
                    page.locator('[data-action=flip]').click()
                    assert page.locator('.square-cell').first.get_attribute('data-square')=='h1'
                    page.locator('[data-action=flip]').click()
                if n==0 and slug=='pho':
                    assert page.locator('.lot').count()==40
                    page.locator('.lot[data-lot="1"]').click()
                    page.wait_for_selector('#modal .lot-info')
                    page.keyboard.press('Escape')
                what=act(page,slug,m,counts)
                counts[what]+=1
                n+=1
                if n%25==0:print(slug,n,dict(counts),flush=True)
                page.locator(f'.board-label:not([data-version="{version}"]), #modal[open] .final-box, .notice.bad').first.wait_for(timeout=11000)
                assert not page.locator('.notice.bad').count(),page.locator('.notice.bad').all_inner_texts()
                assert n<2000,'Quá số lượt dự kiến'
            page.screenshot(path=str(ART/(stem+'-result.png')),animations='disabled')
            page.locator('#modal a[href^="#replay/"]').click()
            page.wait_for_selector('#time-control')
            last=int(page.locator('#time-control').get_attribute('max'))
            assert last>0
            page.locator('[data-action=seek][title="Cuối ván"]').click()
            page.wait_for_selector('.board-label[data-version="'+str(last)+'"]')
            page.screenshot(path=str(ART/(stem+'-replay.png')),animations='disabled')
            final=page.request.get(URL+f'api.php?op=replay&id={mid}&seq={last}').json()['data']
            assert final['state']=='finished' and final['seq']==final['version']==last
            assert final['people'][0]['outcome'] in ['win','loss','draw']
            assert final['people'][1]['controller']=='bot' and final['people'][0]['controller']=='human'
            assert not any(t in final['reason'] for t in ['Đầu hàng','Quản trị viên','Mất kết nối'])
            if slug=='sac':assert 'hands' not in final['snapshot'] and 'deck' not in final['snapshot']
            if slug=='cau-may':assert counts['bridge'] and last==34 and not final['snapshot']['legal']
            if slug=='dao-ngoc':
                assert counts['bank'] and counts['dive'] and last==2*final['snapshot']['limit']
                assert final['snapshot']['cargo']==[0,0]
            if slug=='ludo':assert 4 in final['snapshot']['score']
            if slug=='pho':assert counts['buy'] and counts['build'] and counts['sell']
            # Lịch sử, tự phát, dừng, quay lại phòng và đóng bàn QA.
            page.locator('[data-action=seek][title="Đầu ván"]').click()
            page.wait_for_selector('.board-label[data-version="0"]')
            page.locator('[data-action=auto-replay]').click()
            page.wait_for_selector('.board-label[data-version="1"]')
            page.locator('[data-action=auto-replay]').click()
            page.goto(URL+'#history')
            page.wait_for_selector('a[href="#replay/'+str(mid)+'"]')
            page.goto(URL+'#room/'+str(room))
            page.wait_for_selector('.waiting-panel')
            page.locator('[data-action=close-room]').click()
            page.locator('#confirm-ok').click()
            page.wait_for_url('**/#rooms')
            result={'game':slug,'browser':engine,'version':browser.version,'width':width,'match':mid,'commands':last,
                    'actions':dict(counts),'result':final['people'][0]['outcome'],'reason':final['reason'],
                    'duration':round(time.monotonic()-timer,1),'issues':issues}
            (ART/(stem+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
            print(result)
            assert not issues
        except Exception:
            print('Lỗi',slug,engine,'lượt',dict(counts),issues,flush=True)
            page.screenshot(path=str(ART/(stem+'-error.png')),animations='disabled')
            print(page.locator('#main').inner_text()[:700],page.locator('#modal[open]').all_inner_texts()[:1])
            raise
        finally:
            browser.close()

if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],int(sys.argv[3]))
