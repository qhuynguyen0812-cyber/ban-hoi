<?php
declare(strict_types=1);
namespace BanHoi;
require __DIR__.'/../src/bootstrap.php';
if(PHP_SAPI!=='cli'||config('url')!=='http://127.0.0.1:8795'||config('mail')['mode']!=='preview')exit(3);
$_SERVER['REMOTE_ADDR']='127.0.0.1';
function ok(bool $condition,string $message):void{
    if(!$condition)throw new \Exception($message);
}
function reject(callable $fn):void{
    try{$fn();}catch(Problem){return;}
    throw new \Exception('Cần từ chối thao tác.');
}
$example=decode(file_get_contents(ROOT.'/config.example.json'));
$options=$example['oauth'];
ok((new Social($options))->available()===[],'Phải tắt khi chưa cấu hình');
foreach(['google','facebook'] as $name){
    $options[$name]['id']='123456789';
    $options[$name]['secret']=opaque();
}
$subject=(string)random_int(1000000000,9999999999);
$googleChallenge=null;$different=false;$exchanges=0;
$transport=function(string $url,array $p,bool $post,?string $bearer)use(&$googleChallenge,&$different,&$exchanges,$options,$subject){
    ++$exchanges;
    if($url==='https://oauth2.googleapis.com/token'){
        ok($post && $p['grant_type']==='authorization_code' && $p['client_secret']===$options['google']['secret'],'Lỗi thông số Google');
        ok($googleChallenge===rtrim(strtr(base64_encode(digest($p['code_verifier'])),'+/','-_'),'='),'Sai PKCE');
        return ['access_token'=>'only-for-test'];
    }
    if($url==='https://openidconnect.googleapis.com/v1/userinfo'){
        ok($bearer==='only-for-test','Lỗi xác thực thông tin');
        return ['sub'=>$subject,'email'=>'ignored@example.test'];
    }
    $root='https://graph.facebook.com/'.$options['facebook']['version'].'/';
    if($url===$root.'oauth/access_token'){
        ok(!$post && $p['redirect_uri']===config('url').'/oauth.php?provider=facebook','Sai địa chỉ trả về Facebook');
        return ['access_token'=>'only-for-test'];
    }
    if($url===$root.'debug_token'){
        ok($bearer===$options['facebook']['id'].'|'.$options['facebook']['secret'],'Sai thông tin ứng dụng');
        return ['data'=>['is_valid'=>true,'app_id'=>$different?'000':'123456789','user_id'=>$subject]];
    }
    if($url===$root.'me'){
        ok($bearer==='only-for-test' && $p['appsecret_proof']===hash_hmac('sha256',$bearer,$options['facebook']['secret']),'Thiếu xác minh Graph');
        return ['id'=>$subject];
    }
    throw new \Exception('Yêu cầu ngoài dự kiến');
};
$client=new Social($options,$transport);
Auth::csrf();
$start=function(string $provider,string $intent='login',string $current='')use($client,&$googleChallenge,$options){
    $url=$client->begin(compact('provider','intent','current'),Auth::current(false))['url'];
    ok(!str_contains($url,$options[$provider]['secret']),'Khóa không được ra trình duyệt');
    parse_str(parse_url($url,PHP_URL_QUERY),$params);
    ok($params['redirect_uri']===config('url').'/oauth.php?provider='.$provider,'Sai địa chỉ chuyển hướng');
    if($provider==='google'){
        ok($params['code_challenge_method']==='S256','Thiếu PKCE S256');
        $googleChallenge=$params['code_challenge'];
    }
    return ['provider'=>$provider,'state'=>$params['state'],'code'=>'demo'];
};
$finish=fn($params)=>$client->complete($params,Auth::current(false));
reject(fn()=>$start('other'));
$g=$start('google');
reject(fn()=>$finish(array_replace($g,['state'=>opaque()])));
reject(fn()=>$finish(array_replace($g,['provider'=>'facebook'])));
$save=$_COOKIE;
Auth::cookie('csrf',opaque(),time()+3600);
reject(fn()=>$finish($g));
$_COOKIE=$save;
ok($exchanges===0,'Không trao đổi mã khi sai phiên');
ok($finish($g)==='#signup','Người mới cần tự đặt thông tin');
reject(fn()=>$finish($g));
ok(Social::enrollment(null)==='google','Không có phiếu đăng ký');
$name='gg'.bin2hex(random_bytes(6));$pass=opaque();
$u=Auth::login('register',['username'=>$name,'password'=>$pass,'social'=>true],null);
ok(!$u['email'] && !Social::enrollment($u),'Không nhập email tự động');
ok(val("SELECT user_id FROM identities WHERE subject=? AND provider='google'",[$subject])===$u['id'],'Không gắn đúng định danh');
reject(fn()=>Social::enroll($u['id'],null));
reject(fn()=>$start('facebook','link','wrong-password'));
$different=true;
$f=$start('facebook','link',$pass);
reject(fn()=>$finish($f));
$different=false;
ok($finish($start('facebook','link',$pass))==='#settings','Chưa liên kết Facebook');
reject(fn()=>$start('facebook','link',$pass));
foreach(['facebook','google'] as $provider){
    Auth::logout();
    ok($finish($start($provider))==='#home' && Auth::current()['id']===$u['id'],'Đăng nhập không đúng người');
}
$client->begin(['provider'=>'facebook','intent'=>'unlink','current'=>$pass],$u);
ok(!val("SELECT 1 FROM identities WHERE provider='facebook' AND user_id=?",[$u['id']]),'Gỡ liên kết thất bại');
Auth::settings('account.delete',['current'=>$pass,'confirm'=>$name],$u);
ok(!val('SELECT 1 FROM identities WHERE user_id=?',[$u['id']]),'Chưa xóa định danh');
echo "Đạt • Google và Facebook mô phỏng, tắt mặc định, phiên, state một lần, PKCE, xác minh ứng dụng, đăng ký, liên kết lại và thu hồi. Không có HTTP ra ngoài.\n";
