"""Dấu vết lỗi cho bài kiểm tra. Không lưu URL, dữ liệu biểu mẫu hoặc giá trị tham số."""
import json,re,time

READS={'boot','home','games','game','ticket','pulse','rooms','ranking','search','profile','history',
       'room','receipt','replay','summary','comments','friends','messages','notifications','admin'}
FUNCTIONS={'request','get','post','pulse','syncTable','loadChat','bootstrap','navigate','resync','finished',
           'refresh','sendMove','afterMove','boardClick','updateLists','sendChat','wire','renew','checkRead'}
FILES={'app','ui','boards','browse','account','islands','motion','admin','room','socket.io.min'}

def describe(err):
    # WebKit có thể tách "http://..." thành name="...http" và message="//...".
    stack=str(err.stack or '')
    name=str(err.name or '')
    head=(stack.splitlines() or [''])[0]
    raw=f'{name}: {err.message or ""}\n{head}'
    operation=re.search(r'api\.php\?op=([a-z.]+)(?:[&#\s)]|$)',raw)
    op=operation.group(1) if operation and operation.group(1) in READS|{'message','play','quick','close','refresh'} else None
    # Phân loại thông báo tuỳ ý, tuyệt đối không chép nguyên văn giá trị của ngoại lệ.
    kind=next((x for x in ('TypeError','ReferenceError','RangeError','SyntaxError','AbortError','TimeoutError',
                  'SecurityError','NetworkError','NotAllowedError','InvalidStateError','DOMException')
               if name==x or head.startswith(x+':')),'Error')
    reason='exception'
    if 'Fetch API cannot load' in raw:
        reason='access-control' if 'due to access control checks' in raw else 'fetch'
    elif any(s in raw for s in ('Failed to fetch','Load failed','NetworkError')):reason='network'
    elif 'is not defined' in raw or "Can't find variable" in raw:reason='undefined'
    elif 'null is not an object' in raw or 'Cannot read properties of null' in raw:reason='null'
    frames=[]
    for line in stack.splitlines():
        m=re.search(r'/(?:assets|lib)/([\w.]+)\.js(?:\?v=[0-9a-f]+)?(?::(\d{1,7}):(\d{1,7}))?(?:\)|\s|$)',line)
        if not m or m[1] not in FILES:continue
        fn=re.match(r'\s*(?:at )?(?:async )?([\w$.]{1,48})[ (@]',line)
        frame={'file':m[1]+'.js'}
        if fn and fn[1] in FUNCTIONS:frame['function']=fn[1]
        if m[2]:frame.update(line=int(m[2]),column=int(m[3]))
        frames.append(frame)
        if len(frames)==12:break
    result=dict(name=kind,reason=reason,op=op,stack=frames)
    if reason=='access-control':
        result['message']='Fetch API cannot load '+('/api.php?op='+op if op else '[URL]')+' due to access control checks.'
    return result

class Journal:
    def __init__(self,path,profile,engine,version):
        self.path=path
        self.started=time.monotonic()
        self.data=dict(profile=profile,engine=engine,version=version,checks=[],issues=[],complete=False)
        self.step='init'
        self.slug=None
        self.save()

    def save(self):
        tmp=self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.data,ensure_ascii=False,indent=2)+'\n','utf8')
        tmp.replace(self.path)

    def issue(self,kind,**info):
        self.data['issues'].append(dict(kind=kind,slug=self.slug,step=self.step,
            ms=round((time.monotonic()-self.started)*1000),**info))
        self.save()

    def watch(self,page,slug,base):
        self.slug=slug
        self.step='init'
        page.on('pageerror',lambda e:self.issue('pageerror',**describe(e)))
        page.on('crash',lambda *_:self.issue('crash'))
        page.on('response',lambda r:self.issue('http',status=r.status) if r.status>=500 else None)
        page.on('request',lambda r:self.issue('external') if r.url.startswith('http') and not r.url.startswith(base) else None)

    def finish(self):
        self.data['complete']=True
        self.data['passed']=not self.data['issues']
        self.save()
        assert not self.data['issues'],self.data['issues']
