<?php
declare(strict_types=1);
namespace BanHoi;

use BanHoi\Games\Chess;

// Một tiến trình UCI cho mỗi worker. Không giữ khóa MySQL trong lúc máy suy nghĩ.
// Mỗi đề nghị gắn với đúng ván và phiên bản. Mọi nước đều phải qua Chess::act.
final class Stockfish {
    private const EXE=ROOT.'/.local/stockfish-19/stockfish.exe';
    private const SHA='45bc8e4969147db9c2eb533810637994619bff0eacc81ccfd9854394901bcbd0';
    private static $proc=null,$input=null,$output=null;
    private static string $file='', $buffer='', $pending='';
    private static int $started=0, $idle=0, $cooldown=0;
    private static bool $registered=false;
    private static bool $warming=false;
    private static array $completed=[];

    public static function installed(): bool {
        return is_file(self::EXE) && filesize(self::EXE)===103046300;
    }
    // Xác minh từng lần mở. Không đọc tham số, vị trí cờ hay lệnh từ trình duyệt ở đây.
    public static function runEngine(): int {
        if(PHP_SAPI!=='cli' || !self::installed())return 41;
        $before=self::identity();
        if(!hash_equals(self::SHA,hash_file('sha256',self::EXE)) || $before!==self::identity())return 42;
        $engine=proc_open([realpath(self::EXE)],[0=>STDIN,1=>STDOUT,2=>STDERR],
            $pipes,dirname(self::EXE),null,['bypass_shell'=>true,'suppress_errors'=>true]);
        return $engine?proc_close($engine):43;
    }
    public static function warmup(): void {
        if(!self::$proc)self::prepare();
    }
    public static function checking(): bool {return self::$warming || self::$pending!=='';}
    private static function identity(): array {
        clearstatcache(true,self::EXE);
        $info=stat(self::EXE);
        if(!$info || $info['size']!==103046300)throw new \RuntimeException('Tệp Stockfish');
        return [$info['dev'],$info['ino'],$info['size'],$info['mtime'],$info['ctime']];
    }
    private static function prepare(): bool {
        clearstatcache(true,self::EXE);
        if(PHP_SAPI!=='cli' || !function_exists('proc_open') || !self::installed() || self::$cooldown>nowMs())return false;
        if(!self::$registered){
            register_shutdown_function([self::class,'stop']);
            self::$registered=true;
        }
        try{
            // Trên Windows, đọc pipe rỗng có thể giữ cả worker. Ghi luồng UCI vào tệp riêng
            // ngoài public và đọc tăng dần. Không gửi tên người chơi hay dữ liệu phiên.
            self::$file=dataDir().'/uci-'.bin2hex(random_bytes(10)).'.tmp';
            $out=fopen(self::$file,'xb');
            if(!$out)throw new \RuntimeException('Tệp UCI');
            try{
                self::$proc=proc_open([PHP_BINARY,ROOT.'/bin/uci.php'],[0=>['pipe','r'],1=>$out,2=>$out],
                    $pipes,dirname(self::EXE),null,['bypass_shell'=>true,'suppress_errors'=>true]);
            }finally{fclose($out);}
            if(!self::$proc)throw new \RuntimeException('Tiến trình UCI');
            self::$input=$pipes[0];
            self::$output=fopen(self::$file,'rb');
            self::$idle=self::$started=nowMs();
            self::$warming=true;
            if(!self::$output || !self::write("uci\nsetoption name Threads value 1\nsetoption name Hash value 16\nisready\n"))
                throw new \RuntimeException('Mở UCI');
            return true;
        }catch(\Throwable $failure){self::fail();return false;}
    }
    private static function write(string $line): bool {
        return @fwrite(self::$input,$line)===strlen($line) && fflush(self::$input);
    }
    public static function stop(): void {
        self::$warming=false;
        if(is_resource(self::$input)){
            @fwrite(self::$input,"stop\nquit\n");
            @fclose(self::$input);
        }
        if(is_resource(self::$proc)){
            for($i=0;$i<40 && proc_get_status(self::$proc)['running'];$i++)usleep(5000);
            if(proc_get_status(self::$proc)['running'])proc_terminate(self::$proc);
            proc_close(self::$proc);
        }
        if(is_resource(self::$output))fclose(self::$output);
        if(self::$file!=='' && is_file(self::$file))@unlink(self::$file);
        self::$input=self::$output=self::$proc=null;
        self::$file=self::$pending=self::$buffer='';
    }
    private static function fail(): void {
        self::$cooldown=nowMs()+60000;
        self::stop();
        error_log('Stockfish không phản hồi. Tạm dùng máy PHP trong 60 giây.');
    }
    // Trả true khi nạp xong máy hoặc có nước mới, để worker xử lý hàng đợi ngay.
    public static function tick(): bool {
        $now=nowMs();
        foreach(self::$completed as $key=>[$end])if($end<$now)unset(self::$completed[$key]);
        if(!self::$proc)return false;
        if(!self::$warming && !self::$pending){
            if($now-self::$idle>90000 || ftell(self::$output)>4000000)self::stop();
            return false;
        }
        fseek(self::$output,0,SEEK_CUR);
        self::$buffer.=stream_get_contents(self::$output,131072);
        if(self::$warming){
            if(preg_match('/^readyok\r?$/m',self::$buffer)){
                self::$warming=false;
                self::$idle=$now;
                self::$buffer='';
                return true;
            }
            if($now-self::$started>20000 || strlen(self::$buffer)>262144 || !proc_get_status(self::$proc)['running']){
                self::fail();
                return true;
            }
            return false;
        }
        if(preg_match('/^bestmove ([a-h][1-8][a-h][1-8][qrbn]?)(?: |\r?\n)/m',self::$buffer,$match)){
            self::$completed[self::$pending]=[$now+8000,$match[1]];
            self::$buffer=self::$pending='';
            self::$idle=$now;
            return true;
        }elseif($now-self::$started>4100 || strlen(self::$buffer)>262144 || !proc_get_status(self::$proc)['running']){
            self::fail();
            return true;
        }
        return false;
    }

    // null: đang nghĩ, chuỗi rỗng: dùng máy PHP. Chỉ nhận chuỗi UCI do PHP tự dựng.
    public static function request(string $key,array $s,string $level,bool $canStart=true): ?string {
        if(isset(self::$completed[$key])){
            [, $move]=self::$completed[$key];
            unset(self::$completed[$key]);
            return in_array($move,$s['legal'],true)?$move:'';
        }
        // Khi hàng đợi quá dài, lấy nốt kết quả đã bắt đầu, tránh mở lượt mới sắp hết hạn.
        if(self::$pending===$key)return null;
        if(!$canStart)return '';
        if(self::$pending!=='')return null;
        if(!self::$proc)return self::prepare()?null:'';
        // Trả quyền cho PHP ở lượt chậm, giữ máy đang nạp cho những lượt sau.
        if(self::$warming)return nowMs()-max(self::$started,$s['at']??0)<3700?null:'';
        $elo=match($level){'club'=>1600,'strong'=>2200,default=>null};
        $options=$elo?"setoption name UCI_LimitStrength value true\nsetoption name UCI_Elo value $elo\n"
            :"setoption name UCI_LimitStrength value false\nsetoption name Skill Level value 20\n";
        $position=$s['uciPosition']??Chess::fen($s);
        if(!preg_match('~^[rnbqkpRNBQKP1-8/]+ [wb] [-KQkq]+ (?:-|[a-h][36]) \d+ \d+(?: moves(?: [a-h][1-8][a-h][1-8][qrbn]?)+)?$~D',$position))return '';
        $go=$elo?'go nodes 40000 movetime 100':'go nodes 110000 movetime 180';
        if(!self::write($options."ucinewgame\nposition fen $position\n$go\n")){
            self::fail();
            return '';
        }
        self::$pending=$key;
        self::$started=nowMs();
        return null;
    }
}
