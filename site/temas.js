/* Usado pela página inicial e pelo painel */
const CORES={ // "tema" usa as cores do próprio tema e "marca" as da logo
 tema:{},marca:{},
 azul:{},
 vermelho:{"--giro-cor":"hue-rotate(158deg) saturate(1.7)","--borda":"#facc15","--faixa":"#b91c1c","--etq":"linear-gradient(#ffe766,#facc15)","--etq-b":"#d99a00","--num":"#8f1010","--rodape":"linear-gradient(#dc2626,#7f1212)","--claro":"#fde047"},
 verde:{"--giro-cor":"hue-rotate(-75deg) saturate(1.2)","--borda":"#4ade80","--faixa":"#14693a","--etq":"linear-gradient(#ffe766,#facc15)","--etq-b":"#d99a00","--num":"#0b4a27","--rodape":"linear-gradient(#16843f,#0a4022)","--claro":"#fde047"},
 roxo:{"--giro-cor":"hue-rotate(65deg) saturate(1.2)","--borda":"#c084fc","--faixa":"#6b21a8","--etq":"linear-gradient(#ead5ff,#c99bff)","--etq-b":"#9333ea","--num":"#4a1080","--rodape":"linear-gradient(#8b2fd6,#431070)","--claro":"#e9d5ff"},
 amarelo:{"--giro-cor":"hue-rotate(-158deg) saturate(1.8)","--borda":"#facc15","--faixa":"#8a4b00","--etq":"linear-gradient(#ffe766,#facc15)","--etq-b":"#d99a00","--num":"#5c2e00","--rodape":"linear-gradient(#b86e00,#6b3a00)","--claro":"#fde047"},
 laranja:{"--giro-cor":"hue-rotate(-178deg) saturate(1.8)","--borda":"#fb923c","--faixa":"#b93f0a","--etq":"linear-gradient(#ffe766,#facc15)","--etq-b":"#d99a00","--num":"#8a2c04","--rodape":"linear-gradient(#ea580c,#8a2c04)","--claro":"#fde68a"},
 rosa:{"--giro-cor":"hue-rotate(125deg) saturate(1.4)","--borda":"#f472b6","--faixa":"#ad1457","--etq":"linear-gradient(#ffd6ea,#ffa3cf)","--etq-b":"#db2777","--num":"#860f45","--rodape":"linear-gradient(#db2777,#7d0f42)","--claro":"#fbcfe8"}};
const LETRAS={moderna:["Montserrat",'"Open Sans"'],impacto:["Anton","Anton"],amiga:['"Baloo 2"','"Baloo 2"']};
const precoHTML=(a,b,un="UND")=>{ // a e b são só números
 const d=a.length>1?24:0,g=a.length>2?`;font-size:${Math.floor(165/a.length)}px;top:14px`:"";
 return `<span class="rs" style="left:${31-d}px">R$</span><span class="in" style="right:calc(100% - ${125+d}px)${g}">${a}</span><span class="ct" style="left:${123+d}px">,${b}</span><span class="un" style="left:${135+d}px">${un}</span>`;
};
// "Tomate kg" é vendido por quilo: o KG vai para o preço e sai do nome. Em "Arroz 1kg" e "Arroz 5 kg" o peso é do pacote e o preço continua por unidade
const unidadeDe=nome=>{
 let un="UND";const limpo=nome.replace(/(^|[\s\/(-]+)(?:(?:o|por|no)\s+)?(?:kg|quilo|kilo)[.)]*(?=[\s\/-]|$)/gi,(m,_,i)=>{if(/\d$/.test(nome.slice(0,i)))return m;un="KG";return " ";}).replace(/\s+/g," ").trim();
 return un==="KG"&&limpo?{nome:limpo,un}:{nome,un:"UND"};
};
const NOME_COR=c=>({tema:"Cores do tema",marca:"Cores da minha marca"})[c]||c[0].toUpperCase()+c.slice(1),corDe=nome=>Object.keys(CORES).find(c=>NOME_COR(c)===nome)||"tema";
const TINTAS={tema:"conic-gradient(#ef4444,#facc15,#22c55e,#3b82f6,#a855f7,#ef4444)",marca:"linear-gradient(135deg,#fff 50%,#38bdf8 50%)",azul:"#0ea5e9",vermelho:"#dc2626",verde:"#16a34a",roxo:"#9333ea",amarelo:"#facc15",laranja:"#f97316",rosa:"#ec4899"};
// tema: o que vai escrito na faixa. O texto completa o título e nunca repete uma palavra dele
const TEMAS={"Ofertas da semana":"APROVEITE","Ofertas em destaque":"ESCOLHIDAS PARA VOCÊ","Mega Ofertas":"PREÇO BAIXO",
 "Segunda e Terça da Horta":"TUDO FRESQUINHO","Terça do Hortifruti":"SAÚDE NA MESA","Quarta do Hortifruti":"DIA DE FEIRA","Bebidas Geladas":"PARA BRINDAR","Festival de Bebidas":"CHAME A GALERA","Ofertas da Adega":"VINHOS E DESTILADOS",
 "Ano Novo":"BOAS FESTAS","Carnaval":"CAIA NA FOLIA","Carnaval Brasileiro":"SAMBA NO PREÇO","Dia da Mulher":"COM CARINHO","Dia do Consumidor":"APROVEITE","Páscoa":"SABOR EM FAMÍLIA","Dia das Mães":"COM AMOR","Dia dos Namorados":"PARA CURTIR A DOIS","São João":"ARRAIÁ DA ECONOMIA","Dia dos Pais":"PARA O SEU HERÓI","Dia do Cliente":"VOCÊ MERECE","Dia das Crianças":"PARA A GAROTADA","Halloween":"SEM SUSTO NO PREÇO","Black Friday":"","Natal":"BOAS FESTAS","Aniversário da loja":"A FESTA É SUA"};
// o que usa IA é só dos assinantes: coroa no botão e o aviso embaixo
const COROA='<svg class="coroa" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 18.500h18v2.500H3zM2 6.500l5 4L12 3l5 7.500 5-4-2 10H4z"/></svg>',soAssinante=(b,txt,quem="Apenas para assinantes")=>{b.classList.add("premium");b.innerHTML=`${COROA}<span>${txt}<small>${quem}</small></span>`;};
const PROPRIO="Personalizado",semAcento=t=>t.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim(); // o Personalizado é só dos planos pagos
// o que a arte do título já diz em cada tema: a fita não pode repetir
const NO_TITULO={anonovo:/ano novo/,carnaval:/carnaval/,folia:/carnaval|oferta/,mulher:/mulher/,consumidor:/consumidor/,pascoa:/pascoa/,maes:/\bmaes?\b/,namorados:/namorad/,saojoao:/sao joao/,pais:/\bpais?\b/,cliente:/cliente/,criancas:/crianca/,halloween:/halloween/,natal:/natal/,aniversario:/aniversario/,geladas:/bebida|gelad/,festival:/festival|bebida/,adega:/adega/,trabalho:/trabalh/,brasil:/feriado/,semana:/semana/,destaque:/destaque/,mega:/mega/};
// na Black Friday e no Personalizado, a fita leva o nome do mercado. proprio: tema criado com a IA, que usa o título Ofertas em destaque
const faixaDe=(t,mercado="Seu mercado",proprio=false)=>{
 const slug=proprio?"destaque":Visual.temaDe(t);if(slug==="propria"||slug==="blackfriday")return mercado.toUpperCase();
 const pronto=!proprio&&Object.keys(TEMAS).find(x=>semAcento(x)===semAcento(t));if(pronto)return TEMAS[pronto];
 const livre=t.trim().replace(/^((mega|super)\s+)?(ofertas?|descontos?|promo[cç](ão|ões|ao|oes))(\s+(de|da|do|das|dos|em)(?=\s)|\s*$)\s*/i,"");
 if(livre&&!NO_TITULO[slug].test(semAcento(livre)))return livre.toUpperCase();
 return slug==="trabalho"?"PARA QUEM FAZ ACONTECER":TEMAS[Object.keys(TEMAS).find(x=>Visual.temaDe(x)===slug)]||"APROVEITE";
};
function lerLista(texto,max){
 let itens=texto.split("\n").map(x=>x.trim()).filter(Boolean);
 // lista numerada (1. Arroz, 2. Feijão…): o número não faz parte do nome
 const n=/^(\d{1,2})\s*[.):–—-]?\s+(?=\S)/;if(itens.length>1&&itens.every((x,i)=>{const m=x.match(n);return m&&+m[1]===i+1;}))itens=itens.map(x=>x.replace(n,""));
 const ruim=itens.find(x=>!/\S.*\s(R\$\s*)?\d{1,4}[.,]\d{2}$/.test(x));
 const erro=!itens.length?"Escreva pelo menos um produto com o preço.":ruim?`Falta o preço no fim da linha: "${ruim.slice(0,40)}". Exemplo: Arroz 1kg 3,99`:itens.length>max?`A lista tem ${itens.length} produtos e o tamanho escolhido é de ${max}.`:"";
 return{itens,erro};
}
const rascunho={ // escolhas feitas na página inicial, até virarem pedido no painel
 ler(){try{const r=JSON.parse(localStorage.getItem("myencartes-rascunho-2"))||{},s={};if([12,24,48].includes(r.qtd))s.qtd=r.qtd;if([4,8].includes(r.destaques))s.destaques=r.destaques;if(Object.hasOwn(CORES,r.cor))s.cor=r.cor;if(typeof r.tema==="string"&&r.tema)s.tema=r.tema.slice(0,60);if(typeof r.lista==="string")s.lista=r.lista;return s;}catch{return{};}},
 salvar(r){try{localStorage.setItem("myencartes-rascunho-2",JSON.stringify(r));}catch{}},
 limpar(){localStorage.removeItem("myencartes-rascunho-2");}
};
// conversa com o servidor; o erro já vem escrito para a pessoa
async function servidor(rota,dados){
 let r,j;try{r=await fetch("/api/"+rota,dados?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(dados)}:{});j=await r.json();}
 catch{throw Object.assign(Error("Não consegui falar com o servidor. Tente de novo em instantes."),{codigo:0});}
 if(!r.ok)throw Object.assign(Error(j.erro||"Algo deu errado."),{codigo:r.status});return j;
}
