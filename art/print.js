// Chỉ dùng trong công cụ xuất WebP, không phải mã khởi động của trang chủ.
export {cover} from './covers.js'
import {createTableau} from '../web/tableau.js'

export function poster(){
  const canvas=document.createElement('canvas')
  return new Promise((resolve,reject)=>{
    const stage=createTableau(canvas,status=>{
      if(status==='start'){
        stage.frame({width:1440,height:960,dpr:1,extra:0,tx:0,ty:0,progress:0,greeting:0})
      }else if(status==='idle'){
        resolve(canvas.toDataURL('image/webp',.93))
        stage.dispose()
      }else if(status==='fallback')reject(Error('Cần WebGL 2 để xuất ảnh'))
    })
  })
}
