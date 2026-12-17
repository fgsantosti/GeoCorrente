import { useEffect, useState } from 'react';
import L from 'leaflet';
import { MapContainer, Marker, TileLayer } from 'react-leaflet';

import { CATEGORIAS, LISTA_CATEGORIAS } from '../constants/categorias.js';
import { navegar } from '../navegacao.js';
import {
  aprovarRegistro,
  baixarRelatorio,
  entrar,
  listarModeracao,
  listarMunicipios,
  obterEstatisticas,
  obterToken,
  reabrirRegistro,
  rejeitarRegistro,
  sair,
  SessaoExpirada,
  usuarioAtual,
} from '../services/api.js';

const STATUS = {
  PENDENTE: { rotulo: 'Pendente', classe: 'pendente' },
  APROVADO: { rotulo: 'Aprovado', classe: 'aprovado' },
  REJEITADO: { rotulo: 'Rejeitado', classe: 'rejeitado' },
};

const ABAS_STATUS = [
  { valor: 'PENDENTE', rotulo: 'Pendentes' },
  { valor: 'APROVADO', rotulo: 'Aprovados' },
  { valor: 'REJEITADO', rotulo: 'Rejeitados' },
  { valor: '', rotulo: 'Todos' },
];

const CENTRO_CORRENTE = [-10.441, -45.162];

function iconePara(categoria) {
  const info = CATEGORIAS[categoria];
  return L.divIcon({
    className: '',
    html: `<span class="marcador marcador-${info?.classe || 'novo'}"><span>${info?.simbolo || '?'}</span></span>`,
    iconSize: [32, 32],
    iconAnchor: [16, 32],
  });
}

function formatarData(iso) {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' });
  } catch {
    return iso;
  }
}

function rotuloDe(reg) {
  return reg.nome_parque || reg.ponto_referencia || 'Sem referência';
}

function irParaMapa(evento) {
  evento.preventDefault();
  navegar('/');
}

// --------------------------------------------------------------------------- //
export default function Moderacao() {
  const [usuario, setUsuario] = useState(null);
  const [verificando, setVerificando] = useState(true);

  useEffect(() => {
    if (!obterToken()) {
      setVerificando(false);
      return;
    }
    usuarioAtual()
      .then(setUsuario)
      .catch(() => {})
      .finally(() => setVerificando(false));
  }, []);

  if (verificando) {
    return <div className="mod-vazio">Carregando…</div>;
  }
  if (!usuario) {
    return <TelaLogin aoEntrar={setUsuario} />;
  }
  return <PainelEquipe usuario={usuario} aoSair={() => setUsuario(null)} />;
}

// --------------------------------------------------------------------------- //
function TelaLogin({ aoEntrar }) {
  const [usuario, setUsuario] = useState('');
  const [senha, setSenha] = useState('');
  const [erro, setErro] = useState('');
  const [enviando, setEnviando] = useState(false);

  async function enviar(evento) {
    evento.preventDefault();
    setEnviando(true);
    setErro('');
    try {
      const dados = await entrar(usuario.trim(), senha);
      aoEntrar(dados);
    } catch (err) {
      setErro(err.message);
      setEnviando(false);
    }
  }

  return (
    <div className="mod-login">
      <form className="mod-login-cartao" onSubmit={enviar}>
        <h1>GeoCorrente</h1>
        <p className="mod-login-sub">Área da equipe de moderação</p>

        <label htmlFor="mod-usuario">Usuário</label>
        <input
          id="mod-usuario"
          value={usuario}
          onChange={(e) => setUsuario(e.target.value)}
          autoComplete="username"
          autoFocus
          required
        />

        <label htmlFor="mod-senha">Senha</label>
        <input
          id="mod-senha"
          type="password"
          value={senha}
          onChange={(e) => setSenha(e.target.value)}
          autoComplete="current-password"
          required
        />

        {erro && (
          <p className="alerta alerta-erro" role="alert">
            {erro}
          </p>
        )}

        <button type="submit" className="botao-principal" disabled={enviando}>
          {enviando ? 'Entrando…' : 'Entrar'}
        </button>

        <a className="link-manual" href="/" onClick={irParaMapa}>
          ← Voltar ao mapa público
        </a>
      </form>
    </div>
  );
}

// --------------------------------------------------------------------------- //
function PainelEquipe({ usuario, aoSair }) {
  const [aba, setAba] = useState('fila');
  const [municipios, setMunicipios] = useState([]);

  useEffect(() => {
    listarMunicipios().then(setMunicipios);
  }, []);

  async function sairAgora() {
    await sair();
    aoSair();
  }

  return (
    <div className="mod">
      <header className="mod-cabecalho">
        <div className="mod-marca">
          <strong>GeoCorrente</strong>
          <span>Área da equipe</span>
        </div>
        <nav className="mod-abas">
          <button
            type="button"
            className={aba === 'fila' ? 'ativa' : ''}
            onClick={() => setAba('fila')}
          >
            Fila de moderação
          </button>
          <button
            type="button"
            className={aba === 'relatorios' ? 'ativa' : ''}
            onClick={() => setAba('relatorios')}
          >
            Relatórios
          </button>
        </nav>
        <div className="mod-usuario">
          <span title={usuario.email}>{usuario.nome || usuario.usuario}</span>
          <a href="/" onClick={irParaMapa}>
            Ver o mapa
          </a>
          <button type="button" className="botao-texto" onClick={sairAgora}>
            Sair
          </button>
        </div>
      </header>

      {aba === 'fila' ? (
        <FilaModeracao municipios={municipios} aoExpirar={aoSair} />
      ) : (
        <Relatorios municipios={municipios} aoExpirar={aoSair} />
      )}
    </div>
  );
}

// --------------------------------------------------------------------------- //
function FilaModeracao({ municipios, aoExpirar }) {
  const [status, setStatus] = useState('PENDENTE');
  const [categoria, setCategoria] = useState('');
  const [municipio, setMunicipio] = useState('');
  const [busca, setBusca] = useState('');
  const [buscaAtiva, setBuscaAtiva] = useState('');
  const [pagina, setPagina] = useState(1);

  const [dados, setDados] = useState({ count: 0, results: [], next: null, previous: null });
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');
  const [recarga, setRecarga] = useState(0);

  const [selecionado, setSelecionado] = useState(null);
  const [ocupado, setOcupado] = useState(false);
  const [acaoErro, setAcaoErro] = useState('');
  const [mensagem, setMensagem] = useState('');
  const [modoRejeicao, setModoRejeicao] = useState(false);
  const [motivo, setMotivo] = useState('');

  useEffect(() => {
    setPagina(1);
  }, [status, categoria, municipio, buscaAtiva]);

  useEffect(() => {
    let ativo = true;
    setCarregando(true);
    setErro('');
    listarModeracao({ status, categoria, municipio, busca: buscaAtiva, page: pagina })
      .then((resposta) => {
        if (!ativo) return;
        setDados(resposta);
        setSelecionado((atual) =>
          atual ? resposta.results.find((r) => r.id === atual.id) || null : null,
        );
      })
      .catch((err) => {
        if (!ativo) return;
        if (err instanceof SessaoExpirada) return aoExpirar();
        setErro(err.message);
      })
      .finally(() => {
        if (ativo) setCarregando(false);
      });
    return () => {
      ativo = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, categoria, municipio, buscaAtiva, pagina, recarga]);

  useEffect(() => {
    setModoRejeicao(false);
    setMotivo('');
    setAcaoErro('');
    setMensagem('');
  }, [selecionado?.id]);

  async function executar(fn, textoOk) {
    setOcupado(true);
    setAcaoErro('');
    setMensagem('');
    try {
      await fn();
      setMensagem(textoOk);
      setModoRejeicao(false);
      setMotivo('');
      setRecarga((n) => n + 1);
    } catch (err) {
      if (err instanceof SessaoExpirada) return aoExpirar();
      setAcaoErro(err.message);
    } finally {
      setOcupado(false);
    }
  }

  function confirmarRejeicao() {
    if (!motivo.trim()) {
      setAcaoErro('Informe o motivo da rejeição.');
      return;
    }
    executar(() => rejeitarRegistro(selecionado.id, motivo.trim()), 'Ponto rejeitado.');
  }

  const porPagina = 20;
  const temPaginas = dados.count > porPagina;

  return (
    <div className="mod-corpo">
      <section className="mod-lista">
        <div className="mod-filtros">
          <div className="mod-status">
            {ABAS_STATUS.map((item) => (
              <button
                key={item.valor || 'todos'}
                type="button"
                className={status === item.valor ? 'ativa' : ''}
                onClick={() => setStatus(item.valor)}
              >
                {item.rotulo}
              </button>
            ))}
          </div>

          <div className="mod-filtros-linha">
            <select value={categoria} onChange={(e) => setCategoria(e.target.value)} aria-label="Categoria">
              <option value="">Todas as categorias</option>
              {LISTA_CATEGORIAS.map((c) => (
                <option key={c} value={c}>
                  {CATEGORIAS[c].rotulo}
                </option>
              ))}
            </select>
            <select value={municipio} onChange={(e) => setMunicipio(e.target.value)} aria-label="Município">
              <option value="">Todos os municípios</option>
              {municipios.map((m) => (
                <option key={m.codigo_ibge} value={m.codigo_ibge}>
                  {m.nome}/{m.uf}
                </option>
              ))}
            </select>
          </div>

          <form
            className="mod-busca"
            onSubmit={(e) => {
              e.preventDefault();
              setBuscaAtiva(busca.trim());
            }}
          >
            <input
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              placeholder="Buscar por referência, descrição…"
              aria-label="Buscar"
            />
            <button type="submit" className="botao-secundario">
              Buscar
            </button>
          </form>
        </div>

        <p className="mod-contagem">
          {carregando ? 'Carregando…' : `${dados.count} ponto(s)`}
        </p>

        {mensagem && (
          <div className="alerta alerta-sucesso" role="status">
            {mensagem}
          </div>
        )}
        {erro && (
          <div className="alerta alerta-erro" role="alert">
            {erro}
          </div>
        )}

        <ul className="mod-cards">
          {dados.results.map((reg) => (
            <li key={reg.id}>
              <button
                type="button"
                className={`mod-card ${selecionado?.id === reg.id ? 'selecionado' : ''}`}
                onClick={() => setSelecionado(reg)}
              >
                <span className={`marcador marcador-mini marcador-${CATEGORIAS[reg.categoria]?.classe}`} aria-hidden="true">
                  <span>{CATEGORIAS[reg.categoria]?.simbolo}</span>
                </span>
                <span className="mod-card-texto">
                  <strong>{rotuloDe(reg)}</strong>
                  <small>
                    {reg.municipio ? `${reg.municipio.nome}/${reg.municipio.uf}` : 'Fora da área'} ·{' '}
                    {formatarData(reg.criado_em)}
                  </small>
                </span>
                <span className={`mod-badge mod-badge-${STATUS[reg.status]?.classe}`}>
                  {STATUS[reg.status]?.rotulo}
                </span>
              </button>
            </li>
          ))}
          {!carregando && dados.results.length === 0 && (
            <li className="mod-vazio">Nenhum ponto neste filtro.</li>
          )}
        </ul>

        {temPaginas && (
          <div className="mod-paginacao">
            <button
              type="button"
              className="botao-secundario"
              disabled={!dados.previous}
              onClick={() => setPagina((p) => Math.max(1, p - 1))}
            >
              Anterior
            </button>
            <span>Página {pagina}</span>
            <button
              type="button"
              className="botao-secundario"
              disabled={!dados.next}
              onClick={() => setPagina((p) => p + 1)}
            >
              Próxima
            </button>
          </div>
        )}
      </section>

      <section className="mod-detalhe">
        {!selecionado ? (
          <p className="mod-vazio">Selecione um ponto na lista para revisar.</p>
        ) : (
          <DetalheRegistro
            reg={selecionado}
            ocupado={ocupado}
            acaoErro={acaoErro}
            modoRejeicao={modoRejeicao}
            motivo={motivo}
            setMotivo={setMotivo}
            onAprovar={() =>
              executar(() => aprovarRegistro(selecionado.id), 'Ponto aprovado e publicado no mapa.')
            }
            onReabrir={() =>
              executar(() => reabrirRegistro(selecionado.id), 'Ponto devolvido à fila.')
            }
            onAbrirRejeicao={() => {
              setModoRejeicao(true);
              setMensagem('');
              setAcaoErro('');
            }}
            onCancelarRejeicao={() => {
              setModoRejeicao(false);
              setMotivo('');
            }}
            onConfirmarRejeicao={confirmarRejeicao}
          />
        )}
      </section>
    </div>
  );
}

// --------------------------------------------------------------------------- //
function Campo({ rotulo, valor }) {
  if (valor === null || valor === undefined || valor === '') return null;
  return (
    <p className="mod-campo">
      <span>{rotulo}</span>
      <strong>{valor}</strong>
    </p>
  );
}

function DetalheRegistro({
  reg,
  ocupado,
  acaoErro,
  modoRejeicao,
  motivo,
  setMotivo,
  onAprovar,
  onReabrir,
  onAbrirRejeicao,
  onCancelarRejeicao,
  onConfirmarRejeicao,
}) {
  const eCemiterio = reg.categoria === 'CEMITERIO';

  return (
    <div className="mod-detalhe-conteudo">
      <div className="mod-detalhe-topo">
        <div>
          <span className={`etiqueta etiqueta-${CATEGORIAS[reg.categoria]?.classe}`}>
            {CATEGORIAS[reg.categoria]?.rotulo}
          </span>
          <h2>{rotuloDe(reg)}</h2>
        </div>
        <span className={`mod-badge mod-badge-${STATUS[reg.status]?.classe}`}>
          {STATUS[reg.status]?.rotulo}
        </span>
      </div>

      <MapContainer
        key={reg.id}
        center={[reg.latitude, reg.longitude]}
        zoom={15}
        className="mod-mini-mapa"
        scrollWheelZoom={false}
      >
        <TileLayer
          attribution='&copy; OpenStreetMap'
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          maxZoom={19}
        />
        <Marker position={[reg.latitude, reg.longitude]} icon={iconePara(reg.categoria)} />
      </MapContainer>

      <div className="mod-dados">
        <Campo rotulo="Ponto de referência" valor={reg.ponto_referencia} />
        <Campo rotulo="Descrição" valor={reg.descricao} />
        {eCemiterio ? (
          <>
            <Campo rotulo="Área estimada" valor={reg.area_estimada_m2 && `${reg.area_estimada_m2} m²`} />
            <Campo
              rotulo="Em uso"
              valor={reg.em_uso === true ? 'Sim' : reg.em_uso === false ? 'Não' : null}
            />
          </>
        ) : (
          <>
            <Campo
              rotulo="Funcionamento"
              valor={{ ATIVO: 'Ativo', INATIVO: 'Inativo' }[reg.status_funcionamento] || null}
            />
            <Campo rotulo="Capacidade" valor={reg.capacidade_publico && `${reg.capacidade_publico} pessoas`} />
            <Campo rotulo="Estrutura" valor={reg.estrutura} />
          </>
        )}
        <Campo rotulo="Município" valor={reg.municipio ? `${reg.municipio.nome}/${reg.municipio.uf}` : null} />
        <Campo rotulo="Coordenadas" valor={`${reg.latitude.toFixed(6)}, ${reg.longitude.toFixed(6)}`} />
        <Campo rotulo="Enviado em" valor={formatarData(reg.criado_em)} />
        {reg.status === 'REJEITADO' && <Campo rotulo="Motivo da rejeição" valor={reg.motivo_rejeicao} />}
        {reg.moderado_em && <Campo rotulo="Moderado em" valor={formatarData(reg.moderado_em)} />}
      </div>

      {reg.fotos?.length > 0 && (
        <div className="mod-fotos">
          {reg.fotos.map((foto) => (
            <a key={foto.id} href={foto.url} target="_blank" rel="noreferrer">
              <img src={foto.url} alt={foto.legenda || 'Foto do local'} loading="lazy" />
            </a>
          ))}
        </div>
      )}

      {acaoErro && (
        <p className="alerta alerta-erro" role="alert">
          {acaoErro}
        </p>
      )}

      {modoRejeicao ? (
        <div className="mod-rejeicao">
          <label htmlFor="mod-motivo">Motivo da rejeição</label>
          <textarea
            id="mod-motivo"
            rows={3}
            value={motivo}
            onChange={(e) => setMotivo(e.target.value)}
            placeholder="Explique por que o ponto foi rejeitado. Fica guardado no histórico."
            autoFocus
          />
          <div className="mod-acoes">
            <button type="button" className="botao-perigo" onClick={onConfirmarRejeicao} disabled={ocupado}>
              Confirmar rejeição
            </button>
            <button type="button" className="botao-secundario" onClick={onCancelarRejeicao} disabled={ocupado}>
              Cancelar
            </button>
          </div>
        </div>
      ) : (
        <div className="mod-acoes">
          {reg.status !== 'APROVADO' && (
            <button type="button" className="botao-principal mod-acao" onClick={onAprovar} disabled={ocupado}>
              Aprovar
            </button>
          )}
          {reg.status !== 'REJEITADO' && (
            <button type="button" className="botao-perigo" onClick={onAbrirRejeicao} disabled={ocupado}>
              Rejeitar
            </button>
          )}
          {reg.status !== 'PENDENTE' && (
            <button type="button" className="botao-secundario" onClick={onReabrir} disabled={ocupado}>
              Reabrir
            </button>
          )}
        </div>
      )}
    </div>
  );
}

// --------------------------------------------------------------------------- //
function Relatorios({ municipios, aoExpirar }) {
  const [categoria, setCategoria] = useState('');
  const [municipio, setMunicipio] = useState('');
  const [de, setDe] = useState('');
  const [ate, setAte] = useState('');

  const [dados, setDados] = useState(null);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');
  const [recarga, setRecarga] = useState(0);
  const [baixando, setBaixando] = useState('');

  useEffect(() => {
    let ativo = true;
    setCarregando(true);
    setErro('');
    obterEstatisticas({ categoria, municipio, de, ate })
      .then((resposta) => {
        if (ativo) setDados(resposta);
      })
      .catch((err) => {
        if (!ativo) return;
        if (err instanceof SessaoExpirada) return aoExpirar();
        setErro(err.message);
      })
      .finally(() => {
        if (ativo) setCarregando(false);
      });
    return () => {
      ativo = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [recarga]);

  async function baixar(formato) {
    setBaixando(formato);
    setErro('');
    try {
      await baixarRelatorio(formato, { categoria, municipio, de, ate });
    } catch (err) {
      if (err instanceof SessaoExpirada) return aoExpirar();
      setErro(err.message);
    } finally {
      setBaixando('');
    }
  }

  const situacao = dados?.por_situacao || {};

  return (
    <div className="mod-relatorios">
      <div className="mod-rel-filtros">
        <div>
          <label htmlFor="rel-categoria">Categoria</label>
          <select id="rel-categoria" value={categoria} onChange={(e) => setCategoria(e.target.value)}>
            <option value="">Todas</option>
            {LISTA_CATEGORIAS.map((c) => (
              <option key={c} value={c}>
                {CATEGORIAS[c].rotulo}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="rel-municipio">Município</label>
          <select id="rel-municipio" value={municipio} onChange={(e) => setMunicipio(e.target.value)}>
            <option value="">Corrente e vizinhos</option>
            {municipios.map((m) => (
              <option key={m.codigo_ibge} value={m.codigo_ibge}>
                {m.nome}/{m.uf}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="rel-de">De</label>
          <input id="rel-de" type="date" value={de} onChange={(e) => setDe(e.target.value)} />
        </div>
        <div>
          <label htmlFor="rel-ate">Até</label>
          <input id="rel-ate" type="date" value={ate} onChange={(e) => setAte(e.target.value)} />
        </div>
        <button type="button" className="botao-principal" onClick={() => setRecarga((n) => n + 1)}>
          Atualizar
        </button>
      </div>

      <p className="mod-rel-obs">Os relatórios consideram apenas pontos aprovados.</p>

      {erro && (
        <div className="alerta alerta-erro" role="alert">
          {erro}
        </div>
      )}

      {carregando || !dados ? (
        <p className="mod-vazio">Carregando estatísticas…</p>
      ) : (
        <>
          <div className="mod-stats">
            <div className="mod-stat mod-stat-destaque">
              <span>Total de pontos aprovados</span>
              <strong>{dados.total}</strong>
            </div>
            <div className="mod-stat">
              <span>Cemitérios</span>
              <strong>{dados.por_categoria?.CEMITERIO || 0}</strong>
            </div>
            <div className="mod-stat">
              <span>Parques de vaquejada</span>
              <strong>{dados.por_categoria?.PARQUE_VAQUEJADA || 0}</strong>
            </div>
          </div>

          <div className="mod-stats-detalhe">
            <div className="mod-quadro">
              <h3>Situação dos cemitérios</h3>
              <Campo rotulo="Em uso" valor={situacao.cemiterios_em_uso ?? 0} />
              <Campo rotulo="Sem uso" valor={situacao.cemiterios_sem_uso ?? 0} />
              <Campo rotulo="Não informado" valor={situacao.cemiterios_nao_informado ?? 0} />
            </div>
            <div className="mod-quadro">
              <h3>Situação dos parques</h3>
              <Campo rotulo="Ativos" valor={situacao.parques_ativos ?? 0} />
              <Campo rotulo="Inativos" valor={situacao.parques_inativos ?? 0} />
            </div>
          </div>

          <div className="mod-quadro">
            <h3>Por município</h3>
            {dados.por_municipio?.length ? (
              <table className="mod-tabela">
                <thead>
                  <tr>
                    <th>Município</th>
                    <th>UF</th>
                    <th>Total</th>
                  </tr>
                </thead>
                <tbody>
                  {dados.por_municipio.map((m) => (
                    <tr key={m.codigo_ibge || m.nome}>
                      <td>{m.nome || 'Não identificado'}</td>
                      <td>{m.uf || '—'}</td>
                      <td>{m.total}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p className="mod-vazio">Nenhum ponto aprovado neste filtro.</p>
            )}
          </div>

          <div className="mod-exportar">
            <button type="button" className="botao-secundario" onClick={() => baixar('csv')} disabled={baixando}>
              {baixando === 'csv' ? 'Gerando…' : 'Baixar planilha (CSV)'}
            </button>
            <button type="button" className="botao-secundario" onClick={() => baixar('pdf')} disabled={baixando}>
              {baixando === 'pdf' ? 'Gerando…' : 'Baixar relatório (PDF)'}
            </button>
          </div>
        </>
      )}
    </div>
  );
}
