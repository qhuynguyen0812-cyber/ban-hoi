"""Đối chiếu CSV của phép thử tải với các sự kiện MySQL. Chỉ đọc hồ sơ QA."""
import csv, hashlib, json, os, subprocess, sys
from pathlib import Path
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8795'
LOAD=ROOT/'output'/'load'

def rows_digest(rows):
    # Giữ thứ tự số, bỏ độ trễ mạng khi so với cơ sở dữ liệu.
    normalized=''.join(f'{m},{seq},{action}\n' for m,seq,action in sorted(rows))
    return hashlib.sha256(normalized.encode('utf8')).hexdigest()

def utc(s):
    t=datetime.fromisoformat(s.replace('Z','+00:00'))
    assert t.utcoffset()==timezone.utc.utcoffset(t)
    return t.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]

def verify(folder):
    assert folder.is_dir() and folder.resolve().parent==LOAD.resolve() and folder.name.startswith('full-')
    report=json.loads((folder/'report.json').read_text('utf8'))
    assert report['ok'] and not report['smoke'] and report['target']==BASE and not report['errors']
    with (folder/'commands.csv').open(encoding='utf8',newline='') as f:
        cmd=list(csv.DictReader(f))
    client=[(int(x['match']),int(x['version']),x['action']) for x in cmd]
    ids={m for m,_,_ in client}
    size=len(client)
    assert size==report['metrics']['play']['n']==report['metrics']['everyoneRead']['n']==report['metrics']['lastSignal']['n']
    assert size==len({(m,seq) for m,seq,_ in client}) and min(ids)>0
    # Giới hạn theo cả ván lẫn khoảng đo. Các lệnh đóng bàn sau giờ đo không thuộc mẫu.
    args=[min(ids),max(ids),utc(report['started']),utc(report['stopped'])]
    php=r"""namespace BanHoi;
    require 'src/bootstrap.php';
    if(config('db')['host']!=='127.0.0.1'||config('db')['port']!==33367||
       config('url')!=='http://127.0.0.1:8795'||config('mail')['mode']!=='preview')exit(41);
    $args=decode(stream_get_contents(STDIN));
    $from=' FROM match_events WHERE match_id BETWEEN ? AND ? AND occurred_at BETWEEN ? AND ?';
    db()->exec('SET TRANSACTION READ ONLY');
    echo encode(tx(static fn()=>[
        'counts'=>row("SELECT COUNT(*) total, COUNT(DISTINCT command_id) uniqueCommands,
            COUNT(DISTINCT match_id) matches, SUM(source='player') playerActions".$from,$args),
        'events'=>rows('SELECT match_id,seq,event_type'.$from.' ORDER BY match_id,seq',$args)]));"""
    output=subprocess.check_output([str(ROOT/'.local/php/php.exe'),'-r',php],input=json.dumps(args).encode(),
        cwd=ROOT,env={**os.environ,'BANHOI_DATA':str(ROOT/'.local/qa')})
    db=json.loads(output)
    stats={k:int(n) for k,n in db['counts'].items()}
    stored=[(e['match_id'],e['seq'],e['event_type']) for e in db['events']]
    assert stats['total']==stats['uniqueCommands']==stats['playerActions']==size,stats
    assert stats['matches']==len(ids)
    assert stored==sorted(client),'Sai ván, thứ tự hoặc loại hành động giữa MySQL và CSV'
    proof=dict(started=report['started'],stopped=report['stopped'],**stats,
               csvSHA256=hashlib.sha256((folder/'commands.csv').read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
               eventsSHA256=rows_digest(stored))
    destination=folder/'mysql.json'
    if destination.exists():
        assert json.loads(destination.read_text('utf8'))==proof
    else:
        with destination.open('x',encoding='utf8',newline='\n') as f:
            json.dump(proof,f,ensure_ascii=False,indent=2)
            f.write('\n')
    print(folder.name,'· Khớp',size,'lệnh riêng biệt của',len(ids),'ván giữa MySQL và CSV.')

if __name__=='__main__':
    if not __debug__:raise SystemExit('Cần bật assert để đối chiếu.')
    verify(LOAD/sys.argv[1] if len(sys.argv)>1 else max(LOAD.glob('full-*')))
