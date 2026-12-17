<?php
declare(strict_types=1);
namespace BanHoi;

/**
 * Không tự ghép tài khoản theo email. Chỉ nhận định danh từ máy chủ nhà cung cấp.
 * Thông tin do trình duyệt gửi lên không được dùng làm định danh mạng xã hội.
 */
final class Social {
    private const PROVIDERS=['google','facebook'];

    public function __construct(private array $options,private ?\Closure $transport=null) {}

    public function available(): array {
        $out=[];
        foreach(self::PROVIDERS as $provider){
            $c=$this->options[$provider]??[];
            if(!empty($c['id']) && !empty($c['secret']) &&
              ($provider!=='facebook'||preg_match('/^v[0-9]{1,3}\.[0-9]$/D',$c['version']??'')))$out[]=$provider;
        }
        return $out;
    }
    private static function proof(string $nonce): string {
        return digest($nonce.'|'.Auth::readCookie('csrf').'|'.Auth::readCookie('refresh'));
    }
    private static function callback(string $provider): string {
        return config('url').'/oauth.php?provider='.$provider;
    }
    private static function challenge(string $nonce): string {
        return rtrim(strtr(base64_encode(digest($nonce)),'+/','-_'),'=');
    }
    private static function store(string $state,string $nonce,string $provider,string $purpose,?int $owner,?string $subject=null): void {
        query("INSERT INTO oauth_pending(state_hash,browser_hash,provider,purpose,user_id,subject,expires_at)
              VALUES (?,?,?,?,?,?,NOW(3)+INTERVAL 10 MINUTE)",
              [digest($state),self::proof($nonce),$provider,$purpose,$owner,$subject]);
    }
    private static function consume(string $state,string $nonce,?int $uid,?string $provider): array {
        return tx(function()use($state,$nonce,$uid,$provider){
            $key=digest($state);
            $entry=row('SELECT * FROM oauth_pending WHERE state_hash=? AND expires_at>NOW(3) FOR UPDATE',[$key]);
            demand($entry && $entry['user_id']===$uid && strlen($nonce)===43 &&
                hash_equals($entry['browser_hash'],self::proof($nonce)) &&
                ($provider===null?$entry['purpose']==='signup':($entry['provider']===$provider && $entry['purpose']!=='signup')),
                'Lượt xác nhận không hợp lệ hoặc đã hết hạn.',410);
            query('DELETE FROM oauth_pending WHERE state_hash=?',[$key]);
            return $entry;
        });
    }
    public function begin(array $a,?array $u): array {
        $provider=choice($a['provider']??null,$this->available());
        $op=choice($a['intent']??null,['login','link','unlink']);
        limit('oauth',$_SERVER['REMOTE_ADDR'],35,600);
        $id=$u['id']??null;
        if($op==='login'){
            demand(!$u||$u['role']==='guest','Đăng xuất trước khi chuyển tài khoản.',409);
        }else{
            demand($u,'Cần đăng nhập.',401);
            guardMember($u);
            Auth::checkPassword($u,$a);
            if($op==='unlink'){
                query('DELETE FROM identities WHERE provider=? AND user_id=?',[$provider,$id]);
                return ['unlinked'=>true];
            }
            demand(!val('SELECT 1 FROM identities WHERE provider=? AND user_id=?',[$provider,$id]),'Đã liên kết nhà cung cấp này.',409);
        }
        $c=$this->options[$provider];
        $state=opaque();$nonce=opaque();
        self::store($state,$nonce,$provider,$op,$id);
        Auth::cookie('social',$nonce,time()+600);
        $fields=['client_id'=>$c['id'],'redirect_uri'=>self::callback($provider),'response_type'=>'code','state'=>$state];
        if($provider==='google'){
            $endpoint='https://accounts.google.com/o/oauth2/v2/auth';
            $fields+=['scope'=>'openid','code_challenge'=>self::challenge($nonce),'code_challenge_method'=>'S256','prompt'=>'select_account'];
        }else{
            $endpoint='https://www.facebook.com/'.$c['version'].'/dialog/oauth';
            $fields+=['scope'=>'public_profile'];
        }
        return ['url'=>$endpoint.'?'.http_build_query($fields,'','&',PHP_QUERY_RFC3986)];
    }
    private function fetch(string $url,array $params=[],bool $post=false,?string $bearer=null): array {
        if($this->transport)return ($this->transport)($url,$params,$post,$bearer);
        $query=http_build_query($params,'','&',PHP_QUERY_RFC3986);
        $ch=curl_init($url.(!$post&&$query?'?'.$query:''));
        $headers=['Accept: application/json'];
        if($bearer!==null){
            demand(!preg_match('/[\x00-\x20\x7f]/',$bearer));
            $headers[]='Authorization: Bearer '.$bearer;
        }
        curl_setopt_array($ch,[CURLOPT_RETURNTRANSFER=>true,CURLOPT_HTTPHEADER=>$headers,
            CURLOPT_CONNECTTIMEOUT=>5,CURLOPT_TIMEOUT=>12,CURLOPT_FOLLOWLOCATION=>false,
            CURLOPT_PROTOCOLS=>CURLPROTO_HTTPS,CURLOPT_SSL_VERIFYPEER=>true,CURLOPT_SSL_VERIFYHOST=>2]);
        if($post)curl_setopt($ch,CURLOPT_POSTFIELDS,$query);
        $body=curl_exec($ch);
        $ok=curl_getinfo($ch,CURLINFO_RESPONSE_CODE)===200;
        demand($ok && is_string($body) && strlen($body)<131072,'Nhà cung cấp chưa trả được định danh.',502);
        return decode($body);
    }
    private function subject(string $provider,string $code,string $nonce): string {
        $c=$this->options[$provider];
        $fields=['client_id'=>$c['id'],'client_secret'=>$c['secret'],'code'=>$code,'redirect_uri'=>self::callback($provider)];
        if($provider==='google'){
            $res=$this->fetch('https://oauth2.googleapis.com/token',$fields+['code_verifier'=>$nonce,'grant_type'=>'authorization_code'],true);
            $token=field($res,'access_token',1,16384);
            $person=$this->fetch('https://openidconnect.googleapis.com/v1/userinfo',[],false,$token);
            $sub=field($person,'sub',1,255);
        }else{
            $graph='https://graph.facebook.com/'.$c['version'].'/';
            $res=$this->fetch($graph.'oauth/access_token',$fields);
            $token=field($res,'access_token',1,16384);
            $proof=hash_hmac('sha256',$token,$c['secret']);
            $info=$this->fetch($graph.'debug_token',['input_token'=>$token],false,$c['id'].'|'.$c['secret'])['data']??[];
            demand(($info['is_valid']??false)===true && (string)($info['app_id']??'')===(string)$c['id']);
            $person=$this->fetch($graph.'me',['fields'=>'id','appsecret_proof'=>$proof],false,$token);
            $sub=field($person,'id',1,255);
            demand($sub===(string)($info['user_id']??''));
        }
        demand(preg_match('/^[\x21-\x7e]+$/D',$sub));
        return $sub;
    }
    public function complete(array $a,?array $u): string {
        $provider=choice($a['provider']??null,$this->available());
        $nonce=Auth::readCookie('social');
        $uid=$u['id']??null;
        $entry=self::consume(field($a,'state',43,43),$nonce,$uid,$provider);
        Auth::cookie('social','',time()-3600);
        demand(!isset($a['error']) && !isset($a['access_token']));
        if(isset($a['iss']))demand($provider==='google' && $a['iss']==='https://accounts.google.com');
        $sub=$this->subject($provider,field($a,'code',1,8192),$nonce);
        // Kiểm tra lại phiên sau khi chờ phản hồi từ nhà cung cấp.
        demand((Auth::current(false)['id']??null)===$uid,'Phiên đã thay đổi.',401);
        if($entry['purpose']==='link'){
            guardMember($u);
            query('INSERT INTO identities(provider,subject,user_id) VALUES (?,?,?)',[$provider,$sub,$uid]);
            notify($uid,'Đã liên kết tài khoản','Bạn có thể đăng nhập bằng '.ucfirst($provider).'.','#settings');
            return '#settings';
        }
        demand(!$u||$u['role']==='guest');
        $linked=val('SELECT user_id FROM identities WHERE provider=? AND subject=?',[$provider,$sub]);
        if(!$linked){
            // Người mới tự đặt tên và mật khẩu dự phòng. Không lưu token của nhà cung cấp.
            $signup=opaque();
            self::store('enroll:'.$signup,$signup,$provider,'signup',$uid,$sub);
            Auth::cookie('enroll',$signup,time()+600);
            return '#signup';
        }
        if($uid)demand(!val('SELECT 1 FROM room_seats WHERE user_id=?',[$uid]),'Hãy rời phòng khách trước khi đăng nhập.',409);
        demand(val("SELECT 1 FROM users WHERE id=? AND status='active' AND role<>'guest'",[$linked]),'Tài khoản không khả dụng.',403);
        Auth::logout();
        Auth::issue($linked);
        return '#home';
    }
    public static function enrollment(?array $u): ?string {
        $token=Auth::readCookie('enroll');
        if(strlen($token)!==43 || ($u && $u['role']!=='guest'))return null;
        return val("SELECT provider FROM oauth_pending WHERE state_hash=? AND browser_hash=? AND user_id<=>? AND purpose='signup' AND expires_at>NOW(3)",
            [digest('enroll:'.$token),self::proof($token),$u['id']??null])?:null;
    }
    public static function enroll(int $id,?int $guest): void {
        $token=Auth::readCookie('enroll');
        $entry=self::consume('enroll:'.$token,$token,$guest,null);
        query('INSERT INTO identities(provider,subject,user_id) VALUES (?,?,?)',[$entry['provider'],$entry['subject'],$id]);
    }
}
