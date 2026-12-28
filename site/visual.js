/* Visual de cada tema: arte própria, cores e formato dos cartões. As cores também podem sair da logo do mercado. */
const Visual=(()=>{
const PASTA="encarte/temas/",ORIGINAL={fundo:"encarte/fundo.webp",titulo:"encarte/titulo.webp"};
// forma: desenho do cartão. topo: título no centro, ou de lado com a logo em destaque. cores: principal e destaque
const VISUAIS={
 semana:{forma:"vitrine",topo:"esq",cores:["#0b6b34","#ff9a2e"],lisa:1},destaque:{forma:"etiqueta",topo:"dir",cores:["#0a3f94","#ffd21f"]},mega:{forma:"vitrine",topo:"esq",cores:["#b91c1c","#facc15"]},anonovo:{forma:"classica",topo:"centro"},carnaval:{forma:"selo",topo:"centro",cores:["#7e1896","#fbbf24"]},
 folia:{forma:"solta",topo:"esq",cores:["#13247f","#ffcf1a"],sob:"#ffffff"},
 mulher:{forma:"etiqueta",topo:"centro",cores:["#6d28b4","#e3c4ff"]},consumidor:{forma:"vitrine",topo:"dir",cores:["#0b5a63","#ffb020"]},pascoa:{forma:"selo",topo:"centro",cores:["#5b3216","#f6c667"]},
 maes:{forma:"etiqueta",topo:"esq",cores:["#b3154f","#ffb3cf"]},namorados:{forma:"selo",topo:"dir",cores:["#a30f24","#ffd0d6"]},saojoao:{forma:"classica",topo:"centro",cores:["#b4320a","#ffcf33"]},
 pais:{forma:"reta",topo:"esq",cores:["#16323f","#ff9f43"]},cliente:{forma:"etiqueta",topo:"dir",cores:["#04603a","#ffd24a"]},criancas:{forma:"selo",topo:"centro",cores:["#1565c0","#ffd21f"]},
 halloween:{forma:"vitrine",topo:"centro",cores:["#4a1a78","#ff9a2e"]},blackfriday:{forma:"reta",topo:"centro",cores:["#141414","#f2c14e"]},natal:{forma:"classica",topo:"centro",cores:["#a31515","#ffd36b"]},
 brasil:{forma:"vitrine",topo:"esq",cores:["#0b6b34","#ffdd33"]},trabalho:{forma:"reta",topo:"dir",cores:["#33302c","#ffb21a"]},aniversario:{forma:"etiqueta",topo:"centro",cores:["#8f1024","#ffd36b"]},
 horta:{forma:"feira",topo:"esq",cores:["#176317","#ffc52e"],sob:"#3a1600",lisa:1},hortiterca:{forma:"vitrine",topo:"dir",cores:["#0b5d2e","#ffd21f"],sob:"#ffffff",lisa:1},hortiquarta:{forma:"etiqueta",topo:"esq",cores:["#b91616","#ffd21f"],sob:"#ffffff",lisa:1},
 geladas:{forma:"gelo",topo:"dir",cores:["#0a4a9c","#ffd21f"],sob:"#0a2f66",lisa:1},festival:{forma:"selo",topo:"dir",cores:["#6a1291","#22d3e6"],sob:"#04303a",lisa:1},adega:{forma:"reta",topo:"esq",cores:["#5c0f1f","#e3bd62"],sob:"#4a0d18",lisa:1},
 propria:{forma:"propria",topo:"esq",cores:["#14284b","#f58a1f"]}};
const PALAVRAS=[[/^personalizado$/,"propria"],[/^mega ofertas?$/,"mega"],[/destaque/,"destaque"],
 // o título destes traz o dia escrito na arte: só vale para o nome certo
 [/^segunda e terca d[ao] (horta|hortifruti)$/,"horta"],[/^terca d[ao] hortifruti$/,"hortiterca"],[/^quarta d[ao] hortifruti$/,"hortiquarta"],[/adega|\bvinhos?\b|destilad/,"adega"],[/festival de bebida/,"festival"],[/bebida|cerveja/,"geladas"],
 [/ano novo|reveillon|confraternizacao/,"anonovo"],[/carnaval brasileiro/,"folia"],[/carnaval/,"carnaval"],[/mulher/,"mulher"],[/consumidor/,"consumidor"],[/pascoa|sexta-feira santa|paixao/,"pascoa"],[/\bmaes\b|\bmae\b/,"maes"],[/namorad/,"namorados"],
 [/sao joao|junin|santo antonio|sao pedro|arraia/,"saojoao"],[/dia dos pais|\bpai\b/,"pais"],[/cliente/,"cliente"],[/crianca/,"criancas"],[/halloween|bruxas/,"halloween"],[/black/,"blackfriday"],[/natal/,"natal"],
 [/trabalh/,"trabalho"],[/independencia|republica|tiradentes|brasil/,"brasil"],[/aniversario/,"aniversario"]];
const temaDe=nome=>{const n=nome.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();return (PALAVRAS.find(([r])=>r.test(n))||[0,"semana"])[1];};
// o cenário junino serve para Santo Antônio, São Pedro e festa junina, mas a arte "São João" só para o São João
const tituloDe=(nome,slug)=>slug==="saojoao"&&!/s[aã]o jo[aã]o/i.test(nome.normalize("NFC"))?"semana":slug;
const mini=nome=>`${PASTA}mini-${temaDe(nome)}.webp`;

// contas de cor
const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),hex=c=>"#"+c.map(x=>Math.round(Math.min(255,Math.max(0,x))).toString(16).padStart(2,"0")).join("");
const misturar=(a,b,p)=>{const x=rgb(a),y=rgb(b);return hex(x.map((v,i)=>v+(y[i]-v)*p));};
const luz=h=>{const [r,g,b]=rgb(h).map(v=>(v/=255)<=.03928?v/12.92:((v+.055)/1.055)**2.4);return .2126*r+.7152*g+.0722*b;};
const contraste=(a,b)=>{const x=luz(a),y=luz(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);};
const ate=(cor,sobre,min,para)=>{let c=cor;for(let p=0;p<=1&&contraste(c,sobre)<min;p+=.06)c=misturar(cor,para,p);return c;};
const legivel=fundo=>contraste("#ffffff",fundo)>=4?"#ffffff":"#1c1917";
const hsl=(r,g,b)=>{r/=255;g/=255;b/=255;const a=Math.max(r,g,b),i=Math.min(r,g,b),d=a-i,l=(a+i)/2;return [d?((a===r?(g-b)/d+6:a===g?(b-r)/d+2:(r-g)/d+4)%6)*60:0,d?d/(1-Math.abs(2*l-1)):0,l,d];};
const longe=(a,b)=>{const d=Math.abs(a-b)%360;return d>180?360-d:d;};

function paleta([a,b]){
 const base=ate(a,"#ffffff",4.5,"#000000"),fundoPreco=misturar(b,"#ffffff",.12),escuro=ate(misturar(base,"#000000",.25),fundoPreco,5,"#000000");
 return {"--giro-cor":"none","--borda":b,"--faixa":base,"--etq":`linear-gradient(${misturar(b,"#ffffff",.3)},${b})`,"--etq-b":misturar(b,"#000000",.22),"--num":contraste(escuro,b)>=4?escuro:"#ffffff","--rodape":`linear-gradient(${misturar(base,"#ffffff",.08)},${misturar(base,"#000000",.4)})`,"--claro":ate(b,base,4.5,"#ffffff"),"--tinta":ate(base,"#ffffff",6,"#000000"),"--placa":"#ffffff","--halo":misturar(b,"#ffffff",.72),"--gelo":misturar(base,"#ffffff",.8)};
}

const carregar=src=>new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=no;i.src=src;});
const tela=(i,l,a)=>{const c=document.createElement("canvas");c.width=l;c.height=a;const g=c.getContext("2d",{willReadFrequently:true});g.drawImage(i,0,0,l,a);return [c,g];};

// as duas cores mais fortes da logo, já em ordem de uso: principal (escura o bastante para letra branca) e destaque
const logos=new Map();
function coresDaLogo(src){
 if(!logos.has(src))logos.set(src,(async()=>{
  const i=await carregar(src),k=Math.min(1,120/Math.max(i.naturalWidth,i.naturalHeight)),l=Math.max(1,Math.round(i.naturalWidth*k)),a=Math.max(1,Math.round(i.naturalHeight*k)),d=tela(i,l,a)[1].getImageData(0,0,l,a).data;
  const caixas=Array.from({length:24},()=>[0,0,0,0]);let vistos=0,claros=0;
  for(let p=0;p<d.length;p+=4){
   if(d[p+3]<128)continue;vistos++;const [h,,z,c]=hsl(d[p],d[p+1],d[p+2]);if(z>.88)claros++;
   if(c<.2||z<.08||z>.93)continue;const x=caixas[Math.floor(h/15)%24];x[0]+=c;for(let j=0;j<3;j++)x[j+1]+=d[p+j]*c;
  }
  const juntas=caixas.map((x,n)=>({n,peso:x[0]+caixas[(n+1)%24][0]*.5+caixas[(n+23)%24][0]*.5,x})).filter(c=>c.x[0]).sort((m,n)=>n.peso-m.peso),cor=c=>hex(c.x.slice(1).map(v=>v/c.x[0]));
  const clara=vistos<l*a*.97&&claros>vistos*.08; // recortada e com letra branca: sumiria em uma placa branca
  if(!juntas.length||juntas[0].peso<vistos*.01)return {cores:["#262626","#facc15"],clara,propria:false};
  let um=cor(juntas[0]);const outra=juntas.find(c=>longe(c.n*15,juntas[0].n*15)>=40&&c.peso>juntas[0].peso*.12);let dois=outra?cor(outra):"";
  if(contraste(um,"#ffffff")<2.6){ // amarelo e outras claras viram destaque; o fundo fica com a cor escura da logo
   if(dois&&contraste(dois,"#ffffff")>=2.6)[um,dois]=[dois,um];else{dois=um;um="#1c1917";}
  }
  if(!dois){const h=hsl(...rgb(um))[0];dois=longe(h,48)<25?"#ffffff":"#facc15";}
  if(contraste(um,dois)<2.4)dois=ate(dois,um,3,"#ffffff");
  return {cores:[ate(um,"#ffffff",3.6,"#000000"),dois],clara,propria:true};
 })());
 return logos.get(src);
}

/* Logo que se lê em qualquer fundo: se parte da borda dela some na cor de trás, ganha um contorno que aparece dos dois lados. */
const contornadas=new Map();
function logoSobre(src,fundo,larg,alt,traco){
 const chave=[fundo,larg,src].join();if(contornadas.has(chave))return contornadas.get(chave);
 const feito=(async()=>{
  const i=await carregar(src),z=2*Math.min((larg-2*traco)/i.naturalWidth,(alt-2*traco)/i.naturalHeight),l=Math.max(1,Math.round(i.naturalWidth*z)),a=Math.max(1,Math.round(i.naturalHeight*z)),[c,g]=tela(i,l,a),d=g.getImageData(0,0,l,a).data;
  const opaco=(x,y)=>x>=0&&y>=0&&x<l&&y<a&&d[(y*l+x)*4+3]>127,escuro=misturar(fundo,"#000000",.82),lb=luz("#ffffff"),lf=luz(fundo),le=luz(escuro),razao=(m,n)=>(Math.max(m,n)+.05)/(Math.min(m,n)+.05),perto=(m,n)=>razao(m,n)<2.7;
  let borda=0,some=0,noBranco=0,noEscuro=0,cheios=0;
  for(let y=0;y<a;y++)for(let x=0;x<l;x++){
   if(!opaco(x,y))continue;cheios++;if(opaco(x-3,y)&&opaco(x+3,y)&&opaco(x,y-3)&&opaco(x,y+3))continue;
   const p=(y*l+x)*4,k=luz(hex([d[p],d[p+1],d[p+2]]));borda++;const sumiu=perto(k,lf),v=sumiu?20:1;some+=sumiu;noBranco+=Math.log(razao(k,lb))*v;noEscuro+=Math.log(razao(k,le))*v; // o contorno tem de aparecer, antes de tudo, onde a logo some
  }
  if(!borda||cheios>l*a*.97||some<borda*.08)return src; // foto com fundo próprio, ou já aparece bem
  const branco=noBranco>noEscuro,lc=branco?lb:le,f=traco*2,s=document.createElement("canvas"),q=document.createElement("canvas");s.width=l;s.height=a;q.width=l+2*f;q.height=a+2*f;
  const h=s.getContext("2d");m=h.createImageData(l,a),[r1,g1,b1]=rgb(branco?"#ffffff":escuro);
  for(let p=0;p<d.length;p+=4)if(d[p+3]&&razao(luz(hex([d[p],d[p+1],d[p+2]])),lc)>1.5){m.data[p]=r1;m.data[p+1]=g1;m.data[p+2]=b1;m.data[p+3]=d[p+3];} // letra da cor do contorno já aparece: não engorda
  h.putImageData(m,0,0);
  const o=q.getContext("2d");for(let n=0;n<32;n++)o.drawImage(s,f+Math.cos(n*Math.PI/16)*f,f+Math.sin(n*Math.PI/16)*f);o.drawImage(c,f,f);
  return q.toDataURL("image/png");
 })();
 contornadas.set(chave,feito);feito.catch(()=>contornadas.delete(chave));if(contornadas.size>40)contornadas.delete(contornadas.keys().next().value);
 return feito;
}

/* Troca só a cor do cenário (ou da fita do título). Plumas, flores e o que tiver outra cor continuam como estão. */
const pintadas=new Map();
function repintar(src,cor,pontos,comeco=0,mascara=""){ // a máscara marca a parte lisa do cenário; fora dela nada muda de cor
 const chave=src+cor;if(pintadas.has(chave))return pintadas.get(chave);
 const feito=(async()=>{
  const i=await carregar(src),[c,g]=tela(i,i.naturalWidth,i.naturalHeight),L=c.width,A=c.height,y0=Math.floor(A*comeco),im=g.getImageData(0,y0,L,A-y0),d=im.data;
  const lisa=mascara&&tela(await carregar(mascara),L,A)[1].getImageData(0,y0,L,A-y0).data;
  const refs=pontos.map(([x,y])=>{const p=(Math.floor(y*A)-y0)*L*4+Math.floor(x*L)*4;return hsl(d[p],d[p+1],d[p+2]);}),coloridas=refs.filter(r=>r[3]>.07),cinza=coloridas.length<refs.length/2;
  const [th,ts,tl]=hsl(...rgb(cor)),q=x=>Math.max(0,Math.min(1,Math.abs(((th/60+x)%6)-3)-1)),u=[q(0),q(4),q(2)],curva=l=>Math.max(.4,Math.min(3,Math.log(Math.max(.12,Math.min(.85,tl)))/Math.log(Math.max(.04,Math.min(.96,l)))));
  // para cada tom: quanto ele faz parte do cenário e como clarear ou escurecer
  const peso=new Float32Array(361),exp=new Float32Array(361),media=refs.reduce((s,r)=>s+r[2],0)/refs.length;
  for(let h=0;h<=360;h++){ // média dos tons vizinhos: um degradê continua degradê, sem manchas
   let m=999,soma=1e-3,lz=media*1e-3;for(const x of coloridas){const z=longe(h,x[0]),q=Math.exp(-z*z/450);m=Math.min(m,z);soma+=q;lz+=x[2]*q;}
   peso[h]=cinza?0:Math.max(0,Math.min(1,(42-m)/20));exp[h]=curva(cinza?media:lz/soma);
  }
  for(let p=0;p<d.length;p+=4){
   if(!d[p+3])continue;const [h,s,l,cr]=hsl(d[p],d[p+1],d[p+2]),t=Math.round(h),breu=Math.max(0,Math.min(1,(.24-l)/.12));
   let w=cinza?Math.max(0,Math.min(1,(.16-cr)/.08))*Math.max(0,Math.min(1,(.7-l)/.15)):Math.max(breu,peso[t]*Math.min(1,cr/.05));
   if(lisa)w*=lisa[p]/255;if(!w)continue;const n=Math.pow(l,exp[t]),sat=ts*(cinza?1:Math.min(1,.45+s)),k=(1-Math.abs(2*n-1))*sat;
   for(let j=0;j<3;j++)d[p+j]+=(255*(n+k*(u[j]-.5))-d[p+j])*w;
  }
  g.putImageData(im,0,y0);const b=await new Promise((ok,no)=>c.toBlob(x=>x?ok(x):no(Error("imagem vazia")),"image/webp",.95));return URL.createObjectURL(b);
 })();
 pintadas.set(chave,feito);feito.catch(()=>pintadas.delete(chave));
 if(pintadas.size>16){const v=pintadas.keys().next().value;pintadas.get(v).then(URL.revokeObjectURL,()=>{});pintadas.delete(v);}
 return feito;
}
// Personalizado: o azul da arte vira a cor principal do mercado e o laranja vira o destaque. Frutas, folhas e parede ficam como estão.
function repintarDuas(src,a,b,claridade,frutas=[]){
 const chave=src+a+b;if(pintadas.has(chave))return pintadas.get(chave);
 const feito=(async()=>{
  const i=await carregar(src),[c,g]=tela(i,i.naturalWidth,i.naturalHeight),L=c.width,im=g.getImageData(0,0,L,c.height),d=im.data,lim=(x,m,n)=>Math.max(m,Math.min(n,x));
  const alvo=(cor,ref)=>{const [th,ts,tl]=hsl(...rgb(cor)),q=x=>lim(Math.abs(((th/60+x)%6)-3)-1,0,1);return {u:[q(0),q(4),q(2)],s:ts,e:lim(Math.log(lim(tl,.04,.94))/Math.log(ref),.05,3)};},A=alvo(a,claridade),B=alvo(b,.5);
  for(let p=0;p<d.length;p+=4){
   if(!d[p+3])continue;const [h,s,l,cr]=hsl(d[p],d[p+1],d[p+2]);let w=lim((62-longe(h,218))/22,0,1)*lim((cr-.03)/.06,0,1),t=A;
   if(!w&&frutas.length){const x=p/4%L,y=Math.floor(p/4/L);if(frutas.some(f=>(x-f[0])**2+(y-f[1])**2<f[2]**2))continue;w=lim((30-longe(h,20))/12,0,1)*lim((cr-.12)/.2,0,1);t=B;}
   if(!w)continue;const n=Math.pow(lim(l,.01,.99),t.e),k=(1-Math.abs(2*n-1))*t.s*Math.min(1,.5+s);
   for(let j=0;j<3;j++)d[p+j]+=(255*(n+k*(t.u[j]-.5))-d[p+j])*w;
  }
  g.putImageData(im,0,0);const z=await new Promise((ok,no)=>c.toBlob(x=>x?ok(x):no(Error("imagem vazia")),"image/webp",.95));return URL.createObjectURL(z);
 })();
 pintadas.set(chave,feito);feito.catch(()=>pintadas.delete(chave));return feito;
}
const MEIO=[.3,.36,.42,.48,.54,.6,.66,.72,.78,.84,.9].map(y=>[.5,y]),FITA=[[.4,.77],[.45,.78],[.5,.78],[.55,.78],[.6,.77]];

/* tudo o que o encarte precisa para se vestir: variáveis de cor, imagens e formato */
// proprio: tema que o cliente descreveu para a IA. Usa o modelo Ofertas em destaque e tira as cores do cenário criado
async function montar({tema,cor,logo,fundo,proprio}){
 const slug=proprio?"destaque":temaDe(tema),v=VISUAIS[slug],novo=slug==="anonovo",da=logo?await coresDaLogo(logo):null;
 const r={slug,forma:v.forma,topo:logo?v.topo:"centro",filtro:"",vars:{},fundo:novo?ORIGINAL.fundo:`${PASTA}fundo-${slug}.webp`,titulo:novo?ORIGINAL.titulo:`${PASTA}titulo-${tituloDe(tema,slug)}.webp`};
 const marca=cor==="marca"&&da?da.cores:proprio&&fundo&&(cor==="tema"||cor==="marca")?(await coresDaLogo(fundo)).cores:null;
 if(novo){
  if(marca){const h=hsl(...rgb(marca[0])),giro=h[3]<.06?"hue-rotate(0deg) saturate(0)":`hue-rotate(${Math.round((h[0]-212+540)%360-180)}deg) saturate(1.5)`;r.vars={...paleta(marca),"--giro-cor":giro};}
  else r.vars=CORES[cor]||{};
  r.filtro=r.vars["--giro-cor"]||"";
 }else if(marca||cor!=="tema"&&CORES[cor]&&cor!=="marca"){
  const x=CORES[cor],[a,b]=marca||[x["--faixa"]||"#0a3f94",x["--borda"]||"#38bdf8"];
  r.vars=marca?paleta(marca):cor==="azul"?paleta(["#0a3f94","#5fd0ff"]):{...paleta([a,b]),...x,"--giro-cor":"none"};
  [r.fundo,r.titulo]=await Promise.all(slug==="propria"?[fundo||repintarDuas(r.fundo,a,b,.3),repintarDuas(r.titulo,a,b,.23,[[125,474,53],[762,490,38]])]:[fundo||repintar(r.fundo,v.forma==="solta"?b:a,MEIO,0,v.lisa?`${PASTA}mascara-${slug}.webp`:""),repintar(r.titulo,b,FITA,.69)]);r.vars["--sob"]=legivel(b);
 }else{r.vars=paleta(v.cores);if(v.sob)r.vars["--sob"]=v.sob;if(slug==="cliente")r.vars["--sob"]="#3b2600";}
 if(da&&da.clara)r.vars["--placa"]=misturar(r.vars["--faixa"]||"#0a3f94","#000000",.6);
 if(logo){const base=r.vars["--faixa"]||"#0a3f94";[r.logoTopo,r.logoRodape]=await Promise.all([logoSobre(logo,r.vars["--placa"]||"#ffffff",310,140,4),logoSobre(logo,misturar(base,"#000000",.18),240,78,3)]);}
 if(v.forma==="solta"){const b=r.vars["--borda"];r.vars["--solto"]=ate(r.vars["--faixa"],b,5,contraste("#000000",b)>5?"#000000":"#ffffff");} // o nome fica direto no cenário, que tem a cor de destaque
 if(fundo)r.fundo=fundo;
 return r;
}
function vestir(arte,r,logo){
 arte.className=`f-${r.forma} t-${r.topo}${r.slug==="anonovo"?" anonovo":""}`;arte.dataset.fundo=r.fundo.startsWith("fundos/")?"ia":"";
 for(const k in r.vars)arte.style.setProperty(k,r.vars[k]);
 arte.querySelector("#a-fundo").src=r.fundo;arte.querySelector("#a-titulo").src=r.titulo;
 const m=arte.querySelector("#a-marca");m.replaceChildren();if(r.topo!=="centro"){const i=new Image();i.alt="";i.src=r.logoTopo||logo;m.append(i);}
 const pe=arte.querySelector("#a-logo img");if(pe&&r.logoRodape)pe.src=r.logoRodape;
}
// produtos soltos no cenário: a foto que tem fundo ganha uma placa branca atrás
async function placas(arte){
 if(!arte.classList.contains("f-solta"))return;
 await Promise.all([...arte.querySelectorAll(".c .foto")].map(async i=>{try{await i.decode();}catch{return;}const L=64,g=tela(i,L,L)[1],beira=[[0,0,L,1],[0,L-1,L,1],[0,0,1,L],[L-1,0,1,L]].flatMap(r=>[...g.getImageData(...r).data].filter((_,k)=>k%4===3));i.parentNode.classList.toggle("opaca",beira.filter(a=>a>200).length>beira.length*.95);}));
}
const semCaixa=nome=>VISUAIS[temaDe(nome)].forma==="solta";
return {placas,semCaixa,logoSobre,temaDe,mini,montar,vestir,coresDaLogo,VISUAIS};
})();
