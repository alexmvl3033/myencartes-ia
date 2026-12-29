/* Tela de editor: as peças saem da biblioteca, são arrastadas para a folha e o encarte é montado. */
(()=>{
const $=s=>document.querySelector(s),ed=$("#editor"),mesa=$("#mesa"),folha=$("#folha"),arte=$("#arte"),midia=$("#midia"),camadas=$("#camadas"),agente=$("#agente"),cursores=$("#cursores");
const L=1081,A=1442,PASTA="encarte/";
// arquivo, nome, preço e posição da foto dentro do cartão (medidas do Canva)
const PRODUTOS=[
 ["arroz","ARROZ ACHEI\nPARB. 1KG","3,99",26.4,11,199.2,168],["acucar","AÇÚCAR ECOÇUCAR\nCRISTAL 1KG","3,19",30,11,192,168],["macarrao","MACARRÃO BONSABOR\nESPAG. 400G","1,85",10,28.1,232,150.9],["cafe","CAFÉ PURO\nA VÁCUO 250G","11,99",41.2,11,169.7,168],
 ["flocao","FLOCÃO DE MILHO\nDONA CLARA 500G","1,69",43.1,11,165.8,168],["oleo","ÓLEO DE SOJA\nLIZA 900ML","8,79",60.1,11,131.9,168],["feijao","FEIJÃO DONA DÊ\nCARIOCA 1KG","7,99",24,11,204,168],["batata","BATATA PRÉ-FRITA\nEASY CHEF 2KG","22,49",23.3,11,205.5,168],
 ["coquinho","BISC. COQUINHO\nCOELHO 300G","3,99",22.1,11,207.8,168],["sortido","BISC. SORTIDO\nDOCE COELHO 300G","3,99",19.3,11,213.4,168],["achocolatado","ACHOC. NESCAU\nPRONTINHO 180ML","1,99",15.2,11,221.5,168],["creme","CREME CULINÁRIO\nMOCOCA 200G","2,19",20.1,11,211.8,168]];
const DATA="OFERTAS VÁLIDAS ATÉ 31 DE DEZEMBRO",FAIXA=TEMAS["Ano Novo"],SITE="my.encartes",SUA="SEU <b>MERCADO</b>";

const mini=(id,src,cl="")=>{const d=document.createElement("div");d.id="m-"+id;d.className=cl;d.innerHTML=`<img src="${PASTA+src}.webp" alt="">`;midia.append(d);};
mini("fundo","fundo","fundo");mini("titulo","titulo","capa");
PRODUTOS.forEach(([id,nome,preco,x,y,w,h],i)=>{
 mini(id,id);
 const [a,b]=preco.split(","),c=document.createElement("div");
 c.className="c";c.id="c-"+id;c.style.cssText=`left:${20+263*(i%4)}px;top:${318+342*(i/4|0)}px`;
 c.innerHTML=`<div class="q p"></div><img class="f p" src="${PASTA+id}.webp" alt="" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px"><div class="n p"><span></span></div><div class="v p">${precoHTML(a,b)}</div>`;
 arte.append(c);
});

// cada tipo de encarte mostra os seus produtos; os cartões são os mesmos, só muda o que vai dentro
const GERAL=PRODUTOS.map(([id,nome,preco,x,y,w,h])=>({foto:PASTA+id+".webp",nome,preco,un:"UND",caixa:[x,y,w,h]}));
let lista=GERAL;
function rechear(c,p,escrever){
 const f=c.querySelector(".f"),[x,y,w,h]=p.caixa||[10,11,232,168];f.src=p.foto;f.style.cssText=`left:${x}px;top:${y}px;width:${w}px;height:${h}px;object-fit:contain`;
 c.querySelector(".v").innerHTML=precoHTML(...p.preco.split(","),p.un);if(escrever)c.querySelector(".n span").textContent=p.nome;
}
function mostrarLista(l){
 lista=l;PRODUTOS.forEach(([id],i)=>{rechear($("#c-"+id),l[i],terminado);$("#m-"+id+" img").src=l[i].foto;});
 cenas.forEach((c,i)=>rechear(c,l[PRODUTOS.findIndex(p=>p[0]===STORIES[i])],terminado));if(terminado)caber();
}

let k=1,foco=null,cenas=[];
// stories: folha e três stories lado a lado; no celular, dois em cima e dois embaixo
const STORIES=["arroz","cafe","batata"];
function repartir(){
 const W=mesa.clientWidth,H=mesa.clientHeight,larga=innerWidth>720,g=larga?16:10,m=larga?28:16,vagas=[];let h;
 if(larga){h=Math.min(H-m,(W-m-3*g)/2.4375);let x=(W-h*2.4375-3*g)/2;for(const p of [.75,.5625,.5625,.5625]){vagas.push([x,(H-h)/2]);x+=h*p+g;}}
 else{const c=(W-m-g)/2;h=Math.min((H-m-g)/2,c/.75);[.75,.5625,.5625,.5625].forEach((p,i)=>vagas.push([m/2+(i%2)*(c+g)+(c-h*p)/2,(H-2*h-g)/2+(i>>1)*(h+g)]));}
 folha.style.transform=`translate(-50%,-50%) translate(${vagas[0][0]+h*.375-W/2}px,${vagas[0][1]+h/2-H/2}px) scale(${h/(A*k)})`;
 cenas.forEach((c,i)=>{c.style.left=vagas[i+1][0]+"px";c.style.top=vagas[i+1][1]+"px";c.style.width=h*.5625+"px";c.style.height=h+"px";c.firstChild.style.transform=`scale(${h/960})`;});
}
function criarStories(){
 cenas=STORIES.map(id=>{
  const c=document.createElement("div"),e=document.createElement("div");c.className="story";e.className="st";
  e.innerHTML=`<img class="st-fundo e" src="${PASTA}fundo.webp" alt=""><div class="st-topo e"><div class="st-bola"></div><img src="${PASTA}titulo.webp" alt=""></div><div class="st-cartao e"></div><div class="st-pe e"><b>My.<i>Encartes</i></b></div>`;
  for(const q of ["#a-faixa","#a-gorro"]){const x=$(q).cloneNode(true);x.removeAttribute("id");x.removeAttribute("class");x.querySelectorAll("defs").forEach(d=>d.remove());x.querySelectorAll("#a-texto,#curva").forEach(y=>y.removeAttribute("id"));if(q==="#a-faixa")x.querySelector("textPath").textContent=FAIXA;e.querySelector(".st-topo").append(x);}
  const k=$("#c-"+id).cloneNode(true);k.removeAttribute("id");k.removeAttribute("style");k.querySelectorAll(".p").forEach(x=>{x.classList.remove("p","on");if(!x.classList.contains("q"))x.classList.add("e");});k.querySelector(".n span").textContent="";e.querySelector(".st-topo>svg:last-child").classList.add("st-gorro");
  e.querySelector(".st-cartao").append(k);c.append(e);mesa.append(c);return c;});
 if(veste)aplicar(veste);
}
function tirarStories(){cenas.forEach(c=>c.remove());cenas=[];}
// câmera: null mostra a folha inteira; um número aproxima daquela altura do encarte (só em tela larga)
function enquadrar(y=foco){
 foco=y;let z=1,ty=0;
 if(y!==null&&innerWidth>720){
  const alvo=Math.min((mesa.clientWidth-24)/L,mesa.clientHeight/430),meia=mesa.clientHeight/alvo/2;
  z=Math.max(1,alvo/k);ty=(A/2-Math.max(meia-16,Math.min(A-meia+16,y)))*k*z;
 }
 folha.style.transform=`translate(-50%,-50%) translateY(${ty}px) scale(${z})`;
}
function ajustar(){
 const m=innerWidth>720?28:16;k=Math.min((mesa.clientWidth-m)/L,(mesa.clientHeight-m)/A);
 folha.style.width=L*k+"px";folha.style.height=A*k+"px";arte.style.transform=`scale(${k})`;if(cenas.length)repartir();else enquadrar();
}
new ResizeObserver(ajustar).observe(mesa);ajustar();

// personalização: usada pela animação e também pelo visitante, direto no painel
const LOGO=$("#a-logo").innerHTML,barra=$("#tamanho"),marcar=(attr,v)=>document.querySelectorAll(`[data-${attr}]`).forEach(b=>{const s=b.dataset[attr]===v;b.classList.toggle("sel",s);b.setAttribute("aria-pressed",s);});
function mudarCor(c){cor=c;marcar("cor",c);return vestir();}
// tema e cor: a mesma roupa vale para o encarte e para os stories
let tema="Ano Novo",cor="tema",veste=null,troca=0,sua=false;
const faixa=()=>faixaDe(tema);
function escrever(svg,t){const f=svg.querySelector("text");svg.querySelector("textPath").textContent=t;f.setAttribute("font-size",58);const w=f.getComputedTextLength();if(w>415)f.setAttribute("font-size",58*415/w);}
function rodapeLogo(){$("#a-logo").innerHTML=sua||veste&&veste.slug==="propria"?SUA:LOGO;}
function aplicar(r){
 const propria=r.slug==="propria",cl=`f-${r.forma}${r.slug==="anonovo"?" anonovo":""}`;
 if(veste)for(const p in veste.vars)mesa.style.removeProperty(p);veste=r;for(const p in r.vars)mesa.style.setProperty(p,r.vars[p]);
 arte.className=`${cl} t-${propria?"esq":"centro"}`;$("#a-fundo").src=r.fundo;$("#a-titulo").src=r.titulo;$("#a-marca").innerHTML=propria?`<div class="sua-logo">${SUA}</div>`:"";rodapeLogo();
 if($("#a-texto").textContent&&terminado){escrever($("#a-faixa"),faixa());$("#a-data span").textContent=tema==="Ano Novo"?DATA:"OFERTAS VÁLIDAS ENQUANTO DURAREM OS ESTOQUES";}
 cenas.forEach(c=>{c.firstChild.className="st "+cl;c.querySelector(".st-fundo").src=r.fundo;c.querySelector(".st-topo img").src=r.titulo;escrever(c.querySelector(".st-topo svg"),faixa());c.querySelector(".st-pe b").innerHTML=propria?SUA:"My.<i>Encartes</i>";});
 mostrarLista(LISTAS[r.slug]||GERAL);
}
async function vestir(suave){
 const n=++troca,r=await Visual.montar({tema,cor});
 await Promise.all([r.fundo,r.titulo,...(LISTAS[r.slug]||GERAL).map(p=>p.foto)].map(s=>{const i=new Image();i.src=s;return i.decode().catch(()=>{});})); // só troca com a arte já carregada
 if(n!==troca)return;aplicar(r);
 if(suave&&!matchMedia("(prefers-reduced-motion:reduce)").matches)[folha,...cenas].forEach((e,i)=>e.animate([{opacity:.15,scale:.95},{opacity:1,scale:1}],{duration:460,delay:i*70,easing:"cubic-bezier(.2,.8,.2,1)",fill:"backwards"}));
}
const fila=$("#temas"),NOMES=["Personalizado",...new Set(["Ano Novo","Ofertas da semana","Ofertas em destaque","São João","Dia das Mães","Dia dos Namorados",...Object.keys(TEMAS)])];
fila.innerHTML=NOMES.map(n=>`<button type="button" data-tema="${n}"><img src="${Visual.mini(n)}" alt="" loading="lazy">${n}</button>`).join("");
function marcarTema(){marcar("tema",tema);$(".ed-arquivo").textContent=tema==="Personalizado"?"Encarte personalizado":"Encarte: "+tema;const b=fila.querySelector(".sel");fila.scrollTo({left:b.offsetLeft-(fila.clientWidth-b.offsetWidth)/2,behavior:"smooth"});}
function mudarTema(t){tema=t;cor="tema";marcar("cor",cor);marcarTema();return vestir(true);}
document.querySelectorAll("#faixa-temas .seta").forEach(b=>b.addEventListener("click",()=>fila.scrollBy({left:b.dataset.lado*fila.clientWidth*.7,behavior:"smooth"})));
function caber(){ // nome comprido encolhe para nunca sair da faixa
 const spans=[...arte.querySelectorAll(".n span")];spans.forEach(s=>s.style.fontSize="");
 const w=spans.map(s=>s.offsetWidth);spans.forEach((s,i)=>{if(w[i]>236)s.style.fontSize=barra.value*236/w[i]+"px";});
}
function mudarTamanho(v){barra.value=v;mesa.style.setProperty("--t",v+"px");caber();}
function mudarLetra(l){mesa.style.setProperty("--fn",LETRAS[l][0]);mesa.style.setProperty("--fp",LETRAS[l][1]);marcar("letra",l);caber();document.fonts.load(`800 20px ${LETRAS[l][0]}`).then(caber,()=>{});}
function mudarLogo(s){sua=s;rodapeLogo();$("#logo-troca").textContent=sua?"Tirar minha logo":"Colocar minha logo";$("#logo-troca").classList.toggle("sel",sua);}
let terminado=false;
const original=()=>{tema="Ano Novo";marcarTema();mudarCor("tema");mudarLetra("moderna");mudarTamanho(18);mudarLogo(false);};
let dono=false; // o visitante assumiu o painel: a demonstração para de mexer
$("#estilo").addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;dono=true;if(b.dataset.cor)mudarCor(b.dataset.cor);else if(b.dataset.letra)mudarLetra(b.dataset.letra);else mudarLogo(!b.classList.contains("sel"));});
fila.addEventListener("click",e=>{
 const b=e.target.closest("button");if(!b)return;
 if(!terminado){vez++;cursores.textContent="";original();pronto();} // clicou antes do fim da animação: mostra tudo pronto na hora
 dono=true;$("#agente").textContent="Tema: "+b.dataset.tema;mudarTema(b.dataset.tema);
});
barra.addEventListener("input",()=>{dono=true;mudarTamanho(barra.value);});

function pronto(){
 terminado=true;arte.querySelectorAll("*").forEach(e=>{e.classList.remove("digitando");e.getAnimations().forEach(a=>a.cancel());});enquadrar(null);
 arte.querySelectorAll(".p").forEach(e=>e.classList.add("on"));
 PRODUTOS.forEach(p=>$("#c-"+p[0]+" .n span").textContent=p[1]);
 $("#a-data span").textContent=DATA;$("#a-texto").textContent=FAIXA;$("#a-site").textContent=SITE;agente.textContent="Encarte pronto ✓";ed.classList.add("personalizar");caber();
 tirarStories();criarStories();repartir();cenas.forEach((c,i)=>{c.querySelectorAll(".e").forEach(x=>x.classList.add("on"));c.querySelector(".n span").textContent=PRODUTOS.find(p=>p[0]===STORIES[i])[1];});agente.textContent="Encarte e stories prontos ✓";
}
let vez=0,mexeu=false;const PAROU=Symbol();
addEventListener("unhandledrejection",e=>{if(e.reason===PAROU)e.preventDefault();}); // animação interrompida de propósito
for(const e of ["wheel","touchstart","pointerdown","keydown"])addEventListener(e,()=>{mexeu=true;},{passive:true,capture:true});
const sorte=(a,b)=>a+Math.random()*(b-a);
function rodar(){
 mexeu=dono=terminado=false;const minha=++vez,vivo=()=>{if(minha!==vez)throw PAROU;};
 const espera=ms=>new Promise((ok,no)=>setTimeout(()=>minha===vez?ok():no(PAROU),ms));
 const mover=async(el,q,o)=>{vivo();const a=el.animate(q,{easing:"cubic-bezier(.2,.8,.2,1)",fill:"both",...o});await Promise.race([a.finished.catch(()=>{}),espera((o.duration||0)+(o.delay||0)+300)]);vivo();return a;};
 const lugar=el=>{const e=cursores.getBoundingClientRect(),r=el.getBoundingClientRect();return{x:r.left-e.left,y:r.top-e.top,w:r.width,h:r.height};};
 const camada=t=>{const li=document.createElement("li");li.textContent=t;camadas.prepend(li);while(camadas.children.length>30)camadas.lastChild.remove();};
 const ferramenta=n=>document.querySelectorAll(".ed-ferramentas span").forEach(s=>s.classList.toggle("ativa",s.dataset.f===n));
 const surgir=(el,q,o)=>{el.classList.add("on");return q?mover(el,q,{fill:"none",...o}):null;};
 const PULO=[{transform:"scale(.3)",opacity:0},{transform:"scale(1.14)",opacity:1,offset:.6},{transform:"none",opacity:1}];
 async function digitar(el,t,ms){
  el.classList.add("digitando");const n=Math.max(1,Math.ceil(t.length/(ms/28)));
  for(let i=0;i<=t.length;i+=n){el.textContent=t.slice(0,i);await espera(28);}
  el.textContent=t;el.classList.remove("digitando");
 }
 function criarCursor(nome,cor){
  const c=document.createElement("div");c.className="cursor";c.style.setProperty("--c",cor);
  c.innerHTML=`<svg viewBox="0 0 20 22"><path d="M2 1l15 10-7 1.4L6.4 19z" fill="${cor}" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg><span>${nome}</span>`;
  cursores.append(c);let x=cursores.clientWidth/2,y=cursores.clientHeight+30;c.style.transform=`translate(${x}px,${y}px)`;
  return{ir:async(nx,ny,ms)=>{c.style.opacity=1;const q=[{transform:`translate(${x}px,${y}px)`},{transform:`translate(${nx}px,${ny}px)`}];x=nx;y=ny;await mover(c,q,{duration:ms,easing:"cubic-bezier(.45,.05,.2,1)"});},sair:()=>{c.style.opacity=0;}};
 }
 // pega a miniatura na biblioteca e leva até o destino {x,y,w,h}
 async function arrastar(cur,id,alvo,ms=360){
  const m=$("#m-"+id);
  if(m.offsetTop<midia.scrollTop||m.offsetTop+m.offsetHeight>midia.scrollTop+midia.clientHeight)midia.scrollTop=m.offsetTop+m.offsetHeight-midia.clientHeight;
  if(midia.scrollWidth>midia.clientWidth+4)midia.scrollLeft=m.offsetLeft-midia.clientWidth/2+39;
  const o=lugar(m.firstChild);await cur.ir(o.x+o.w*.6,o.y+o.h*.6,110);
  m.classList.add("pego");
  const f=m.firstChild.cloneNode();f.className="fantasma";f.style.cssText=`width:${alvo.w}px;height:${alvo.h}px;max-width:none;max-height:none`;cursores.append(f);
  const e=Math.min(o.w/alvo.w,o.h/alvo.h);
  await Promise.all([
   mover(f,[{transform:`translate(${o.x}px,${o.y}px) scale(${e})`},{transform:`translate(${alvo.x}px,${alvo.y}px) scale(1)`}],{duration:ms,easing:"cubic-bezier(.45,.05,.2,1)"}),
   cur.ir(alvo.x+alvo.w*.6,alvo.y+alvo.h*.6,ms)]);
  m.classList.remove("pego");m.classList.add("usado");
  return()=>f.remove();
 }
 function confetes(){
  const cores=["#38bdf8","#22d3ee","#fff","#0a84ff","#bae6fd"],camada=$("#a-confete");
  for(let i=0;i<90;i++){
   const c=document.createElement("i"),t=sorte(9,22);
   c.style.cssText=`position:absolute;left:${sorte(0,L)}px;top:-40px;width:${t}px;height:${t*sorte(.4,1)}px;background:${cores[i%5]};border-radius:${i%4?2:50}px`;
   camada.append(c);
   c.animate([{transform:"translate(0,0) rotate(0)"},{transform:`translate(${sorte(-140,140)}px,1540px) rotate(${sorte(-900,900)}deg) rotateX(${sorte(300,900)}deg)`}],{duration:sorte(1500,3300),delay:sorte(0,900),easing:"cubic-bezier(.3,.2,.7,1)",fill:"both"}).finished.then(()=>c.remove(),()=>{});
  }
 }
 function limpar(){
  arte.querySelectorAll(".p").forEach(e=>{e.classList.remove("on");e.getAnimations().forEach(a=>a.cancel());});
  arte.querySelectorAll(".n span").forEach(e=>e.textContent="");$("#a-data span").textContent=$("#a-texto").textContent=$("#a-site").textContent="";
  $("#a-confete").textContent=cursores.textContent=camadas.textContent="";midia.scrollTop=midia.scrollLeft=0;
  $("#a-topo").getAnimations().forEach(a=>a.cancel());
  document.querySelectorAll("#midia .usado,#midia .pego").forEach(e=>e.classList.remove("usado","pego"));
 }
 async function montarStory(cur,i){
  const id=STORIES[i],c=cenas[i],q=x=>c.querySelector(x),origem=$("#c-"+id+" .f");
  surgir(q(".st-fundo"),[{opacity:0},{opacity:1}],{duration:260});
  await surgir(q(".st-topo"),[{transform:"translateY(-420px)"},{transform:"translateY(16px)",offset:.7},{transform:"none"}],{duration:420});
  surgir(q(".st-cartao"),[{transform:"translateY(900px)"},{transform:"none"}],{duration:360});
  // a foto sai do encarte e vai para o story
  const o=lugar(origem);await cur.ir(o.x+o.w*.6,o.y+o.h*.6,300);
  const f=origem.cloneNode();f.className="fantasma";const d=lugar(q(".f"));f.style.cssText=`width:${d.w}px;height:${d.h}px`;cursores.append(f);
  await Promise.all([mover(f,[{transform:`translate(${o.x}px,${o.y}px) scale(${o.w/d.w})`},{transform:`translate(${d.x}px,${d.y}px)`}],{duration:480,easing:"cubic-bezier(.45,.05,.2,1)"}),cur.ir(d.x+d.w*.6,d.y+d.h*.6,480)]);
  surgir(q(".f"));f.remove();
  surgir(q(".n"),[{transform:"scaleX(0)"},{transform:"none"}],{duration:180});await digitar(q(".n span"),PRODUTOS.find(p=>p[0]===id)[1],260);
  await surgir(q(".v"),[{transform:"scale(1.9) rotate(-7deg)",opacity:0},{transform:"scale(.93)",opacity:1,offset:.6},{transform:"none",opacity:1}],{duration:280});
  surgir(q(".st-pe"),[{transform:"translateY(160px)"},{transform:"none"}],{duration:260});await espera(260);
 }
 const camera=async y=>{enquadrar(y);if(innerWidth>720)await espera(680);};
 tirarStories();limpar();enquadrar(null);ed.classList.remove("personalizar");original();
 if(matchMedia("(prefers-reduced-motion:reduce)").matches)return pronto();
 (async()=>{
  agente.textContent="Abrindo página em branco…";ferramenta("modelos");
  await Promise.all([...document.querySelectorAll("#midia img")].map(i=>i.decode().catch(()=>{})));await espera(350);
  const tema=criarCursor("IA Tema","#22d3ee"),prod=criarCursor("IA Produtos","#7dd3fc"),prec=criarCursor("IA Preços","#fff");
  // 1. fundo
  agente.textContent="Escolhendo o tema: Ano Novo…";
  const fl=lugar(folha);(await arrastar(tema,"fundo",fl,480))();surgir($("#a-fundo"));camada("Fundo de fogos");
  // 2. título no centro, bolinha atrás, confetes
  ferramenta("elementos");agente.textContent="Colocando o título…";
  const E=1.75,desceY=A/2-156,tw=462*k*E,th=308*k*E;
  const solta=await arrastar(tema,"titulo",{x:fl.x+(fl.w-tw)/2,y:fl.y+(fl.h-th)/2,w:tw,h:th},480);
  const noCentro=`translate(${L/2-541}px,${desceY}px) scale(${E})`,topo=$("#a-topo");
  const preso=topo.animate([{transform:noCentro},{transform:noCentro}],{duration:1,fill:"both"});
  surgir($("#a-titulo"));solta();camada("Título 3D");
  surgir($("#a-bola"),PULO,{duration:420});camada("Bolinha");confetes();camada("Confetes");await espera(650);enquadrar(0);
  await mover(topo,[{transform:noCentro},{transform:"none"}],{duration:680,fill:"none",easing:"cubic-bezier(.6,0,.2,1)"}).then(()=>preso.cancel());
  surgir($("#a-gorro"),[{transform:"translateY(-420px) rotate(-50deg)"},{transform:"translateY(0) rotate(0)",offset:.6},{transform:"translateY(-26px) rotate(5deg)",offset:.8},{transform:"none"}],{duration:480});camada("Chapéu de festa");
  ferramenta("texto");surgir($("#a-faixa"));await digitar($("#a-texto"),FAIXA,260);camada("Texto: "+FAIXA);
  surgir($("#a-data"),[{transform:"translateX(1100px)"},{transform:"none"}],{duration:300});await digitar($("#a-data span"),DATA,340);camada("Validade da oferta");tema.sair();await espera(350);
  // 3. produtos um por um; o agente de preços vem logo atrás
  ferramenta("elementos");agente.textContent="Puxando os produtos da biblioteca…";
  const fila=[];let acabou=false,feitos=0;
  const precos=(async()=>{
   while(!acabou||fila.length){
    if(!fila.length){await espera(30);continue;}
    const id=fila.shift(),v=$("#c-"+id+" .v"),r=lugar(v);
    await prec.ir(r.x+r.w*.72,r.y+r.h*.6,90);
    surgir(v,[{transform:"scale(1.9) rotate(-7deg)",opacity:0},{transform:"scale(.93)",opacity:1,offset:.6},{transform:"none",opacity:1}],{duration:230});
    await espera(110);feitos++;
   }
   prec.sair();
  })();
  precos.catch(()=>{});
  for(const [i,p] of PRODUTOS.entries()){
   const c=$("#c-"+p[0]),lado=i%4<2?-1:1;
   if(i%4===0){while(feitos<i)await espera(40);await camera(485+342*(i/4));}
   if(i===6)agente.textContent="Colocando os preços…";
   surgir(c.querySelector(".q"),[{transform:`translateX(${lado*1100}px)`},{transform:"none"}],{duration:330});
   const larga=await arrastar(prod,p[0],lugar(c.querySelector(".f")),340);
   surgir(c.querySelector(".f"),[{transform:"scale(1.12)"},{transform:"none"}],{duration:200});larga();
   surgir(c.querySelector(".n"),[{transform:"scaleX(0)"},{transform:"none"}],{duration:160});camada(p[1].replace("\n"," "));
   digitar(c.querySelector(".n span"),p[1],240).then(()=>fila.push(p[0]),()=>{});
  }
  while(feitos<PRODUTOS.length)await espera(40);prod.sair();acabou=true;await precos;
  // 4. rodapé
  ferramenta("texto");agente.textContent="Assinando o encarte…";
  await surgir($("#a-rodape"),[{transform:"translateY(220px)"},{transform:"translateY(-10px)",offset:.7},{transform:"none"}],{duration:380});camada("Rodapé My.Encartes");
  await digitar($("#a-site"),SITE,300);await espera(300);await camera(null);
  // 5. o cliente personaliza tudo
  await espera(500);ed.classList.add("personalizar");ferramenta("modelos");await espera(550);
  const voce=criarCursor("Você","#fbbf24");if(innerWidth>1020)cursores.lastChild.classList.add("esq");
  const livre=()=>{vivo();return !dono;};
  const clicar=async(el,faz,pausa)=>{
   if(!livre())return;const r=lugar(el);await voce.ir(r.x+r.w*.55,r.y+r.h*.55,480);if(!livre())return;
   el.animate([{scale:1},{scale:.82},{scale:1}],{duration:240});faz();await espera(pausa);
  };
  const deslizar=async(ate)=>{
   if(!livre())return;const r=lugar(barra),px=v=>r.x+8+(r.w-16)*(v-13)/9,de=+barra.value;
   await voce.ir(px(de),r.y+r.h*.5,420);const n=Math.abs(ate-de)*2;
   for(let i=1;i<=n;i++){if(!livre())return;const v=de+(ate-de)*i/n;mudarTamanho(v);await voce.ir(px(v),r.y+r.h*.5,60);}
   await espera(450);
  };
  const cor=c=>$(`[data-cor=${c}]`),letra=l=>$(`[data-letra=${l}]`);
  agente.textContent="Você escolhe a cor…";
  for(const c of ["vermelho","verde","roxo"])await clicar(cor(c),()=>mudarCor(c),950);
  if(livre()){agente.textContent="Você escolhe a letra…";await camera(485);}
  for(const l of ["impacto","amiga"])await clicar(letra(l),()=>mudarLetra(l),950);
  if(livre())agente.textContent="Você escolhe o tamanho…";
  await deslizar(13);await deslizar(22);
  if(livre()&&$("#logo-troca").offsetWidth){agente.textContent="Você coloca a sua logo…";await camera(1400);await clicar($("#logo-troca"),()=>mudarLogo(true),1300);}
  if(livre()){agente.textContent="Tudo do seu jeito";await camera(null);await espera(900);if(livre()){original();await espera(500);}}
  enquadrar(null);voce.sair();
  // 6. os stories nascem do encarte
  if(livre()){
   agente.textContent="Encarte pronto ✓ Criando os stories…";ferramenta("elementos");await espera(700);
   const st=criarCursor("IA Stories","#22d3ee");criarStories();repartir();
   cenas.forEach((c,n)=>c.animate([{transform:"translateX(900px)"},{transform:"none"}],{duration:600,delay:n*110,easing:"cubic-bezier(.2,.8,.2,1)",fill:"backwards"}));await espera(900);
   for(let n=0;n<cenas.length;n++){agente.textContent=`Criando story ${n+1} de ${cenas.length}…`;await montarStory(st,n);}
   st.sair();
  }
  terminado=true;agente.textContent=cenas.length?"Encarte e stories prontos ✓":"Encarte pronto ✓";ferramenta("");
  folha.animate([{boxShadow:"0 0 0 0 rgba(56,189,248,.9)"},{boxShadow:"0 0 0 26px rgba(56,189,248,0)"}],{duration:800});
  // 7. o mesmo encarte em outros temas
  const vestirTema=async t=>{agente.textContent=t==="Personalizado"?"Personalizado: um visual só do seu mercado":"Tema: "+t;await mudarTema(t);vivo();};
  await espera(1500);for(const t of ["São João","Dia das Mães","Personalizado"])if(livre()){await vestirTema(t);await espera(2100);}
  // 8. desce sozinho até o texto, menos se a pessoa já estiver mexendo na página
  if(!mexeu&&!document.querySelector("dialog[open]"))$("#inicio").scrollIntoView({behavior:"smooth",block:"start"});
  // 9. continua alternando enquanto o encarte está à vista e ninguém mexeu nele
  for(let n=NOMES.indexOf("Dia dos Namorados");livre();){
   await espera(4200);if(!livre())return;
   if(document.hidden||document.querySelector("dialog[open]")||ed.getBoundingClientRect().bottom<140)continue;
   await vestirTema(NOMES[n]);n=(n+1)%NOMES.length;
  }
 })().catch(e=>{if(e!==PAROU){console.error(e);if(minha===vez){vez++;cursores.textContent="";pronto();}}});
}
$("#denovo").addEventListener("click",rodar);
rodar();
})();
