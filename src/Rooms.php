<?php
declare(strict_types=1);
namespace BanHoi;

final class Rooms {
    public static function rule(string $slug,array $a): array {
        return match($slug){
            'chess','co-tuong'=>['clock'=>choice(num($a['clock']??600),[180,300,600,900,1800])],
            'sac'=>['hand'=>num($a['hand']??6,4,9)],
            'ludo'=>['safe'=>flag($a['safe']??false)],
            'pho'=>['rounds'=>choice(num($a['rounds']??18),[8,12,18,25,40])],
            'cau-may'=>['wind'=>choice(num($a['wind']??2),[1,2,3])],
            'dao-ngoc'=>['voyages'=>choice(num($a['voyages']??9),[6,9,12])],
            'den-bien'=>['days'=>choice(num($a['days']??6),[4,6,8])]
        };
    }
    public static function room(int $id,bool $lock=true): array {
        $r=row('SELECT * FROM rooms WHERE id=?'.($lock?' FOR UPDATE':''),[$id]);
        demand($r && $r['state']!=='closed','Phòng đã đóng hoặc không tồn tại.',404);
        $g=row('SELECT slug,name AS game,enabled,max_players,rules_version FROM games WHERE id=?',[$r['game_id']]);
        return $r+$g;
    }
    public static function seats(int $id): array {
        $items=rows("SELECT s.seat_no,s.user_id,s.ready,u.display_name,u.avatar_url,u.username,u.role,
            COALESCE(u.status='active' AND u.last_seen>NOW(3)-INTERVAL 25 SECOND,0) AS online
            FROM room_seats s LEFT JOIN users u ON u.id=s.user_id WHERE s.room_id=? ORDER BY s.seat_no",[$id]);
        foreach($items as &$s)if(!$s['user_id']){
            $s['display_name']='Máy '.['Mít','Na','Bơ','Ổi','Mận','Dâu'][$s['seat_no']-1];
            $s['avatar_url']='bot';
            $s['role']='bot';
        }
        return $items;
    }
    public static function audience(int $id): array {
        return array_column(rows('SELECT user_id FROM room_seats WHERE room_id=? AND user_id IS NOT NULL UNION SELECT user_id FROM spectators WHERE room_id=?',[$id,$id]),'user_id');
    }
    public static function changed(int $id,array $extra=[],bool $lobby=true): void {
        query('UPDATE rooms SET version=version+1,touched_at=NOW(3) WHERE id=?',[$id]);
        queueEvent('table',[...self::audience($id),...$extra],['id'=>$id]);
        if($lobby)queueEvent('lobby');
    }
    public static function read(array $a,array $u): array {
        $id=num($a['id']??0);
        $uid=$u['id'];
        // Đọc một ảnh chụp nhất quán của phòng, ghế và ván mà không chặn lệnh ghi.
        if(!db()->inTransaction())db()->exec('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY');
        return tx(function()use($id,$uid){
            $r=self::room($id,false);
            $seats=self::seats($id);
            $player=in_array($uid,array_column($seats,'user_id'),true);
            $watch=!$player && $r['allow_spectators'] && val('SELECT 1 FROM spectators WHERE room_id=? AND user_id=?',[$id,$uid]);
            demand($player||$watch,'Bạn đã rời phòng hoặc chưa được vào phòng.',403);
            $r['rules']=decode($r['rules']);
            unset($r['secret_hash'],$r['live_code']);
            $r['seats']=$seats;
            $r['watching']=$watch;
            $r['spectators']=val('SELECT COUNT(*) FROM spectators WHERE room_id=?',[$id]);
            $r['match']=$r['state']==='playing'?Play::view($id,$uid):null;
            $r['last']=row("SELECT m.id,m.version,m.state,p.outcome,p.score,CAST(p.elo_after AS SIGNED)-CAST(p.elo_before AS SIGNED) AS delta,
                JSON_UNQUOTE(JSON_EXTRACT(m.server_state,'$.reason')) AS reason FROM matches m JOIN match_players p ON p.match_id=m.id
                WHERE m.room_id=? AND p.user_id=? AND m.state<>'live' ORDER BY m.id DESC LIMIT 1",[$id,$uid]);
            return $r;
        });
    }
    private static function options(array $a,array $g,bool $preset=false): array {
        $n=num($a['capacity']??min(4,$g['max_players']),2,$g['max_players']);
        $secs=choice(num($a['seconds']??45),[15,30,45,60,90,120]);
        $rules=$preset?decode($g['default_rules']):($a['rules']??[]);
        demand(is_array($rules));
        $rules=self::rule($g['slug'],$rules);
        if(array_key_exists('botLevel',$a)){
            $levels=$g['slug']==='chess' && Stockfish::installed()?['practice','club','strong','expert']:['practice','expert'];
            $level=choice($a['botLevel'],$levels);
            // Giữ JSON mặc định khớp các phòng ghép nhanh từ phiên bản trước.
            if($level!=='expert')$rules['botLevel']=$level;
        }
        return [$n,$secs,encode($rules)];
    }
    private static function access(array $a,?array $r=null): array {
        $mode=choice($a['access']??'public',['public','pin','invite']);
        if($mode==='public')return [$mode,null];
        $pin=$a['pin']??'';
        if($r && $r['access_mode']===$mode && $pin==='')return [$mode,$r['secret_hash']];
        demand(is_string($pin) && preg_match('/^[0-9]{6}$/D',$pin),'Mã bảo vệ phải có đúng 6 chữ số.');
        return [$mode,hash_hmac('sha256',$pin,keyFor('room'),true)];
    }
    private static function compatible(int $id,int $uid): bool {
        return !(bool)val('SELECT 1 FROM room_seats s JOIN blocks b ON (b.blocker_id=? AND b.blocked_id=s.user_id) OR (b.blocked_id=? AND b.blocker_id=s.user_id) WHERE s.room_id=? LIMIT 1',[$uid,$uid,$id]);
    }
    private static function idle(int $uid,bool $queued=false): void {
        demand(row("SELECT id FROM users WHERE id=? AND status='active' FOR UPDATE",[$uid]),'Tài khoản không khả dụng.',403);
        demand(!val('SELECT 1 FROM room_seats WHERE user_id=?',[$uid]),'Bạn đang ngồi ở một phòng khác. Hãy trở về bàn hoặc rời phòng đó.',409);
        if(!$queued)demand(!val('SELECT 1 FROM queue_entries WHERE user_id=? AND expires_at>NOW(3)',[$uid]),'Hãy hủy tìm trận xếp hạng trước.',409);
        query('DELETE FROM queue_entries WHERE user_id=?',[$uid]);
        foreach(rows('SELECT room_id FROM spectators WHERE user_id=?',[$uid]) as $s){
            query('DELETE FROM spectators WHERE room_id=? AND user_id=?',[$s['room_id'],$uid]);
            self::changed($s['room_id'],[],false);
        }
    }
    private static function seat(array $r,?int $uid,bool $ready,?int $requested=null): void {
        demand($r['state']==='waiting','Phòng đã vào ván.',409);
        $busy=array_column(rows('SELECT seat_no FROM room_seats WHERE room_id=?',[$r['id']]),'seat_no');
        $free=array_diff(range(1,$r['capacity']),$busy);
        demand($free,'Phòng vừa đủ người. Hãy chọn phòng khác.',409);
        $seat=$requested??min($free);
        demand(in_array($seat,$free,true),'Ghế vừa có người ngồi. Hãy chọn một ghế trống khác.',409);
        query('INSERT INTO room_seats(room_id,seat_no,user_id,ready) VALUES (?,?,?,?)',[$r['id'],$seat,$uid,$ready]);
    }
    private static function make(array $g,array $a,int $host,bool $quick=false,bool $ranked=false): array {
        [$n,$secs,$rules]=self::options($a,$g,$quick||$ranked);
        [$mode,$secret]=self::access($quick||$ranked?[]:$a);
        $title=$ranked?'Xếp hạng · '.$g['name']:($quick?(!empty($a['solo'])?'Chơi với máy · ':'Ghép nhanh · ').$g['name']:field($a,'name',2,72));
        $watch=$ranked||$quick||flag($a['spectators']??true);
        for($i=0;;$i++){
            $code=(string)random_int(100000,999999);
            try{
                $id=insert("INSERT INTO rooms(game_id,host_id,name,code,access_mode,secret_hash,mode,capacity,turn_seconds,rules,allow_spectators)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?)",[$g['id'],$host,$title,$code,$mode,$secret,$ranked?'ranked':'casual',$n,$secs,$rules,$watch]);
                break;
            }catch(\PDOException $e){
                if(($e->errorInfo[1]??0)!==1062 || $i>=7)throw $e;
            }
        }
        $r=self::room($id);
        self::seat($r,$host,true);
        return $r;
    }
    private static function enter(string $op,array $a,array $u): array {
        $uid=$u['id'];
        if($op==='create'||$op==='ranked')guardMember($u);
        $slug=gameSlug($a['game']??null);
        // Khóa cùng một trò khi ghép nhanh để hai yêu cầu trống không cùng tạo hai phòng.
        $g=row('SELECT * FROM games WHERE slug=? AND enabled=1 FOR UPDATE',[$slug]);
        demand($g,'Trò chơi đang tạm đóng.',404);
        self::idle($uid);
        $solo=$op==='quick' && flag($a['solo']??false);
        if(!$solo && $op!=='create'){
            demand(!array_key_exists('botLevel',$a) && !isset($a['rules']['botLevel']),'Chỉ chọn trình độ cho phòng có máy.');
        }
        if($op==='ranked')return self::enqueue($a,$g,$uid);
        if($op==='quick' && !$solo){
            [$n,$sec,$rules]=self::options($a,$g,true);
            $candidates=rows("SELECT id FROM rooms WHERE game_id=? AND state='waiting' AND mode='casual' AND access_mode='public'
                AND capacity=? AND turn_seconds=? AND rules=CAST(? AS JSON) ORDER BY id",[$g['id'],$n,$sec,$rules]);
            foreach($candidates as $c){
                $r=row("SELECT * FROM rooms WHERE id=? AND state='waiting' AND access_mode='public' AND capacity=? AND turn_seconds=? AND rules=CAST(? AS JSON) FOR UPDATE",[$c['id'],$n,$sec,$rules]);
                if(!$r)continue;
                // Dùng cùng điều kiện trực tuyến như lúc bắt đầu ván. Giữ ghế cho người
                // đang nối lại, nhưng không đẩy người ghép nhanh vào một bàn bị kẹt.
                $seats=self::seats($r['id']);
                if(count($seats)>=$n || array_filter($seats,static fn($p)=>$p['user_id'] && !$p['online'])
                    || !self::compatible($r['id'],$uid))continue;
                self::seat($r,$uid,false);
                self::changed($r['id']);
                return ['id'=>$r['id']];
            }
        }
        $r=self::make($g,$a,$uid,$op==='quick');
        if($solo){
            for($i=1;$i<$r['capacity'];$i++)self::seat($r,null,true);
            Play::begin($r);
        }
        self::changed($r['id']);
        return ['id'=>$r['id']];
    }
    private static function enqueue(array $a,array $g,int $uid): array {
        $size=num($a['capacity']??2,2,$g['max_players']);
        $elo=val('SELECT elo FROM game_ratings WHERE user_id=? AND game_id=?',[$uid,$g['id']]);
        if($elo===false)$elo=1200;
        query("INSERT INTO queue_entries(user_id,game_id,mode,elo,capacity,turn_seconds,expires_at) VALUES (?,?,'ranked',?,?,45,NOW(3)+INTERVAL 90 SECOND)",[$uid,$g['id'],$elo,$size]);
        $id=self::pair($g,$size);
        return ['id'=>$id && val('SELECT 1 FROM room_seats WHERE user_id=? AND room_id=?',[$uid,$id])?$id:null];
    }
    private static function pair(array $g,int $n): ?int {
        $pool=rows("SELECT q.*, LEAST(300,100+50*FLOOR(TIMESTAMPDIFF(SECOND,enqueued_at,NOW(3))/15)) AS span
            FROM queue_entries q JOIN users u ON q.user_id=u.id WHERE q.game_id=? AND capacity=? AND expires_at>NOW(3)
            AND u.status='active' AND u.last_seen>NOW(3)-INTERVAL 25 SECOND ORDER BY enqueued_at,user_id LIMIT 150 FOR UPDATE",[$g['id'],$n]);
        if(count($pool)<$n)return null;
        foreach($pool as $first){
            $team=[$first];
            $others=array_filter($pool,fn($p)=>$p['user_id']!==$first['user_id']);
            usort($others,fn($a,$b)=>abs($a['elo']-$first['elo'])<=>abs($b['elo']-$first['elo']));
            foreach($others as $p){
                foreach($team as $peer)
                    if(abs($p['elo']-$peer['elo'])>min($p['span'],$peer['span']) || blocked($p['user_id'],$peer['user_id']))continue 2;
                $team[]=$p;
                if(count($team)===$n)break;
            }
            if(count($team)!==$n)continue;
            $ids=array_column($team,'user_id');
            foreach($ids as $id)self::idle($id,true);
            $r=self::make($g,['capacity'=>$n],$ids[0],false,true);
            foreach(array_slice($ids,1) as $id)self::seat($r,$id,true);
            Play::begin($r);
            self::changed($r['id']);
            queueEvent('queue',$ids,['id'=>$r['id']]);
            return $r['id'];
        }
        return null;
    }
    public static function pairQueues(): void {
        query('DELETE FROM queue_entries WHERE expires_at<=NOW(3)');
        foreach(rows('SELECT game_id,capacity FROM queue_entries GROUP BY game_id,capacity HAVING COUNT(*)>=capacity') as $q)
            tx(function()use($q){
                $g=row('SELECT * FROM games WHERE id=? AND enabled=1 FOR UPDATE',[$q['game_id']]);
                if($g)self::pair($g,$q['capacity']);
            });
    }
    private static function join(array $a,array $u,bool $watch): array {
        $uid=$u['id'];
        $code=field($a,'code',6,6);
        demand(preg_match('/^[0-9]{6}$/D',$code),'Mã phòng gồm 6 chữ số.');
        $id=val('SELECT id FROM rooms WHERE live_code=?',[$code]);
        demand($id,'Mã phòng không đúng hoặc phòng đã đóng.',404);
        $r=self::room($id);
        demand($r['enabled'] || ($watch && $r['state']==='playing'),'Trò chơi đang tạm đóng.',409);
        if(val('SELECT 1 FROM room_seats WHERE user_id=? AND room_id=?',[$uid,$id]))return ['id'=>$id];
        self::idle($uid);
        demand(self::compatible($id,$uid),'Không thể tham gia phòng này.',403);
        if(!empty($a['token'])){
            $token=field($a,'token',43,43);
            // Vé chơi có thể dùng để xem. Vé xem chỉ hợp lệ ở thao tác watch, kể cả khi ghế vừa trống.
            $inv=row('SELECT * FROM invitations WHERE room_id=? AND token_hash IN (?,?) AND used_at IS NULL AND expires_at>NOW(3) FOR UPDATE',
                [$id,digest($token),$watch?digest('watch:'.$token):null]);
            demand($inv && val('SELECT 1 FROM room_seats WHERE room_id=? AND user_id=?',[$id,$inv['sender_id']]) && (!$inv['recipient_id']||$inv['recipient_id']===$uid) && !blocked($inv['sender_id'],$uid),'Lời mời đã dùng, hết hạn hoặc không dành cho bạn.',403);
            query('UPDATE invitations SET used_at=NOW(3) WHERE id=?',[$inv['id']]);
        }elseif($r['access_mode']!=='public'){
            $pin=field($a,'pin',0,6,'');
            demand(hash_equals($r['secret_hash'],hash_hmac('sha256',$pin,keyFor('room'),true)),'Mã bảo vệ không đúng.',403);
        }
        if($watch){
            demand($r['allow_spectators'],'Phòng không cho phép khán giả.',403);
            query('INSERT INTO spectators(room_id,user_id) VALUES (?,?)',[$id,$uid]);
        }else{
            demand($r['mode']==='casual','Hãy dùng ghép hạng để vào bàn xếp hạng.',403);
            self::seat($r,$uid,false);
        }
        self::changed($id);
        return ['id'=>$id];
    }
    private static function invite(array $r,array $a,array $u): array {
        $id=$r['id'];
        $full=$r['state']==='playing' || val('SELECT COUNT(*) FROM room_seats WHERE room_id=?',[$id])>=$r['capacity'];
        // Giữ đúng vai trò đã chọn khi mở hộp mời. Bản cũ không gửi watch thì xét trạng thái phòng.
        $watch=array_key_exists('watch',$a)?flag($a['watch']):$full;
        demand($r['mode']==='casual','Phòng xếp hạng không nhận lời mời.',409);
        demand($watch || !$full,$r['allow_spectators']
            ?'Bàn vừa đủ người hoặc đã bắt đầu. Đóng cửa sổ này rồi chọn Mời xem để mời khán giả.'
            :'Bàn đã đủ người hoặc đang chơi và không nhận khán giả.',409);
        demand(!$watch || $r['allow_spectators'],'Phòng không cho phép khán giả.',409);
        $other=empty($a['user'])?null:num($a['user']);
        if($other)demand(friends($u['id'],$other)&&!blocked($u['id'],$other),'Chỉ có thể gửi đến bạn bè.',403);
        $token=opaque();
        query("INSERT INTO invitations(room_id,sender_id,recipient_id,token_hash,expires_at) VALUES (?,?,?,?,NOW(3)+INTERVAL 15 MINUTE)",[$id,$u['id'],$other,digest($watch?'watch:'.$token:$token)]);
        // Giữ đường dẫn và bản băm của vé chơi cũ. Chế độ xem có đường dẫn riêng.
        $link='#invite/'.$r['code'].'/'.($watch?'watch/':'').$token;
        if($other){
            notify($other,$watch?'Lời mời xem bàn':'Lời mời chơi cùng',$u['display_name'].($watch?' mời bạn xem ':' mời bạn vào ').$r['name'],$link,'invite');
            Mail::invite($other,$u['display_name'],$r['name'],$link,$watch);
        }
        return ['url'=>config('url').'/?room='.$r['code'].$link];
    }
    public static function close(int $id): void {
        $users=self::audience($id);
        query("UPDATE rooms SET state='closed',version=version+1,touched_at=NOW(3) WHERE id=?",[$id]);
        query('DELETE FROM room_seats WHERE room_id=?',[$id]);
        query('DELETE FROM spectators WHERE room_id=?',[$id]);
        query('UPDATE invitations SET used_at=NOW(3) WHERE room_id=? AND used_at IS NULL',[$id]);
        queueEvent('table',$users,['id'=>$id,'closed'=>true]);
        queueEvent('lobby');
    }
    public static function remove(array $r,int $seat): void {
        $id=$r['id'];
        $old=val('SELECT user_id FROM room_seats WHERE room_id=? AND seat_no=?',[$id,$seat]);
        demand($old!==false,'Ghế đang trống.');
        query('DELETE FROM room_seats WHERE room_id=? AND seat_no=?',[$id,$seat]);
        // Mọi đường rời ghế đều qua đây, kể cả dọn ghế mất kết nối.
        // Thu hồi cả vé chơi lẫn vé xem của đúng người vừa rời.
        if($old!==null)query('UPDATE invitations SET used_at=NOW(3) WHERE room_id=? AND sender_id=? AND used_at IS NULL',[$id,$old]);
        if($old===$r['host_id']){
            $next=val('SELECT user_id FROM room_seats WHERE room_id=? AND user_id IS NOT NULL ORDER BY seat_no LIMIT 1',[$id]);
            if(!$next && $r['state']==='waiting'){self::close($id);queueEvent('table',[$old],['id'=>$id,'closed'=>true]);return;}
            if($next){
                query('UPDATE rooms SET host_id=? WHERE id=?',[$next,$id]);
                query('UPDATE room_seats SET ready=1 WHERE room_id=? AND user_id=?',[$id,$next]);
            }
        }
        self::changed($id,[$old]);
    }
    public static function action(string $op,array $a,array $u): array {
        $uid=$u['id'];
        if(in_array($op,['join','watch'],true))limit('join',(string)$uid,20,60);
        if(in_array($op,['create','quick','ranked','invite'],true))limit('room',(string)$uid,30,60);
        return tx(function()use($op,$a,$u,$uid){
            if(in_array($op,['create','quick','ranked'],true))return self::enter($op,$a,$u);
            if($op==='cancel'){query('DELETE FROM queue_entries WHERE user_id=?',[$uid]);return [];}
            if(in_array($op,['join','watch'],true))return self::join($a,$u,$op==='watch');
            $id=num($a['id']??0);
            $r=self::room($id);
            $my=val('SELECT seat_no FROM room_seats WHERE room_id=? AND user_id=?',[$id,$uid]);
            if(!$my && $op==='leave'){
                if(query('DELETE FROM spectators WHERE user_id=? AND room_id=?',[$uid,$id])->rowCount())self::changed($id,[],false);
                return [];
            }
            demand($my,'Bạn không có ghế trong phòng.',403);
            if($op==='invite')return self::invite($r,$a,$u);
            if($op==='leave' && $r['state']==='playing'){
                // Chỉ trả lại ghế khi đã bị loại. Lịch sử và điểm vẫn thuộc về người chơi cũ.
                $view=Play::view($id,$uid);
                demand($view['me']!==null && in_array($view['me'],$view['state']['out'],true),'Hãy kết thúc ván hoặc đầu hàng trước.',409);
                self::remove($r,$my);
                return [];
            }
            demand($r['state']==='waiting','Hãy kết thúc ván hoặc đầu hàng trước.',409);
            if($op==='leave'){self::remove($r,$my);return [];}
            if($op==='ready'){
                demand($uid!==$r['host_id'],'Chủ phòng luôn sẵn sàng.');
                query('UPDATE room_seats SET ready=? WHERE room_id=? AND user_id=?',[flag($a['ready']??null),$id,$uid]);
            }else{
                demand($r['host_id']===$uid,'Chỉ chủ phòng được thực hiện thao tác này.',403);
                if($op==='close'){self::close($id);return [];}
                if($op==='kick'){
                    $seat=num($a['seat']??0,1,6);
                    demand($seat!==$my,'Dùng nút rời phòng để nhường chủ phòng.');
                    self::remove($r,$seat);
                    return [];
                }
                if($op==='bot')self::seat($r,null,true,isset($a['seat'])?num($a['seat'],1,$r['capacity']):null);
                if($op==='settings'){
                    guardMember($u);
                    [$n,$secs,$rules]=self::options($a,$r);
                    [$mode,$hash]=self::access($a,$r);
                    $watch=flag($a['spectators']??true);
                    demand(val('SELECT MAX(seat_no) FROM room_seats WHERE room_id=?',[$id])<=$n,'Hãy dọn các ghế ngoài sức chứa mới trước.');
                    query("UPDATE rooms SET name=?,access_mode=?,secret_hash=?,capacity=?,rules=?,turn_seconds=?,allow_spectators=? WHERE id=?",
                        [field($a,'name',2,72),$mode,$hash,$n,$rules,$secs,$watch,$id]);
                    query("UPDATE room_seats SET ready=0 WHERE room_id=? AND user_id<>?",[$id,$uid]);
                    query("UPDATE invitations SET used_at=NOW(3) WHERE room_id=? AND used_at IS NULL",[$id]);
                    if(!$watch || $mode!==$r['access_mode'] || $hash!==$r['secret_hash']){
                        queueEvent('table',self::audience($id),['id'=>$id]);
                        query('DELETE FROM spectators WHERE room_id=?',[$id]);
                    }
                }
                if($op==='start')Play::begin($r);
            }
            self::changed($id);
            return ['id'=>$id];
        });
    }
}
