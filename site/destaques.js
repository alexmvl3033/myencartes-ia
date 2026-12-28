/* Encarte com ofertas em destaque: os primeiros da lista em um painel, maiores, e os outros embaixo. */
function comDestaques(max,quantos,total){
 // colunas e tamanho dos produtos que não estão em destaque
 const [col,z]={12:{4:[4,.86],8:[4,.8]},24:{4:[7,.565],8:[8,.5]},48:{4:[9,.44],8:[10,.395]}}[max][quantos];
 const FIM=1342,TOPO=333,ESQ=12,LARG=1057,ini=TOPO+34,vao=22,linhas=Math.ceil((max-quantos)/col),baixo=FIM-linhas*342*z,fimPainel=baixo-6,filas=quantos/4;
 const alt=(fimPainel-18-ini-(filas-1)*vao)/filas,zd=Math.min(.92,alt/318),mais=alt/zd-334,lado=Math.max(0,Math.floor((240/zd-252)/28)*28),wd=(252+lado)*zd,folga=(LARG-4*wd)/5; // de 28 em 28, a medida dos bicos do toldo
 const passo=col===4?wd+folga:Math.min(263*z*1.08,1049/col),resto=Math.max(0,total-quantos);
 const px=(c,x,y,k)=>{c.style.cssText=`left:${x}px;top:${y}px;transform:scale(${k});transform-origin:0 0`;};
 return {
  por(c,i){
   if(i<quantos){const nesta=Math.min(4,Math.min(quantos,total)-Math.floor(i/4)*4);px(c,(1081-nesta*wd-(nesta-1)*folga)/2+(i%4)*(wd+folga),ini+Math.floor(i/4)*(alt+vao),zd);c.classList.add("dest");c.style.setProperty("--mais",mais+"px");c.style.setProperty("--lado",lado+"px");return;}
   const n=i-quantos,l=Math.floor(n/col),nesta=Math.min(col,resto-l*col),larg=passo*(nesta-1)+252*z; // a última linha fica no centro
   px(c,(1081-larg)/2+(n%col)*passo,baixo+l*342*z,z);
  },
  painel(){
   const p=document.createElement("div"),t=document.createElement("div");p.className="des-painel";t.className="des-faixa";t.textContent="IMPERDÍVEIS";
   p.style.cssText=`left:${ESQ}px;top:${TOPO}px;width:${LARG}px;height:${fimPainel-TOPO}px`;t.style.top=TOPO-19+"px";return [p,t];
  }
 };
}
