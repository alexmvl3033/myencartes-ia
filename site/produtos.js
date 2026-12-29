/* Produtos mostrados em cada tipo de encarte: bebidas nas bebidas, hortifruti no hortifruti e o resto no geral.
   Foto do acervo (ou da pasta encarte, no geral), nome em duas linhas, preço e unidade. Sempre 12 por lista. */
const LISTAS=(()=>{
 const g=(...l)=>l.map(([foto,nome,preco,un="UND"])=>({foto:`acervo/${foto}.webp`,nome,preco,un}));
 const horta=g(["tomate","TOMATE\nFRESCO","4,99","KG"],["cebola-branca","CEBOLA\nBRANCA","3,99","KG"],["cenoura","CENOURA\nFRESCA","4,49","KG"],["pimentao","PIMENTÃO\nVERDE","5,99","KG"],
  ["laranja","LARANJA\nPERA","2,99","KG"],["maca-nacional","MAÇÃ\nNACIONAL","8,99","KG"],["mamao","MAMÃO\nFORMOSA","4,49","KG"],["abacaxi","ABACAXI\nPÉROLA","5,99"],
  ["melao-amarelo","MELÃO\nAMARELO","4,99","KG"],["goiaba","GOIABA\nVERMELHA","5,49","KG"],["uva-verde","UVA\nVERDE","12,99","KG"],["beterraba","BETERRABA\nFRESCA","4,29","KG"]);
 const skol=["cerveja-skol-lt-350ml","CERVEJA SKOL\nLATA 350ML","3,29"],brahma=["cerveja-brahma-chopp-lata-350ml","CERVEJA BRAHMA\nCHOPP LATA 350ML","3,49"],monster=["energetico-monster-green-473ml","ENERGÉTICO\nMONSTER 473ML","8,99"],mango=["energetico-monster-mango-473ml","MONSTER MANGO\nLOCO 473ML","8,99"],
  wave=["redwave-2l-tradicional","ENERGÉTICO\nRED WAVE 2L","9,99"],cabare=["cabare-ice-limao-275ml","CABARÉ ICE\nLIMÃO 275ML","5,99"],tropical=["smirnoff-ice-275ml-tropical","SMIRNOFF ICE\nTROPICAL 275ML","7,99"],pergola=["vinho-pergola-tinto-suave-1l","VINHO PÉRGOLA\nTINTO SUAVE 1L","21,99"],
  red=["whisky-red-label-1l","WHISKY RED\nLABEL 1L","89,90"],gin=["gin-tanqueray-750ml","GIN TANQUERAY\n750ML","109,90"],orloff=["vodka-orloff-1l","VODKA ORLOFF\n1L","34,99"],dreher=["conhaque-dreher-900ml","CONHAQUE\nDREHER 900ML","18,99"];
 const geladas=g(skol,brahma,["cerveja-bohemia-lt-350ml","CERVEJA BOHEMIA\nLATA 350ML","3,69"],["cerveja-lokal-lata-350ml","CERVEJA LOKAL\nLATA 350ML","2,49"],wave,monster,mango,["energetico-monster-ultra-473ml","MONSTER ULTRA\n473ML","8,99"],
  ["redwave-2l-melancia","RED WAVE\nMELANCIA 2L","9,99"],cabare,["smirnoff-ice-275ml-raspberry","SMIRNOFF ICE\nRASPBERRY 275ML","7,99"],tropical);
 const festival=g(skol,red,monster,pergola,brahma,gin,wave,tropical,orloff,dreher,["cachaca-pirassununga-51-965ml","CACHAÇA 51\n965ML","12,99"],cabare);
 const adega=g(pergola,["vinho-campestre-da-serra-900ml","VINHO CAMPESTRE\nDA SERRA 900ML","16,99"],["vinho-quinta-do-morgado-750ml","VINHO QUINTA DO\nMORGADO 750ML","18,99"],["vinho-sao-braz-900ml","VINHO SÃO BRAZ\n900ML","12,99"],
  red,["whisky-old-parr-12-anos-750ml","WHISKY OLD PARR\n12 ANOS 750ML","149,90"],["whisky-cavalo-branco-1l","WHISKY CAVALO\nBRANCO 1L","74,90"],gin,orloff,["vodka-slova-970ml","VODKA SLOVA\n970ML","14,99"],dreher,["ypioca-empalhada-965ml","YPIÓCA\nEMPALHADA 965ML","27,99"]);
 return{horta,hortiterca:horta,hortiquarta:horta,geladas,festival,adega};
})();
// exemplo de como escrever a lista, no tipo de encarte escolhido
const exemploDe=tema=>{const l=LISTAS[Visual.temaDe(tema)];return l?l.slice(0,3).map(p=>`${p.nome.replace("\n"," ").toLowerCase().replace(/^./,x=>x.toUpperCase())}${p.un==="KG"?" kg":""} ${p.preco}`).join("\n"):"Arroz 1kg 3,99\nCafé 250g 11,99\nTomate kg 4,99";};
