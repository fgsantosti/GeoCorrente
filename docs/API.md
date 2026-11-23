# API REST do GeoCorrente

Especificação das rotas sob o prefixo `/api/v1`. **As rotas ainda não estão implementadas.**

Perfis de acesso:

- **Público:** qualquer visitante, sem login.
- **Moderador:** usuário autenticado do grupo `moderadores`.

## Rotas públicas

| Método | URL | Filtros | Descrição | Permissão |
|---|---|---|---|---|
| GET | `/registros/` | `categoria`, `bbox`, `em_uso`, `status_funcionamento` | Lista os registros aprovados em GeoJSON | Público |
| GET | `/registros/{id}/` | | Detalha um registro aprovado em GeoJSON | Público |
| POST | `/registros/` | | Envia um registro, sempre com status `PENDENTE` | Público, com limite de envios por IP |
| GET | `/municipios/` | | Lista código IBGE, nome e UF dos municípios aceitos | Público |

## Autenticação

| Método | URL | Descrição | Permissão |
|---|---|---|---|
| POST | `/auth/login/` | Recebe usuário e senha e devolve um token | Público, com limite de tentativas |
| POST | `/auth/logout/` | Invalida o token atual | Autenticado |
| GET | `/auth/me/` | Retorna o usuário atual e seus grupos | Autenticado |

## Moderação

| Método | URL | Filtros | Descrição | Permissão |
|---|---|---|---|---|
| GET | `/moderacao/registros/` | `status`, `categoria`, `municipio`, `bbox`, `busca`, `criado_de`, `criado_ate`, `page` | Lista registros em qualquer status | Moderador |
| GET | `/moderacao/registros/{id}/` | | Detalha o registro com dados de moderação | Moderador |
| PATCH | `/moderacao/registros/{id}/` | | Corrige campos do registro, exceto os de moderação | Moderador |
| POST | `/moderacao/registros/{id}/aprovar/` | | Publica o registro. Corpo: `observacao` opcional | Moderador |
| POST | `/moderacao/registros/{id}/rejeitar/` | | Rejeita o registro. Corpo: `motivo` e `duplicata_de` opcional | Moderador |
| POST | `/moderacao/registros/{id}/reabrir/` | | Devolve o registro à fila e o retira do mapa | Moderador |
| GET | `/moderacao/registros/{id}/duplicatas/` | `raio` em metros, padrão 100 | Lista registros próximos da mesma categoria | Moderador |
| GET | `/moderacao/registros/{id}/historico/` | | Lista as decisões de moderação | Moderador |
| PATCH | `/moderacao/fotos/{id}/` | | Altera a `legenda` | Moderador |
| DELETE | `/moderacao/fotos/{id}/` | | Remove uma foto imprópria | Moderador |

## Relatórios

Consideram apenas registros `APROVADO`. Sem o filtro `municipio`, incluem Corrente e os vizinhos.

| Método | URL | Filtros | Descrição | Permissão |
|---|---|---|---|---|
| GET | `/relatorios/estatisticas/` | `categoria`, `municipio`, `de`, `ate` | Totais por categoria, situação e município, em JSON | Moderador |
| GET | `/relatorios/registros.csv` | `categoria`, `municipio`, `de`, `ate` | Exporta os registros com município, UF, latitude e longitude | Moderador |
| GET | `/relatorios/consolidado.pdf` | `categoria`, `municipio`, `de`, `ate` | Gera o relatório para a Prefeitura | Moderador |

## Formato dos filtros

- `categoria`: `CEMITERIO` ou `PARQUE_VAQUEJADA`. Sem o filtro, retorna as duas.
- `municipio`: um ou mais códigos IBGE separados por vírgula. Corrente é `2202901`.
- `bbox`: `oeste,sul,leste,norte`, em graus decimais.
- `de`, `ate`, `criado_de`, `criado_ate`: datas `AAAA-MM-DD`.

## Contrato usado pelo front-end

### `GET /registros/`

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "id": "6f7ab5f0-8a39-4a4f-9d55-7a7f5a0f7d11",
      "geometry": { "type": "Point", "coordinates": [-45.162, -10.441] },
      "properties": {
        "categoria": "PARQUE_VAQUEJADA",
        "ponto_referencia": "Saída da cidade",
        "descricao": "Ruído em dias de evento.",
        "area_estimada_m2": null,
        "em_uso": null,
        "nome_parque": "Parque Exemplo",
        "status_funcionamento": "ATIVO",
        "capacidade_publico": 500,
        "estrutura": "Arquibancada e curral",
        "fotos": [{ "id": "…", "url": "/media/registros/…/foto.jpg", "legenda": "" }],
        "criado_em": "2026-11-18T10:00:00-03:00"
      }
    }
  ]
}
```

Em GeoJSON, a ordem das coordenadas é `[longitude, latitude]`.

### `POST /registros/`

Envio em `multipart/form-data`:

| Campo | Regra |
|---|---|
| `categoria` | Obrigatório |
| `latitude`, `longitude` | Obrigatórios. O servidor monta o ponto e valida a área |
| `ponto_referencia`, `descricao` | Obrigatórios |
| `area_estimada_m2`, `em_uso` | Opcionais, somente para `CEMITERIO` |
| `nome_parque`, `status_funcionamento`, `capacidade_publico`, `estrutura` | Opcionais, somente para `PARQUE_VAQUEJADA` |
| `fotos` | Opcional e repetível, até 5 arquivos JPG, PNG ou WebP de até 5 MB cada |

Respostas:

- `201`: `{ "id": "…", "status": "PENDENTE" }`.
- `400`: erros por campo, como `{ "localizacao": ["…"] }`.
- `429`: limite de envios atingido, com `{ "detail": "…" }`.

## Regras de implementação

- O serializer público não expõe `status`, `motivo_rejeicao`, `duplicata_de` nem dados do moderador.
- As fotos ficam públicas junto com o registro aprovado, então devem ser conferidas antes da aprovação.
- O filtro `municipio` usa `Registro.objects.no_municipio()`, e as colunas de município usam `com_municipio()`.
- O `POST` público ignora qualquer campo de moderação enviado pelo cliente.
- O serializer de escrita deve chamar `full_clean()` para aplicar as regras do modelo.
- O conteúdo das fotos deve ser verificado com Pillow, sem confiar só na extensão.
- Em produção, fotos de registros não aprovados não podem ficar em uma pasta servida publicamente.
- Registros não são apagados pela API. A rejeição preserva o histórico.
