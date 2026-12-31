<?php
declare(strict_types=1);
namespace BanHoi\Games {
    function random_int(int $min,int $max): int {
        if($min!==1 || $max!==6)return \random_int($min,$max);
        return 1;
    }
}
namespace BanHoi {
if(PHP_SAPI!=='cli')exit(40);
require __DIR__.'/../src/bootstrap.php';
if(config('db')['host']!=='127.0.0.1' || config('db')['port']!==33367 || config('mail')['mode']!=='preview'
    || config('url')!=='http://127.0.0.1:8795' || realpath(dataDir())!==realpath(__DIR__.'/../.local/qa'))exit(41);
if(val("SELECT COUNT(*) FROM queue_entries") || val("SELECT COUNT(*) FROM matches WHERE state='live'"))
    throw new \RuntimeException('Đợi QA trống bàn trước khi thử các thế cờ dựng sẵn.');
$failures=0;
function checkCase(bool $ok,string $detail): void {
    global $failures;
    if(!$ok)$failures++;
    echo ($ok?'Đạt':'Lỗi').' • '.$detail.PHP_EOL;
}
function ranked(string $game,int $count): array {
    $players=[];
    for($i=0;$i<$count;$i++){
        $id=Auth::create('member','case'.bin2hex(random_bytes(7)),'Thử hạng '.($i+1),null,null);
        Auth::touch($id);
        $u=['id'=>$id,'role'=>'member'];
        $players[]=$u;
        $r=Rooms::action('ranked',['game'=>$game,'capacity'=>$count],$u);
    }
    $m=row('SELECT * FROM matches WHERE live_room_id=?',[$r['id']]);
    $ids=array_column(rows('SELECT user_id FROM match_players WHERE match_id=? ORDER BY seat_no',[$m['id']]),'user_id');
    if(!$m['is_ranked']||$ids!==array_column($players,'id'))throw new \LogicException('Sai ghế');
    return [$players,$m,decode($m['server_state'])];
}
function finishAt(array $m,array $s,array $u,array $action): array {
    query('UPDATE matches SET server_state=? WHERE id=?',[encode($s),$m['id']]);
    $result=Play::command(['match'=>$m['id'],'version'=>0,'command'=>bin2hex(random_bytes(16)),'action'=>$action],$u);
    if(!$result['finished'])throw new \LogicException('Chưa kết thúc');
    return Play::summary(['id'=>$m['id']]);
}
function compare(array $final,array $outcomes,array $expected,string $case): void {
    $people=$final['people'];
    $rating=array_column($people,'elo_after');
    $results=array_column($people,'outcome');
    checkCase($rating===$expected && $results===$outcomes && $final['version']===1,
        $case.' · '.encode([$results,$rating,array_column($people,'score')]));
}
// Giao dịch không được commit. Các ván, tài khoản, thông báo và vị trí biên chỉ tồn tại trong bài thử.
db()->beginTransaction();
try {
    [$players,$m,$s]=ranked('ludo',2);
    $s['steps']=1799;
    $s['horses'][0][0]=57;
    $s['score']=[1,0];
    $final=finishAt($m,$s,$players[0],['type'=>'roll']);
    compare($final,['draw','draw'],[1200,1200],'Hòa sau lần đổ 1.800, chênh số ngựa không tạo thắng bại');
    [$players,$m,$s]=ranked('dao-ngoc',3);
    $s['turn']=2;$s['round']=$s['limit'];$s['score']=[8,8,0];$s['cargo'][2]=2;$s['gems'][2]=[1,0,0];
    $final=finishAt($m,$s,$players[2],['type'=>'bank']);
    compare($final,['draw','draw','loss'],[1208,1208,1184],'Hai người đồng hạng nhất chia đều lợi thế trước ghế cuối');
    [$players,$m,$s]=ranked('chess',2);
    // Cả hai vượt mốc trong cùng lượt quét. Người mất kết nối trước phải nhận kết quả trước.
    foreach([30100,31800] as $i=>$elapsed){
        $t=stamp(nowMs()-$elapsed);
        query('UPDATE users SET last_seen=? WHERE id=?',[$t,$players[$i]['id']]);
        query("UPDATE match_players SET disconnected_at=? WHERE match_id=? AND user_id=?",[$t,$m['id'],$players[$i]['id']]);
    }
    Play::presence();
    compare(Play::summary(['id'=>$m['id']]),['win','loss'],[1216,1184],'Mất mạng trong cùng lần quét, xét đúng người hết hạn trước');
    [$players,$m,$s]=ranked('chess',2);
    $t=stamp(nowMs()-32000);
    foreach($players as $p){
        query('UPDATE users SET last_seen=? WHERE id=?',[$t,$p['id']]);
    }
    query('UPDATE match_players SET disconnected_at=? WHERE match_id=?',[$t,$m['id']]);
    Play::presence();
    compare(Play::summary(['id'=>$m['id']]),['draw','draw'],[1200,1200],'Hai ghế có cùng hạn tới mili giây, không để số ghế quyết định');
    [$players,$m,$s]=ranked('chess',2);
    $t=stamp(nowMs()-30500);
    query('UPDATE users SET last_seen=? WHERE id=?',[$t,$players[0]['id']]);
    query('UPDATE users SET last_seen=? WHERE id=?',[stamp(nowMs()-800),$players[1]['id']]);
    query('UPDATE match_players SET disconnected_at=? WHERE match_id=?',[$t,$m['id']]);
    Play::presence();
    compare(Play::summary(['id'=>$m['id']]),['loss','win'],[1184,1216],'Một ghế trở lại trước hạn dù máy chủ quét muộn');
    [$players,$m,$s]=ranked('chess',2);
    $s['at']=nowMs()-1100;$s['clocks'][0]=1000;
    $s['board']='k.......'.str_repeat('.',40).'P.......K.......';
    $s['legal']=Games\Chess::legal($s);
    query("UPDATE matches SET server_state=?,deadline_at=?,wake_at=? WHERE id=?",[encode($s),stamp(nowMs()-1),stamp(nowMs()-1),$m['id']]);
    Play::due();
    compare(Play::summary(['id'=>$m['id']]),['draw','draw'],[1200,1200],'Hết đồng hồ, đối thủ chỉ còn vua');
    // Lần quét kế tiếp chưa tới. Lệnh bấm sau khi đối thủ đã hết hạn không được đảo kết quả.
    [$players,$m,$s]=ranked('chess',2);
    $t=stamp(nowMs()-30400);
    query('UPDATE users SET last_seen=? WHERE id=?',[$t,$players[1]['id']]);
    query('UPDATE match_players SET disconnected_at=? WHERE match_id=? AND seat_no=2',[$t,$m['id']]);
    $late=false;
    try{
        Play::command(['match'=>$m['id'],'version'=>0,'command'=>bin2hex(random_bytes(16)),'action'=>['type'=>'resign']],$players[0]);
    }catch(Problem $e){$late=$e->getCode()===409;}
    Play::presence();
    $final=Play::summary(['id'=>$m['id']]);
    checkCase($late && $final['reason']==='Mất kết nối quá hạn','Từ chối lệnh đến sau hạn nối lại của đối thủ');
    compare($final,['win','loss'],[1216,1184],'Không đảo kết quả giữa hai lần quét');
    // Hạn nối lại của Đen và đồng hồ của Trắng cùng qua trước khi worker có thể chạy.
    foreach([true,false] as $disconnectedFirst){
        [$players,$m,$s]=ranked('chess',2);
        $time=nowMs();
        $deadline=$time-550;
        $t=stamp($time-30000-($disconnectedFirst?1050:150));
        $s['at']=$deadline-4000;$s['clocks'][0]=4000;
        query('UPDATE matches SET server_state=?,deadline_at=?,wake_at=? WHERE id=?',[encode($s),stamp($deadline),stamp($deadline),$m['id']]);
        query('UPDATE users SET last_seen=? WHERE id=?',[$t,$players[1]['id']]);
        query('UPDATE match_players SET disconnected_at=? WHERE match_id=? AND seat_no=2',[$t,$m['id']]);
        Play::due();
        Play::presence();
        $final=Play::summary(['id'=>$m['id']]);
        if($disconnectedFirst)compare($final,['win','loss'],[1216,1184],'Đen mất mạng quá hạn trước khi đồng hồ Trắng về 0');
        else compare($final,['loss','win'],[1184,1216],'Đồng hồ Trắng về 0 trước khi Đen hết hạn nối lại');
    }
    [$players,$m,$s]=ranked('chess',2);
    $t=stamp(nowMs()-30300);
    query('UPDATE users SET last_seen=? WHERE id=?',[stamp(nowMs()-800),$players[0]['id']]);
    query('UPDATE match_players SET disconnected_at=? WHERE match_id=? AND seat_no=1',[$t,$m['id']]);
    $back=false;
    try{
        $res=Play::command(['match'=>$m['id'],'version'=>0,'command'=>bin2hex(random_bytes(16)),'action'=>['type'=>'move','move'=>'e2e4']],$players[0]);
        $back=$res['version']===1;
    }catch(Problem $e){if($e->getCode()!==409)throw $e;}
    checkCase($back,'Trở lại trước hạn được đi ngay cả khi worker chưa quét lại');
    Play::voidRoom(Rooms::room($m['room_id']));
    // Không được xếp các ghế hết hạn cùng lúc theo số ghế.
    foreach(['sac','ludo','pho','dao-ngoc','den-bien'] as $game){
        [$players,$m,$s]=ranked($game,3);
        $t=stamp(nowMs()-30800);
        foreach([0,1] as $i)query('UPDATE users SET last_seen=? WHERE id=?',[$t,$players[$i]['id']]);
        query('UPDATE match_players SET disconnected_at=? WHERE match_id=? AND seat_no<=2',[$t,$m['id']]);
        Play::presence();
        $final=Play::summary(['id'=>$m['id']]);
        compare($final,['loss','loss','win'],[1192,1192,1216],"Hai trong ba người cùng hạn, đồng hạng khi rời · $game");
    }
    // Đến lượt cuối của đảo. Người đã hết hạn cùng lúc với chủ lượt không được giữ điểm để thắng.
    [$players,$m,$s]=ranked('dao-ngoc',4);
    $s['turn']=3;$s['round']=$s['limit'];$s['score']=[99,8,2,10];
    query('UPDATE matches SET server_state=? WHERE id=?',[encode($s),$m['id']]);
    $t=stamp(nowMs()-30800);
    foreach([0,3] as $i)query('UPDATE users SET last_seen=? WHERE id=?',[$t,$players[$i]['id']]);
    query('UPDATE match_players SET disconnected_at=? WHERE match_id=? AND seat_no IN (1,4)',[$t,$m['id']]);
    Play::presence();
    compare(Play::summary(['id'=>$m['id']]),['loss','win','loss','loss'],[1189,1216,1205,1189],'Hết hạn theo nhóm cuối ván trước khi so điểm ngọc');
    // Hai người rời đúng lúc lật đêm cuối. Bỏ lá chưa lật trước khi so điểm.
    [$players,$m,$s]=ranked('den-bien',4);
    $s['turn']=3;$s['day']=$s['days'];$s['score']=[99,8,2,10];
    $s['sealed']=['wreck','watch','oil',null];$s['targets'][1]=0;
    $s['food']=3;$s['oil']=30;
    query('UPDATE matches SET server_state=? WHERE id=?',[encode($s),$m['id']]);
    $t=stamp(nowMs()-30800);
    foreach([0,3] as $i)query('UPDATE users SET last_seen=? WHERE id=?',[$t,$players[$i]['id']]);
    query('UPDATE match_players SET disconnected_at=? WHERE match_id=? AND seat_no IN (1,4)',[$t,$m['id']]);
    Play::presence();
    $final=Play::summary(['id'=>$m['id']]);
    compare($final,['loss','win','loss','loss'],[1189,1216,1205,1189],'Hai ghế hết hạn đồng thời khi lật đêm cuối');
    checkCase($final['rescue']['caught']===0 && $final['rescue']['picks'][0]===null && $final['people'][1]['score']===9,
        'Lá đi săn đã bị thu hồi không tính là bắt được');
    [$players,$m,$s]=ranked('den-bien',3);
    $s['turn']=2;$s['day']=$s['days'];$s['sealed']=['oil','oil',null];$s['food']=3;$s['oil']=24;
    $final=finishAt($m,$s,$players[2],['type'=>'seal','card'=>'watch','target'=>0]);
    compare($final,['draw','draw','loss'],[1208,1208,1184],'Đèn Biển hòa dẫn đầu khi đủ dầu');
    // Worker chưa ghi disconnected_at khi trở lại sau gián đoạn.
    foreach([false,true] as $touch){
        [$players,$m,$s]=ranked('chess',2);
        $deadline=nowMs()-500;
        $s['at']=$deadline-4000;$s['clocks'][0]=4000;
        query('UPDATE matches SET server_state=?,deadline_at=?,wake_at=? WHERE id=?',[encode($s),stamp($deadline),stamp($deadline),$m['id']]);
        query('UPDATE users SET last_seen=? WHERE id=?',[stamp($deadline-31000),$players[1]['id']]);
        if($touch)Auth::touch($players[1]['id']);
        Play::due();
        compare(Play::summary(['id'=>$m['id']]),['win','loss'],[1216,1184],'Worker lỡ lượt đánh dấu, hết hạn trước đồng hồ'.($touch?', có kết nối muộn':''));
    }
    [$players,$m,$s]=ranked('sac',2);
    Play::voidRoom(Rooms::room($m['room_id']));
    compare(Play::summary(['id'=>$m['id']]),['void','void'],[null,null],'Hủy ván không tính Elo');
} finally {
    db()->rollBack();
}
exit($failures?1:0);
}
