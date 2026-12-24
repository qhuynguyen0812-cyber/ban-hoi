"""Chọn trình độ và đổi trò trên giao diện QA. Dùng tài khoản tạm, không gửi thư."""
import json
from layout import URL, ART, sync_playwright, expect, launch, quit_game

def check(engine,width,level):
    issues=[]
    with sync_playwright() as pw:
        browser=launch(pw,engine)
        page=browser.new_page(viewport={'width':width,'height':860},locale='vi-VN',has_touch=width<520)
        page.set_default_timeout(11000)
        page.on('pageerror',lambda exc:issues.append(str(exc)))
        page.on('response',lambda r:issues.append(r.status) if r.status>=500 else None)
        page.goto(URL)
        page.locator('#home-games [data-game=chess]').first.click()
        form=page.locator('[data-form=play-options]')
        difficulty=form.locator('[name=botLevel]')
        expect(difficulty).to_have_value('expert')
        engine_on=page.request.get(URL+'api.php?op=boot').json()['data']['stockfish']
        expect(difficulty.locator('option')).to_have_count(4 if engine_on else 2)
        if engine_on:
            difficulty.select_option('strong')
            expect(form.locator('#bot-note')).to_contain_text('2.200')
        for mode in ['quick','ranked','solo']:
            form.locator(f'[name=mode][value={mode}]').check()
            expect(difficulty).to_be_visible() if mode=='solo' else expect(difficulty).to_be_hidden()
        def pick(slug):
            form.locator('label').filter(has=page.locator('input[name=game][value="'+slug+'"]')).click()
        for slug in ['sac','pho','dao-ngoc','ludo','cau-may']:
            pick(slug)
            expect(difficulty).to_have_value('expert')
            expect(difficulty.locator('option')).to_have_count(2)
            expect(form.locator('#bot-note')).not_to_contain_text('Stockfish')
        pick('chess')
        difficulty.select_option(level)
        difficulty.scroll_into_view_if_needed()
        assert form.evaluate('f=>f.scrollWidth<=f.clientWidth+1')
        page.screenshot(path=str(ART/f'bot-menu-{engine}.png'),animations='disabled')
        form.locator('[type=submit]').click()
        page.wait_for_selector('.play-panel.chess')
        page.wait_for_selector('.connection.ok')
        label='Cao thủ' if level=='expert' else 'Tập chơi'
        expect(page.locator('#table-head')).to_contain_text('Máy '+label)
        page.locator('[data-square=e2]').click()
        page.locator('[data-square=e4].legal').click()
        page.wait_for_selector('.board-label[data-version="2"]')
        room=page.url.rsplit('/',1)[-1]
        match=page.request.get(URL+'api.php?op=room&id='+room).json()['data']['match']
        assert match['state']['botLevel']==level
        source=match['state']['lastBotEngine']
        assert source==('basic' if level=='practice' else 'stockfish' if engine_on else 'php'),source
        page.reload()
        page.wait_for_selector('.board-label[data-version="2"]')
        expect(page.locator('#table-head')).to_contain_text('Máy '+label)
        if source=='stockfish':expect(page.locator('#table-head')).to_contain_text('Stockfish')
        page.screenshot(path=str(ART/f'bot-chess-{engine}.png'),animations='disabled')
        page.locator('[data-action=players]').click()
        expect(page.locator('#modal')).to_contain_text('Máy '+label)
        page.keyboard.press('Escape')
        quit_game(page)
        assert not issues,issues
        result=dict(engine=engine,version=browser.version,width=width,level=level,source=source,issues=issues)
        browser.close()
        print('Đạt',result,flush=True)
        return result

if __name__=='__main__':
    data=[check('chrome',1366,'expert'),check('webkit',320,'practice')]
    (ART/'bot-choices.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
