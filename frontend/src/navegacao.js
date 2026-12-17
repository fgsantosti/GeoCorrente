// Navegação leve entre páginas, sem dependência de roteador.
// As páginas são /, o mapa público, e /moderacao, a área da equipe.

export function rotaAtual() {
  return window.location.pathname.replace(/\/+$/, '') || '/';
}

export function navegar(caminho) {
  if (caminho === rotaAtual()) return;
  window.history.pushState({}, '', caminho);
  window.dispatchEvent(new PopStateEvent('popstate'));
}
