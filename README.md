# GeoCorrente

Plataforma colaborativa para mapear cemitérios informais e parques de vaquejada em Corrente (PI) e nos municípios vizinhos. Os dados validados servirão de base para um relatório técnico à Prefeitura Municipal, que pode ser filtrado por município.

Municípios aceitos: Corrente, Cristalândia do Piauí, Parnaguá, Riacho Frio, São Gonçalo do Gurguéia e Sebastião Barros (PI), e Formosa do Rio Preto (BA). Os limites vêm da malha municipal do IBGE e são carregados pelas migrações.

## Estrutura

```text
GeoCorrente/
├── docker-compose.yml          # PostgreSQL/PostGIS e Django
├── .env.example
├── docs/
│   └── API.md                  # Rotas e contrato da API
├── backend/
│   ├── Dockerfile
│   ├── manage.py
│   ├── requirements.txt
│   ├── config/                 # Configurações do projeto Django
│   └── apps/
│       └── mapeamento/
│           ├── models.py       # Municipio, Registro, FotoRegistro, HistoricoModeracao
│           ├── dados/          # Limites municipais do IBGE
│           ├── tests.py
│           └── migrations/
└── frontend/
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── components/
        │   ├── MapaColaborativo.jsx
        │   └── FormularioRegistro.jsx
        ├── constants/categorias.js
        ├── services/api.js
        └── styles.css
```

## Como executar

Requisitos: Docker com Compose e Node.js 18 ou superior.

```bash
cp .env.example .env
docker compose up --build
```

Em outro terminal:

```bash
cd frontend
npm install
npm run dev
```

O front-end abre em `http://localhost:5173`. O Django responde em `http://localhost:8000`.

O passo a passo de uso, incluindo a criação do administrador no primeiro acesso, está em [docs/MANUAL_DE_USO.md](docs/MANUAL_DE_USO.md). A parte para o público também é servida pelo front-end em `http://localhost:5173/manual/index.html`.

Se o seu usuário não tiver UID e GID 1000, defina `HOST_UID` e `HOST_GID` antes de subir os containers.

## Testes do back-end

```bash
docker compose run --rm backend python manage.py test
```

## Estado atual

Os modelos, a migração e a interface do mapa estão prontos. As rotas de `docs/API.md` ainda precisam ser implementadas, e até lá o mapa mostra um aviso de erro ao carregar os pontos e o formulário não consegue enviar registros.
