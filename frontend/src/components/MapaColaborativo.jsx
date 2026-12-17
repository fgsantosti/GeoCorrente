import { useEffect, useMemo, useState } from 'react';
import L from 'leaflet';
import { MapContainer, Marker, Popup, TileLayer, useMap, useMapEvents } from 'react-leaflet';

import { CATEGORIAS, CEMITERIO, LISTA_CATEGORIAS } from '../constants/categorias.js';
import { listarRegistros } from '../services/api.js';
import { navegar } from '../navegacao.js';
import FormularioRegistro from './FormularioRegistro.jsx';

const CENTRO_CORRENTE = [-10.441, -45.162];
const ZOOM_INICIAL = 12;

function criarIcone(classe, simbolo) {
  return L.divIcon({
    className: '',
    html: `<span class="marcador marcador-${classe}"><span>${simbolo}</span></span>`,
    iconSize: [32, 32],
    iconAnchor: [16, 32],
    popupAnchor: [0, -30],
  });
}

const ICONES = Object.fromEntries(
  LISTA_CATEGORIAS.map((categoria) => [
    categoria,
    criarIcone(CATEGORIAS[categoria].classe, CATEGORIAS[categoria].simbolo),
  ]),
);
const ICONE_NOVO_PONTO = criarIcone('novo', '+');

function CapturaDeClique({ onSelecionar }) {
  useMapEvents({
    click(evento) {
      onSelecionar({ lat: evento.latlng.lat, lng: evento.latlng.lng });
    },
  });
  return null;
}

function CentralizarNoGps({ ponto }) {
  const mapa = useMap();
  useEffect(() => {
    if (ponto) mapa.flyTo([ponto.lat, ponto.lng], Math.max(mapa.getZoom(), 16));
  }, [mapa, ponto]);
  return null;
}

function Detalhe({ rotulo, valor }) {
  if (valor === null || valor === undefined || valor === '') return null;
  return (
    <p>
      <strong>{rotulo}:</strong> {valor}
    </p>
  );
}

function textoEmUso(valor) {
  if (valor === true) return 'Sim';
  if (valor === false) return 'Não';
  return null;
}

function textoFuncionamento(valor) {
  return { ATIVO: 'Ativo', INATIVO: 'Inativo' }[valor] ?? null;
}

function PopupRegistro({ propriedades: p }) {
  const categoria = CATEGORIAS[p.categoria];
  return (
    <Popup>
      <div className="popup">
        <span className={`etiqueta etiqueta-${categoria.classe}`}>{categoria.rotulo}</span>
        <h3>{p.nome_parque || p.ponto_referencia}</h3>
        {p.nome_parque && <Detalhe rotulo="Referência" valor={p.ponto_referencia} />}
        <p>{p.descricao}</p>
        {p.categoria === CEMITERIO ? (
          <>
            <Detalhe
              rotulo="Área estimada"
              valor={p.area_estimada_m2 && `${p.area_estimada_m2.toLocaleString('pt-BR')} m²`}
            />
            <Detalhe rotulo="Em uso" valor={textoEmUso(p.em_uso)} />
          </>
        ) : (
          <>
            <Detalhe rotulo="Funcionamento" valor={textoFuncionamento(p.status_funcionamento)} />
            <Detalhe
              rotulo="Capacidade estimada"
              valor={p.capacidade_publico && `${p.capacidade_publico.toLocaleString('pt-BR')} pessoas`}
            />
            <Detalhe rotulo="Estrutura" valor={p.estrutura} />
          </>
        )}
        {p.fotos?.length > 0 && (
          <div className="popup-fotos">
            {p.fotos.map((foto) => (
              <img key={foto.id} src={foto.url} alt={foto.legenda || 'Foto do local'} loading="lazy" />
            ))}
          </div>
        )}
      </div>
    </Popup>
  );
}

export default function MapaColaborativo() {
  const [registros, setRegistros] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [erroCarregamento, setErroCarregamento] = useState('');
  const [tentativa, setTentativa] = useState(0);
  const [visiveis, setVisiveis] = useState(() => new Set(LISTA_CATEGORIAS));
  const [novoPonto, setNovoPonto] = useState(null);
  const [pontoGps, setPontoGps] = useState(null);
  const [buscandoGps, setBuscandoGps] = useState(false);
  const [aviso, setAviso] = useState(null);

  useEffect(() => {
    const controle = new AbortController();
    setCarregando(true);
    setErroCarregamento('');

    listarRegistros(controle.signal)
      .then(setRegistros)
      .catch((erro) => {
        if (erro.name !== 'AbortError') {
          setErroCarregamento('Não foi possível carregar os pontos do mapa.');
        }
      })
      .finally(() => {
        if (!controle.signal.aborted) setCarregando(false);
      });

    return () => controle.abort();
  }, [tentativa]);

  const totais = useMemo(() => {
    const contagem = Object.fromEntries(LISTA_CATEGORIAS.map((categoria) => [categoria, 0]));
    registros.forEach((registro) => {
      if (registro.properties.categoria in contagem) contagem[registro.properties.categoria] += 1;
    });
    return contagem;
  }, [registros]);

  const registrosVisiveis = useMemo(
    () => registros.filter((registro) => visiveis.has(registro.properties.categoria)),
    [registros, visiveis],
  );

  function alternarCategoria(categoria) {
    setVisiveis((atuais) => {
      const proximas = new Set(atuais);
      if (proximas.has(categoria)) proximas.delete(categoria);
      else proximas.add(categoria);
      return proximas;
    });
  }

  function selecionarPonto(ponto) {
    setAviso(null);
    setNovoPonto(ponto);
  }

  function usarGps() {
    if (!navigator.geolocation) {
      setAviso({ tipo: 'erro', texto: 'Este navegador não oferece geolocalização.' });
      return;
    }

    setBuscandoGps(true);
    setAviso(null);
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        const ponto = { lat: coords.latitude, lng: coords.longitude };
        setNovoPonto(ponto);
        setPontoGps(ponto);
        setBuscandoGps(false);
      },
      () => {
        setAviso({
          tipo: 'erro',
          texto: 'Não foi possível obter sua localização. Clique no mapa para marcar o ponto.',
        });
        setBuscandoGps(false);
      },
      { enableHighAccuracy: true, timeout: 15000 },
    );
  }

  function concluirEnvio() {
    setNovoPonto(null);
    setAviso({
      tipo: 'sucesso',
      texto: 'Registro enviado. Ele aparecerá no mapa depois da análise da equipe.',
    });
  }

  return (
    <div className="aplicacao">
      <aside className="painel">
        <header>
          <h1>GeoCorrente</h1>
          <p>Mapeamento colaborativo de Corrente (PI) e municípios vizinhos</p>
          <a className="link-manual" href="/manual/index.html">
            Manual de uso
          </a>
        </header>

        <a
          className="link-equipe"
          href="/moderacao"
          onClick={(evento) => {
            evento.preventDefault();
            navegar('/moderacao');
          }}
        >
          Área da equipe
        </a>

        {aviso && (
          <p className={`alerta alerta-${aviso.tipo}`} role="status">
            {aviso.texto}
          </p>
        )}

        {novoPonto ? (
          <FormularioRegistro
            ponto={novoPonto}
            onCancelar={() => setNovoPonto(null)}
            onEnviado={concluirEnvio}
          />
        ) : (
          <>
            <fieldset className="filtros">
              <legend>Mostrar no mapa</legend>
              {LISTA_CATEGORIAS.map((categoria) => {
                const { plural, classe, simbolo } = CATEGORIAS[categoria];
                return (
                  <label key={categoria} className="filtro">
                    <input
                      type="checkbox"
                      checked={visiveis.has(categoria)}
                      onChange={() => alternarCategoria(categoria)}
                    />
                    <span className={`marcador marcador-mini marcador-${classe}`} aria-hidden="true">
                      <span>{simbolo}</span>
                    </span>
                    <span className="filtro-nome">{plural}</span>
                    <span className="filtro-total">{totais[categoria]}</span>
                  </label>
                );
              })}
            </fieldset>

            <section className="contribuir">
              <h2>Contribua com um ponto</h2>
              <p>Clique no local exato no mapa ou use a localização do seu dispositivo.</p>
              <button type="button" className="botao-secundario" onClick={usarGps} disabled={buscandoGps}>
                {buscandoGps ? 'Obtendo localização…' : 'Usar minha localização'}
              </button>
            </section>
          </>
        )}

        {carregando && <p className="estado">Carregando pontos…</p>}
        {erroCarregamento && (
          <div className="alerta alerta-erro" role="alert">
            <p>{erroCarregamento}</p>
            <button type="button" className="botao-texto" onClick={() => setTentativa((n) => n + 1)}>
              Tentar novamente
            </button>
          </div>
        )}
        {!carregando && !erroCarregamento && registros.length === 0 && (
          <p className="estado">Ainda não há pontos aprovados.</p>
        )}
      </aside>

      <main className="area-mapa">
        <MapContainer center={CENTRO_CORRENTE} zoom={ZOOM_INICIAL} className="mapa">
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
            maxZoom={19}
          />
          <CapturaDeClique onSelecionar={selecionarPonto} />
          <CentralizarNoGps ponto={pontoGps} />

          {registrosVisiveis
            .filter((registro) => CATEGORIAS[registro.properties.categoria])
            .map((registro) => {
              const [longitude, latitude] = registro.geometry.coordinates;
              return (
                <Marker
                  key={registro.id}
                  position={[latitude, longitude]}
                  icon={ICONES[registro.properties.categoria]}
                  title={CATEGORIAS[registro.properties.categoria].rotulo}
                  alt={CATEGORIAS[registro.properties.categoria].rotulo}
                >
                  <PopupRegistro propriedades={registro.properties} />
                </Marker>
              );
            })}

          {novoPonto && (
            <Marker
              position={[novoPonto.lat, novoPonto.lng]}
              icon={ICONE_NOVO_PONTO}
              title="Novo ponto"
              alt="Novo ponto"
              interactive={false}
            />
          )}
        </MapContainer>
      </main>
    </div>
  );
}
