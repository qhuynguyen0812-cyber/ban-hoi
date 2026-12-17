<?php
declare(strict_types=1);
namespace BanHoi;
use PHPMailer\PHPMailer\PHPMailer;

final class Mail {
    private static function token(int $uid,string $email,string $purpose,int $ttl): string {
        $code=opaque();
        if($purpose!=='unsubscribe')
            query('UPDATE account_tokens SET used_at=NOW(3) WHERE user_id=? AND purpose=? AND used_at IS NULL',[$uid,$purpose]);
        query('INSERT INTO account_tokens(token_hash,user_id,purpose,target_email,expires_at) VALUES (?,?,?,?,?)',
            [digest($code),$uid,$purpose,$email,stamp(nowMs()+$ttl*1000)]);
        return $code;
    }
    private static function add(int $uid,string $to,string $kind,string $subject,string $text,string $button,string $link,?string $unsub=null): void {
        // Không ghi mã khôi phục dạng rõ vào bảng công việc.
        $plain=encode(compact('to','kind','subject','text','button','link','unsub'));
        $iv=random_bytes(12);
        $encrypted=openssl_encrypt($plain,'aes-256-gcm',keyFor('mail'),OPENSSL_RAW_DATA,$iv,$tag,(string)$uid);
        demand($encrypted!==false,'Không thể tạo thư.',500);
        query("INSERT INTO outbox(channel,recipient_id,dedup_key,payload,due_at) VALUES('email',?,?,?,NOW(3))",
            [$uid,opaque(),encode(['data'=>base64_encode($iv.$tag.$encrypted)])]);
    }
    public static function verification(int $id,string $to,bool $welcome=false,bool $change=false): void {
        $key=self::token($id,$to,$change?'change_email':'verify_email',86400);
        self::add($id,$to,$change?'change':'verify',$welcome?'Chào mừng bạn đến Bàn Hội':'Xác thực địa chỉ email',
            ($welcome?"Chúc bạn có thật nhiều ván vui!\n\n":'').'Hãy xác nhận đây là email của bạn để có thể đặt lại mật khẩu. Liên kết dùng một lần trong 24 giờ.',
            'Xác nhận email','#verify/'.$key);
    }
    public static function reset(int $id,string $to): void {
        $key=self::token($id,$to,'reset_password',1800);
        self::add($id,$to,'reset','Đặt lại mật khẩu Bàn Hội','Liên kết có hiệu lực 30 phút. Nếu bạn không yêu cầu thay đổi, hãy bỏ qua thư này.','Chọn mật khẩu mới','#reset/'.$key);
    }
    public static function invite(int $id,string $sender,string $room,string $link,bool $watch=false): void {
        $to=val('SELECT email FROM users JOIN preferences p ON p.user_id=users.id WHERE users.id=? AND email_verified_at IS NOT NULL AND p.email_invites=1',[$id]);
        $role=$watch?'xem':'vào';
        if($to)self::add($id,$to,'invite',$watch?'Có bạn mời xem bàn':'Có bạn mời chơi cùng',
            "$sender mời bạn $role phòng “{$room}”. Liên kết dùng một lần trong 15 phút.",'Xem lời mời',$link);
    }
    public static function broadcast(string $title,string $body): int {
        $count=0;
        foreach(rows("SELECT u.id,u.email FROM users u JOIN preferences p ON p.user_id=u.id WHERE p.newsletter=1 AND u.email_verified_at IS NOT NULL AND u.status='active'") as $u){
            $unsub=self::token($u['id'],$u['email'],'unsubscribe',180*86400);
            self::add($u['id'],$u['email'],'newsletter',$title,$body,'Bảng xếp hạng','#ranking','#unsubscribe/'.$unsub);
            $count++;
        }
        return $count;
    }
    public static function digestWeek(): void {
        $local=(new \DateTimeImmutable('now',new \DateTimeZone('Asia/Ho_Chi_Minh')));
        if((int)$local->format('N')!==1 || (int)$local->format('H')<8)return;
        $today=$local->format('Y-m-d');
        if(val('SELECT 1 FROM weekly_digest WHERE week_of=?',[$today]))return;
        tx(function()use($today){
            if(!query('INSERT IGNORE INTO weekly_digest(week_of) VALUES (?)',[$today])->rowCount())return;
            $top=rows("SELECT u.display_name,SUM(CAST(p.elo_after AS SIGNED)-CAST(p.elo_before AS SIGNED)) AS delta FROM match_players p JOIN users u ON p.user_id=u.id JOIN matches m ON m.id=p.match_id
                WHERE m.state='finished' AND m.is_ranked AND u.status='active' AND m.ended_at>=? AND m.ended_at<? GROUP BY u.id ORDER BY delta DESC,u.id LIMIT 5",
                [gmdate('Y-m-d H:i:s',strtotime($today)-7*86400-25200),gmdate('Y-m-d H:i:s',strtotime($today)-25200)]);
            $text="Tuần mới, hẹn nhau một ván nhé!\n";
            if($top)$text.="\nNhững người chơi dẫn đầu tuần qua theo biến động Elo\n";
            foreach($top as $i=>$user)$text.=($i+1).'. '.$user['display_name'].' · '.sprintf('%+d',$user['delta'])." Elo\n";
            self::broadcast('Chuyện bàn chơi tuần này',$text);
        });
    }
    public static function process(): bool {
        $job=tx(function(){
            $q=row("SELECT * FROM outbox WHERE channel='email' AND sent_at IS NULL AND due_at<=NOW(3) AND (lease_until IS NULL OR lease_until<NOW(3)) AND attempts<5 ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED");
            if($q)query('UPDATE outbox SET lease_until=NOW(3)+INTERVAL 2 MINUTE,attempts=attempts+1 WHERE id=?',[$q['id']]);
            return $q;
        });
        if(!$job)return false;
        try{
            $uid=$job['recipient_id'];
            $buf=base64_decode(decode($job['payload'])['data']);
            $raw=openssl_decrypt(substr($buf,28),'aes-256-gcm',keyFor('mail'),OPENSSL_RAW_DATA,substr($buf,0,12),substr($buf,12,16),(string)$uid);
            $d=decode($raw);
            $u=row("SELECT u.email,u.email_verified_at,p.newsletter,p.email_invites FROM users u JOIN preferences p ON u.id=p.user_id WHERE u.id=? AND u.status='active'",[$uid]);
            $ok=$u && ($d['kind']==='change'||$u['email']===$d['to']);
            if(in_array($d['kind'],['newsletter','invite'],true))
                $ok=$ok && $u['email_verified_at'] && $u[$d['kind']==='newsletter'?'newsletter':'email_invites'];
            if($ok)self::deliver($job['id'],$d);
            query("UPDATE outbox SET sent_at=NOW(3),lease_until=NULL,last_error=NULL,payload=JSON_OBJECT('status',?) WHERE id=?",[$ok?'sent':'cancelled',$job['id']]);
        }catch(\Throwable $e){
            query("UPDATE outbox SET last_error=?,due_at=NOW(3)+INTERVAL ? SECOND,lease_until=NULL WHERE id=?",
                [get_class($e),min(3600,30*2**$job['attempts']),$job['id']]);
            error_log('Thư #'.$job['id'].' gặp lỗi '.get_class($e));
        }
        return true;
    }
    private static function deliver(int $id,array $d): void {
        $c=config('mail');
        $url=config('url').'/';
        $title=html($d['subject']);
        $text=nl2br(html($d['text']));
        $link=html($url.$d['link']);
        $button=html($d['button']);
        $footer=$d['unsub']?'<a href="'.html($url.$d['unsub']).'">Hủy đăng ký bản tin</a>':'<a href="'.$url.'#settings">Cài đặt nhận thư</a>';
        $body=<<<HTML
<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<body style="font:16px/1.65 Arial,sans-serif;background:#f5f5e9;color:#143b34;padding:22px">
<div style="background:white;max-width:520px;margin:auto;border-radius:22px;padding:32px">
<b style="font-size:22px;color:#087653">Bàn Hội</b><h1 style="font-size:24px">$title</h1>
<p>$text</p><p style="margin:30px 0"><a href="$link" style="padding:13px 22px;border-radius:12px;background:#126247;color:white;text-decoration:none">$button</a></p>
<p style="font-size:13px;color:#526863">Nếu nút không hoạt động, mở liên kết sau<br><span style="overflow-wrap:anywhere">$link</span></p><hr>$footer</div></body></html>
HTML;
        $mail=new PHPMailer(true);
        $mail->CharSet='UTF-8';
        $mail->setFrom($c['from'],'Bàn Hội');
        $mail->addAddress($d['to']);
        $mail->Subject=$d['subject'];
        $mail->isHTML(true);
        $mail->Body=$body;
        $mail->AltBody=$d['text']."\n".$url.$d['link'].($d['unsub']?"\nHủy nhận thư ".$url.$d['unsub']:'');
        if($c['mode']==='preview'){
            $dir=dataDir().'/thu-thu';
            if(!is_dir($dir))mkdir($dir,0700,true);
            $mail->preSend();
            demand(file_put_contents("$dir/$id-".$d['kind'].'.html',$body)!==false);
            demand(file_put_contents("$dir/$id.eml",$mail->getSentMIMEMessage())!==false);
            return;
        }
        demand($c['mode']==='smtp' && $c['host']!=='');
        $mail->isSMTP();
        $mail->Host=$c['host']; $mail->Port=(int)$c['port'];
        $mail->Timeout=15;
        $mail->SMTPAuth=$c['username']!=='';
        $mail->Username=$c['username']; $mail->Password=$c['password'];
        $mail->SMTPSecure=choice($c['encryption'],['tls','ssl']);
        $mail->send();
    }
}
