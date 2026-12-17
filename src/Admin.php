<?php
declare(strict_types=1);
namespace BanHoi;
final class Admin {
    public static function read(array $a,array $u): array {
        guardAdmin($u);
        $type=choice($a['type']??'overview',['overview','users','rooms','games','reports','comments','audit','mail']);
        if($type==='overview'){
            $stats=row("SELECT (SELECT COUNT(*) FROM users WHERE role<>'guest' AND status<>'deleted') AS users,
                (SELECT COUNT(*) FROM users WHERE status='active' AND last_seen>NOW(3)-INTERVAL 25 SECOND) AS online,
                (SELECT COUNT(*) FROM matches) AS matches,(SELECT COUNT(*) FROM rooms WHERE state<>'closed') AS rooms,
                (SELECT COUNT(*) FROM reports WHERE status='pending') AS reports,
                (SELECT COUNT(*) FROM outbox WHERE channel='email' AND sent_at IS NULL) AS mail");
            $days=rows("WITH RECURSIVE cal AS (SELECT DATE(NOW()+INTERVAL 7 HOUR)-INTERVAL 13 DAY AS day UNION ALL SELECT day+INTERVAL 1 DAY FROM cal WHERE day<DATE(NOW()+INTERVAL 7 HOUR))
                SELECT day,(SELECT COUNT(*) FROM matches WHERE started_at>=day-INTERVAL 7 HOUR AND started_at<day+INTERVAL 17 HOUR) AS games,
                (SELECT COUNT(*) FROM users WHERE role<>'guest' AND created_at>=day-INTERVAL 7 HOUR AND created_at<day+INTERVAL 17 HOUR) AS members FROM cal ORDER BY day");
            $mailMode=config('mail')['mode'];
            return compact('stats','days','mailMode');
        }
        [$size,$skip,$page]=pageArgs($a,15);
        $term=field($a,'q',0,80,'');
        $q=pattern($term);
        $login=preg_match('/^[a-z0-9_]*$/iD',$term)?$q:null;
        $roomCode=preg_match('/^[0-9]{0,6}$/D',$term)?$q:null;
        [$select,$from,$params,$sort]=match($type){
            'users'=>['id,username,display_name,avatar_url,role,status,last_seen,created_at',"FROM users WHERE status<>'deleted' AND (username LIKE ? ESCAPE '!' OR display_name LIKE ? ESCAPE '!')",[$login,$q],'id DESC'],
            'rooms'=>['r.id,r.name,r.code,r.mode,r.state,g.name AS game,v.occupied,r.capacity,r.touched_at',
                "FROM rooms r JOIN games g ON g.id=r.game_id JOIN room_availability v ON v.room_id=r.id WHERE r.state<>'closed' AND (r.name LIKE ? ESCAPE '!' OR r.code LIKE ? ESCAPE '!' OR g.name LIKE ? ESCAPE '!')",[$q,$roomCode,$q],'r.id DESC'],
            'games'=>['id,name,slug,default_rules,enabled,rules_version','FROM games',[],'id ASC'],
            'reports'=>['r.id,r.target_id,r.reason,r.reply_text,r.status,r.reporter_id,r.match_id,r.message_id,r.comment_id,r.created_at,a.display_name AS reporter,b.display_name AS target,c.body AS comment_body,m.body AS message_body',
                "FROM reports r JOIN users a ON a.id=r.reporter_id LEFT JOIN users b ON b.id=r.target_id LEFT JOIN comments c ON c.id=r.comment_id LEFT JOIN messages m ON m.id=r.message_id WHERE (r.reason LIKE ? ESCAPE '!' OR b.display_name LIKE ? ESCAPE '!')",[$q,$q],"r.status='pending' DESC,r.id DESC"],
            'comments'=>['c.id,c.body,c.stars,c.author_id,c.visibility,c.created_at,u.display_name,g.name AS game',
                "FROM comments c JOIN users u ON u.id=c.author_id JOIN games g ON g.id=c.game_id WHERE c.visibility<>'deleted' AND (c.body LIKE ? ESCAPE '!' OR u.display_name LIKE ? ESCAPE '!')",[$q,$q],'c.id DESC'],
            'audit'=>['a.id,u.display_name,a.action_name,a.target_type,a.target_id,a.reason,a.created_at',
                "FROM audit_log a JOIN users u ON u.id=a.admin_id WHERE a.reason LIKE ? ESCAPE '!'",[$q],'a.id DESC'],
            'mail'=>['id,recipient_id,attempts,due_at,last_error,sent_at',"FROM outbox WHERE channel='email'",[],'id DESC']
        };
        $total=val("SELECT COUNT(*) $from",$params);
        $items=rows("SELECT $select $from ORDER BY $sort LIMIT ? OFFSET ?",[...$params,$size,$skip]);
        if($type==='games')foreach($items as &$it)$it['default_rules']=decode($it['default_rules']);
        return compact('items','total','size','page');
    }
    public static function action(array $a,array $u): array {
        guardAdmin($u);
        $op=choice($a['do']??null,['status','role','game','comment','report','message','close','broadcast','newsletter']);
        $id=in_array($op,['broadcast','newsletter'],true)?null:num($a['id']??null);
        $reason=field($a,'reason',3,500);
        limit('admin-ops',(string)$u['id'],50,60);
        return tx(function()use($a,$u,$op,$id,$reason){
            demand(val("SELECT id FROM users WHERE id=? AND role='admin' AND status='active' FOR UPDATE",[$u['id']]),'Quyền đã thay đổi.',403);
            $response=[];
            switch($op){
                case 'status':
                case 'role':
                    $user=row("SELECT * FROM users WHERE id=? AND status<>'deleted' FOR UPDATE",[$id]);
                    demand($user && $user['id']!==$u['id'],'Không thể tự thay đổi quyền hoặc tự khóa.',403);
                    if($op==='role'){
                        demand($user['role']!=='guest','Không thể phân quyền cho khách.');
                        query("UPDATE users SET role=? WHERE id=?",[choice($a['value']??null,['member','admin']),$id]);
                    }else{
                        $status=choice($a['value']??null,['active','locked']);
                        query('UPDATE users SET status=? WHERE id=?',[$status,$id]);
                        if($status==='locked'){
                            query('DELETE FROM queue_entries WHERE user_id=?',[$id]);
                            $seat=row('SELECT s.room_id,s.seat_no,r.state FROM room_seats s JOIN rooms r ON r.id=s.room_id WHERE s.user_id=? FOR UPDATE',[$id]);
                            if($seat && $seat['state']==='waiting')Rooms::remove(Rooms::room($seat['room_id']),$seat['seat_no']);
                        }
                    }
                    Auth::revoke($id);
                    break;
                case 'game':
                    $g=row('SELECT * FROM games WHERE id=? FOR UPDATE',[$id]);
                    demand($g && is_array($a['rules']??null));
                    $rules=Rooms::rule($g['slug'],$a['rules']);
                    $enabled=flag($a['enabled']??null);
                    query('UPDATE games SET enabled=?,default_rules=?,rules_version=rules_version+1 WHERE id=?',[$enabled,encode($rules),$id]);
                    if(!$enabled){
                        $players=array_column(rows('SELECT user_id FROM queue_entries WHERE game_id=?',[$id]),'user_id');
                        query('DELETE FROM queue_entries WHERE game_id=?',[$id]);
                        queueEvent('queue',$players);
                    }
                    queueEvent('lobby');
                    break;
                case 'comment':
                    $v=choice($a['value']??null,['visible','hidden','deleted']);
                    demand(val("SELECT id FROM comments WHERE id=? AND visibility<>'deleted' FOR UPDATE",[$id]),'Bình luận không còn.',404);
                    query("UPDATE comments SET visibility=?,body=IF(?='deleted','Đã xóa',body),updated_at=NOW(3) WHERE id=?",[$v,$v,$id]);
                    break;
                case 'message':
                    demand(val('SELECT 1 FROM reports WHERE message_id=?',[$id]),'Chỉ xử lý tin bị báo cáo.',403);
                    $msg=row('SELECT room_id,sender_id,recipient_id FROM messages WHERE id=? FOR UPDATE',[$id]);
                    demand($msg,'Tin nhắn không còn.',404);
                    query('UPDATE messages SET hidden_at=NOW(3) WHERE id=?',[$id]);
                    if($msg['room_id'])queueEvent('chat',Rooms::audience($msg['room_id']),['id'=>$msg['room_id']]);
                    else queueEvent('dm',[$msg['sender_id'],$msg['recipient_id']],['from'=>$msg['sender_id'],'to'=>$msg['recipient_id'],'moderated'=>true]);
                    break;
                case 'report':
                    $v=choice($a['value']??null,['resolved','dismissed']);
                    $report=row("SELECT * FROM reports WHERE id=? AND status='pending' FOR UPDATE",[$id]);
                    demand($report,'Báo cáo đã xử lý hoặc không tồn tại.',409);
                    $responseText=field($a,'reply',0,480,'');
                    $label=$report['target_id']===null?'Phản hồi kỹ thuật':'Báo cáo';
                    query("UPDATE reports SET status=?,handled_by=?,reply_text=? WHERE id=?",[$v,$u['id'],$responseText?:null,$id]);
                    notify($report['reporter_id'],$label.' #'.$id.' đã được xem xét',$responseText?:($v==='resolved'?'Quản trị viên đã xử lý phản ánh.':'Chưa đủ căn cứ để xử lý.'),'','report');
                    break;
                case 'close':
                    Play::voidRoom(Rooms::room($id));
                    break;
                case 'broadcast':
                case 'newsletter':
                    $title=field($a,'title',1,100);$body=field($a,'body',1,1800);
                    if($op==='newsletter')$response['count']=Mail::broadcast($title,$body);
                    else{
                        $response['count']=query("INSERT INTO notifications(user_id,kind,content) SELECT u.id,'system',? FROM users u JOIN preferences p ON p.user_id=u.id WHERE status='active' AND role<>'guest' AND web_on=1",
                            [encode(['title'=>$title,'text'=>$body,'link'=>''])])->rowCount();
                        queueEvent('broadcast');
                    }
                    break;
            }
            query('INSERT INTO audit_log(admin_id,action_name,target_type,target_id,reason) VALUES (?,?,?,?,?)',
                [$u['id'],$op,in_array($op,['role','status'],true)?'user':$op,$id,$reason]);
            return $response;
        });
    }
}
