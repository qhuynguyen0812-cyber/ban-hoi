<?php
declare(strict_types=1);
namespace BanHoi;

final class Catalog {
    public static function games(array $a=[]): array {
        $q=pattern(field($a,'q',0,80,''));
        $players=num($a['players']??0,0,6);
        $level=num($a['level']??0,0,3);
        $duration=num($a['duration']??180,1,300);
        $games=rows("SELECT g.*,
            (SELECT COUNT(*) FROM rooms r JOIN room_availability v ON v.room_id=r.id WHERE r.game_id=g.id AND v.display_state='waiting' AND r.mode='casual') AS rooms,
            (SELECT AVG(c.stars) FROM comments c WHERE c.game_id=g.id AND c.visibility='visible') AS stars,
            (SELECT COUNT(c.stars) FROM comments c WHERE c.game_id=g.id AND c.visibility='visible') AS reviews
            FROM games g WHERE g.enabled=1 AND g.name LIKE ? ESCAPE '!' AND (?=0 OR ? BETWEEN min_players AND max_players)
            AND (?=0 OR difficulty=?) AND duration_min<=? ORDER BY id",[$q,$players,$players,$level,$level,$duration]);
        foreach($games as &$game){
            $game['default_rules']=decode($game['default_rules']);
            $game['stars']=$game['stars']===null?null:round((float)$game['stars'],1);
        }
        return $games;
    }
    public static function game(array $a): array {
        $slug=field($a,'game',1,40);
        foreach(self::games() as $g)if($slug===$g['slug'])return $g;
        throw new Problem('Trò chơi tạm đóng hoặc không tồn tại.',404);
    }
    public static function rooms(array $a): array {
        [$size,$skip,$page]=pageArgs($a,10);
        $where=["r.state<>'closed'","g.enabled=1"];
        $args=[];
        if(isset($a['game']) && $a['game']!==''){$where[]='g.slug=?'; $args[]=gameSlug($a['game']);}
        if(isset($a['players']) && $a['players']!==''){$where[]='r.capacity=?'; $args[]=num($a['players'],2,6);}
        if(isset($a['free']) && $a['free']!==''){
            // Chỉ đếm chỗ có thể vào chơi. Bàn đang chơi có thể còn ghế chưa dùng.
            $where[]="v.display_state='waiting' AND v.free_seats=?";
            $args[]=num($a['free'],1,5);
        }
        if(isset($a['state']) && $a['state']!==''){
            $where[]='v.display_state=?';
            $args[]=choice($a['state'],['playing','waiting','full']);
        }
        if(isset($a['access']) && $a['access']!=='')$where[]=match(choice($a['access'],['public','private'])){'public'=>"r.access_mode='public'",'private'=>"r.access_mode<>'public'"};
        $q=field($a,'q',0,96,'');
        if($q!==''){
            // Mã phòng chỉ có sáu chữ số. Không ép tên tiếng Việt về ASCII.
            $byCode=preg_match('/^[0-9]{6}$/D',$q);
            $where[]='('.($byCode?'r.code=? OR ':'')."r.name LIKE ? ESCAPE '!' OR g.name LIKE ? ESCAPE '!')";
            if($byCode)$args[]=$q;
            array_push($args,pattern($q),pattern($q));
        }
        $sql=' FROM rooms r JOIN games g ON g.id=r.game_id JOIN room_availability v ON v.room_id=r.id JOIN users u ON u.id=r.host_id WHERE '.implode(' AND ',$where);
        $total=val('SELECT COUNT(*)'.$sql,$args);
        $items=rows("SELECT r.id,r.code,r.name,r.capacity,r.access_mode,r.mode,r.turn_seconds,r.allow_spectators,r.state,g.slug,g.name AS game,
            u.display_name AS host,u.avatar_url,v.display_state AS display,v.occupied ".$sql."
            ORDER BY FIELD(v.display_state,'waiting','playing','full'),r.id DESC LIMIT ? OFFSET ?",[...$args,$size,$skip]);
        return compact('total','items','page','size');
    }
    public static function stats(?int $viewer=null): array {
        $stats=row("SELECT COUNT(*) AS online, COUNT(CASE WHEN u.id=? THEN 1 END) AS includesMe,
            (SELECT COUNT(*) FROM rooms WHERE state='playing') AS playing
            FROM users u WHERE ".Auth::ONLINE_SQL,[$viewer]);
        $stats['includesMe']=(bool)$stats['includesMe'];
        return $stats;
    }
    public static function home(?int $viewer=null): array {
        // Đọc số phòng trên thẻ và danh sách từ cùng một thời điểm. Chỉ đổi mức
        // cô lập cho giao dịch đọc này, giữ nguyên cấu hình của các lệnh chơi.
        if(!db()->inTransaction())db()->exec('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY');
        return tx(static function()use($viewer): array {
            $waiting=self::rooms(['state'=>'waiting']);
            $stats=self::stats($viewer);
            $stats['waiting']=$waiting['total'];
            return ['stats'=>$stats,'games'=>self::games(),'rooms'=>array_slice($waiting['items'],0,5),
                'leaders'=>array_slice(self::leaders([])['items'],0,5)];
        });
    }
    public static function search(array $a): array {
        $q=field($a,'q',0,80,'');
        [$size,$skip,$page]=pageArgs($a,10);
        $login=preg_match('/^[a-z0-9_]*$/iD',$q)?$q:null;
        $args=[$login===null?null:pattern($login),pattern($q)];
        $sql=" FROM users u WHERE role<>'guest' AND status='active' AND (username LIKE ? ESCAPE '!' OR display_name LIKE ? ESCAPE '!')";
        $total=val("SELECT COUNT(*)".$sql,$args);
        $items=rows("SELECT id,username,display_name,avatar_url,(".Auth::ONLINE_SQL.") AS online".$sql." ORDER BY username=? DESC,username,id LIMIT ? OFFSET ?",[...$args,$login,$size,$skip]);
        return ['games'=>self::games($a),'rooms'=>self::rooms($a),'people'=>compact('total','items','page','size')];
    }
    public static function leaders(array $a): array {
        [$size,$skip,$page]=pageArgs($a,15);
        $period=choice($a['period']??'all',['week','month','all']);
        $game=field($a,'game',0,40,'');
        $args=[];
        if($period==='all'){
            $sql="SELECT u.id,u.display_name,u.username,u.avatar_url,ROUND(AVG(r.elo)) AS points,SUM(r.ranked_played) AS games
                FROM game_ratings r JOIN users u ON r.user_id=u.id JOIN games g ON g.id=r.game_id WHERE r.ranked_played>0 AND u.status='active' AND u.role<>'guest'";
        }else{
            $start=(new \DateTimeImmutable('now',new \DateTimeZone('Asia/Ho_Chi_Minh')))->modify($period==='week'?'monday this week':'first day of this month')->setTime(0,0);
            $args[]=gmdate('Y-m-d H:i:s',$start->getTimestamp());
            $sql="SELECT u.id,u.display_name,u.username,u.avatar_url,SUM(CAST(p.elo_after AS SIGNED)-CAST(p.elo_before AS SIGNED)) AS points,COUNT(*) AS games FROM match_players p
                JOIN users u ON u.id=p.user_id JOIN matches m ON m.id=p.match_id JOIN games g ON g.id=m.game_id WHERE m.state='finished' AND m.is_ranked=1 AND u.status='active' AND m.ended_at>=?";
        }
        if($game!==''){$args[]=gameSlug($game); $sql.=' AND g.slug=?';}
        $sql.=' GROUP BY u.id';
        $total=val("SELECT COUNT(*) FROM ($sql) scores",$args);
        $items=rows($sql.' ORDER BY points DESC,games DESC,u.id LIMIT ? OFFSET ?',[...$args,$size,$skip]);
        return compact('items','total','page','size');
    }
    public static function favorites(int $uid): array {
        return array_column(rows("SELECT g.slug FROM games g JOIN user_favorites f ON f.game_id=g.id
            WHERE f.user_id=? AND g.enabled=1 ORDER BY g.id",[$uid]),'slug');
    }
    public static function profile(array $a,?array $u): array {
        $id=num($a['id']??$u['id']??0);
        $person=row("SELECT id,display_name,username,avatar_url,bio,country,experience,role,created_at,(".Auth::ONLINE_SQL.") AS online
            FROM users u WHERE id=? AND status='active' AND (role<>'guest' OR id=?)",[$id,$u['id']??0]);
        demand($person,'Không tìm thấy hồ sơ.',404);
        $person['favorites']=self::favorites($id);
        $me=$u['id']??0;
        $rel=$me?row('SELECT status,requested_by FROM friendships WHERE low_id=? AND high_id=?',[min($id,$me),max($id,$me)]):null;
        $blocked=$me?(bool)val('SELECT 1 FROM blocks WHERE blocker_id=? AND blocked_id=?',[$me,$id]):false;
        $stats=rows('SELECT g.name,g.slug,COALESCE(r.elo,1200) AS elo,COALESCE(r.played,0) AS played,COALESCE(r.wins,0) AS wins,COALESCE(r.draws,0) AS draws,COALESCE(r.losses,0) AS losses,COALESCE(r.ranked_played,0) AS ranked
            FROM games g LEFT JOIN game_ratings r ON r.game_id=g.id AND r.user_id=? ORDER BY g.id',[$id]);
        $badges=rows('SELECT b.id,b.name,ub.awarded_at FROM user_badges ub JOIN badges b ON b.id=ub.badge_id WHERE ub.user_id=? ORDER BY ub.awarded_at',[$id]);
        return compact('person','stats','badges','rel','blocked');
    }
    public static function history(array $a,array $u): array {
        [$size,$skip,$page]=pageArgs($a,10);
        $args=[$u['id']];
        $sql=" FROM match_players p JOIN matches m ON p.match_id=m.id JOIN games g ON m.game_id=g.id JOIN rooms r ON m.room_id=r.id WHERE m.state<>'live' AND p.user_id=?";
        if(isset($a['game']) && $a['game']!==''){$sql.=' AND g.slug=?';$args[]=gameSlug($a['game']);}
        $total=val('SELECT COUNT(*)'.$sql,$args);
        $items=rows('SELECT m.id,g.name,g.slug,r.name AS room,m.started_at,m.ended_at,m.is_ranked,p.outcome,CAST(p.elo_after AS SIGNED)-CAST(p.elo_before AS SIGNED) AS delta,m.version'.$sql.' ORDER BY m.ended_at DESC,m.id DESC LIMIT ? OFFSET ?',[...$args,$size,$skip]);
        return compact('items','total','page','size');
    }
}
