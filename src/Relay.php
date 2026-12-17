<?php
declare(strict_types=1);
namespace BanHoi;

final class Relay {
    public static function send(): void {
        $batch=rows("SELECT id,payload FROM outbox WHERE channel='socket' AND sent_at IS NULL AND due_at<=NOW(3) ORDER BY id LIMIT 120");
        if(!$batch)return;
        $events=array_map(fn($item)=>decode($item['payload']),$batch);
        $payload=encode(['time'=>nowMs(),'events'=>$events]);
        $internal=(config()['relayOrigin']??'')?:config('originSocket');
        demand(preg_match('~^http://127[.]0[.]0[.]1:[0-9]{1,5}$~D',$internal),'Địa chỉ chuyển tín hiệu nội bộ không hợp lệ.');
        $ch=curl_init($internal.'/events');
        curl_setopt_array($ch,[
            CURLOPT_POST=>true,CURLOPT_POSTFIELDS=>$payload,CURLOPT_RETURNTRANSFER=>true,
            CURLOPT_CONNECTTIMEOUT_MS=>200,CURLOPT_TIMEOUT_MS=>500,CURLOPT_NOPROXY=>'*',
            CURLOPT_HTTPHEADER=>['Content-Type: application/json','X-Signature: '.hash_hmac('sha256',$payload,keyFor('relay'))]
        ]);
        curl_exec($ch);
        $ok=curl_getinfo($ch,CURLINFO_RESPONSE_CODE)===204;
        $set=$ok?'sent_at=NOW(3)':"due_at=NOW(3)+INTERVAL 2 SECOND,attempts=LEAST(attempts+1,1000)";
        query("UPDATE outbox SET $set WHERE id IN (".implode(',',array_map('intval',array_column($batch,'id'))).')');
    }
    public static function clean(): void {
        query('DELETE FROM rate_limits WHERE window_start<NOW()-INTERVAL 1 DAY LIMIT 5000');
        query("DELETE FROM outbox WHERE (channel='socket' AND (sent_at IS NOT NULL OR due_at<NOW()-INTERVAL 5 MINUTE)) OR sent_at<NOW()-INTERVAL 14 DAY LIMIT 5000");
        query("DELETE FROM account_tokens WHERE expires_at<NOW()-INTERVAL 1 DAY LIMIT 1000");
        query("DELETE FROM oauth_pending WHERE expires_at<NOW() LIMIT 1000");
        query("DELETE FROM sessions WHERE expires_at<NOW()-INTERVAL 1 DAY LIMIT 1000");
        query("DELETE FROM invitations WHERE expires_at<NOW()-INTERVAL 1 DAY LIMIT 1000");
        $idle=rows("SELECT s.user_id,s.room_id,s.seat_no FROM room_seats s JOIN users u ON s.user_id=u.id JOIN rooms r ON r.id=s.room_id WHERE r.state='waiting' AND (u.status<>'active' OR u.last_seen IS NULL OR u.last_seen<NOW()-INTERVAL 3 MINUTE) LIMIT 100");
        foreach($idle as $s)tx(function()use($s){
            $id=$s['room_id'];
            $r=row("SELECT * FROM rooms WHERE id=? AND state='waiting' FOR UPDATE",[$id]);
            if($r && val("SELECT 1 FROM room_seats s JOIN users u ON s.user_id=u.id WHERE s.room_id=? AND s.user_id=? AND s.seat_no=? AND (u.status<>'active' OR u.last_seen IS NULL OR u.last_seen<NOW()-INTERVAL 3 MINUTE)",[$id,$s['user_id'],$s['seat_no']])) Rooms::remove($r,$s['seat_no']);
        });
        query("DELETE s FROM spectators s JOIN users u ON u.id=s.user_id WHERE u.last_seen IS NULL OR u.last_seen<NOW()-INTERVAL 2 MINUTE OR u.status<>'active'");
        query("UPDATE users SET status='deleted',display_name='Khách cũ',avatar_url=NULL WHERE role='guest' AND guest_until<NOW() AND status='active'");
    }
}
