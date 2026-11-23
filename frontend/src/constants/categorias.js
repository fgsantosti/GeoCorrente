export const CEMITERIO = 'CEMITERIO';
export const PARQUE_VAQUEJADA = 'PARQUE_VAQUEJADA';

export const CATEGORIAS = {
  [CEMITERIO]: { rotulo: 'Cemitério', plural: 'Cemitérios', classe: 'cemiterio', simbolo: '✝' },
  [PARQUE_VAQUEJADA]: {
    rotulo: 'Parque de vaquejada',
    plural: 'Parques de vaquejada',
    classe: 'parque',
    simbolo: 'U',
  },
};

export const LISTA_CATEGORIAS = Object.keys(CATEGORIAS);
