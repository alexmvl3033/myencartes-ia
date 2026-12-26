/* Usado pela página inicial e pelo painel */
const CORES={
 azul:{},
 vermelho:{"--giro-cor":"hue-rotate(158deg) saturate(1.7)","--borda":"#facc15","--faixa":"#b91c1c","--etq":"linear-gradient(#ffe766,#facc15)","--etq-b":"#d99a00","--num":"#8f1010","--rodape":"linear-gradient(#dc2626,#7f1212)","--claro":"#fde047"},
 verde:{"--giro-cor":"hue-rotate(-75deg) saturate(1.2)","--borda":"#4ade80","--faixa":"#14693a","--etq":"linear-gradient(#ffe766,#facc15)","--etq-b":"#d99a00","--num":"#0b4a27","--rodape":"linear-gradient(#16843f,#0a4022)","--claro":"#fde047"},
 roxo:{"--giro-cor":"hue-rotate(65deg) saturate(1.2)","--borda":"#c084fc","--faixa":"#6b21a8","--etq":"linear-gradient(#ead5ff,#c99bff)","--etq-b":"#9333ea","--num":"#4a1080","--rodape":"linear-gradient(#8b2fd6,#431070)","--claro":"#e9d5ff"},
 amarelo:{"--giro-cor":"hue-rotate(-158deg) saturate(1.8)","--borda":"#facc15","--faixa":"#8a4b00","--etq":"linear-gradient(#ffe766,#facc15)","--etq-b":"#d99a00","--num":"#5c2e00","--rodape":"linear-gradient(#b86e00,#6b3a00)","--claro":"#fde047"},
 laranja:{"--giro-cor":"hue-rotate(-178deg) saturate(1.8)","--borda":"#fb923c","--faixa":"#b93f0a","--etq":"linear-gradient(#ffe766,#facc15)","--etq-b":"#d99a00","--num":"#8a2c04","--rodape":"linear-gradient(#ea580c,#8a2c04)","--claro":"#fde68a"},
 rosa:{"--giro-cor":"hue-rotate(125deg) saturate(1.4)","--borda":"#f472b6","--faixa":"#ad1457","--etq":"linear-gradient(#ffd6ea,#ffa3cf)","--etq-b":"#db2777","--num":"#860f45","--rodape":"linear-gradient(#db2777,#7d0f42)","--claro":"#fbcfe8"}};
const LETRAS={moderna:["Montserrat",'"Open Sans"'],impacto:["Anton","Anton"],amiga:['"Baloo 2"','"Baloo 2"']};
const precoHTML=(a,b)=>{ // a e b são só números
 const d=a.length>1?24:0,g=a.length>2?`;font-size:${Math.floor(165/a.length)}px;top:14px`:"";
 return `<span class="rs" style="left:${31-d}px">R$</span><span class="in" style="right:${105-d}px${g}">${a}</span><span class="ct" style="left:${123+d}px">,${b}</span><span class="un" style="left:${135+d}px">UND</span>`;
};
const TINTAS={azul:"#0ea5e9",vermelho:"#dc2626",verde:"#16a34a",roxo:"#9333ea",amarelo:"#facc15",laranja:"#f97316",rosa:"#ec4899"};
// tema: o que vai escrito na faixa do título
const TEMAS={"Ofertas da semana":"DA SEMANA","Ano Novo":"DE ANO NOVO","Carnaval":"DE CARNAVAL","Páscoa":"DE PÁSCOA","Dia das Mães":"DIA DAS MÃES","São João":"DE SÃO JOÃO","Dia dos Pais":"DIA DOS PAIS","Dia das Crianças":"DIA DAS CRIANÇAS","Black Friday":"BLACK FRIDAY","Natal":"DE NATAL"};
function lerLista(texto,max){
 let itens=texto.split("\n").map(x=>x.trim()).filter(Boolean);
 // lista numerada (1. Arroz, 2. Feijão…): o número não faz parte do nome
 const n=/^(\d{1,2})\s*[.):–-]?\s+(?=\S)/;if(itens.length>1&&itens.every((x,i)=>{const m=x.match(n);return m&&+m[1]===i+1;}))itens=itens.map(x=>x.replace(n,""));
 const ruim=itens.find(x=>!/\S.*\s(R\$\s*)?\d{1,4}[.,]\d{2}$/.test(x));
 const erro=!itens.length?"Escreva pelo menos um produto com o preço.":ruim?`Falta o preço no fim da linha: "${ruim.slice(0,40)}". Exemplo: Arroz 1kg 3,99`:itens.length>max?`A lista tem ${itens.length} produtos e o tamanho escolhido é de ${max}.`:"";
 return{itens,erro};
}
const rascunho={ // escolhas feitas na página inicial, até virarem pedido no painel
 ler(){try{const r=JSON.parse(localStorage.getItem("myencartes-rascunho"))||{},s={};if([12,24,48].includes(r.qtd))s.qtd=r.qtd;if(Object.hasOwn(CORES,r.cor))s.cor=r.cor;if(typeof r.tema==="string"&&r.tema)s.tema=r.tema.slice(0,60);if(typeof r.lista==="string")s.lista=r.lista;return s;}catch{return{};}},
 salvar(r){try{localStorage.setItem("myencartes-rascunho",JSON.stringify(r));}catch{}},
 limpar(){localStorage.removeItem("myencartes-rascunho");}
};
// conversa com o servidor; o erro já vem escrito para a pessoa
async function servidor(rota,dados){
 let r,j;try{r=await fetch("/api/"+rota,dados?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(dados)}:{});j=await r.json();}
 catch{throw Object.assign(Error("Não consegui falar com o servidor. Tente de novo em instantes."),{codigo:0});}
 if(!r.ok)throw Object.assign(Error(j.erro||"Algo deu errado."),{codigo:r.status});return j;
}
