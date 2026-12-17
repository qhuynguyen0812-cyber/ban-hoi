<?php
declare(strict_types=1);
namespace BanHoi;

final class Community {
    private static function pair(int $uid,int $other): array {
        demand($uid!==$other && val("SELECT 1 FROM users WHERE id=? AND status='active' AND role<>'guest'",[$other]),'Không tìm thấy người chơi.',404);
        return [min($uid,$other),max($uid,$other)];
    }
    private static function friend(array $a,array $u): array {
        $uid=$u['id'];$other=num($a['user']??null);
        $pair=self::pair($uid,$other);
        $op=choice($a['do']??null,['request','accept','remove','block','unblock']);
        rows('SELECT id FROM users WHERE id IN (?,?) ORDER BY id FOR UPDATE',$pair);
        $f=row('SELECT * FROM friendships WHERE low_id=? AND high_id=? FOR UPDATE',$pair);
        if($op==='block'){
            query('INSERT IGNORE INTO blocks(blocker_id,blocked_id) VALUES (?,?)',[$uid,$other]);
            query('DELETE FROM friendships WHERE low_id=? AND high_id=?',$pair);
            query('UPDATE invitations SET used_at=NOW(3) WHERE used_at IS NULL AND ((sender_id=? AND recipient_id=?) OR (sender_id=? AND recipient_id=?))',[$uid,$other,$other,$uid]);
        }elseif($op==='unblock'){
            query('DELETE FROM blocks WHERE blocker_id=? AND blocked_id=?',[$uid,$other]);
        }elseif($op==='remove'){
            query('DELETE FROM friendships WHERE low_id=? AND high_id=?',$pair);
        }else{
            demand(!blocked($uid,$other),'Không thể kết bạn với người này.',403);
            if($op==='request'){
                demand(!$f,'Đã kết bạn hoặc có lời mời đang chờ.',409);
                query("INSERT INTO friendships(low_id,high_id,requested_by,status) VALUES(?,?,?,'pending')",[...$pair,$uid]);
                notify($other,'Lời mời kết bạn',$u['display_name'].' muốn kết bạn với bạn.','#friends','friend');
            }else{
                demand($f && $f['status']==='pending' && $f['requested_by']===$other,'Không có lời mời phù hợp.',409);
                query("UPDATE friendships SET status='accepted' WHERE low_id=? AND high_id=?",$pair);
                notify($other,'Bạn mới',$u['display_name'].' đã nhận lời kết bạn.','#profile/'.$uid,'friend');
            }
        }
        queueEvent('social',[$uid,$other]);
        return [];
    }
    private static function friendsOf(int $uid): array {
        $list=rows("SELECT u.id,u.display_name,u.avatar_url,u.username,u.last_seen>NOW(3)-INTERVAL 25 SECOND AS online,f.status,f.requested_by
            FROM friendships f JOIN users u ON u.id=IF(f.low_id=?,f.high_id,f.low_id)
            WHERE (f.low_id=? OR f.high_id=?) AND u.status='active' ORDER BY online DESC,u.display_name",[$uid,$uid,$uid]);
        $blocked=rows("SELECT u.id,u.display_name,u.username,u.avatar_url FROM blocks b JOIN users u ON b.blocked_id=u.id WHERE b.blocker_id=?",[$uid]);
        return compact('list','blocked');
    }
    private static function filtered(string $s): string {
        $s=preg_replace('/\p{Cf}/u','',$s);
        $s=preg_replace('/(?<![\pL\d])(?:đ[ịi]t\s*m[ẹe]|đ[mM]|đ[ụu]\s*m[áa]|l[ồo]n|c[ặa]c|fuck|shit|clm|vcl|đcm)(?![\pL\d])/iu','•••',$s);
        demand(trim($s)!=='','Nội dung trống.');
        return $s;
    }
    private static function channel(array $a,array $u,bool $send): array {
        $uid=$u['id'];
        if(isset($a['room'])){
            $room=num($a['room']);
            $player=val('SELECT 1 FROM room_seats WHERE room_id=? AND user_id=?',[$room,$uid]);
            demand($player || (!$send && val('SELECT 1 FROM spectators WHERE room_id=? AND user_id=?',[$room,$uid])),'Chỉ người ngồi tại bàn có thể trò chuyện.',403);
            return [$room,null];
        }
        guardMember($u);
        $other=num($a['user']??null);
        $pair=self::pair($uid,$other);
        if($send)rows('SELECT id FROM users WHERE id IN (?,?) ORDER BY id FOR UPDATE',$pair);
        demand(friends($uid,$other) && !blocked($uid,$other),'Chỉ có thể nhắn riêng với bạn bè.',403);
        return [null,$other];
    }
    private static function messages(array $a,array $u): array {
        [$rid,$peer]=self::channel($a,$u,false);
        $uid=$u['id'];
        $filter=$rid?'m.room_id=?':'((m.sender_id=? AND m.recipient_id=?) OR (m.recipient_id=? AND m.sender_id=?))';
        $args=$rid?[$rid]:[$peer,$uid,$peer,$uid];
        if(!empty($a['before'])){$filter.=' AND m.id<?';$args[]=num($a['before']);}
        $items=rows("SELECT m.id,m.sender_id,m.body,m.sent_at,u.display_name,u.avatar_url,u.role FROM messages m JOIN users u ON m.sender_id=u.id
            WHERE $filter AND m.hidden_at IS NULL AND NOT EXISTS(SELECT 1 FROM blocks b WHERE (b.blocker_id=? AND b.blocked_id=m.sender_id) OR (b.blocked_id=? AND b.blocker_id=m.sender_id))
            ORDER BY m.id DESC LIMIT 51",[...$args,$uid,$uid]);
        return ['items'=>array_reverse(array_slice($items,0,50)),'more'=>count($items)>50];
    }
    private static function send(array $a,array $u): array {
        [$rid,$peer]=self::channel($a,$u,true);
        $body=self::filtered(field($a,'body',1,600));
        $id=insert('INSERT INTO messages(sender_id,room_id,recipient_id,body) VALUES (?,?,?,?)',[$u['id'],$rid,$peer,$body]);
        if($peer){
            queueEvent('dm',[$u['id'],$peer],['from'=>$u['id'],'to'=>$peer]);
            notify($peer,'Tin nhắn từ '.$u['display_name'],'Mở cuộc trò chuyện riêng.','#dm/'.$u['id'],'message');
        }else queueEvent('chat',Rooms::audience($rid),['id'=>$rid]);
        return compact('id');
    }
    private static function report(array $a,array $u): array {
        $uid=$u['id']; $other=num($a['user']??null);
        demand($uid!==$other && val("SELECT 1 FROM users WHERE id=? AND status<>'deleted'",[$other]),'Không thể báo cáo tài khoản này.');
        $reason=field($a,'reason',3,500);
        $mid=$cid=$message=null;
        if(isset($a['match'])){
            $mid=num($a['match']);
            demand(val("SELECT COUNT(*) FROM match_players WHERE match_id=? AND user_id IN (?,?)",[$mid,$uid,$other])===2,'Bạn không ở trong ván này.',403);
        }
        if(isset($a['comment'])){
            $cid=num($a['comment']);
            demand(val("SELECT id FROM comments WHERE id=? AND author_id=? AND visibility='visible'",[$cid,$other]),'Không tìm thấy bình luận.',404);
        }elseif(isset($a['message'])){
            $message=num($a['message']);
            // Khán giả được báo cáo đúng tin họ có thể đọc, nhưng vẫn không được gửi tin vào bàn.
            $visible=val("SELECT m.id FROM messages m WHERE m.id=? AND m.sender_id=? AND m.hidden_at IS NULL
                AND (m.recipient_id=? OR EXISTS(SELECT 1 FROM room_seats WHERE user_id=? AND room_id=m.room_id)
                    OR EXISTS(SELECT 1 FROM spectators WHERE user_id=? AND room_id=m.room_id))",
                [$message,$other,$uid,$uid,$uid]);
            demand($visible && !blocked($uid,$other),'Không tìm thấy tin nhắn.',404);
        }
        $id=insert('INSERT INTO reports(reporter_id,target_id,match_id,comment_id,message_id,reason) VALUES (?,?,?,?,?,?)',[$uid,$other,$mid,$cid,$message,$reason]);
        return compact('id');
    }
    private static function played(int $uid,int $game): bool {
        return (bool)val("SELECT 1 FROM match_players p JOIN matches m ON p.match_id=m.id
            WHERE p.user_id=? AND m.game_id=? AND m.state='finished' LIMIT 1",[$uid,$game]);
    }
    private static function comment(array $a,array $u): array {
        $uid=$u['id']; $op=choice($a['do']??null,['new','edit','delete']);
        if($op!=='new'){
            $id=num($a['id']??null);
            $c=row("SELECT * FROM comments WHERE id=? AND author_id=? AND visibility<>'deleted' FOR UPDATE",[$id,$uid]);
            demand($c,'Bạn không có quyền sửa bình luận này.',403);
            if($op==='delete'){
                query("UPDATE comments SET visibility='deleted',body='Đã xóa',updated_at=NOW(3) WHERE id=?",[$id]);
                return [];
            }
            $stars=$c['parent_id']?null:num($a['stars']??null,1,5);
            query('UPDATE comments SET body=?,stars=?,updated_at=NOW(3) WHERE id=?',[self::filtered(field($a,'body',1,1800)),$stars,$id]);
        }else{
            $g=Catalog::game($a);
            $body=self::filtered(field($a,'body',1,1800));
            $parent=$stars=null;
            if(!empty($a['parent'])){
                $parent=num($a['parent']);
                $p=row("SELECT author_id FROM comments WHERE id=? AND game_id=? AND visibility='visible' AND parent_id IS NULL FOR UPDATE",[$parent,$g['id']]);
                demand($p,'Bình luận gốc không còn khả dụng.',404);
            }else{
                demand(self::played($uid,$g['id']),'Hãy hoàn tất một ván trò này trước khi đánh giá.',403);
                $stars=num($a['stars']??null,1,5);
                demand(!val("SELECT 1 FROM comments WHERE game_id=? AND review_by=?",[$g['id'],$uid]),'Bạn đã đánh giá trò này. Hãy sửa đánh giá cũ.',409);
            }
            $id=insert('INSERT INTO comments(author_id,game_id,body,stars,parent_id) VALUES (?,?,?,?,?)',[$uid,$g['id'],$body,$stars,$parent]);
            if($parent && $p['author_id']!==$uid && !blocked($uid,$p['author_id']))
                notify($p['author_id'],'Có người trả lời bạn',$u['display_name'].' đã trả lời ở '.$g['name'],'#game/'.$g['slug'],'comment');
        }
        return compact('id');
    }
    private static function comments(array $a,?array $u): array {
        $uid=$u['id']??0;
        $g=Catalog::game($a);
        [$size,$skip,$page]=pageArgs($a,8);
        $sql="SELECT c.id,c.parent_id,c.stars,c.body,c.author_id,c.created_at,c.updated_at,u.display_name,u.avatar_url,
            (SELECT COUNT(*) FROM comment_likes l WHERE l.comment_id=c.id) AS likes,
            EXISTS (SELECT 1 FROM comment_likes l WHERE l.comment_id=c.id AND l.user_id=?) AS liked
            FROM comments c JOIN users u ON u.id=c.author_id WHERE c.visibility='visible' AND c.game_id=?";
        $orders=($a['sort']??'')==='likes'?'likes DESC,c.id DESC':'c.id DESC';
        $items=rows($sql." AND c.parent_id IS NULL ORDER BY $orders LIMIT ? OFFSET ?",[$uid,$g['id'],$size,$skip]);
        $total=$g['reviews'];
        $replies=$items?rows($sql.' AND c.parent_id IN ('.implode(',',array_map('intval',array_column($items,'id'))).') ORDER BY c.id',[$uid,$g['id']]):[];
        $mine=row("SELECT id,stars,body,visibility FROM comments WHERE game_id=? AND review_by=?",[$g['id'],$uid]);
        $canReview=$uid && $u['role']!=='guest' && self::played($uid,$g['id']);
        return compact('items','total','page','size','replies','mine','canReview');
    }
    public static function action(string $op,array $a,array $u): array {
        $uid=$u['id'];
        if(!in_array($op,['message','read','report'],true))guardMember($u);
        limit('community-'.$op,(string)$uid,match($op){'message'=>35,'report'=>6,'support'=>3,default=>30},60);
        return tx(function()use($op,$a,$u,$uid){
            if($op==='friend')return self::friend($a,$u);
            if($op==='message')return self::send($a,$u);
            if($op==='support'){
                $id=insert("INSERT INTO reports(reporter_id,reason) VALUES (?,?)",[$uid,field($a,'body',3,490)]);
                return ['id'=>$id];
            }
            if($op==='report')return self::report($a,$u);
            if($op==='comment')return self::comment($a,$u);
            if($op==='like'){
                $id=num($a['id']??null);
                demand(row("SELECT id FROM comments WHERE id=? AND visibility='visible' FOR UPDATE",[$id]),'Bình luận không tồn tại.',404);
                if(flag($a['value']??null))query('INSERT IGNORE INTO comment_likes(comment_id,user_id) VALUES (?,?)',[$id,$uid]);
                else query('DELETE FROM comment_likes WHERE comment_id=? AND user_id=?',[$id,$uid]);
            }else{
                if(isset($a['id']))query('UPDATE notifications SET read_at=NOW(3) WHERE user_id=? AND id=?',[$uid,num($a['id'])]);
                else query('UPDATE notifications SET read_at=NOW(3) WHERE user_id=? AND read_at IS NULL',[$uid]);
            }
            return [];
        });
    }
    public static function get(string $op,array $a,?array $u): array {
        if($op==='comments')return self::comments($a,$u);
        if($op==='messages')return self::messages($a,$u);
        if($op==='friends'){guardMember($u);return self::friendsOf($u['id']);}
        $items=rows('SELECT id,kind,content,read_at,created_at FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 60',[$u['id']]);
        foreach($items as &$item)$item['content']=decode($item['content']);
        return compact('items');
    }
}
