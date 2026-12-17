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
│           ├── serializers.py  # GeoJSON público, escrita e moderação
│           ├── views.py        # Rotas públicas, autenticação, moderação e relatórios
│           ├── urls.py         # Mapeamento das rotas sob /api/v1/
│           ├── permissions.py  # Perfil de moderador (grupo moderadores)
│           ├── filtros.py      # Filtros de categoria, município, bbox e período
│           ├── throttling.py   # Limites por IP no envio e no login
│           ├── admin.py        # Painel de moderação (aprovar, rejeitar, reabrir)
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

O fluxo principal está funcionando de ponta a ponta:

- **Mapa e envio público:** o mapa carrega os pontos aprovados e o formulário envia novos registros (que entram como `PENDENTE`).
- **API REST** de `docs/API.md` implementada sob `/api/v1/`: rotas públicas, autenticação por token, moderação e relatórios (estatísticas em JSON, CSV e PDF).
- **Moderação pelo painel** do Django (`/admin/`): aprovar, rejeitar com motivo, reabrir, corrigir registros e remover fotos impróprias. O grupo `moderadores` é criado pelas migrações já com as permissões necessárias.
- **Área da equipe no site** (`/moderacao`): mesma moderação e os relatórios em uma interface própria do front-end, com login por token, filtros (status, categoria, município, busca) e exportação em CSV e PDF.

O passo a passo de administração e moderação está em [docs/MANUAL_DE_USO.md](docs/MANUAL_DE_USO.md).

Ainda previstos, mas não prontos: telas gráficas de relatório (hoje os relatórios saem por endereço, como arquivo ou JSON), marcação de duplicatas na tela de rejeição e correção de pontos pelo próprio autor.
