const API_URL = import.meta.env.VITE_API_URL || '/api/v1';

export class ErroApi extends Error {
  constructor(mensagem, campos = {}) {
    super(mensagem);
    this.name = 'ErroApi';
    this.campos = campos;
  }
}

export async function listarRegistros(signal) {
  const resposta = await fetch(`${API_URL}/registros/`, {
    signal,
    headers: { Accept: 'application/json' },
  });
  if (!resposta.ok) {
    throw new ErroApi('Não foi possível carregar os pontos do mapa.');
  }
  const dados = await resposta.json();
  return dados.features ?? [];
}

export async function criarRegistro(formData) {
  let resposta;
  try {
    resposta = await fetch(`${API_URL}/registros/`, {
      method: 'POST',
      headers: { Accept: 'application/json' },
      body: formData,
    });
  } catch {
    throw new ErroApi('Sem conexão com o servidor. Tente novamente.');
  }

  const dados = await resposta.json().catch(() => null);
  if (resposta.ok) return dados;

  if (resposta.status === 400 && dados) {
    throw new ErroApi('Revise os campos destacados.', dados);
  }
  throw new ErroApi(dados?.detail || 'Não foi possível enviar o registro.');
}

// --------------------------------------------------------------------------- //
// Área da equipe: autenticação, moderação e relatórios
// --------------------------------------------------------------------------- //
const CHAVE_TOKEN = 'geocorrente_token';

export function obterToken() {
  return localStorage.getItem(CHAVE_TOKEN);
}

function guardarToken(token) {
  if (token) localStorage.setItem(CHAVE_TOKEN, token);
  else localStorage.removeItem(CHAVE_TOKEN);
}

function cabecalhosAutenticados(extra = {}) {
  const token = obterToken();
  return token ? { ...extra, Authorization: `Token ${token}` } : extra;
}

function queryLimpa(params = {}) {
  const busca = new URLSearchParams();
  Object.entries(params).forEach(([chave, valor]) => {
    if (valor !== undefined && valor !== null && `${valor}`.trim() !== '') {
      busca.set(chave, valor);
    }
  });
  const texto = busca.toString();
  return texto ? `?${texto}` : '';
}

export class SessaoExpirada extends Error {}

async function corpoJson(resposta) {
  return resposta.json().catch(() => null);
}

export async function entrar(usuario, senha) {
  let resposta;
  try {
    resposta = await fetch(`${API_URL}/auth/login/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ usuario, senha }),
    });
  } catch {
    throw new ErroApi('Sem conexão com o servidor. Tente novamente.');
  }
  const dados = await corpoJson(resposta);
  if (resposta.status === 429) {
    throw new ErroApi(dados?.detail || 'Muitas tentativas. Aguarde um instante.');
  }
  if (!resposta.ok) {
    throw new ErroApi(dados?.detail || 'Usuário ou senha inválidos.');
  }
  guardarToken(dados.token);
  return dados.usuario;
}

export async function usuarioAtual() {
  const resposta = await fetch(`${API_URL}/auth/me/`, {
    headers: cabecalhosAutenticados({ Accept: 'application/json' }),
  });
  if (resposta.status === 401) throw new SessaoExpirada();
  if (!resposta.ok) throw new ErroApi('Não foi possível verificar a sessão.');
  return resposta.json();
}

export async function sair() {
  try {
    await fetch(`${API_URL}/auth/logout/`, {
      method: 'POST',
      headers: cabecalhosAutenticados(),
    });
  } catch {
    // Mesmo sem resposta do servidor, encerramos a sessão localmente.
  }
  guardarToken(null);
}

export async function listarMunicipios() {
  try {
    const resposta = await fetch(`${API_URL}/municipios/`, {
      headers: { Accept: 'application/json' },
    });
    if (!resposta.ok) return [];
    return resposta.json();
  } catch {
    return [];
  }
}

export async function listarModeracao(params = {}) {
  const resposta = await fetch(`${API_URL}/moderacao/registros/${queryLimpa(params)}`, {
    headers: cabecalhosAutenticados({ Accept: 'application/json' }),
  });
  if (resposta.status === 401) throw new SessaoExpirada();
  if (!resposta.ok) throw new ErroApi('Não foi possível carregar a fila de moderação.');
  return resposta.json();
}

async function acaoModeracao(id, acao, corpo = {}) {
  const resposta = await fetch(`${API_URL}/moderacao/registros/${id}/${acao}/`, {
    method: 'POST',
    headers: cabecalhosAutenticados({ 'Content-Type': 'application/json', Accept: 'application/json' }),
    body: JSON.stringify(corpo),
  });
  if (resposta.status === 401) throw new SessaoExpirada();
  const dados = await corpoJson(resposta);
  if (!resposta.ok) {
    const mensagem =
      dados?.detail || dados?.motivo_rejeicao?.[0] || 'Não foi possível concluir a ação.';
    throw new ErroApi(mensagem, dados || {});
  }
  return dados;
}

export function aprovarRegistro(id, observacao = '') {
  return acaoModeracao(id, 'aprovar', { observacao });
}

export function reabrirRegistro(id, observacao = '') {
  return acaoModeracao(id, 'reabrir', { observacao });
}

export function rejeitarRegistro(id, motivo) {
  return acaoModeracao(id, 'rejeitar', { motivo });
}

export async function obterEstatisticas(params = {}) {
  const resposta = await fetch(`${API_URL}/relatorios/estatisticas/${queryLimpa(params)}`, {
    headers: cabecalhosAutenticados({ Accept: 'application/json' }),
  });
  if (resposta.status === 401) throw new SessaoExpirada();
  if (!resposta.ok) throw new ErroApi('Não foi possível carregar as estatísticas.');
  return resposta.json();
}

export async function baixarRelatorio(formato, params = {}) {
  const arquivo = formato === 'pdf' ? 'consolidado.pdf' : 'registros.csv';
  const resposta = await fetch(`${API_URL}/relatorios/${arquivo}${queryLimpa(params)}`, {
    headers: cabecalhosAutenticados(),
  });
  if (resposta.status === 401) throw new SessaoExpirada();
  if (!resposta.ok) throw new ErroApi('Não foi possível gerar o relatório.');
  const blob = await resposta.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = arquivo;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
