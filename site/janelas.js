/* Põe o botão de fechar em todas as janelas da página. */
document.querySelectorAll("dialog").forEach(d=>{
 const barra=document.createElement("div"),b=document.createElement("button");barra.className="barra-janela";b.className="fechar-janela";b.type="button";b.title="Fechar";b.setAttribute("aria-label","Fechar");
 b.innerHTML='<svg viewBox="0 0 12 12" fill="none" aria-hidden="true"><path d="M2 2l8 8M10 2l-8 8"/></svg>';b.onclick=()=>d.close();barra.append(b);d.prepend(barra);
});
