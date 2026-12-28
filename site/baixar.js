/* Transforma o encarte que está na tela em uma imagem JPG, lendo as posições reais de cada peça. */
const encarteEmImagem=(()=>{
// mesmas contas do hue-rotate e do saturate do CSS, feitas aqui porque nem todo celular aceita filtro no canvas
const vezes=(a,b)=>a.map((_,i)=>{const l=i/3|0,c=i%3;return a[l*3]*b[c]+a[l*3+1]*b[3+c]+a[l*3+2]*b[6+c];});
function matriz(filtro){
 let m=[1,0,0,0,1,0,0,0,1];
 for(const [,nome,v] of filtro.matchAll(/(hue-rotate|saturate)\((-?[\d.]+)/g)){
  let n;if(nome==="saturate"){const s=+v;n=[.213+.787*s,.715-.715*s,.072-.072*s,.213-.213*s,.715+.285*s,.072-.072*s,.213-.213*s,.715-.715*s,.072+.928*s];}
  else{const r=v*Math.PI/180,c=Math.cos(r),s=Math.sin(r);n=[.213+c*.787-s*.213,.715-c*.715-s*.715,.072-c*.072+s*.928,.213-c*.213+s*.143,.715+c*.285+s*.14,.072-c*.072-s*.283,.213-c*.213-s*.787,.715-c*.715+s*.715,.072+c*.928+s*.072];}
  // cada filtro do CSS limita a cor entre 0 e 255 antes do próximo
  m=Array.isArray(m[0])?[...m,n]:[n];
 }
 return Array.isArray(m[0])?m:[];
}
// a letra Anton só existe em um peso; pedir negrito deixaria borrada
const peso=(c,p=c.fontWeight)=>/^"?Anton/.test(c.fontFamily)?400:p;
const carregar=src=>new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=no;i.src=src;});
return async(arte,filtro,valido,S=1.5)=>{
 const L=arte.offsetWidth,A=arte.offsetHeight; // encarte ou story
 const q=s=>arte.querySelector(s),svg=q("#a-gorro").cloneNode(true);
 svg.setAttribute("xmlns","http://www.w3.org/2000/svg");svg.setAttribute("viewBox","-60 -60 1020 720");svg.setAttribute("width",1020);svg.setAttribute("height",720);
 const chapeu=await carregar("data:image/svg+xml;charset=utf-8,"+encodeURIComponent(new XMLSerializer().serializeToString(svg)));
 await Promise.all([...arte.querySelectorAll("img")].map(i=>i.decode()));await document.fonts.ready;
 if(!valido())return null;
 const folha=()=>{const c=document.createElement("canvas");c.width=Math.round(L*S);c.height=Math.round(A*S);const x=c.getContext("2d",{willReadFrequently:true});x.scale(S,S);x.imageSmoothingQuality="high";return [c,x];};
 const [cv,principal]=folha();let g=principal;
 const base=arte.getBoundingClientRect(),k=base.width/L;
 const area=r=>({x:(r.left-base.left)/k,y:(r.top-base.top)/k,w:r.width/k,h:r.height/k}),lugar=el=>area(el.getBoundingClientRect());
 const foto=(el,cobrir)=>{const r=lugar(el),z=Math[cobrir?"max":"min"](r.w/el.naturalWidth,r.h/el.naturalHeight),w=el.naturalWidth*z,h=el.naturalHeight*z;g.drawImage(el,r.x+(r.w-w)/2,r.y+(r.h-h)/2,w,h);};
 const contorno=(x,y,w,h,raios)=>{const [a,b,c,d]=raios.map(r=>Math.max(0,Math.min(r,w/2,h/2)));g.beginPath();g.moveTo(x+a,y);g.arcTo(x+w,y,x+w,y+h,b);g.arcTo(x+w,y+h,x,y+h,c);g.arcTo(x,y+h,x,y,d);g.arcTo(x,y,x+w,y,a);g.closePath();};
 function caixa(el){
  const c=getComputedStyle(el),r=lugar(el),z=r.w/el.offsetWidth,b=parseFloat(c.borderTopWidth)*z,raio=["TopLeft","TopRight","BottomRight","BottomLeft"].map(q=>parseFloat(c[`border${q}Radius`])*z);
  const oval=c.borderTopLeftRadius==="50%",traco=m=>{if(oval){g.beginPath();g.ellipse(r.x+r.w/2,r.y+r.h/2,r.w/2-m,r.h/2-m,0,0,7);}else contorno(r.x+m,r.y+m,r.w-2*m,r.h-2*m,raio.map(q=>q-m));};
  const cores=c.backgroundImage.startsWith("linear")&&c.backgroundImage.match(/rgba?\([^)]+\)/g);let f=c.backgroundColor;
  if(cores){f=g.createLinearGradient(0,r.y,0,r.y+r.h);cores.forEach((x,i)=>f.addColorStop(i/(cores.length-1||1),x));}
  traco(0);g.fillStyle=f;g.fill();
  if(b){traco(b/2);g.lineWidth=b;g.strokeStyle=c.borderTopColor;g.setLineDash(c.borderTopStyle==="dashed"?[b*3,b*2]:[]);g.stroke();g.setLineDash([]);}
 }
 const medida={};
 function textos(raiz){ // letra por letra, exatamente onde o navegador colocou
  const nos=document.createTreeWalker(raiz,NodeFilter.SHOW_TEXT),faixa=document.createRange();
  while(nos.nextNode()){
   const no=nos.currentNode,c=getComputedStyle(no.parentElement);let p=0;
   for(const letra of no.data){
    const ini=p;p+=letra.length;if(!letra.trim())continue;
    faixa.setStart(no,ini);faixa.setEnd(no,p);const r=area(faixa.getBoundingClientRect());if(!r.h)continue;
    const chave=peso(c)+"|"+c.fontFamily;
    if(!medida[chave]){g.font=`${peso(c)} 100px ${c.fontFamily}`;const m=g.measureText("H");medida[chave]=[m.fontBoundingBoxAscent/100,m.fontBoundingBoxDescent/100];}
    const [sobe,desce]=medida[chave],t=r.h/(sobe+desce);
    g.font=`${peso(c)} ${t}px ${c.fontFamily}`;g.fillStyle=c.color;g.fillText(letra,r.x,r.y+sobe*t);
   }
  }
 }
 // camada que muda de tom com a cor escolhida: fundo, bolinha, título e chapéu
 const ms=matriz(filtro||"");
 function tingir(){
  if(!ms.length)return;const im=g.getImageData(0,0,cv.width,cv.height),d=im.data,lim=x=>x<0?0:x>255?255:x;
  for(let i=0;i<d.length;i+=4){if(!d[i+3])continue;let a=d[i],b=d[i+1],c=d[i+2];for(const m of ms){const x=lim(a*m[0]+b*m[1]+c*m[2]),y=lim(a*m[3]+b*m[4]+c*m[5]),z=lim(a*m[6]+b*m[7]+c*m[8]);a=x;b=y;c=z;}d[i]=a;d[i+1]=b;d[i+2]=c;}
  g.putImageData(im,0,0);
 }
 foto(q("#a-fundo"),true);if(arte.dataset.fundo!=="ia")tingir();
 const topo=lugar(q("#a-topo")),u=topo.w/900,festa=arte.classList.contains("anonovo"),[camada,separada]=folha();g=separada;
 if(festa){const r=lugar(q("#a-bola")),cx=r.x+r.w/2,cy=r.y+r.h/2,f=g.createRadialGradient(r.x+r.w*.36,r.y+r.h*.28,0,r.x+r.w*.36,r.y+r.h*.28,r.w*.96);
  [[0,"#fff"],[.45,"#e6f6ff"],[.78,"#a9dcfb"],[1,"#6dbdf0"]].forEach(x=>f.addColorStop(...x));
  g.save();g.shadowColor="rgba(56,189,248,.75)";g.shadowBlur=50*S;g.fillStyle=f;g.beginPath();g.arc(cx,cy,r.w/2,0,7);g.fill();g.restore();}
 foto(q("#a-titulo"));
 if(festa)g.drawImage(chapeu,topo.x-60*u,topo.y-60*u,1020*u,720*u);
 tingir();g=principal;g.drawImage(camada,0,0,L,A);
 // texto curvo da faixa
 {const no=q("#a-texto"),c=getComputedStyle(no),ponto=t=>[(1-t)**2*225+2*t*(1-t)*450+t*t*675,(1-t)**2*497+2*t*(1-t)*477+t*t*497];
  g.save();g.translate(topo.x,topo.y);g.scale(u,u);g.font=`${peso(c,900)} ${no.parentNode.getAttribute("font-size")}px ${c.fontFamily}`;g.fillStyle=getComputedStyle(no.parentNode).fill;g.textAlign="center";
  const txt=no.textContent,tot=g.measureText(txt).width;
  [...txt].forEach((l,i,v)=>{const ini=g.measureText(v.slice(0,i).join("")).width,w=g.measureText(l).width,t=(450-tot/2+ini+w/2-225)/450,[x,y]=ponto(t);g.save();g.translate(x,y);g.rotate(Math.atan2(40*(2*t-1),450));g.fillText(l,0,0);g.restore();});
  g.restore();}
 g.textAlign="left";g.textBaseline="alphabetic";
 {const m=q("#a-marca img");if(m){caixa(q("#a-marca"));foto(m);}}
 caixa(q("#a-data"));textos(q("#a-data"));
 arte.querySelectorAll("#grade>.des-painel,#grade>.des-faixa").forEach(x=>{caixa(x);textos(x);});
 for(const c of arte.querySelectorAll(".c")){
  const q0=c.querySelector(".q"),r=lugar(c),z=r.w/c.offsetWidth,mais=c.offsetHeight-334,lado=c.offsetWidth-252,vp=arte.classList.contains("f-propria");
  if(vp){g.save();g.shadowColor="rgba(20,40,75,.2)";g.shadowBlur=20*z*S;g.shadowOffsetY=8*z*S;}caixa(q0);
  if(vp){g.restore();g.fillStyle=getComputedStyle(arte).getPropertyValue("--halo")||"#ffe3c2";g.beginPath();g.arc(r.x+(126+lado/2)*z,r.y+(236+mais/2)*z,86*z,0,7);g.fill();
   g.fillStyle=getComputedStyle(c.querySelector(".v")).backgroundColor;for(let i=0;i<9+lado/28;i++){g.beginPath();g.arc(r.x+(14+28*i)*z,r.y+81*z,13.8*z,0,Math.PI);g.fill();}} // bicos do toldo
  const f=c.querySelector(".foto"),s=c.querySelector(".semfoto");
  if(f)foto(f);if(s){caixa(s);textos(s);}
  for(const x of [".n",".v"]){caixa(c.querySelector(x));textos(c.querySelector(x));}
 }
 caixa(q("#a-rodape"));const logo=q("#a-logo img");if(logo)foto(logo);
 arte.querySelectorAll("#a-info .entrega").forEach(caixa);
 arte.querySelectorAll("#a-info svg").forEach(s=>{const r=lugar(s);g.save();g.translate(r.x,r.y);g.scale(r.w/24,r.h/24);g.fillStyle="#fff";g.fill(new Path2D(s.querySelector("path").getAttribute("d")));g.restore();});
 textos(q("#a-rodape"));
 return new Promise((ok,no)=>cv.toBlob(b=>b?ok(b):no(Error("imagem vazia")),"image/jpeg",.93));
};
})();
/* Põe a imagem do encarte em uma folha A4 (PDF), centralizada e com 5 mm de margem, que é o que as impressoras comuns alcançam. */
async function encarteEmPDF(imagem){
 const foto=new Uint8Array(await imagem.arrayBuffer()),b=await createImageBitmap(imagem),W=595.28,H=841.89,m=14.17;
 const z=Math.min((W-2*m)/b.width,(H-2*m)/b.height),w=b.width*z,h=b.height*z,n=x=>x.toFixed(2);
 const desenho=`q ${n(w)} 0 0 ${n(h)} ${n((W-w)/2)} ${n((H-h)/2)} cm /F Do Q`,cod=new TextEncoder(),partes=[],pos=[];let t=0;
 const por=x=>{if(typeof x==="string")x=cod.encode(x);partes.push(x);t+=x.length;},obj=(i,...x)=>{pos[i]=t;por(i+" 0 obj\n");x.forEach(por);por("\nendobj\n");};
 por("%PDF-1.4\n");
 obj(1,"<</Type/Catalog/Pages 2 0 R>>");obj(2,"<</Type/Pages/Kids[3 0 R]/Count 1>>");
 obj(3,`<</Type/Page/Parent 2 0 R/MediaBox[0 0 ${W} ${H}]/Resources<</XObject<</F 4 0 R>>>>/Contents 5 0 R>>`);
 obj(4,`<</Type/XObject/Subtype/Image/Width ${b.width}/Height ${b.height}/ColorSpace/DeviceRGB/BitsPerComponent 8/Filter/DCTDecode/Length ${foto.length}>>\nstream\n`,foto,"\nendstream");
 obj(5,`<</Length ${desenho.length}>>\nstream\n${desenho}\nendstream`);
 const x=t;por("xref\n0 6\n0000000000 65535 f \n"+pos.slice(1).map(p=>String(p).padStart(10,"0")+" 00000 n \n").join("")+`trailer\n<</Size 6/Root 1 0 R>>\nstartxref\n${x}\n%%EOF`);
 return new Blob(partes,{type:"application/pdf"});
}
