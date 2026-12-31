<?php
declare(strict_types=1);
namespace BanHoi;
use BanHoi\Games\{Chess,Xiangqi,Colors,Ludo,Town,Skyways,Pearls,Beacon};

final class Play {
    public static function engine(string $slug): string {
        return match($slug){'chess'=>Chess::class,'co-tuong'=>Xiangqi::class,'sac'=>Colors::class,'ludo'=>Ludo::class,'pho'=>Town::class,
            'cau-may'=>Skyways::class,'dao-ngoc'=>Pearls::class,'den-bien'=>Beacon::class};
    }
    private static function roster(int $mid): array {
        return rows("SELECT p.seat_no,p.user_id,p.controller,p.disconnected_at,p.outcome,p.score,p.elo_before,p.elo_after,
            u.display_name,u.avatar_url,u.role FROM match_players p LEFT JOIN users u ON u.id=p.user_id WHERE p.match_id=? ORDER BY p.seat_no",[$mid]);
    }
    private static function who(array $people,int $uid): ?int {
        $i=array_search($uid,array_column($people,'user_id'),true);
        return $i===false?null:$i;
    }
    private static function timing(array $s,array $players,int $seconds,int $time): array {
        $turn=$s['turn'];
        $limit=$seconds*1000;
        if(isset($s['clocks']))$limit=min($limit,$s['clocks'][$turn]);
        $end=$time+$limit;
        $bot=$players[$turn]['controller']==='bot' || (isset($s['offer']) && $players[1-$s['offer']]['controller']==='bot');
        // Chỉ rút ngắn khoảng nghỉ của ghế máy ở hai trò có đồng hồ. Giữ nguyên giờ của người
        // chơi, máy thay người mất kết nối và ngân sách tìm nước của Stockfish.
        $pause=isset($s['clocks']) && $players[$turn]['user_id']===null ? 240 : 1150;
        return [stamp($end),stamp($bot?min($end,$time+$pause):$end)];
    }
    public static function begin(array $r): void {
        demand($r['enabled'] && $r['state']==='waiting','Phòng chưa thể bắt đầu.',409);
        $seats=Rooms::seats($r['id']);
        $n=count($seats);
        demand($n>=2 && $n<=$r['capacity'],'Cần ít nhất hai người. Bạn có thể thêm máy.',409);
        $players=[];
        foreach($seats as $p){
            demand($p['ready'],'Hãy đợi tất cả người chơi sẵn sàng.',409);
            demand(!$p['user_id']||$p['online'],'Có người chơi đang mất kết nối.',409);
            demand($p['user_id']||$r['mode']!=='ranked','Không dùng máy trong trận xếp hạng.');
            $players[]=$p+['controller'=>$p['user_id']?'human':'bot'];
        }
        $engine=self::engine($r['slug']);
        $time=nowMs();
        $rules=decode($r['rules']);
        $s=$engine::init($n,$rules)+['out'=>[],'n'=>$n,'at'=>$time,'note'=>'Bắt đầu ván'];
        if(in_array('bot',array_column($players,'controller'),true))$s['botLevel']=$rules['botLevel']??'expert';
        [$deadline,$wake]=self::timing($s,$players,$r['turn_seconds'],$time);
        // Thức dậy một lần ở đầu ván để nạp máy cờ ngay trong lúc người chơi
        // đang chọn nước đầu. Không thay đổi hạn lượt, không đi thay người.
        if(isset($s['clocks']) && ($s['botLevel']??'practice')!=='practice' && $players[$s['turn']]['controller']==='human')
            $wake=stamp($time);
        $initial=encode($s);
        $mid=insert("INSERT INTO matches(room_id,game_id,is_ranked,rules_version,rules,initial_state,server_state,deadline_at,wake_at)
            VALUES (?,?,?,?,?,?,?,?,?)",[$r['id'],$r['game_id'],$r['mode']==='ranked',$r['rules_version'],$r['rules'],$initial,$initial,$deadline,$wake]);
        foreach($players as $p)query('INSERT INTO match_players(match_id,seat_no,user_id,controller) VALUES (?,?,?,?)',[$mid,$p['seat_no'],$p['user_id'],$p['controller']]);
        query("UPDATE rooms SET state='playing' WHERE id=?",[$r['id']]);
    }
    public static function view(int $room,int $uid): array {
        $m=row("SELECT m.id,m.version,m.started_at,m.deadline_at,m.server_state,g.slug FROM matches m JOIN games g ON m.game_id=g.id WHERE live_room_id=?",[$room]);
        demand($m,'Ván vừa kết thúc.',409);
        $people=self::roster($m['id']);
        $i=self::who($people,$uid);
        $state=self::engine($m['slug'])::view(decode($m['server_state']),$i);
        $log=rows("SELECT e.seq,e.seat_no,e.source,e.event_type AS action,JSON_UNQUOTE(JSON_EXTRACT(e.server_payload,'$.note')) AS note FROM match_events e WHERE e.match_id=? ORDER BY e.seq DESC LIMIT 12",[$m['id']]);
        return ['id'=>$m['id'],'version'=>$m['version'],'deadline'=>millis($m['deadline_at']),'me'=>$i,'people'=>$people,'state'=>$state,'log'=>$log];
    }
    private static function adjust(int $uid,int $game,string $result,bool $ranked,int $change): array {
        query('INSERT INTO game_ratings(user_id,game_id) VALUES (?,?) ON DUPLICATE KEY UPDATE user_id=user_id',[$uid,$game]);
        $before=val("SELECT elo FROM game_ratings WHERE user_id=? AND game_id=? FOR UPDATE",[$uid,$game]);
        $after=max(0,$before+$change);
        query('UPDATE game_ratings SET elo=?,played=played+1,ranked_played=ranked_played+?,wins=wins+?,draws=draws+?,losses=losses+? WHERE user_id=? AND game_id=?',
            [$after,$ranked,$result==='win',$result==='draw',$result==='loss',$uid,$game]);
        $summary=row('SELECT SUM(played) AS played,SUM(wins) AS wins,MAX(elo) AS elo,COUNT(*) AS games FROM game_ratings WHERE user_id=?',[$uid]);
        foreach(rows("SELECT b.* FROM badges b WHERE NOT EXISTS(SELECT 1 FROM user_badges ub WHERE ub.badge_id=b.id AND ub.user_id=?)",[$uid]) as $badge){
            $rule=decode($badge['criteria']); $key=array_key_first($rule);
            if($summary[$key]>=$rule[$key]){
                query('INSERT IGNORE INTO user_badges(user_id,badge_id) VALUES (?,?)',[$uid,$badge['id']]);
                notify($uid,'Mở khóa huy hiệu',$badge['name'],'#profile/'.$uid,'badge');
            }
        }
        return $ranked?[$before,$after]:[null,null];
    }
    private static function finish(array $m,array $s,array $people,array $r,bool $void): void {
        $ranked=(bool)$m['is_ranked'];$mid=$m['id'];
        $points=[]; $order=[]; $results=[];
        foreach($people as $i=>$p){
            $eliminated=array_search($i,$s['out'],true);
            $winner=in_array($i,$s['winners'],true);
            $results[$i]=$void?'void':($eliminated!==false || !empty($s['stranded'])?'loss':(!$s['winners']||($winner && count($s['winners'])>1)?'draw':($winner?'win':'loss')));
            // Một ván hòa toàn bàn không phân thắng bại bằng điểm phụ (ví dụ số ngựa
            // đã vào đích). Người đã bị loại vẫn xếp sau những người còn chơi.
            $order[$i]=$eliminated!==false?(-100+($s['exitRank'][$i]??$eliminated))
                :(!$s['winners']?0:($winner?100000000:($s['score'][$i]??0)));
            if($ranked && !$void){
                $rating=val("SELECT elo FROM game_ratings WHERE user_id=? AND game_id=? FOR UPDATE",[$p['user_id'],$m['game_id']]);
                $points[$i]=$rating===false?1200:$rating;
            }
        }
        foreach($people as $i=>$person){
            $before=$after=null;
            $uid=$person['user_id'];
            if($uid && !$void && val("SELECT 1 FROM users WHERE id=? AND role<>'guest' AND status<>'deleted'",[$uid])){
                $change=0;
                if($ranked){
                    $sum=0;
                    foreach($points as $j=>$elo)if($i!==$j){
                        $actual=($order[$i]<=>$order[$j])/2+0.5;
                        $sum+=$actual-1/(1+10**(($elo-$points[$i])/400));
                    }
                    // Thất bại chung của Đèn Biển không trao Elo khi cả nhóm còn đủ.
                    if(empty($s['stranded']) || $s['out'])$change=(int)round(32*$sum/(count($points)-1));
                }
                [$before,$after]=self::adjust($uid,$m['game_id'],$results[$i],$ranked,$change);
            }
            query('UPDATE match_players SET outcome=?,score=?,elo_before=?,elo_after=? WHERE match_id=? AND seat_no=?',
                [$results[$i],$s['score'][$i]??null,$before,$after,$mid,$person['seat_no']]);
        }
        $audience=Rooms::audience($r['id']);
        queueEvent('match',[...$audience,...array_column($people,'user_id')],['id'=>$r['id'],'match'=>$mid,'finished'=>true]);
        if($ranked || $void || !val('SELECT 1 FROM room_seats WHERE room_id=? AND user_id IS NOT NULL LIMIT 1',[$r['id']])){Rooms::close($r['id']);return;}
        query("UPDATE rooms SET state='waiting' WHERE id=?",[$r['id']]);
        query('UPDATE room_seats SET ready=IF(user_id IS NULL OR user_id=?,1,0) WHERE room_id=?',[$r['host_id'],$r['id']]);
        Rooms::changed($r['id'],$audience);
    }
    private static function withdraw(array &$s,string $engine,int $i,string $reason): void {
        demand(!in_array($i,$s['out'],true),'Bạn đã rời ván.',409);
        $s['out'][]=$i;
        $s['note']=$reason;
        $active=array_values(array_diff(range(0,$s['n']-1),$s['out']));
        if(count($active)===1){
            $s['winners']=$active;$s['reason']=$reason;
            // Không gắn lời đầu hàng cho người vừa đi nước trước khi xem lại.
            if($engine===Skyways::class)$s['last']=['by'=>$i,'type'=>'resign'];
            if($engine===Pearls::class || $engine===Beacon::class)$engine::withdraw($s,$i);
            return;
        }
        $engine::withdraw($s,$i);
    }
    private static function autoMove(string $engine,array $s,bool $timer): array {
        if(!$timer)return $engine::bot($s);
        return match($engine){
            Colors::class=>['type'=>'draw'],
            Pearls::class=>Pearls::timeout($s),
            Beacon::class=>Beacon::timeout($s),
            Town::class=>match($s['phase']){
                'roll'=>['type'=>'roll'], // Không tự trả phí ra trạm thay người hết giờ.
                'debt'=>$engine::bot($s),
                default=>['type'=>'end']
            },
            default=>$engine::bot($s)
        };
    }
    // Cùng một thứ tự xét hạn cho lệnh người chơi, đồng hồ và vòng kiểm tra kết nối.
    // Hạn của lượt được ưu tiên nếu trùng đúng mili giây. Bỏ qua ghế đã bị loại.
    private static function rankedExit(array $m,array $people,array $s,int $now): ?array {
        if(!$m['is_ranked'])return null;
        $limit=min($now,millis($m['deadline_at'])-1);
        // Vòng kiểm tra kết nối có thể bị chậm. Đọc cùng một ảnh chụp cho mọi ghế,
        // kể cả khi worker chưa kịp ghi disconnected_at. Không đưa last_seen ra API.
        $seen=array_column(rows("SELECT u.id,u.last_seen FROM match_players p JOIN users u ON u.id=p.user_id
            WHERE p.match_id=? AND u.status='active'",[$m['id']]),'last_seen','id');
        $deadlines=[];
        foreach($people as $i=>$p){
            if(in_array($i,$s['out'],true))continue;
            $last=millis($seen[$p['user_id']]??null);
            $away=millis($p['disconnected_at'])??$last;
            if($away===null)continue;
            // Người chơi có thể đã trở lại đúng hạn và vắng lần nữa trước lần quét sau.
            if($last!==null && $last>$away && $last<=$away+30000)$away=$last;
            if($away+30000<=$limit)$deadlines[$i]=$away+30000;
        }
        if(!$deadlines)return null;
        $at=min($deadlines);
        $seats=array_keys($deadlines,$at,true);
        $tie=count($seats)===count($people)-count($s['out']);
        // Xử lý ghế đang đi sau cùng để so điểm cuối vòng khi đã loại đủ các ghế cùng hạn.
        $actor=in_array($s['turn'],$seats,true)?$s['turn']:$seats[0];
        return [$actor,['type'=>$tie?'disconnect_draw':'resign','expiredAt'=>$at,'seats'=>$seats]];
    }
    // Mọi đường ghi đều khóa phòng trước rồi mới khóa ván, kể cả lệnh từ worker.
    private static function apply(array $r,array $m,array $people,int $i,array $action,string $source,string $cmd,?string $botEngine=null): array {
        $s=decode($m['server_state']);
        $engine=self::engine($r['slug']);
        if($botEngine!==null && isset($s['botLevel']))$s['lastBotEngine']=$botEngine;
        $time=nowMs();
        if($source==='timer' && ($exit=self::rankedExit($m,$people,$s,$time))){
            [$i,$action]=$exit;
            $source='system';
        }
        $turn=$s['turn'];
        $type=field($action,'type',1,20);
        $isDraw=in_array($type,['offer','accept','decline'],true);
        $void=$type==='void' && $source==='system';
        $sameDeadline=$isDraw || ($type==='resign' && $turn!==$i);
        if(isset($s['clocks'])){
            $stop=$source==='system'?($action['expiredAt']??$time):$time;
            $spent=max(0,min($stop,millis($m['deadline_at']))-$s['at']);
            $s['clocks'][$turn]=max(0,$s['clocks'][$turn]-$spent);
        }
        $s['at']=$time;
        if($void){
            $s['reason']=$s['note']='Quản trị viên hủy ván';$s['winners']=[];
            if($engine===Skyways::class || $engine===Pearls::class)$s['last']=null;
        }
        elseif(isset($s['clocks']) && $s['clocks'][$turn]<=0){
            $s['winners']=$engine===Chess::class && Chess::noForce($s['board'],1-$turn)?[]:[1-$turn];
            $s['reason']=$s['note']=$s['winners']?'Hết giờ toàn ván':'Hết giờ, đối phương không đủ lực chiếu hết';
        }elseif($type==='disconnect_draw' && $source==='system'){
            $s['winners']=[];
            $s['note']=$s['reason']='Cùng hết hạn kết nối lại';
            if($engine===Skyways::class || $engine===Pearls::class)$s['last']=null;
        }elseif($type==='resign'){
            if($source==='system' && count($action['seats']??[])>1){
                $sameRank=count($s['out']);
                foreach($action['seats'] as $seat){
                    $s['exitRank'][$seat]=$sameRank;
                    if($seat!==$i)self::withdraw($s,$engine,$seat,'Mất kết nối quá hạn');
                }
            }
            self::withdraw($s,$engine,$i,$source==='system'?'Mất kết nối quá hạn':'Đầu hàng');
        }else{
            demand(!in_array($i,$s['out'],true),'Bạn đã bị loại.',409);
            demand($turn===$i || (isset($s['clocks']) && $isDraw),'Chưa đến lượt của bạn.',409);
            $engine::act($s,$i,$action);
        }
        $mid=$m['id']; $seq=$m['version']+1;
        $finished=isset($s['winners']);
        $deadline=$wake=null;
        if(!$finished){
            [$deadline,$wake]=self::timing($s,$people,$r['turn_seconds'],$time);
            // Một lượt gồm nhiều bước. Chỉ đặt lại giờ sau khi đổi lượt hoặc được thưởng.
            // Nếu đã hết hạn, worker xử lý nốt từng bước bắt buộc ở lần quét kế tiếp.
            $inTurn=($engine===Town::class && $s['turn']===$turn)
                || ($engine===Ludo::class && $type==='roll' && $s['die']!==0);
            if($sameDeadline || $inTurn){
                $deadline=$m['deadline_at'];$wake=min($deadline,$wake);
            }
        }
        $json=encode($s);
        query('INSERT INTO match_events(match_id,seq,command_id,seat_no,source,event_type,server_payload) VALUES (?,?,?,?,?,?,?)',
            [$mid,$seq,$cmd,$people[$i]['seat_no'],$source,$type,$json]);
        query("UPDATE matches SET server_state=?,version=?,deadline_at=?,wake_at=?,state=?,ended_at=? WHERE id=?",
            [$json,$seq,$deadline,$wake,$finished?($void?'void':'finished'):'live',$finished?stamp($time):null,$mid]);
        if($finished)self::finish($m,$s,$people,$r,$void);
        else queueEvent('match',Rooms::audience($r['id']),['id'=>$r['id'],'match'=>$mid,'version'=>$seq]);
        return ['match'=>$mid,'version'=>$seq,'finished'=>$finished];
    }
    private static function commandBytes(array $a): string {
        $id=str_replace('-','',field($a,'command',32,36));
        demand(preg_match('/^[a-f0-9]{32}$/Di',$id),'Mã lệnh không hợp lệ.');
        return hex2bin($id);
    }
    // Chỉ xác nhận lệnh do chính ghế này gửi. Không phát lại thao tác hay trả dữ liệu bàn.
    public static function receipt(array $a,array $u): ?array {
        $mid=num($a['match']??null);
        $cmd=self::commandBytes($a);
        $ack=row("SELECT e.seq,m.state FROM match_events e
            JOIN match_players p ON p.match_id=e.match_id AND p.seat_no=e.seat_no
            JOIN matches m ON m.id=e.match_id
            WHERE e.match_id=? AND e.command_id=? AND e.source='player' AND p.user_id=?",[$mid,$cmd,$u['id']]);
        return $ack?['match'=>$mid,'version'=>$ack['seq'],'finished'=>$ack['state']!=='live']:null;
    }
    public static function command(array $a,array $u): array {
        $mid=num($a['match']??null);
        $version=num($a['version']??null,0);
        $cmd=self::commandBytes($a);
        $action=$a['action']??null;
        demand(is_array($action));
        $uid=$u['id'];
        limit('play',(string)$uid,70,10);
        $withView=($a['withView']??false)===true && ($action['type']??null)==='move';
        return tx(function()use($mid,$uid,$version,$action,$cmd,$withView){
            $rid=val('SELECT room_id FROM matches WHERE id=?',[$mid]);
            demand($rid,'Không có ván này.',404);
            $room=row('SELECT * FROM rooms WHERE id=? FOR UPDATE',[$rid]);
            $m=row('SELECT * FROM matches WHERE id=? FOR UPDATE',[$mid]);
            $people=self::roster($mid);
            $i=self::who($people,$uid);
            demand($i!==null,'Khán giả chỉ có thể xem.',403);
            $prior=row('SELECT seq,seat_no FROM match_events WHERE match_id=? AND command_id=?',[$mid,$cmd]);
            if($prior){
                demand($prior['seat_no']===$people[$i]['seat_no'],'Mã lệnh đã được dùng.',409);
                return ['match'=>$mid,'version'=>$prior['seq'],'duplicate'=>true,'finished'=>$m['state']!=='live'];
            }
            demand($m['state']==='live' && $version===$m['version'],'Bàn đã thay đổi. Đang tải lại nước mới nhất.',409);
            $now=nowMs();
            demand(millis($m['deadline_at'])>$now,'Hết thời gian lượt này.',409);
            if($m['is_ranked'] && self::rankedExit($m,$people,decode($m['server_state']),$now))
                throw new Problem('Có người đã hết hạn kết nối lại. Đang cập nhật bàn.',409);
            if($people[$i]['disconnected_at']!==null){
                $people[$i]['controller']='human';
                query("UPDATE match_players SET controller='human',disconnected_at=NULL WHERE match_id=? AND user_id=?",[$mid,$uid]);
            }
            $room['slug']=val('SELECT slug FROM games WHERE id=?',[$room['game_id']]);
            $ack=self::apply($room,$m,$people,$i,$action,'player',$cmd);
            // Cùng giao dịch với nước vừa ghi. Dùng đúng phần dữ liệu ghế này được xem,
            // không đưa server_state, lịch sử lặp thế hoặc lệnh UCI vào phản hồi.
            if($withView && in_array($room['slug'],['chess','co-tuong'],true) && !$ack['finished'])
                $ack['view']=self::view($rid,$uid);
            return $ack;
        });
    }
    // Tính trước bằng ảnh chụp, không giữ khóa MySQL trong lúc tìm nước.
    // Máy tạm thay người vắng mặt và quy tắc hết giờ không được hưởng mức Cao thủ.
    private static function plan(array $job,array $s,array $people): ?array {
        $i=$s['turn'];
        $now=nowMs();
        $deadline=millis($job['deadline_at']);
        $expired=$deadline<=$now;
        if(!$expired && isset($s['offer']) && $people[1-$s['offer']]['controller']==='bot')
            return [1-$s['offer'],['type'=>'decline'],'bot',null];
        $engine=self::engine($job['slug']);
        $uci=match($engine){Chess::class=>Stockfish::class,Xiangqi::class=>FairyStockfish::class,default=>null};
        if($people[$i]['controller']!=='bot'){
            if(!$expired && !$job['version'] && $uci && ($s['botLevel']??'practice')!=='practice')
                $uci::warmup();
            return [$i,$expired?self::autoMove($engine,$s,true):null,'timer',null];
        }
        $level=$s['botLevel']??'practice';
        if($people[$i]['user_id'] || $level==='practice')
            return [$i,self::autoMove($engine,$s,false),'bot','basic'];
        if($uci && !$expired){
            $canStart=$now-millis($job['wake_at'])<6000 && $deadline-$now>450;
            $move=$uci::request($job['id'].'-'.$job['version'],$s,$level,$canStart);
            if($move===null && $deadline-$now>300)return null;
            if($move && in_array($move,$s['legal'],true))
                return [$i,['type'=>'move','move'=>$move],'bot',$uci===Stockfish::class?'stockfish':'fairy-stockfish'];
        }
        return [$i,$engine::expert($s),'bot','php'];
    }
    public static function due(): void {
        $start=nowMs();
        $jobs=rows("SELECT m.id,m.room_id,m.version,m.server_state,m.wake_at,m.deadline_at,g.slug
            FROM matches m JOIN games g ON g.id=m.game_id
            WHERE m.state='live' AND m.wake_at<=NOW(3) ORDER BY m.wake_at,m.id LIMIT 48");
        foreach($jobs as $job){
            $s=decode($job['server_state']);
            $people=self::roster($job['id']);
            $plan=self::plan($job,$s,$people);
            if($plan===null)continue;
            tx(function()use($job,$people,$plan){
                if(!val("SELECT id FROM rooms WHERE id=? AND state='playing' FOR UPDATE",[$job['room_id']]))return;
                $r=Rooms::room($job['room_id']);
                $m=row("SELECT * FROM matches WHERE id=? AND state='live' AND version=? AND wake_at<=NOW(3) FOR UPDATE",
                    [$job['id'],$job['version']]);
                if(!$m)return;
                [$i,$action,$source,$botEngine]=$plan;
                $current=self::roster($m['id']);
                if($people[$i]['controller']!==$current[$i]['controller'] ||
                    $people[$i]['seat_no']!==$current[$i]['seat_no'] ||
                    $people[$i]['user_id']!==$current[$i]['user_id'])return;
                if(!$action){
                    query('UPDATE matches SET wake_at=deadline_at WHERE id=?',[$m['id']]);
                    return;
                }
                if($action['type']==='decline' && millis($m['deadline_at'])<=nowMs())return;
                self::apply($r,$m,$current,$i,$action,$source,random_bytes(16),$botEngine);
            });
            // Nhường thời gian cho thông báo, kiểm tra kết nối và các bàn còn lại.
            if(nowMs()-$start>=240)break;
        }
    }
    public static function presence(): void {
        $jobs=rows("SELECT m.id,m.room_id,p.user_id FROM matches m JOIN match_players p ON p.match_id=m.id JOIN users u ON u.id=p.user_id JOIN room_seats rs ON rs.room_id=m.room_id AND rs.user_id=p.user_id
          WHERE m.state='live' AND ((p.disconnected_at IS NULL AND (u.last_seen IS NULL OR u.last_seen<NOW(3)-INTERVAL 16 SECOND OR u.status<>'active'))
          OR (p.disconnected_at IS NOT NULL AND ((u.last_seen>NOW(3)-INTERVAL 16 SECOND AND u.status='active') OR (p.controller='human' AND p.disconnected_at<NOW(3)-INTERVAL 30 SECOND))))
          ORDER BY COALESCE(p.disconnected_at,u.last_seen),m.id,p.seat_no");
        foreach($jobs as $job)tx(function()use($job){
            if(!val("SELECT id FROM rooms WHERE id=? AND state='playing' FOR UPDATE",[$job['room_id']]))return;
            $m=row("SELECT * FROM matches WHERE id=? AND state='live' FOR UPDATE",[$job['id']]);
            if(!$m)return;
            $people=self::roster($m['id']);
            $i=self::who($people,$job['user_id']);
            $s=decode($m['server_state']);
            if($i===null || in_array($i,$s['out'],true))return;
            $last=val("SELECT last_seen FROM users WHERE id=? AND status='active'",[$job['user_id']])?:null;
            $disc=millis($people[$i]['disconnected_at']);
            $isHere=$last && millis($last)>nowMs()-16000;
            $away=$disc??millis($last);
            $expired=$away!==null && nowMs()-$away>=30000;
            if($expired && $m['is_ranked'] && (!$isHere || millis($last)>$away+30000)){
                $exit=self::rankedExit($m,$people,$s,nowMs());
                if($exit)self::apply(Rooms::room($m['room_id']),$m,$people,$exit[0],$exit[1],'system',random_bytes(16));
                return;
            }elseif($isHere){
                query("UPDATE match_players SET disconnected_at=NULL,controller='human' WHERE match_id=? AND user_id=?",[$m['id'],$job['user_id']]);
            }elseif(!$disc){
                query('UPDATE match_players SET disconnected_at=? WHERE match_id=? AND user_id=?',[$last?:stamp(nowMs()),$m['id'],$job['user_id']]);
            }elseif($expired && !$m['is_ranked']){
                query("UPDATE match_players SET controller='bot' WHERE match_id=? AND user_id=?",[$m['id'],$job['user_id']]);
                if($s['turn']===$i)query('UPDATE matches SET wake_at=LEAST(deadline_at,NOW(3)+INTERVAL 1 SECOND) WHERE id=?',[$m['id']]);
            }
            Rooms::changed($m['room_id'],[],false);
        });
    }
    public static function voidRoom(array $r): void {
        $m=row("SELECT * FROM matches WHERE live_room_id=? FOR UPDATE",[$r['id']]);
        if(!$m){Rooms::close($r['id']);return;}
        self::apply($r,$m,self::roster($m['id']),0,['type'=>'void'],'system',random_bytes(16));
    }
    public static function summary(array $a): array {
        $mid=num($a['id']??null);
        $m=row("SELECT m.id,m.is_ranked,m.version,m.state,m.ended_at,g.slug,g.name,JSON_UNQUOTE(JSON_EXTRACT(m.server_state,'$.reason')) AS reason
            FROM matches m JOIN games g ON m.game_id=g.id WHERE m.id=? AND m.state<>'live'",[$mid]);
        demand($m,'Chưa có kết quả.',404);
        $m['people']=self::roster($mid);
        // Chỉ công bố báo cáo ngày cuối khi cả nhóm đã lật. Lá úp khi hủy hoặc đầu hàng vẫn kín.
        if($m['slug']==='den-bien' && $m['state']==='finished'){
            $final=decode(val('SELECT server_state FROM matches WHERE id=?',[$mid]));
            if(isset($final['stranded']))$m['rescue']=$final['last'];
        }
        foreach($m['people'] as &$p)unset($p['disconnected_at']);
        return $m;
    }
    public static function replay(array $a,array $u): array {
        $summary=self::summary($a);
        // Khi tua về trước lúc lật bài, chỉ đưa các lá đã mở ở chính mốc đó.
        unset($summary['rescue']);
        $mid=$summary['id'];
        $i=self::who($summary['people'],$u['id']);
        demand($i!==null,'Chỉ người trong ván có thể xem lại diễn biến.',403);
        $engine=self::engine($summary['slug']);
        $seq=num($a['seq']??0,0,$summary['version']);
        $start=max(1,$seq-8);
        $until=$summary['slug']==='den-bien'?$seq:$seq+12;
        $events=rows("SELECT seq,source,seat_no,server_payload FROM match_events WHERE match_id=? AND seq BETWEEN ? AND ? ORDER BY seq",[$mid,$start,$until]);
        $state=null;
        if(!$seq)$state=decode(val('SELECT initial_state FROM matches WHERE id=?',[$mid]));
        $tracks=[];
        foreach($events as $ev){
            $snap=decode($ev['server_payload']); unset($ev['server_payload']);
            if($ev['seq']===$seq)$state=$snap;
            $tracks[]=$ev+['note'=>$snap['note']];
        }
        demand($state,'Không có nước này.',404);
        return $summary+['snapshot'=>$engine::view($state,$i),'log'=>$tracks,'me'=>$i,'seq'=>$seq];
    }
}
