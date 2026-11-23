import { useState } from 'react';

import { CATEGORIAS, CEMITERIO, LISTA_CATEGORIAS, PARQUE_VAQUEJADA } from '../constants/categorias.js';
import { criarRegistro, ErroApi } from '../services/api.js';

const MAXIMO_FOTOS = 5;
const TAMANHO_MAXIMO_FOTO = 5 * 1024 * 1024;

const VALORES_INICIAIS = {
  categoria: CEMITERIO,
  ponto_referencia: '',
  descricao: '',
  area_estimada_m2: '',
  em_uso: '',
  nome_parque: '',
  status_funcionamento: '',
  capacidade_publico: '',
  estrutura: '',
};

const CAMPOS_POR_CATEGORIA = {
  [CEMITERIO]: ['area_estimada_m2', 'em_uso'],
  [PARQUE_VAQUEJADA]: ['nome_parque', 'status_funcionamento', 'capacidade_publico', 'estrutura'],
};

function ErroCampo({ id, mensagens }) {
  if (!mensagens) return null;
  return (
    <p className="erro-campo" id={id}>
      {[].concat(mensagens).join(' ')}
    </p>
  );
}

export default function FormularioRegistro({ ponto, onCancelar, onEnviado }) {
  const [valores, setValores] = useState(VALORES_INICIAIS);
  const [fotos, setFotos] = useState([]);
  const [erros, setErros] = useState({});
  const [erroGeral, setErroGeral] = useState('');
  const [enviando, setEnviando] = useState(false);

  function alterar(evento) {
    const { name, value } = evento.target;
    setValores((atuais) => ({ ...atuais, [name]: value }));
    setErros((atuais) => ({ ...atuais, [name]: undefined }));
  }

  function selecionarFotos(evento) {
    const arquivos = Array.from(evento.target.files);
    let erro;
    if (arquivos.length > MAXIMO_FOTOS) {
      erro = `Selecione no máximo ${MAXIMO_FOTOS} fotos.`;
    } else if (arquivos.some((arquivo) => arquivo.size > TAMANHO_MAXIMO_FOTO)) {
      erro = 'Cada foto deve ter no máximo 5 MB.';
    }

    setErros((atuais) => ({ ...atuais, fotos: erro }));
    if (erro) {
      evento.target.value = '';
      setFotos([]);
    } else {
      setFotos(arquivos);
    }
  }

  async function enviar(evento) {
    evento.preventDefault();
    setEnviando(true);
    setErros({});
    setErroGeral('');

    const dados = new FormData();
    dados.append('categoria', valores.categoria);
    dados.append('latitude', ponto.lat.toFixed(6));
    dados.append('longitude', ponto.lng.toFixed(6));
    dados.append('ponto_referencia', valores.ponto_referencia.trim());
    dados.append('descricao', valores.descricao.trim());

    CAMPOS_POR_CATEGORIA[valores.categoria].forEach((campo) => {
      const valor = valores[campo].trim();
      if (valor) dados.append(campo, valor);
    });
    fotos.forEach((foto) => dados.append('fotos', foto));

    try {
      await criarRegistro(dados);
      onEnviado();
    } catch (erro) {
      setErroGeral(erro.message);
      if (erro instanceof ErroApi) setErros(erro.campos);
      setEnviando(false);
    }
  }

  const erroLocalizacao = erros.localizacao || erros.latitude || erros.longitude;
  // O erro de localização é repetido aqui porque o topo do formulário pode estar fora da tela.
  const errosGerais = [erros.non_field_errors, erros.detail, erroLocalizacao].flat().filter(Boolean);

  return (
    <form className="formulario" onSubmit={enviar}>
      <div className="formulario-topo">
        <h2>Novo registro</h2>
        <button type="button" className="botao-texto" onClick={onCancelar} disabled={enviando}>
          Cancelar
        </button>
      </div>

      <div className="coordenadas">
        <strong>
          {ponto.lat.toFixed(6)}, {ponto.lng.toFixed(6)}
        </strong>
        <span>Clique em outro lugar do mapa para ajustar o ponto.</span>
      </div>
      <ErroCampo mensagens={erroLocalizacao} />

      <label htmlFor="categoria">Categoria</label>
      <select id="categoria" name="categoria" value={valores.categoria} onChange={alterar}>
        {LISTA_CATEGORIAS.map((categoria) => (
          <option key={categoria} value={categoria}>
            {CATEGORIAS[categoria].rotulo}
          </option>
        ))}
      </select>
      <ErroCampo mensagens={erros.categoria} />

      <label htmlFor="ponto_referencia">Ponto de referência</label>
      <input
        id="ponto_referencia"
        name="ponto_referencia"
        value={valores.ponto_referencia}
        onChange={alterar}
        maxLength={255}
        required
      />
      <ErroCampo mensagens={erros.ponto_referencia} />

      <label htmlFor="descricao">Descrição e observações ambientais</label>
      <textarea
        id="descricao"
        name="descricao"
        value={valores.descricao}
        onChange={alterar}
        rows={4}
        placeholder="Ex.: proximidade de corpos d'água, ruído, gestão de resíduos"
        required
      />
      <ErroCampo mensagens={erros.descricao} />

      {valores.categoria === CEMITERIO && (
        <>
          <label htmlFor="area_estimada_m2">Área estimada em m² (opcional)</label>
          <input
            id="area_estimada_m2"
            name="area_estimada_m2"
            type="number"
            min="1"
            step="1"
            inputMode="numeric"
            value={valores.area_estimada_m2}
            onChange={alterar}
          />
          <ErroCampo mensagens={erros.area_estimada_m2} />

          <label htmlFor="em_uso">Ainda está em uso?</label>
          <select id="em_uso" name="em_uso" value={valores.em_uso} onChange={alterar}>
            <option value="">Não sei informar</option>
            <option value="true">Sim</option>
            <option value="false">Não</option>
          </select>
          <ErroCampo mensagens={erros.em_uso} />
        </>
      )}

      {valores.categoria === PARQUE_VAQUEJADA && (
        <>
          <label htmlFor="nome_parque">Nome do parque (se houver)</label>
          <input
            id="nome_parque"
            name="nome_parque"
            value={valores.nome_parque}
            onChange={alterar}
            maxLength={160}
          />
          <ErroCampo mensagens={erros.nome_parque} />

          <label htmlFor="status_funcionamento">Funcionamento</label>
          <select
            id="status_funcionamento"
            name="status_funcionamento"
            value={valores.status_funcionamento}
            onChange={alterar}
          >
            <option value="">Não sei informar</option>
            <option value="ATIVO">Ativo</option>
            <option value="INATIVO">Inativo</option>
          </select>
          <ErroCampo mensagens={erros.status_funcionamento} />

          <label htmlFor="capacidade_publico">Capacidade estimada de público (opcional)</label>
          <input
            id="capacidade_publico"
            name="capacidade_publico"
            type="number"
            min="1"
            step="1"
            inputMode="numeric"
            value={valores.capacidade_publico}
            onChange={alterar}
          />
          <ErroCampo mensagens={erros.capacidade_publico} />

          <label htmlFor="estrutura">Estrutura disponível (opcional)</label>
          <textarea
            id="estrutura"
            name="estrutura"
            value={valores.estrutura}
            onChange={alterar}
            rows={2}
            placeholder="Ex.: arquibancada, currais, banheiros"
          />
          <ErroCampo mensagens={erros.estrutura} />
        </>
      )}

      <label htmlFor="fotos">Fotos (opcional, até {MAXIMO_FOTOS})</label>
      <input
        id="fotos"
        type="file"
        accept="image/jpeg,image/png,image/webp"
        multiple
        onChange={selecionarFotos}
      />
      <p className="ajuda">Evite fotos que mostrem pessoas ou nomes em túmulos.</p>
      <ErroCampo mensagens={erros.fotos} />

      {erroGeral && (
        <p className="alerta alerta-erro" role="alert">
          {erroGeral} {errosGerais.join(' ')}
        </p>
      )}

      <button type="submit" className="botao-principal" disabled={enviando}>
        {enviando ? 'Enviando…' : 'Enviar para análise'}
      </button>
    </form>
  );
}
