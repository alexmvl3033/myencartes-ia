/* Um story 9:16 para cada produto, montado com as mesmas peças do encarte aberto na tela. */
const TAM_STORY=[1080,1920];
async function storiesDoEncarte(arte,onde,filtro,cada,vale){
 const s=arte.cloneNode(true),caixa=document.createElement("div");caixa.className="oficina";caixa.setAttribute("aria-hidden","true");s.classList.add("em-story");s.style.transform="none";s.style.opacity=1;
 const cartoes=[...s.querySelectorAll("#grade .c")],grade=s.querySelector("#grade");grade.removeAttribute("style");grade.replaceChildren();s.querySelector("#a-marca").replaceChildren();
 caixa.append(s);onde.append(caixa);
 try{
  const cabe=(el,larg,t)=>{el.style.fontSize=t+"px";if(el.offsetWidth>larg)el.style.fontSize=t*larg/el.offsetWidth+"px";};
  cabe(s.querySelector("#a-data span"),860,33);
  s.querySelectorAll("#a-info div").forEach(d=>{d.style.zoom=1;d.style.zoom=Math.min(1.9,620/d.offsetWidth);});
  const n=s.querySelector("#a-logo span");if(n)for(let z=64;z>=18;z--){n.style.fontSize=z+"px";if(n.scrollWidth<=330&&n.offsetHeight<=140)break;}
  for(let i=0;i<cartoes.length;i++){
   const c=cartoes[i];if(c.querySelector(".semfoto"))continue; // sem foto não vira story
   c.removeAttribute("style");c.classList.remove("dest");grade.replaceChildren(c);
   const b=await encarteEmImagem(s,filtro,vale,1);if(!b||!vale())return;cada(b,i);
   await new Promise(ok=>setTimeout(ok)); // a tela respira entre um story e outro
  }
 }finally{caixa.remove();}
}
/* Junta os arquivos em um .zip sem comprimir: JPG já é comprimido. */
async function emZip(arquivos){
 const tabela=Array.from({length:256},(_,n)=>{for(let k=0;k<8;k++)n=n&1?0xEDB88320^n>>>1:n>>>1;return n>>>0;}),crc=d=>{let c=~0;for(const x of d)c=tabela[(c^x)&255]^c>>>8;return ~c>>>0;};
 const partes=[],indice=[],h=new Date(),hora=h.getHours()<<11|h.getMinutes()<<5|h.getSeconds()>>1,dia=h.getFullYear()-1980<<9|h.getMonth()+1<<5|h.getDate();let pos=0,tamIndice=0;
 const bloco=(...v)=>{const b=new DataView(new ArrayBuffer(v.reduce((s,x)=>s+x[0],0)));let p=0;for(const [t,x] of v){t===2?b.setUint16(p,x,true):b.setUint32(p,x,true);p+=t;}return new Uint8Array(b.buffer);};
 for(const a of arquivos){
  const d=new Uint8Array(await a.arrayBuffer()),nome=new TextEncoder().encode(a.name),comum=[[2,20],[2,0x800],[2,0],[2,hora],[2,dia],[4,crc(d)],[4,d.length],[4,d.length],[2,nome.length],[2,0]],c=bloco([4,0x04034b50],...comum);
  partes.push(c,nome,d);const f=bloco([4,0x02014b50],[2,20],...comum,[2,0],[2,0],[2,0],[4,0],[4,pos]);indice.push(f,nome);tamIndice+=f.length+nome.length;pos+=c.length+nome.length+d.length;
 }
 return new Blob([...partes,...indice,bloco([4,0x06054b50],[2,0],[2,0],[2,arquivos.length],[2,arquivos.length],[4,tamIndice],[4,pos],[2,0])],{type:"application/zip"});
}
