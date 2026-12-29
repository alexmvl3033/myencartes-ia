/* Passos "Escolha" e "Envie a lista" da página inicial. As escolhas ficam em um rascunho que o painel continua. */
(()=>{
const $=id=>document.getElementById(id),escolha=$("escolha"),lista=$("lista"),r=Object.assign({qtd:12,destaques:0,cor:"tema",tema:"Ofertas da semana",lista:""},rascunho.ler());
let datas=null;
const salvar=()=>rascunho.salvar(r);
const botao=(txt,ligado,faz)=>{const b=document.createElement("button");b.type="button";b.textContent=txt;b.setAttribute("aria-pressed",ligado);b.onclick=faz;return b;};
function mostrar(){
 document.querySelectorAll("#escolha [data-qtd]").forEach(b=>b.setAttribute("aria-pressed",+b.dataset.qtd===r.qtd));
 document.querySelectorAll("#escolha [data-dest]").forEach(b=>b.setAttribute("aria-pressed",+b.dataset.dest===r.destaques));
 $("escCores").replaceChildren(...Object.keys(CORES).map(c=>{const b=botao(NOME_COR(c),c===r.cor,()=>{r.cor=c;salvar();mostrar();}),i=document.createElement("i");i.style.background=TINTAS[c];b.prepend(i);return b;}));
 const temas=Object.keys(TEMAS);if(!temas.includes(r.tema))temas.unshift(r.tema);
 $("escTemas").replaceChildren(...temas.map(t=>{const b=botao(t,t===r.tema,()=>{r.tema=t;salvar();mostrar();}),i=new Image();i.src=Visual.mini(t);i.alt="";i.loading="lazy";b.prepend(i);return b;}));
 $("escResumo").textContent=`${r.qtd} produtos${r.destaques?`, ${r.destaques} em destaque`:""}, ${["tema","marca"].includes(r.cor)?NOME_COR(r.cor).toLowerCase():"cor "+r.cor}, tema ${r.tema}`;
 $("lisResumo").textContent=$("escResumo").textContent+".";
}
document.querySelectorAll("#escolha [data-qtd]").forEach(b=>b.onclick=()=>{r.qtd=+b.dataset.qtd;salvar();mostrar();});

document.querySelectorAll("#escolha [data-dest]").forEach(b=>b.onclick=()=>{r.destaques=+b.dataset.dest;salvar();mostrar();});

// datas do comércio que mudam de dia são calculadas; os feriados vêm da internet
const dia=(a,m,d)=>new Date(a,m-1,d),mais=(d,n)=>new Date(d.getFullYear(),d.getMonth(),d.getDate()+n);
function pascoa(a){const c=a%19,b=a/100|0,e=a%100,h=(19*c+b-(b>>2)-((b-((b+8)/25|0)+1)/3|0)+15)%30,l=(32+2*(b%4)+2*(e>>2)-h-e%4)%7,m=(c+11*h+22*l)/451|0,n=h+l-7*m+114;return dia(a,n/31|0,n%31+1);}
const domingo=(a,m,n)=>{const p=dia(a,m,1);return mais(p,(7-p.getDay())%7+7*(n-1));};
function comercio(a){
 const p=pascoa(a),q=dia(a,11,1);
 return [["Ano Novo",dia(a,1,1)],["Carnaval",mais(p,-47)],["Dia da Mulher",dia(a,3,8)],["Dia do Consumidor",dia(a,3,15)],["Páscoa",p],["Dia das Mães",domingo(a,5,2)],["Dia dos Namorados",dia(a,6,12)],["São João",dia(a,6,24)],["Dia dos Pais",domingo(a,8,2)],["Dia do Cliente",dia(a,9,15)],["Dia das Crianças",dia(a,10,12)],["Halloween",dia(a,10,31)],["Black Friday",mais(q,(11-q.getDay())%7+22)],["Natal",dia(a,12,25)]].map(([nome,d])=>({nome,d}));
}
async function feriados(a){
 const c=new AbortController(),t=setTimeout(()=>c.abort(),8000);
 try{const x=await fetch(`https://brasilapi.com.br/api/feriados/v1/${a}`,{signal:c.signal});if(!x.ok)throw 0;
  return (await x.json()).map(f=>{const [y,m,d]=f.date.split("-").map(Number);return{nome:String(f.name).slice(0,60),d:dia(y,m,d)};});}
 finally{clearTimeout(t);}
}
const simples=x=>x.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
function mostrarDatas(){
 const f=simples($("datFiltro").value.trim()),achou=datas.filter(x=>simples(x.nome).includes(f)),L=$("datLista");
 L.replaceChildren(...achou.map(x=>{const b=botao(x.nome,x.nome===r.tema,()=>usar(x.nome)),s=document.createElement("small");s.textContent=x.d.toLocaleDateString("pt-BR",{day:"numeric",month:"long",year:"numeric"});b.append(s);return b;}));
 const livre=$("datFiltro").value.trim();
 if(livre&&!achou.some(x=>simples(x.nome)===f))L.append(botao(`Usar "${livre}" como tema`,false,()=>usar(livre)));
}
function usar(nome){r.tema=nome;salvar();mostrar();$("datas").hidden=true;$("escTemas").querySelector("[aria-pressed=true]").focus();}
$("buscarDatas").onclick=async()=>{
 $("datas").hidden=false;$("datFiltro").value="";
 if(datas){mostrarDatas();return;}
 const b=$("buscarDatas"),hoje=new Date(),ini=mais(hoje,0),fim=mais(hoje,365),anos=[hoje.getFullYear(),hoje.getFullYear()+1];
 b.disabled=true;$("datAviso").textContent="Buscando na internet…";$("datLista").replaceChildren();
 const base=anos.flatMap(comercio),rede=await Promise.allSettled(anos.map(feriados)),ok=rede.every(x=>x.status==="fulfilled");
 const usados=new Set(base.map(x=>+x.d)),extra=rede.flatMap(x=>x.value||[]).filter(x=>!usados.has(+x.d)&&x.nome!=="Carnaval");
 const todas=[...base,...extra].filter(x=>x.d>=ini&&x.d<=fim).sort((a,c)=>a.d-c.d);
 $("datAviso").textContent=ok?"Próximas datas: feriados nacionais buscados na internet e datas do comércio.":"Não consegui buscar os feriados agora. Estas são as principais datas do comércio.";
 datas=todas;mostrarDatas();if(!ok)datas=null;b.disabled=false;
};
$("datFiltro").addEventListener("input",()=>{if(!datas)datas=[...comercio(new Date().getFullYear()),...comercio(new Date().getFullYear()+1)].filter(x=>x.d>=mais(new Date(),0)).sort((a,c)=>a.d-c.d).slice(0,14);mostrarDatas();});
$("datFiltro").addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();const v=e.target.value.trim();if(v)usar((datas||[]).find(x=>simples(x.nome)===simples(v))?.nome||v);}});

// lista de produtos
const contar=()=>{const n=$("lisTexto").value.split("\n").filter(x=>x.trim()).length;$("lisConta").textContent=`${n} de ${r.qtd} produtos`;$("lisConta").classList.toggle("passou",n>r.qtd);};
$("lisTexto").addEventListener("input",()=>{r.lista=$("lisTexto").value;salvar();contar();$("lisErro").textContent="";});
const abrirEscolha=()=>{lista.close();mostrar();$("datas").hidden=true;escolha.showModal();escolha.scrollTop=0;};
const abrirLista=()=>{escolha.close();mostrar();$("lisTexto").placeholder=exemploDe(r.tema);$("lisTexto").value=r.lista;$("lisErro").textContent="";contar();lista.showModal();$("lisTexto").focus();};
document.querySelectorAll("[data-passo]").forEach(b=>b.addEventListener("click",b.dataset.passo==="escolha"?abrirEscolha:abrirLista));
document.querySelectorAll(".janela [data-fechar]").forEach(b=>b.addEventListener("click",()=>b.closest("dialog").close()));
$("lisForm").addEventListener("submit",async e=>{
 e.preventDefault();const v=lerLista($("lisTexto").value,r.qtd);
 if(v.erro){$("lisErro").textContent=v.erro;$("lisTexto").focus();return;}
 salvar();lista.close();
 // 48 produtos é do plano Completo; os outros tamanhos seguem para o teste ou para o painel
 if(r.qtd!==48){try{await servidor("eu");location.href="painel.html?novo=1";return;}catch{}}
 document.querySelector(r.qtd===48?'[data-plano="Completo"]':"#teste [data-cadastro]").click();$("cadQtd").value=r.qtd;
});
mostrar();
})();
