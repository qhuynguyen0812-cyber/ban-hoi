<?php
declare(strict_types=1);
namespace BanHoi;

use Firebase\JWT\JWT;
use Firebase\JWT\Key;

final class Auth {
    // Dùng bí danh u cho users. Nhiều thiết bị chỉ tính một lần. Rời phiên
    // cuối có hiệu lực ngay, không cần xóa last_seen dùng cho đồng hồ ván.
    public const ONLINE_SQL="u.status='active' AND u.last_seen IS NOT NULL
        AND u.last_seen>NOW(3)-INTERVAL 25 SECOND
        AND (u.guest_until IS NULL OR u.guest_until>NOW(3))
        AND EXISTS (SELECT 1 FROM sessions live_session WHERE live_session.user_id=u.id
            AND live_session.revoked_at IS NULL AND live_session.expires_at>NOW(3)
            AND live_session.last_seen>NOW(3)-INTERVAL 25 SECOND)";
    public const AVATARS=['fox','panda','tiger','owl','frog','rabbit','cat','bear','penguin','koala','dog','chick'];
    // Trình duyệt dùng chung cookie trên các cổng của cùng một máy. Tách phiên theo địa chỉ website.
    private static function cookieName(string $name): string {
        return 'bh_'.substr(hash('sha256',config('url')),0,10).'_'.$name;
    }
    public static function readCookie(string $name): string {
        $value=$_COOKIE[self::cookieName($name)]??'';
        return is_string($value)?$value:'';
    }
    public static function cookie(string $name,string $value,int $until): void {
        setcookie(self::cookieName($name),$value,['path'=>'/','expires'=>$until,'secure'=>str_starts_with(config('url'),'https:'),
            'samesite'=>'Lax','httponly'=>true]);
        $_COOKIE[self::cookieName($name)]=$value;
    }
    public static function csrf(): string {
        $seed=self::readCookie('csrf');
        if(!is_string($seed)||!preg_match('/^[\w-]{43}$/D',$seed)){
            $seed=opaque();
            self::cookie('csrf',$seed,time()+30*86400);
        }
        return hash_hmac('sha256',$seed,keyFor('csrf'));
    }
    public static function checkRequest(): void {
        demand(($_SERVER['HTTP_ORIGIN']??'')===config('url') && hash_equals(self::csrf(),$_SERVER['HTTP_X_CSRF']??''),
            'Phiên biểu mẫu đã thay đổi. Vui lòng tải lại trang.',403);
        demand(strtolower(trim(explode(';',$_SERVER['CONTENT_TYPE']??'')[0]))==='application/json','Định dạng không hỗ trợ.',415);
    }
    private static function claims(string $type): ?object {
        try{
            $c=JWT::decode(self::readCookie($type),new Key(keyFor($type),'HS256'));
            return $c->iss===config('url') && $c->aud==='banhoi' && $c->typ===$type ? $c : null;
        }catch(\Throwable){return null;}
    }
    private static bool $renewSoon=false;
    // Chỉ phiên đã xác thực của yêu cầu hiện tại mới được ghi nhận.
    private static ?int $pendingSession=null;
    public static function renewSoon(): bool {return self::$renewSoon;}
    public static function current(bool $required=true,bool $withFavorites=true): ?array {
        $c=self::claims('access');
        $u=$c ? row("SELECT u.id,u.username,u.display_name,u.avatar_url,u.role,u.email,u.email_verified_at,u.bio,u.country,u.experience,u.guest_until,u.created_at,
            p.sound_on,p.web_on,p.theme,p.email_invites,p.newsletter,s.expires_at AS session_until,
            (s.last_seen IS NULL OR s.last_seen<NOW(3)-INTERVAL 4 SECOND) AS session_due
            FROM sessions s JOIN users u ON u.id=s.user_id JOIN preferences p ON p.user_id=u.id
            WHERE s.id=? AND u.id=? AND s.revoked_at IS NULL AND s.expires_at>NOW(3) AND u.status='active'
            AND (u.guest_until IS NULL OR u.guest_until>NOW(3))",[$c->sid,$c->sub]) : null;
        demand(!$required || $u,'Phiên đã hết hạn. Vui lòng đăng nhập lại.',401);
        // Báo sớm để ván dài không bị gián đoạn ở phút 15. Không tiết lộ token,
        // không tự kéo dài hạn tuyệt đối của tài khoản khách hoặc phiên làm mới.
        self::$renewSoon=$u && $c->exp<=time()+90 && millis($u['session_until'])>$c->exp*1000
            && self::readCookie('refresh')!=='';
        self::$pendingSession=$u && $u['session_due']?(int)$c->sid:null;
        if($u)unset($u['session_until'],$u['session_due']);
        // Các lệnh chơi chỉ cần phiên, không tải lại sở thích sau từng nước.
        if($u && $withFavorites)$u['favorites']=$u['role']==='guest'?[]:Catalog::favorites($u['id']);
        return $u;
    }
    public static function touch(int $id): void {
        if(self::$pendingSession!==null){
            query('UPDATE sessions SET last_seen=NOW(3) WHERE id=? AND user_id=? AND revoked_at IS NULL
                AND (last_seen IS NULL OR last_seen<NOW(3)-INTERVAL 4 SECOND)',[self::$pendingSession,$id]);
            self::$pendingSession=null;
        }
        // Nhịp thường không cần khóa bàn. Khi nối lại sau một quãng vắng dài, giữ
        // mốc quá hạn của ván hạng trước khi cập nhật last_seen, kể cả khi worker bị chậm.
        $changed=query('UPDATE users SET last_seen=NOW(3) WHERE id=? AND (last_seen IS NULL OR
            (last_seen<NOW(3)-INTERVAL 4 SECOND AND last_seen>NOW(3)-INTERVAL 16 SECOND))',[$id]);
        if($changed->rowCount() || !val('SELECT 1 FROM users WHERE id=? AND last_seen<=NOW(3)-INTERVAL 16 SECOND',[$id]))return;
        tx(function()use($id){
            $back=stamp(nowMs());
            $changedSeat=query("UPDATE room_seats rs JOIN matches m ON m.live_room_id=rs.room_id
                JOIN match_players p ON p.match_id=m.id AND p.user_id=rs.user_id
                JOIN users u ON u.id=rs.user_id
                SET p.disconnected_at=IF(COALESCE(p.disconnected_at,u.last_seen)<DATE_SUB(?,INTERVAL 30 SECOND),
                    COALESCE(p.disconnected_at,u.last_seen),NULL)
                WHERE rs.user_id=? AND m.is_ranked=1 AND u.last_seen<=DATE_SUB(?,INTERVAL 16 SECOND)",[$back,$id,$back]);
            query('UPDATE users SET last_seen=? WHERE id=? AND last_seen<=DATE_SUB(?,INTERVAL 16 SECOND)',[$back,$id,$back]);
            if($changedSeat->rowCount()){
                // Thay đổi hiện diện không làm tăng số nước. Nhắc cả người chơi và khán giả đọc lại.
                $room=val('SELECT room_id FROM room_seats WHERE user_id=?',[$id]);
                if($room)queueEvent('table',Rooms::audience($room),['id'=>$room]);
            }
        });
    }
    public static function ticket(?array $u): array {
        $uid=$u['id']??0;
        $exp=nowMs()+15*60*1000;
        $body=rtrim(strtr(base64_encode(encode(compact('uid','exp'))),'+/','-_'),'=');
        return ['ticket'=>$body.'.'.hash_hmac('sha256',$body,keyFor('ticket')),'origin'=>config('originSocket')];
    }
    public static function issue(int $uid,?string $family=null,?int $expires=null): void {
        $user=row("SELECT id,guest_until FROM users WHERE id=? AND status='active' AND (guest_until IS NULL OR guest_until>NOW(3))",[$uid]);
        demand($user,'Tài khoản hiện không khả dụng.',401);
        $now=time();
        $expires??=$user['guest_until']?strtotime($user['guest_until']):$now+30*86400;
        $claims=['iss'=>config('url'),'sub'=>(string)$uid,'aud'=>'banhoi','iat'=>$now,'jti'=>opaque()];
        $refresh=JWT::encode($claims+['typ'=>'refresh','exp'=>$expires],keyFor('refresh'),'HS256');
        $sid=insert('INSERT INTO sessions(user_id,family_id,refresh_hash,expires_at,last_seen) VALUES (?,?,?,FROM_UNIXTIME(?),NOW(3))',
            [$uid,$family??random_bytes(16),digest($refresh),$expires]);
        $exp=min($expires,$now+900);
        $access=JWT::encode($claims+['typ'=>'access','sid'=>$sid,'exp'=>$exp],keyFor('access'),'HS256');
        self::cookie('access',$access,$exp);
        self::cookie('refresh',$refresh,$expires);
        self::$pendingSession=null;
        self::touch($uid);
    }
    public static function refresh(): array {
        $c=self::claims('refresh');
        demand($c,'Cần đăng nhập lại.',401);
        $ok=tx(function()use($c){
            $s=row("SELECT * FROM sessions WHERE refresh_hash=? AND user_id=? AND expires_at>NOW(3) FOR UPDATE",[digest(self::readCookie('refresh')),$c->sub]);
            if(!$s)return false;
            if($s['revoked_at']){
                // Hai thẻ trình duyệt có thể cùng làm mới. Phát lại muộn thì thu hồi cả chuỗi.
                if(millis($s['revoked_at'])<nowMs()-5000)
                    query('UPDATE sessions SET revoked_at=NOW(3) WHERE family_id=? AND revoked_at IS NULL',[$s['family_id']]);
                return false;
            }
            query('UPDATE sessions SET revoked_at=NOW(3) WHERE id=?',[$s['id']]);
            self::issue((int)$c->sub,$s['family_id'],$c->exp);
            return true;
        });
        demand($ok,'Phiên không còn hợp lệ.',401);
        return ['refreshed'=>true];
    }
    public static function revoke(int $id): void {
        query('UPDATE sessions SET revoked_at=NOW(3) WHERE user_id=? AND revoked_at IS NULL',[$id]);
        query('UPDATE users SET last_seen=NULL WHERE id=?',[$id]);
        queueEvent('account',[$id]);
    }
    public static function logout(): array {
        if(self::claims('refresh')){
            $f=val('SELECT family_id FROM sessions WHERE refresh_hash=?',[digest(self::readCookie('refresh'))]);
            if($f)query('UPDATE sessions SET revoked_at=NOW(3) WHERE family_id=? AND revoked_at IS NULL',[$f]);
        }
        self::cookie('refresh','',time()-3600);
        self::cookie('access','',time()-3600);
        return [];
    }
    private static function password(array $a,string $key='password'): string {
        $s=$a[$key]??null;
        demand(is_string($s) && !str_contains($s,"\0") && mb_strlen($s)>=8 && strlen($s)<=72 && trim($s)!=='',
            'Mật khẩu cần ít nhất 8 ký tự và tối đa 72 byte.');
        return $s;
    }
    private static function email(array $a): ?string {
        $v=mb_strtolower(field($a,'email',0,254,''));
        demand($v==='' || filter_var($v,FILTER_VALIDATE_EMAIL),'Địa chỉ email chưa hợp lệ.');
        return $v?:null;
    }
    public static function hash(string $password): string { return password_hash($password,PASSWORD_BCRYPT,['cost'=>11]); }
    public static function checkPassword(array $u,array $a): void {
        limit('password-check',(string)$u['id'],8,600);
        $hash=val('SELECT password_hash FROM users WHERE id=?',[$u['id']]);
        demand($hash && isset($a['current']) && is_string($a['current']) && strlen($a['current'])<=72 && !str_contains($a['current'],"\0")
            && password_verify($a['current'],$hash),'Mật khẩu hiện tại chưa đúng.',403);
    }
    public static function create(string $role,?string $username,string $name,?string $password,?string $email,?int $upgrade=null): int {
        $av=self::AVATARS[array_rand(self::AVATARS)];
        if($upgrade){
            $changed=query("UPDATE users SET role='member',display_name=?,username=?,password_hash=?,email=?,guest_until=NULL WHERE id=? AND role='guest'",
                [$name,$username,$password,$email,$upgrade]);
            demand($changed->rowCount()===1,'Tài khoản đã thay đổi.',409);
            self::revoke($upgrade);
            $id=$upgrade;
        }else{
            $id=insert('INSERT INTO users(role,username,display_name,password_hash,email,avatar_url,guest_until) VALUES (?,?,?,?,?,?,?)',
                [$role,$username,$name,$password,$email,$av,$role==='guest'?stamp(nowMs()+86400000):null]);
            query('INSERT INTO preferences(user_id) VALUES (?)',[$id]);
        }
        if($role!=='guest'){
            notify($id,'Chào mừng đến Bàn Hội','Chọn một trò bất kỳ và thử một ván với máy.','#games');
            if($email)Mail::verification($id,$email,true);
        }
        return $id;
    }
    public static function login(string $op,array $a,?array $u): array {
        $ip=$_SERVER['REMOTE_ADDR'];
        demand(!$u || $u['role']==='guest','Hãy đăng xuất trước khi chuyển tài khoản.',409);
        if($op==='guest'){
            if($u)return $u;
            limit('guest',$ip,150,600);
            $name=field($a,'name',0,32,'')?:'Khách '.random_int(1000,9999);
            $id=tx(fn()=>self::create('guest',null,$name,null,null));
        }else{
            $username=strtolower(field($a,'username',3,32));
            demand(preg_match('/^[a-z0-9_]{3,32}$/D',$username),'Tên đăng nhập gồm 3–32 chữ cái không dấu, chữ số hoặc dấu gạch dưới.');
            if($op==='register'){
                limit('register',$ip,30,600);
                $pass=self::hash(self::password($a));
                $email=self::email($a);
                $name=field($a,'name',0,60,'')?:$username;
                $social=flag($a['social']??false);
                $id=tx(function()use($username,$name,$pass,$email,$u,$social){
                    $guest=$u['id']??null;
                    $id=self::create('member',$username,$name,$pass,$email,$guest);
                    if($social)Social::enroll($id,$guest);
                    return $id;
                });
                if($social)self::cookie('enroll','',time()-3600);
            }else{
                limit('login',$ip.'|'.$username,8,300);
                limit('login-ip',$ip,160,300);
                $p=$a['password']??'';
                $user=row("SELECT id,password_hash,role FROM users WHERE username=? AND status='active'",[$username]);
                if((config()['friendsOnly']??false) && ($user['role']??'')==='admin')$user=null;
                $hash=$user['password_hash']??'$2y$11$X.ZZ2xSDg/fz1zK0us90ludnDhiI/8qg8yZV/fNU/OpQhual8Igja';
                demand(is_string($p) && strlen($p)<=72 && !str_contains($p,"\0") && password_verify($p,$hash) && !empty($user['password_hash']),
                    'Tên đăng nhập hoặc mật khẩu chưa đúng, hoặc tài khoản đã khóa.',422);
                $id=$user['id'];
                query("DELETE FROM rate_limits WHERE scope='login' AND key_hash=?",[digest($ip.'|'.$username)]);
                if($u){
                    demand(!val('SELECT 1 FROM room_seats WHERE user_id=?',[$u['id']]),'Hãy rời phòng khách trước khi đăng nhập.',409);
                    self::logout();
                }
            }
        }
        self::issue($id);
        return self::current();
    }
    public static function settings(string $op,array $a,array $u): array {
        $id=$u['id'];
        if($op==='preferences'){
            $theme=choice($a['theme']??'', ['system','light','dark']);
            $flags=[];
            foreach(['sound_on','web_on','email_invites','newsletter'] as $f)$flags[]=flag($a[$f]??null);
            demand((!$flags[2]&&!$flags[3]) || $u['email_verified_at'],'Xác thực email trước khi bật nhận thư.');
            query('UPDATE preferences SET theme=?,sound_on=?,web_on=?,email_invites=?,newsletter=? WHERE user_id=?',[$theme,...$flags,$id]);
            return self::current();
        }
        guardMember($u);
        if($op==='profile.save'){
            $name=field($a,'name',1,60);
            $bio=field($a,'bio',0,320,'');
            $country=strtoupper(field($a,'country',0,2,''));
            demand(!$country || preg_match('/^[A-Z]{2}$/D',$country),'Mã quốc gia cần đúng hai chữ cái.');
            $avatar=choice($a['avatar']??'',self::AVATARS);
            $experience=choice($a['experience']??$u['experience']??'',['','new','sometimes','regular','experienced']);
            $favorites=$a['favorites']??$u['favorites'];
            demand(is_array($favorites) && array_is_list($favorites) && count($favorites)<=val('SELECT COUNT(*) FROM games WHERE enabled=1'),'Danh sách yêu thích không hợp lệ.');
            tx(function()use($name,$avatar,$bio,$country,$id,$experience,$favorites){
                query('UPDATE users SET display_name=?,avatar_url=?,bio=?,country=?,experience=? WHERE id=?',[$name,$avatar,$bio,$country?:null,$experience?:null,$id]);
                query('DELETE f FROM user_favorites f JOIN games g ON g.id=f.game_id WHERE user_id=? AND g.enabled=1',[$id]);
                foreach($favorites as $slug){
                    $slug=gameSlug($slug);
                    $gameId=val('SELECT id FROM games WHERE slug=? AND enabled=1',[$slug]);
                    demand($gameId,'Trò yêu thích không hợp lệ.');
                    query('INSERT IGNORE INTO user_favorites(user_id,game_id) VALUES (?,?)',[$id,$gameId]);
                }
            });
        }elseif($op==='email.resend'){
            limit('resend',(string)$id,4,3600);
            demand($u['email']&&!$u['email_verified_at'],'Không có email đang chờ xác thực.');
            tx(fn()=>Mail::verification($id,$u['email']));
        }else{
            self::checkPassword($u,$a);
            if($op==='password.change'){
                $hash=self::hash(self::password($a));
                tx(fn()=>self::changePassword($id,$hash));
                self::issue($id);
            }elseif($op==='email.change'){
                $email=self::email($a);
                demand($email && !val('SELECT id FROM users WHERE email=?',[$email]),'Email thiếu hoặc đã sử dụng.');
                tx(fn()=>Mail::verification($id,$email,false,true));
            }elseif($op==='account.delete'){
                demand($u['role']!=='admin' && ($a['confirm']??'')===$u['username'],'Không thể xóa tài khoản hoặc tên xác nhận chưa đúng.',403);
                tx(function()use($id){
                    row('SELECT id FROM users WHERE id=? FOR UPDATE',[$id]);
                    demand(!val('SELECT 1 FROM room_seats WHERE user_id=?',[$id]),'Hãy rời phòng trước khi xóa tài khoản.');
                    self::revoke($id);
                    query("UPDATE users SET status='deleted',username=NULL,email=NULL,email_verified_at=NULL,password_hash=NULL,display_name='Đã xóa',bio=NULL,country=NULL,avatar_url=NULL,experience=NULL WHERE id=?",[$id]);
                    query("DELETE FROM friendships WHERE low_id=? OR high_id=?",[$id,$id]);
                    query("DELETE FROM blocks WHERE blocker_id=? OR blocked_id=?",[$id,$id]);
                    foreach(['identities','oauth_pending','user_favorites','notifications','queue_entries','spectators','account_tokens'] as $table)
                        query("DELETE FROM $table WHERE user_id=?",[$id]);
                    query("UPDATE comments SET body='Đã xóa',visibility='deleted' WHERE author_id=?",[$id]);
                    query("UPDATE messages SET body='Đã xóa',hidden_at=NOW(3) WHERE sender_id=?",[$id]);
                    query("DELETE FROM outbox WHERE recipient_id=?",[$id]);
                });
                return self::logout();
            }
        }
        return self::current();
    }
    public static function changePassword(int $id,string $hash): void {
        query('UPDATE users SET password_hash=? WHERE id=?',[$hash,$id]);
        query("UPDATE account_tokens SET used_at=NOW(3) WHERE user_id=? AND purpose IN('reset_password','change_email') AND used_at IS NULL",[$id]);
        self::revoke($id);
    }
    public static function recover(string $op,array $a): array {
        limit('recover',$_SERVER['REMOTE_ADDR'],24,900);
        if($op==='forgot'){
            $email=self::email($a);
            demand((bool)$email,'Hãy nhập email.');
            limit('forgot',$email,4,900);
            $id=val("SELECT id FROM users WHERE email=? AND status='active' AND email_verified_at IS NOT NULL",[$email]);
            if($id)tx(fn()=>Mail::reset($id,$email));
            return [];
        }
        $hash=$op==='reset'?self::hash(self::password($a)):null;
        $token=digest(field($a,'token',43,43));
        return tx(function()use($op,$hash,$token){
            $t=row('SELECT * FROM account_tokens WHERE token_hash=? AND used_at IS NULL AND expires_at>NOW(3) FOR UPDATE',[$token]);
            demand($t,'Liên kết đã dùng hoặc hết hạn. Hãy yêu cầu liên kết mới.',410);
            $uid=$t['user_id'];
            $user=row("SELECT email FROM users WHERE id=? AND status='active' FOR UPDATE",[$uid]);
            demand($user,'Tài khoản không khả dụng.',410);
            if($op==='reset'){
                demand($t['purpose']==='reset_password' && $t['target_email']===$user['email']);
                self::changePassword($uid,$hash);
            }elseif($op==='unsubscribe'){
                demand($t['purpose']==='unsubscribe' && $t['target_email']===$user['email']);
                query('UPDATE preferences SET newsletter=0 WHERE user_id=?',[$uid]);
            }else{
                demand($t['purpose']==='change_email'||($t['purpose']==='verify_email' && $t['target_email']===$user['email']));
                query('UPDATE users SET email=?, email_verified_at=NOW(3) WHERE id=?',[$t['target_email'],$uid]);
                query("UPDATE account_tokens SET used_at=NOW(3) WHERE user_id=? AND purpose IN ('verify_email','change_email','reset_password') AND used_at IS NULL",[$uid]);
            }
            query('UPDATE account_tokens SET used_at=NOW(3) WHERE token_hash=?',[$token]);
            return [];
        });
    }
}
