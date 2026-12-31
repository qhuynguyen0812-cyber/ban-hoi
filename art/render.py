"""Xuất ảnh tại máy. Không cần khởi động PHP, MySQL hay cổng chia sẻ."""
import base64,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
IMAGES={name:'box-'+name for name in ['cau-may','dao-ngoc','den-bien','co-tuong','chess','sac','ludo','pho']}
IMAGES.update(poster='ban-hoi',lobby='doi-ban',trophy='cup-vang')

def render(directory):
    directory.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as tmp,sync_playwright() as pw:
        js=Path(tmp)/'art.js'
        run(['node','node_modules/esbuild/bin/esbuild','art/print.js','--bundle','--loader:.svg=text','--format=iife',
             '--global-name=paper','--outfile='+str(js)],cwd=ROOT,check=True)
        browser=pw.chromium.launch(channel='chrome')
        p=browser.new_page()
        p.set_content('<!doctype html><html lang="vi"><title>Bàn Hội</title></html>')
        p.add_script_tag(path=str(js))
        for key,name in IMAGES.items():
            data=p.evaluate("key=>key==='poster'?paper.poster():paper.cover(key)",key)
            if not data.startswith('data:image/webp;base64,'):raise ValueError(name)
            image=base64.b64decode(data.split(',',1)[1],validate=True)
            if len(image)<4000 or image[8:12]!=b'WEBP':raise ValueError(name)
            (directory/(name+'.webp')).write_bytes(image)
            print(name,len(image))
        browser.close()
if __name__=='__main__':
    render(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'public/assets')
