// Kiểm chứng hai trò mới xuyên suốt API, ghế máy chủ và lịch sử trên DB QA.
import assert from 'node:assert/strict';
import {Client,delay,eventually,suffix} from './client.mjs';

const [host,peer,third,watch,admin]=await Promise.all(['member','member','guest','guest','admin'].map(role=>new Client().open(role)));
const games=await host.get('games');
assert.deepEqual(games.map(g=>g.slug),['chess','sac','ludo','pho','cau-may','dao-ngoc','co-tuong','den-bien']);
const favorites=games.map(g=>g.slug);
await host.post('profile.save',{avatar:'fox',name:'Người sưu tầm',favorites});
assert.deepEqual((await host.get('profile')).person.favorites,favorites);
for(const [q,slug] of [['cau may','cau-may'],['Đảo Ngọc','dao-ngoc'],['den bien','den-bien']]){
 const results=await host.get('search',{q});
 assert.deepEqual(results.games.map(g=>g.slug),[slug]);
}
assert((await host.get('games',{players:6})).some(g=>g.slug==='dao-ngoc'));
assert(!(await host.get('games',{players:3})).some(g=>g.slug==='cau-may'));
console.log('Đạt • lọc 2–6 người, tìm theo tên, lưu cả tám trò yêu thích.');
const act=(p,m,action,code=200,command=crypto.randomUUID())=>p.post('play',{match:m.id,version:m.version,command,action},code);
const touch=()=>Promise.all([host,peer,third,watch].map(p=>p.get('pulse')));
for(const [slug,custom,bad] of [['cau-may',{wind:3},{wind:4}],['dao-ngoc',{voyages:6},{voyages:5}]]){
 const sky=slug==='cau-may';
 const game=games.find(g=>g.slug===slug);
 const manage=(enabled,rules)=>admin.post('admin',{do:'game',id:game.id,rules,enabled,reason:'Thử luật trên QA'});
 await host.post('quick',{game:slug,capacity:game.max_players+1},422);
 const config={game:slug,capacity:sky?2:3,name:'Quần đảo '+suffix(),seconds:15,access:'pin',pin:'010124',spectators:true};
 await host.post('create',{...config,rules:bad},422);
 await touch();
 const r=await host.post('create',{...config,rules:game.default_rules});
 try{
    await host.post('settings',{...r,...config,rules:custom});
    const {code,rules}=await host.get('room',r);
    assert.deepEqual(rules,custom);
    const token=(await host.post('invite',r)).url.split('/').pop();
    await peer.post('join',{code,token});
    await watch.post('watch',{code,token},403);
    await peer.post('ready',{...r,ready:true});
    if(!sky){
       await third.post('join',{code,pin:config.pin});
       await third.post('ready',{...r,ready:true});
    }
    const viewToken=(await host.post('invite',{...r,watch:true})).url.split('/').pop();
    await watch.post('watch',{code,token:viewToken});
    await host.post('start',r);
    const read=async(p=host)=>(await p.get('room',r)).match;
    let m=await read();
    assert.equal(m.version,0);
    const spectator=await read(watch);
    assert.equal(spectator.me,null);
    assert.deepEqual(spectator.state,m.state);
    if(sky)assert.deepEqual(m.state.wind,[3,3]);
    else assert.equal(m.state.limit,6);
    const command=crypto.randomUUID();
    const move=sky?{type:'bridge',cell:1,points:1000}:{type:'dive',reef:0,roll:0,score:9999};
    await act(watch,m,move,403);
    await act(peer,m,move,409);
    await act(host,m,sky?{type:'bridge',cell:35}:{type:'bank'},422);
    await act(host,m,move,200,command);
    const again=await act(host,m,move,200,command);
    assert(again.duplicate && again.version===1);
    await act(host,m,move,409);
    m=await read();
    assert.equal(m.version,1);
    if(sky){
        assert.equal(m.state.score[0],1);
        await act(peer,m,{type:'bridge',cell:1},422);
    }else{
        assert.equal(m.state.cargo[0],2);
        const until=m.deadline;
        await act(third,m,{type:'resign'});
        m=await read();
        assert.equal(m.deadline,until);
        assert.deepEqual(m.state.out,[2]);
        assert.equal(m.state.turn,1);
        await act(peer,m,{type:'dive',reef:0});
        m=await read();
        assert.equal(m.state.turn,0);
    }
    if(process.argv.includes('--timer')){
        await touch();
        const old=m;
        await delay(7700);
        await touch();
        m=await eventually(async()=>{const cur=await read();return cur.version===old.version+1&&cur},11000);
        assert.equal(m.log[0].source,'timer');
        assert.equal(m.log[0].action,sky?'bridge':'bank');
        assert(m.deadline>old.deadline);
        if(!sky)assert.equal(m.state.score[0],2);
        console.log('Đạt • '+slug+' hết thời gian thật, nhận lượt mới sau '+m.log[0].action+'.');
    }
    assert.deepEqual((await read(watch)).state,m.state);
    await act(peer,m,{type:'resign'});
    const ended=(await host.get('replay',{id:m.id,seq:m.version+1})).snapshot;
    assert.deepEqual(ended.last,{by:1,type:'resign'});
    assert.deepEqual(ended.winners,[0]);
    if(!sky)assert.equal(ended.cargo[1],0);
    await watch.get('replay',{id:m.id},403);
    assert.equal((await host.get('summary',{id:m.id})).people[0].outcome,'win');
    assert.equal((await host.get('replay',{id:m.id,seq:1})).snapshot.turn,1);
 }finally{await host.post('close',r);}
 console.log('Đạt • '+slug+' phòng riêng, vé chơi và xem, chặn sai lượt, lệnh trùng, điểm do máy chủ tính, rút ghế, xem lại.');
 try{
   await manage(false,custom);
   await host.post('quick',{game:slug,capacity:2},404);
   await manage(true,custom);
   assert.deepEqual((await host.get('game',{game:slug})).default_rules,custom);
   await touch();
   assert.equal((await host.post('ranked',{game:slug,capacity:2})).id,null);
   const table=await peer.post('ranked',{game:slug,capacity:2});
   assert(table.id);
   const room=await host.get('room',table);
   assert.equal(room.mode,'ranked');
   assert.deepEqual(room.rules,custom);
   const match=room.match;
   const seats=match.people.map(p=>p.user_id===host.user.id?host:peer);
   let next=match;
   for(let i=0;i<36;i++){
      const s=next.state;
      const move=sky?{type:'bridge',cell:Number(Object.keys(s.legal)[0])}:s.cargo[s.turn]?{type:'bank'}:{type:'dive',reef:i%3};
      const result=await act(seats[s.turn],next,move);
      if(result.finished)break;
      next=(await host.get('room',table)).match;
   }
   const final=await host.get('summary',{id:match.id});
   assert.equal(final.state,'finished');
   assert.equal(final.version,sky?34:12);
   const [a,b]=final.people;
   assert.equal(a.elo_before+b.elo_before,a.elo_after+b.elo_after);
   assert.equal(a.score===b.score,a.outcome==='draw');
   for(const p of [host,peer]){
     const hist=await p.get('history',{game:slug});
     assert.equal(hist.items[0].id,match.id);
     // Bảng có 15 người mỗi trang. Khi chạy lại nhiều lần, ghế vừa chơi có thể ở trang sau.
     const participant=final.people.find(e=>e.user_id===p.user.id);
     let page=1,list,ranked;
     do{
       list=await p.get('ranking',{game:slug,period:'all',page});
       assert.equal(list.page,page);
       ranked=list.items.find(e=>e.id===p.user.id);
     }while(!ranked && page++*list.size<list.total);
     assert(ranked,'Không tìm được người chơi trên các trang xếp hạng');
     assert.equal(Number(ranked.points),participant.elo_after);
     assert.equal(Number(ranked.games),1);
   }
   const review=await host.post('comment',{game:slug,do:'new',stars:5,body:'Nhận xét thử nghiệm '+suffix()});
   assert.equal((await host.get('comments',{game:slug})).mine.id,review.id);
 }finally{await manage(true,game.default_rules);}
 console.log('Đạt • '+slug+' quản trị, đấu hạng tới kết thúc, Elo hai bên, lịch sử theo trò và đánh giá.');
}
