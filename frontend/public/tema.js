// Roda no <head>, antes da primeira pintura, para a página não piscar no tema errado.
// Ordem: escolha salva no navegador; na falta dela, o tema do sistema operacional.
(function () {
  var tema = null;
  try {
    tema = localStorage.getItem("casaforte.tema");
  } catch (e) {}
  if (tema !== "claro" && tema !== "escuro") {
    tema = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "escuro" : "claro";
  }
  document.documentElement.setAttribute("data-tema", tema);
})();
