<?php
declare(strict_types=1);
namespace BanHoi;
use BanHoi\Games\{Chess,Colors,Ludo,Town};

final class Play {
    public static function engine(string $slug): string {
        return match($slug){'chess'=>Chess::class,'sac'=>Colors::class,'ludo'=>Ludo::class,'pho'=>Town::class};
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
        return [stamp($end),stamp($bot?min($end,$time+1150):$end)];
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
        $s=$engine::init($n,decode($r['rules']))+['out'=>[],'n'=>$n,'at'=>$time,'note'=>'Bắt đầu ván'];
        [$deadline,$wake]=self::timing($s,$players,$r['turn_seconds'],$time);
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
            $results[$i]=$void?'void':($eliminated!==false?'loss':(!$s['winners']||($winner && count($s['winners'])>1)?'draw':($winner?'win':'loss')));
            $order[$i]=$eliminated!==false?(-100+$eliminated):($winner?100000000:($s['score'][$i]??0));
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
                    $change=(int)round(32*$sum/(count($points)-1));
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
        if(count($active)===1){$s['winners']=$active;$s['reason']=$reason;return;}
        $engine::withdraw($s,$i);
    }
    private static function autoMove(string $engine,array $s,bool $timer): array {
        if(!$timer)return $engine::bot($s);
        return match($engine){
            Colors::class=>['type'=>'draw'],
            Town::class=>match($s['phase']){
                'roll'=>['type'=>'roll'], // Không tự trả phí ra trạm thay người hết giờ.
                'debt'=>$engine::bot($s),
                default=>['type'=>'end']
            },
            default=>$engine::bot($s)
        };
    }
    // Mọi đường ghi đều khóa phòng trước rồi mới khóa ván, kể cả lệnh từ worker.
    private static function apply(array $r,array $m,array $people,int $i,array $action,string $source,string $cmd): array {
        $s=decode($m['server_state']);
        $engine=self::engine($r['slug']);
        $time=nowMs();
        $turn=$s['turn'];
        $type=field($action,'type',1,20);
        $isDraw=in_array($type,['offer','accept','decline'],true);
        $void=$type==='void' && $source==='system';
        $sameDeadline=$isDraw || ($type==='resign' && $turn!==$i);
        if($engine===Chess::class){
            $spent=max(0,min($time,millis($m['deadline_at']))-$s['at']);
            $s['clocks'][$turn]=max(0,$s['clocks'][$turn]-$spent);
        }
        $s['at']=$time;
        if($void){$s['reason']=$s['note']='Quản trị viên hủy ván';$s['winners']=[];}
        elseif(isset($s['clocks']) && $s['clocks'][$turn]<=0){
            $s['winners']=Chess::noForce($s['board'],1-$turn)?[]:[1-$turn];
            $s['reason']=$s['note']=$s['winners']?'Hết giờ toàn ván':'Hết giờ, đối phương không đủ lực chiếu hết';
        }elseif($type==='resign'){
            self::withdraw($s,$engine,$i,$source==='system'?'Mất kết nối quá hạn':'Đầu hàng');
        }else{
            demand(!in_array($i,$s['out'],true),'Bạn đã bị loại.',409);
            demand($turn===$i || ($engine===Chess::class && $isDraw),'Chưa đến lượt của bạn.',409);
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
    public static function command(array $a,array $u): array {
        $mid=num($a['match']??null);
        $version=num($a['version']??null,0);
        $id=field($a,'command',32,36);
        demand(preg_match('/^[a-f0-9]{32}$/Di',str_replace('-','',$id)),'Mã lệnh không hợp lệ.');
        $cmd=hex2bin(str_replace('-','',$id));
        $action=$a['action']??null;
        demand(is_array($action));
        $uid=$u['id'];
        limit('play',(string)$uid,70,10);
        return tx(function()use($mid,$uid,$version,$action,$cmd){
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
            demand(millis($m['deadline_at'])>nowMs(),'Hết thời gian lượt này.',409);
            if($people[$i]['disconnected_at']!==null){
                demand(!$m['is_ranked'] || millis($people[$i]['disconnected_at'])+30000>nowMs(),'Đã hết thời gian kết nối lại.',409);
                $people[$i]['controller']='human';
                query("UPDATE match_players SET controller='human',disconnected_at=NULL WHERE match_id=? AND user_id=?",[$mid,$uid]);
            }
            $room['slug']=val('SELECT slug FROM games WHERE id=?',[$room['game_id']]);
            return self::apply($room,$m,$people,$i,$action,'player',$cmd);
        });
    }
    public static function due(): void {
        foreach(rows("SELECT id,room_id FROM matches WHERE state='live' AND wake_at<=NOW(3) ORDER BY wake_at LIMIT 48") as $job){
            tx(function()use($job){
                if(!val("SELECT id FROM rooms WHERE id=? AND state='playing' FOR UPDATE",[$job['room_id']]))return;
                $r=Rooms::room($job['room_id']);
                $m=row("SELECT * FROM matches WHERE id=? AND state='live' AND wake_at<=NOW(3) FOR UPDATE",[$job['id']]);
                if(!$m)return;
                $people=self::roster($m['id']);
                $s=decode($m['server_state']);
                $i=$s['turn'];
                $expired=millis($m['deadline_at'])<=nowMs();
                $bot=$people[$i]['controller']==='bot';
                $engine=self::engine($r['slug']);
                if(!$expired && isset($s['offer']) && $people[1-$s['offer']]['controller']==='bot'){
                    $i=1-$s['offer'];
                    $action=['type'=>'decline'];
                }elseif(!$bot && !$expired){
                    query('UPDATE matches SET wake_at=deadline_at WHERE id=?',[$m['id']]);return;
                }else $action=self::autoMove($engine,$s,!$bot);
                self::apply($r,$m,$people,$i,$action,$bot||!$expired?'bot':'timer',random_bytes(16));
            });
        }
    }
    public static function presence(): void {
        $jobs=rows("SELECT m.id,m.room_id,p.user_id FROM matches m JOIN match_players p ON p.match_id=m.id JOIN users u ON u.id=p.user_id JOIN room_seats rs ON rs.room_id=m.room_id AND rs.user_id=p.user_id
          WHERE m.state='live' AND ((p.disconnected_at IS NULL AND (u.last_seen IS NULL OR u.last_seen<NOW(3)-INTERVAL 16 SECOND OR u.status<>'active'))
          OR (p.disconnected_at IS NOT NULL AND ((u.last_seen>NOW(3)-INTERVAL 16 SECOND AND u.status='active') OR (p.controller='human' AND p.disconnected_at<NOW(3)-INTERVAL 30 SECOND))))");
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
            $expired=$disc!==null && nowMs()-$disc>=30000;
            if($expired && $m['is_ranked'] && (!$isHere || millis($last)>$disc+30000)){
                self::apply(Rooms::room($m['room_id']),$m,$people,$i,['type'=>'resign'],'system',random_bytes(16));return;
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
        foreach($m['people'] as &$p)unset($p['disconnected_at']);
        return $m;
    }
    public static function replay(array $a,array $u): array {
        $summary=self::summary($a);
        $mid=$summary['id'];
        $i=self::who($summary['people'],$u['id']);
        demand($i!==null,'Chỉ người trong ván có thể xem lại diễn biến.',403);
        $engine=self::engine($summary['slug']);
        $seq=num($a['seq']??0,0,$summary['version']);
        $start=max(1,$seq-8);
        $events=rows("SELECT seq,source,seat_no,server_payload FROM match_events WHERE match_id=? AND seq BETWEEN ? AND ? ORDER BY seq",[$mid,$start,$seq+12]);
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
