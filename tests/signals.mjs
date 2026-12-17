// Mỗi ghế có thể nhận thông báo trên cả hai kết nối lúc thay vé.
// Chỉ lần nhận đầu tiên cho đúng bàn và lượt mới được tính vào độ trễ.
import { performance } from 'node:perf_hooks';

export function expectSignal(p,room,id,version){
 if(p.expect&&!p.expect.arrived)throw Error('Chưa nhận đủ tín hiệu của lượt trước');
 p.expect={room,id,version,arrived:0,finished:false};
}
export async function connectSignals(p,onDisconnect){
 const old=p.ws;
 const next=await p.socket(socket=>{
    socket.on('disconnect',reason=>{
       if(p.ws===socket)onDisconnect(reason);
    });
    socket.on('match',e=>{
       const tag=p.expect;
       if(!tag||tag.arrived||tag.room!==e.id||tag.id!==e.match)return;
       if(!e.finished&&e.version!==tag.version)return;
       tag.arrived=performance.now();
       tag.finished=!!e.finished;
       tag.retire?.close();
       delete tag.retire;
    });
 });
 p.ws=next;
 // Nếu lượt đang đo đã phát trước lúc máy chủ nhận kết nối mới, tín hiệu
 // có thể vẫn đang trên đường tới kết nối cũ. Đóng sau khi nhận, không chờ thêm vào hạn đo.
 const waiting=!!(old&&p.expect&&!p.expect.arrived);
 if(waiting)p.expect.retire=old;
 else old?.close();
 return waiting;
}
export function closeSignals(p){
 p.expect?.retire?.close();
 p.ws?.close();
}
