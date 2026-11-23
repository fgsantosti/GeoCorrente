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
