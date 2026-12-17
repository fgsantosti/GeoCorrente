import { useEffect, useState } from 'react';

import MapaColaborativo from './components/MapaColaborativo.jsx';
import Moderacao from './components/Moderacao.jsx';
import { rotaAtual } from './navegacao.js';

export default function App() {
  const [rota, setRota] = useState(rotaAtual());

  useEffect(() => {
    const aoNavegar = () => setRota(rotaAtual());
    window.addEventListener('popstate', aoNavegar);
    return () => window.removeEventListener('popstate', aoNavegar);
  }, []);

  if (rota === '/moderacao') return <Moderacao />;
  return <MapaColaborativo />;
}
