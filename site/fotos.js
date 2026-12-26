/* Prepara a foto enviada pelo cliente: tira fundo liso, corta as sobras e devolve um JPG leve em fundo branco (a cor do cartão). */
const prepararFoto=(()=>{
const TRABALHO=700,FINAL=448;
const tela=(w,h)=>{const c=document.createElement("canvas");c.width=Math.max(1,Math.round(w));c.height=Math.max(1,Math.round(h));return c;};
function exportar(origem,x,y,w,h){
 const z=Math.min(1,FINAL/Math.max(w,h)),c=tela(w*z,h*z),g=c.getContext("2d");
 g.fillStyle="#fff";g.fillRect(0,0,c.width,c.height);g.imageSmoothingQuality="high";g.drawImage(origem,x,y,w,h,0,0,c.width,c.height);
 return c.toDataURL("image/jpeg",.86);
}
function semFundo(c){
 const w=c.width,h=c.height,g=c.getContext("2d"),im=g.getImageData(0,0,w,h),d=im.data,borda=[];
 for(let x=0;x<w;x++)borda.push(x,(h-1)*w+x);for(let y=0;y<h;y++)borda.push(y*w,y*w+w-1);
 const transparente=borda.filter(p=>d[p*4+3]<20).length>borda.length*.5;
 const meio=k=>{const v=borda.map(p=>d[p*4+k]).sort((a,b)=>a-b);return v[v.length>>1];},cor=[meio(0),meio(1),meio(2)];
 const fundo=p=>d[p*4+3]<20||(!transparente&&Math.hypot(d[p*4]-cor[0],d[p*4+1]-cor[1],d[p*4+2]-cor[2])<46);
 if(borda.filter(fundo).length<borda.length*.8)return null; // fundo com cena: não dá para tirar com segurança
 const fora=new Uint8Array(w*h),fila=[];let n=0;
 const ver=p=>{if(!fora[p]&&fundo(p)){fora[p]=1;fila.push(p);n++;}};
 borda.forEach(ver);
 while(fila.length){const p=fila.pop(),x=p%w;if(x)ver(p-1);if(x<w-1)ver(p+1);if(p>=w)ver(p-w);if(p<w*(h-1))ver(p+w);}
 if(n>w*h*.96)return null;
 let x0=w,y0=h,x1=-1,y1=-1;
 for(let p=0;p<w*h;p++){
  const x=p%w,y=p/w|0;
  if(fora[p]){d[p*4+3]=0;continue;}
  if((x&&fora[p-1])||(x<w-1&&fora[p+1])||(y&&fora[p-w])||(y<h-1&&fora[p+w]))d[p*4+3]*=.5; // suaviza o contorno
  if(x<x0)x0=x;if(x>x1)x1=x;if(y<y0)y0=y;if(y>y1)y1=y;
 }
 g.putImageData(im,0,0);return exportar(c,x0,y0,x1-x0+1,y1-y0+1);
}
return async arquivo=>{
 if(!/^image\/(png|jpeg|webp)$/.test(arquivo.type))throw Error("tipo");
 const b=await createImageBitmap(arquivo),z=Math.min(1,TRABALHO/Math.max(b.width,b.height)),c=tela(b.width*z,b.height*z);
 c.getContext("2d",{willReadFrequently:true}).drawImage(b,0,0,c.width,c.height);b.close();
 const original=exportar(c,0,0,c.width,c.height);
 return{original,limpa:semFundo(c)};
};
})();
