# Implantação em produção (VPS + Docker)

Guia para colocar o GeoCorrente no ar em um VPS com Docker, atrás do domínio
`geocorrente.axiomaia.com.br`, com HTTPS automático. Ajuste o domínio no
`.env.prod` se usar outro.

Visão geral dos serviços (`docker-compose.prod.yml`):

- **db** — PostgreSQL/PostGIS, só na rede interna, com volume persistente.
- **backend** — Django com gunicorn; aplica migrações e coleta estáticos ao subir.
- **web** — Caddy interno: serve o front-end e faz proxy de `/api` e `/admin`
  para o backend, em **HTTP** numa porta interna. O TLS fica a cargo de um proxy
  reverso na frente (ver a seção **Atrás de um proxy reverso existente**). Numa
  VPS dedicada, sem outro proxy, suba um Caddy/NGINX na frente ou adapte o
  `frontend/Caddyfile` para o modo com domínio e publique nas portas 80/443.

> Pré-requisito: um **VPS/Cloud** (acesso root/SSH). Hospedagem compartilhada
> não roda Docker nem PostGIS.

---

## 1. Apontar o domínio para o servidor

No painel da Hostinger (DNS do domínio `axiomaia.com.br`), crie um registro:

| Tipo | Nome | Valor | TTL |
|---|---|---|---|
| A | `geocorrente` | IP do seu VPS | padrão |

Isso cria `geocorrente.axiomaia.com.br`. A propagação costuma levar de minutos a
algumas horas. Confira com `ping geocorrente.axiomaia.com.br` (deve responder o
IP do VPS) antes de seguir, porque o certificado depende do DNS correto.

## 2. Preparar o servidor (recomendado)

Entre no VPS e, por segurança, crie um usuário não-root e use chave SSH. Troque
a senha de root se ela já foi exposta em algum lugar.

```bash
# como root
adduser deploy
usermod -aG sudo deploy
# copie sua chave pública para o novo usuário (do SEU computador):
#   ssh-copy-id deploy@IP_DO_VPS
```

Firewall liberando apenas SSH e web:

```bash
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw enable
```

## 3. Instalar o Docker

```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER   # entre e saia da sessão para valer
```

Confira: `docker --version` e `docker compose version`.

## 4. Obter o projeto

```bash
git clone <URL_DO_SEU_REPOSITORIO> geocorrente
cd geocorrente
```

## 5. Configurar o `.env.prod`

```bash
cp .env.prod.example .env.prod
nano .env.prod
```

Preencha:

- `DOMAIN=geocorrente.axiomaia.com.br`
- `ACME_EMAIL=` um e-mail seu (avisos de expiração do certificado).
- `DJANGO_SECRET_KEY=` gere com:
  ```bash
  python3 -c "import secrets; print(secrets.token_urlsafe(64))"
  ```
- `POSTGRES_PASSWORD=` gere com:
  ```bash
  openssl rand -base64 36
  ```
- `DJANGO_ALLOWED_HOSTS` e `CSRF_TRUSTED_ORIGINS` já vêm com o domínio; ajuste se
  mudar o subdomínio.

O `.env.prod` fica fora do Git (está no `.gitignore`). **Nunca o versione.**

## 6. Subir os serviços

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

O backend aplica as migrações (incluindo os limites dos municípios e o grupo
`moderadores`) e coleta os estáticos. O Caddy emite o certificado assim que o DNS
estiver apontando para o servidor. Acompanhe:

```bash
docker compose -f docker-compose.prod.yml logs -f
```

## 7. Criar o administrador

Uma única vez, com os containers no ar:

```bash
docker compose -f docker-compose.prod.yml exec \
  -e DJANGO_SUPERUSER_USERNAME=admin \
  -e DJANGO_SUPERUSER_EMAIL=admin@geocorrente.local \
  -e DJANGO_SUPERUSER_PASSWORD='defina-uma-senha-forte' \
  backend python manage.py createsuperuser --noinput
```

Depois troque a senha e cadastre os moderadores pelo
[MANUAL_DE_USO.md](MANUAL_DE_USO.md) (seções 1.5 a 1.7). O grupo `moderadores` já
vem criado com as permissões.

## 8. Testar

- `https://geocorrente.axiomaia.com.br` — o mapa público.
- `https://geocorrente.axiomaia.com.br/moderacao` — a área da equipe.
- `https://geocorrente.axiomaia.com.br/admin/` — o painel do Django.

O cadeado de HTTPS deve aparecer; o Caddy renova o certificado sozinho.

---

## Atualizar o sistema

```bash
cd geocorrente
git pull
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

## Backup e restauração do banco

Backup (guarde fora do servidor):

```bash
docker compose -f docker-compose.prod.yml exec -T db \
  pg_dump -U geocorrente geocorrente | gzip > backup-$(date +%F).sql.gz
```

Restauração (cuidado: sobrescreve os dados):

```bash
gunzip -c backup-AAAA-MM-DD.sql.gz | \
  docker compose -f docker-compose.prod.yml exec -T db psql -U geocorrente -d geocorrente
```

As fotos enviadas ficam no volume `media_data`; inclua-as na rotina de backup se
forem importantes (`docker run --rm -v geocorrente_media_data:/m -v $PWD:/b alpine tar czf /b/media.tgz -C /m .`).

## Comandos úteis

```bash
# status e logs
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs -f web
docker compose -f docker-compose.prod.yml logs -f backend

# reiniciar um serviço
docker compose -f docker-compose.prod.yml restart backend

# parar tudo
docker compose -f docker-compose.prod.yml down
```

## Atrás de um proxy reverso existente na VPS

Se a VPS já roda outros sites atrás de um proxy reverso (ex.: um Caddy que já
ocupa as portas 80/443), **não suba um segundo proxy**. O `web` deste projeto já
vem pronto para esse caso: serve em HTTP e publica em `172.16.0.1:8090` (ajuste
`WEB_BIND`/`WEB_PORT` no `.env.prod` se precisar). Basta encaminhar o domínio
para ele no proxy que já existe.

Exemplo com um **Caddy** central cujo `Caddyfile` fica em
`/root/axioma/redirect-aureon/Caddyfile`:

1. Suba o GeoCorrente (ele não disputa as portas 80/443):
   ```bash
   docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
   ```
2. Adicione ao fim do Caddyfile central (sem alterar os blocos existentes):
   ```caddyfile
   geocorrente.axiomaia.com.br {
           encode zstd gzip
           request_body {
                   max_size 30MB
           }
           header {
                   Strict-Transport-Security "max-age=31536000"
                   X-Content-Type-Options "nosniff"
                   -Server
           }
           reverse_proxy 172.16.0.1:8090
   }
   ```
3. Recarregue o proxy a quente (não derruba os outros domínios):
   ```bash
   docker exec redir-crm-aureon caddy reload --config /etc/caddy/Caddyfile
   ```

O certificado do novo domínio é emitido automaticamente pelo Caddy central,
desde que o registro **A** de `geocorrente.axiomaia.com.br` aponte para a VPS.

## Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| Certificado não emite | DNS ainda não aponta para o VPS, ou portas 80/443 bloqueadas | Confirme o registro A e o firewall; veja `logs -f web` |
| `DisallowedHost` no backend | Domínio fora de `DJANGO_ALLOWED_HOSTS` | Ajuste no `.env.prod` e recrie o backend |
| CSRF ao entrar no `/admin/` | Domínio fora de `CSRF_TRUSTED_ORIGINS` | Inclua `https://seu-dominio` e recrie o backend |
| Estáticos do admin sem estilo | `collectstatic` não rodou | `docker compose -f docker-compose.prod.yml restart backend` |
