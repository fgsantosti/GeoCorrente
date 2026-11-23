import React from 'react';
import { createRoot } from 'react-dom/client';
import 'leaflet/dist/leaflet.css';

import MapaColaborativo from './components/MapaColaborativo.jsx';
import './styles.css';

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <MapaColaborativo />
  </React.StrictMode>,
);
