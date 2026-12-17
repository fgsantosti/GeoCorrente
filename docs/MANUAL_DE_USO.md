# Manual de uso do GeoCorrente

Este manual explica como usar o GeoCorrente, a plataforma colaborativa que mapeia cemitérios informais e parques de vaquejada em Corrente (PI) e nos municípios vizinhos.

Ele tem duas partes:

- **Parte 1, Administração:** primeiro acesso, troca de senha, cadastro de moderadores, moderação dos pontos enviados, relatórios para a Prefeitura e encerramento da sessão. É destinada à equipe técnica.
- **Parte 2, Usuários:** consulta ao mapa e envio de novos pontos. É a mesma orientação publicada para o público em `http://localhost:5173/manual/index.html`.

> **Este arquivo contém a senha inicial do administrador.** Não o publique em sites, grupos de mensagens ou repositórios abertos. A página pública do manual não traz nenhuma credencial.

## Sumário

- [Endereços do sistema](#endereços-do-sistema)
- [Parte 1. Administração](#parte-1-administração)
  - [1.1 Credenciais de primeiro acesso](#11-credenciais-de-primeiro-acesso)
  - [1.2 Criar o administrador em uma instalação nova](#12-criar-o-administrador-em-uma-instalação-nova)
  - [1.3 Entrar no painel](#13-entrar-no-painel)
  - [1.4 Conhecer o painel inicial](#14-conhecer-o-painel-inicial)
  - [1.5 Trocar a senha inicial](#15-trocar-a-senha-inicial)
  - [1.6 Conferir o grupo moderadores](#16-conferir-o-grupo-moderadores)
  - [1.7 Cadastrar um moderador](#17-cadastrar-um-moderador)
  - [1.8 Gerenciar usuários existentes](#18-gerenciar-usuários-existentes)
  - [1.9 Moderar os pontos enviados](#19-moderar-os-pontos-enviados)
  - [1.10 Corrigir um registro pelo painel](#110-corrigir-um-registro-pelo-painel)
  - [1.11 Gerar relatórios para a Prefeitura](#111-gerar-relatórios-para-a-prefeitura)
  - [1.12 Área da equipe no site](#112-área-da-equipe-no-site)
  - [1.13 Encerrar a sessão](#113-encerrar-a-sessão)
  - [1.14 O que ainda está em desenvolvimento](#114-o-que-ainda-está-em-desenvolvimento)
- [Parte 2. Usuários](#parte-2-usuários)
  - [2.1 Abrir o mapa](#21-abrir-o-mapa)
  - [2.2 Navegar no mapa](#22-navegar-no-mapa)
  - [2.3 Filtrar por categoria](#23-filtrar-por-categoria)
  - [2.4 Ver os detalhes de um ponto](#24-ver-os-detalhes-de-um-ponto)
  - [2.5 Cadastrar um cemitério](#25-cadastrar-um-cemitério)
  - [2.6 Cadastrar um parque de vaquejada](#26-cadastrar-um-parque-de-vaquejada)
  - [2.7 Usar a localização do celular](#27-usar-a-localização-do-celular)
  - [2.8 Mensagens do sistema](#28-mensagens-do-sistema)
- [Perguntas frequentes](#perguntas-frequentes)

## Endereços do sistema

| O que é | Endereço | Quem usa |
|---|---|---|
| Mapa colaborativo | `http://localhost:5173` | Qualquer pessoa |
| Manual para usuários | `http://localhost:5173/manual/index.html` | Qualquer pessoa |
| Área da equipe (site) | `http://localhost:5173/moderacao` | Administrador e moderadores |
| Painel administrativo | `http://localhost:8000/admin/` | Administrador e moderadores |

Os endereços acima valem para o ambiente de desenvolvimento, conforme o [README](../README.md). Em um servidor de produção, troque `localhost` pelo domínio definido pela equipe.

---

# Parte 1. Administração

## 1.1 Credenciais de primeiro acesso

| Campo | Valor |
|---|---|
| Endereço | `http://localhost:8000/admin/` |
| Usuário | `admin` |
| Senha inicial | `GeoCorrente@2026` |
| E-mail cadastrado | `admin@geocorrente.local` |
| Perfil | Superusuário (acesso total) |

> **Troque a senha no primeiro acesso.** A senha inicial está escrita neste manual e deve ser considerada pública. Siga a seção [1.5](#15-trocar-a-senha-inicial) logo depois de entrar.

## 1.2 Criar o administrador em uma instalação nova

O banco de dados começa vazio. As migrações carregam os limites dos municípios, mas **não criam nenhum usuário**. Em cada instalação nova, execute os passos abaixo uma única vez, com os containers já em execução (`docker compose up`).

**Passo 1.** Crie o superusuário com as credenciais de primeiro acesso:

```bash
docker compose exec \
  -e DJANGO_SUPERUSER_USERNAME=admin \
  -e DJANGO_SUPERUSER_EMAIL=admin@geocorrente.local \
  -e DJANGO_SUPERUSER_PASSWORD='GeoCorrente@2026' \
  backend python manage.py createsuperuser --noinput
```

A resposta esperada é `Superuser created successfully.` Se aparecer `That username is already taken`, o administrador já existe e você pode ir para a seção 1.3.

**Passo 2.** Nada a fazer: o grupo `moderadores` é criado automaticamente pelas migrações, já com as permissões do painel de moderação. Para conferir, veja a seção [1.6](#16-conferir-o-grupo-moderadores). Se precisar recriá-lo, use:

```bash
docker compose exec backend python manage.py migrate mapeamento
```

**Alternativa interativa.** Se preferir escolher outra senha desde o início, use `docker compose exec backend python manage.py createsuperuser` e responda às perguntas. Nesse caso, o sistema recusa senhas curtas, comuns ou só com números.

## 1.3 Entrar no painel

1. Abra `http://localhost:8000/admin/` no navegador.
2. Em **Usuário**, digite `admin`.
3. Em **Senha**, digite a senha inicial.
4. Clique em **Acessar**.

![Tela de login do painel administrativo](capturas/a01-login.png)

Se aparecer a mensagem de usuário ou senha incorretos, confira se o teclado não está com Caps Lock ativado. Letras maiúsculas e minúsculas fazem diferença.

## 1.4 Conhecer o painel inicial

Depois do login, o painel mostra os módulos disponíveis e, à direita, as suas ações recentes.

![Painel inicial da administração](capturas/a02-painel-inicial.png)

> A imagem acima é de uma versão anterior. O painel atual mostra também o bloco **Mapeamento**, com **Registros** e **Municípios**.

| Área | Para que serve |
|---|---|
| **Grupos** | Conjuntos de permissões. O grupo `moderadores` identifica quem pode moderar registros. |
| **Usuários** | Contas que acessam o painel e as rotas protegidas da API. |
| **Registros** (bloco **Mapeamento**) | Pontos enviados pela população. É aqui que você modera: aprova, rejeita e reabre. Veja a seção [1.9](#19-moderar-os-pontos-enviados). |
| **Municípios** (bloco **Mapeamento**) | Corrente e os vizinhos, só para consulta. |
| **Tokens** (bloco **Token de autenticação**) | Chaves de acesso à API. Criadas automaticamente no login; normalmente não é preciso mexer. |
| **Ações recentes** | Histórico das últimas alterações feitas por você. |
| **Ver o site** (topo) | Abre a página inicial configurada no Django. |
| **Alterar senha** (topo) | Troca a senha da conta atual. |
| **Encerrar sessão** (topo) | Sai do painel. |
| Ícone de meio círculo (topo) | Alterna entre tema claro e escuro. |

Em cada módulo, **Adicionar** abre um formulário em branco e **Modificar** abre a lista de itens já cadastrados.

## 1.5 Trocar a senha inicial

1. No topo do painel, clique em **Alterar senha**.
2. Em **Senha antiga**, digite `GeoCorrente@2026`.
3. Em **Nova senha** e **Confirmação da nova senha**, digite a mesma senha nova.
4. Clique em **Alterar minha senha**.

![Formulário de troca de senha](capturas/a03-trocar-senha.png)

A nova senha precisa ter pelo menos 8 caracteres, não pode ser muito parecida com o nome de usuário, não pode ser uma senha comum e não pode ter apenas números. Um bom exemplo de formato é uma frase curta com número e símbolo, como `Pequi-no-quintal-42!`.

Guarde a nova senha em um gerenciador de senhas. O sistema não tem recuperação por e-mail. Se ela for perdida, alguém com acesso ao servidor precisa redefini-la:

```bash
docker compose exec backend python manage.py changepassword admin
```

## 1.6 Conferir o grupo moderadores

1. No painel inicial, clique em **Grupos**.
2. Confirme que o grupo **moderadores** aparece na lista.

![Lista de grupos com o grupo moderadores](capturas/a04-grupos.png)

O grupo já vem criado pelas migrações, com as permissões necessárias para moderar no painel (ver, corrigir e aprovar registros, ajustar legendas e remover fotos impróprias). As rotas de moderação descritas em [API.md](API.md) também reconhecem os moderadores por esse nome.

Se, por algum motivo, o grupo não aparecer, recrie-o com `docker compose exec backend python manage.py migrate mapeamento`. Evite criá-lo à mão: um grupo vazio não concede as permissões do painel, e o moderador ficaria sem ver a seção Registros.

## 1.7 Cadastrar um moderador

Moderadores são as pessoas da equipe que vão revisar os pontos enviados pela população. O cadastro tem duas etapas.

**Etapa 1. Criar a conta**

1. No painel inicial, clique em **Adicionar**, na linha **Usuários**.
2. Em **Usuário**, digite um identificador sem espaços. Exemplo: `maria.moderadora`.
3. Mantenha **Autenticação baseada em senha** como **Habilitado**.
4. Digite uma senha temporária em **Senha** e repita em **Confirmação de senha**.
5. Clique em **Salvar e continuar editando**.

![Formulário de novo usuário](capturas/a05-adicionar-usuario.png)

**Etapa 2. Completar os dados e dar as permissões**

1. Em **Informações pessoais**, preencha nome, sobrenome e e-mail.
2. Em **Permissões**, deixe **Ativo** marcado.
3. Marque **Membro da equipe**. É esse campo que permite entrar no painel para moderar os pontos (seção [1.9](#19-moderar-os-pontos-enviados)). Sem ele, a conta serviria apenas para as rotas de moderação da API.
4. Deixe **Status de superusuário** desmarcado. Só o administrador principal deve ter acesso total.
5. Em **Grupos**, selecione **moderadores** na caixa da esquerda e clique na seta para a direita.
6. Role até o fim da página e clique em **Salvar**.

![Permissões do usuário com o grupo moderadores escolhido](capturas/a06-permissoes-usuario.png)

Entregue a senha temporária pessoalmente ou por um canal privado e peça que a pessoa a troque no primeiro acesso, como na seção 1.5.

## 1.8 Gerenciar usuários existentes

Clique em **Usuários** no painel inicial para ver todas as contas. A coluna **Membro da equipe** mostra quem pode entrar no painel.

![Lista de usuários cadastrados](capturas/a07-lista-usuarios.png)

| Tarefa | Como fazer |
|---|---|
| Procurar alguém | Digite parte do nome, usuário ou e-mail na caixa de busca e clique em **Pesquisar**. |
| Filtrar a lista | Use os filtros da direita, como **Por membro da equipe** ou **Por grupos**. |
| Editar dados ou grupos | Clique no nome do usuário, altere e clique em **Salvar**. |
| Redefinir a senha de alguém | Abra o usuário e clique em **Redefinir senha**, logo abaixo do campo de senha. |
| Bloquear o acesso | Abra o usuário, desmarque **Ativo** e salve. |

> **Prefira desativar a excluir.** Cada decisão de moderação guarda quem a tomou. Ao desmarcar **Ativo**, a pessoa perde o acesso e o histórico continua mostrando o nome dela. Se a conta for excluída, esse vínculo é apagado dos registros.

## 1.9 Moderar os pontos enviados

Cada ponto enviado pela população entra como **pendente** e só aparece no mapa depois de aprovado. A moderação é feita no bloco **Mapeamento › Registros**.

> Prefere uma tela mais simples? A mesma moderação está disponível na **Área da equipe no site** (seção [1.12](#112-área-da-equipe-no-site)).

**Abrir a fila**

1. No painel inicial, clique em **Registros**, no bloco **Mapeamento**.
2. Para ver só os pendentes, use o filtro de status, à direita, e escolha **Pendente**.
3. A lista mostra, de cada ponto, o nome ou ponto de referência, a categoria, o status, o município e a data de envio. Use a caixa de busca para procurar por texto.

**Conferir um ponto antes de decidir**

Clique no registro para abri-lo. Confira a descrição, a localização no mapa e, principalmente, as **fotos**, que aparecem como miniaturas. As fotos ficam públicas junto com o ponto aprovado, então confira cada uma antes de aprovar. O **histórico de moderação** fica no fim da página. Os campos de moderação (status, quem moderou, motivo) são somente leitura: a decisão é tomada pelas ações abaixo, que registram o histórico.

**Decidir**

Você pode decidir por um ou vários pontos de uma vez: na lista, marque as caixas à esquerda, escolha a ação no menu **Ação**, no alto, e clique em **Ir**.

| Ação | O que faz |
|---|---|
| **Aprovar os registros selecionados** | Publica o ponto no mapa imediatamente. |
| **Rejeitar (pede o motivo)** | Abre uma tela pedindo o motivo, que fica guardado no histórico. O ponto não aparece no mapa. |
| **Reabrir (volta à fila e sai do mapa)** | Devolve o ponto para "pendente" e o retira do mapa, se estava aprovado. |

> Os pontos nunca são apagados pela moderação. Rejeitar preserva o registro e o motivo, para manter o histórico.

**Remover uma foto imprópria**

Abra o registro, localize a foto na seção **Fotos dos registros**, marque a caixa **Excluir?** ao lado dela e clique em **Salvar**. Para só corrigir a legenda, altere o campo **Legenda** e salve.

## 1.10 Corrigir um registro pelo painel

Às vezes o conteúdo precisa de um ajuste antes de aprovar — um ponto de referência mal escrito, a categoria errada ou a localização um pouco deslocada.

1. Abra o registro na lista de **Registros**.
2. Altere os campos de conteúdo: categoria, ponto de referência, descrição e os campos específicos da categoria. Para mover o ponto, arraste o marcador no mapa do campo **Localização**.
3. Clique em **Salvar**.

As regras são as mesmas do envio público: a categoria define quais campos valem (campos de cemitério não convivem com campos de parque), e a localização precisa estar dentro de Corrente ou dos municípios vizinhos. Se algo estiver incompatível, o painel mostra o erro e não salva.

## 1.11 Gerar relatórios para a Prefeitura

Os relatórios consideram **apenas pontos aprovados**. Estando logado no painel, abra os endereços abaixo em uma nova aba do mesmo navegador:

| Relatório | Endereço |
|---|---|
| Estatísticas (totais por categoria, situação e município) | `http://localhost:8000/api/v1/relatorios/estatisticas/` |
| Planilha CSV dos registros | `http://localhost:8000/api/v1/relatorios/registros.csv` |
| Relatório consolidado em PDF | `http://localhost:8000/api/v1/relatorios/consolidado.pdf` |

**Filtrar.** Acrescente os filtros ao fim do endereço, começando com `?` e separando vários com `&`:

- `categoria=CEMITERIO` ou `categoria=PARQUE_VAQUEJADA`
- `municipio=2202901` (código IBGE; Corrente é `2202901`). Separe vários por vírgula.
- `de=AAAA-MM-DD` e `ate=AAAA-MM-DD` para um período.

Exemplo — cemitérios de Corrente aprovados em 2026, em CSV:

```text
http://localhost:8000/api/v1/relatorios/registros.csv?categoria=CEMITERIO&municipio=2202901&de=2026-01-01&ate=2026-12-31
```

Sem o filtro `municipio`, o relatório inclui Corrente e todos os vizinhos. Esses endereços exigem um moderador logado; uma pessoa sem acesso recebe erro.

## 1.12 Área da equipe no site

Além do painel do Django, a equipe pode moderar e consultar relatórios por uma página própria no site, com uma interface mais simples. As duas formas usam os mesmos dados; use a que preferir.

**Entrar**

1. Abra `http://localhost:5173/moderacao` (ou clique em **Área da equipe**, no painel do mapa público).
2. Informe o usuário e a senha de um moderador ou do administrador e clique em **Entrar**.
3. Para sair, use **Sair**, no topo. O link **Ver o mapa** volta à página pública.

A conta precisa ser **Membro da equipe** e estar no grupo `moderadores`, as mesmas condições do painel (seções [1.6](#16-conferir-o-grupo-moderadores) e [1.7](#17-cadastrar-um-moderador)).

**Aba "Fila de moderação"**

- Filtre por **status** (Pendentes, Aprovados, Rejeitados ou Todos), **categoria**, **município** e por **busca** de texto.
- Clique em um ponto da lista para abri-lo à direita: mapa com a localização, todos os dados e as fotos.
- Use os botões **Aprovar**, **Rejeitar** (abre um campo para o motivo) ou **Reabrir**. A decisão vale na hora e também aparece no painel do Django.

**Aba "Relatórios"**

- Filtre por categoria, município e período (**De** / **Até**).
- A tela mostra o total de pontos aprovados, os totais por categoria, a situação de cemitérios e parques e uma tabela por município.
- Os botões **Baixar planilha (CSV)** e **Baixar relatório (PDF)** geram os arquivos com os filtros escolhidos.

Assim como no painel, os relatórios consideram apenas pontos aprovados.

## 1.13 Encerrar a sessão

Clique em **Encerrar sessão** no topo do painel. Faça isso sempre que usar um computador compartilhado.

![Confirmação de sessão encerrada](capturas/a08-sair.png)

## 1.14 O que ainda está em desenvolvimento

O mapa, o envio público, a moderação (pelo painel e pela área do site) e os relatórios já funcionam. Ainda estão previstos, mas não prontos:

| Item | Situação | Observação |
|---|---|---|
| **Gráficos nos relatórios** | A área da equipe mostra totais e tabelas, e exporta CSV e PDF; ainda não há gráficos. | Seção [1.12](#112-área-da-equipe-no-site). |
| **Marcar duplicatas na rejeição** | A API localiza pontos próximos e permite registrar de qual ponto um é duplicata; no painel, a rejeição guarda só o motivo. | Especificado em [API.md](API.md). |
| **Correção pelo próprio autor** | Quem envia um ponto não pode editá-lo depois; a correção é feita pela moderação. | Ver Perguntas frequentes. |

---

# Parte 2. Usuários

Qualquer pessoa pode consultar o mapa e sugerir novos pontos, sem criar conta. Cada sugestão passa pela equipe de moderação antes de aparecer para o público.

> As telas desta parte usam **dados fictícios**, apenas para demonstração.

## 2.1 Abrir o mapa

Acesse `http://localhost:5173` pelo navegador do computador ou do celular. A tela mostra o painel lateral à esquerda e o mapa de Corrente à direita.

![Tela inicial do GeoCorrente](capturas/01-tela-inicial.png)

O painel tem três blocos:

1. **Mostrar no mapa:** as categorias e quantos pontos aprovados existem em cada uma.
2. **Contribua com um ponto:** instruções e o botão **Usar minha localização**.
3. **Mensagens:** avisos como "Ainda não há pontos aprovados."

## 2.2 Navegar no mapa

| Ação | No computador | No celular |
|---|---|---|
| Aproximar | Botão **+** ou rodinha do mouse para frente | Afaste dois dedos na tela |
| Afastar | Botão **−** ou rodinha do mouse para trás | Junte dois dedos na tela |
| Mover | Clique, segure e arraste | Arraste com um dedo |

O mapa cobre Corrente, Cristalândia do Piauí, Parnaguá, Riacho Frio, São Gonçalo do Gurguéia, Sebastião Barros e Formosa do Rio Preto (BA).

## 2.3 Filtrar por categoria

Cada categoria tem um símbolo próprio:

| Símbolo | Categoria |
|---|---|
| Quadrado roxo com cruz (✝) | Cemitério |
| Círculo laranja com a letra **U** | Parque de vaquejada |

Para esconder uma categoria, desmarque a caixa ao lado do nome dela em **Mostrar no mapa**. Marque de novo para que os pontos voltem. O número à direita mostra o total de pontos aprovados de cada categoria.

![Mapa com cemitérios e parques de vaquejada](capturas/02-mapa-com-pontos.png)

## 2.4 Ver os detalhes de um ponto

1. Clique ou toque em um símbolo no mapa.
2. Uma janela mostra a categoria, o nome ou ponto de referência, a descrição e as informações específicas.
3. Para fechar, clique no **×** ou em outra área do mapa.

![Detalhes de um parque de vaquejada](capturas/03-detalhes-do-ponto.png)

**Exemplo.** No parque da imagem, a janela informa que ele está **Ativo**, comporta cerca de **1.200 pessoas** e tem **arquibancada, currais e banheiros**. Para cemitérios, a janela mostra a **área estimada** e se o local **ainda está em uso**. Quando houver fotos aprovadas, elas aparecem no fim da janela.

## 2.5 Cadastrar um cemitério

1. Aproxime o mapa até enxergar bem o local.
2. Clique no ponto exato do cemitério. Um marcador azul com **+** aparece, e o painel passa a mostrar o formulário **Novo registro** com as coordenadas.
3. Se errou o lugar, basta clicar em outro ponto do mapa. As coordenadas são atualizadas.
4. Em **Categoria**, mantenha **Cemitério**.
5. Preencha **Ponto de referência**. Exemplo: "Estrada para o povoado Vereda, depois da ponte".
6. Preencha **Descrição e observações ambientais**. Exemplo: "Local próximo a curso d'água, sem coleta de resíduos".
7. Se souber, informe a **Área estimada em m²**. Exemplo: `800`.
8. Em **Ainda está em uso?**, escolha **Sim**, **Não** ou **Não sei informar**.
9. Se tiver fotos, clique em **Escolher arquivos** e selecione até 5 imagens.
10. Clique em **Enviar para análise**.

![Formulário preenchido para um cemitério](capturas/04-cadastro-cemiterio.png)

Campos obrigatórios: **Ponto de referência** e **Descrição**. Os demais são opcionais.

## 2.6 Cadastrar um parque de vaquejada

1. Clique no local do parque no mapa.
2. Em **Categoria**, escolha **Parque de vaquejada**. Os campos de cemitério somem e aparecem os campos do parque.
3. Preencha **Ponto de referência** e **Descrição**. Exemplo de descrição: "Ruído em dias de evento e resíduos sem destinação definida".
4. Preencha os campos opcionais que souber:
   - **Nome do parque**. Exemplo: "Parque de exemplo".
   - **Funcionamento**: **Ativo**, **Inativo** ou **Não sei informar**.
   - **Capacidade estimada de público**. Exemplo: `1200`.
   - **Estrutura disponível**. Exemplo: "Arquibancada, currais e banheiros".
5. Anexe fotos, se tiver.
6. Clique em **Enviar para análise**.

![Formulário preenchido para um parque de vaquejada](capturas/05-cadastro-parque-vaquejada.png)

**Regras para fotos**

- Até 5 fotos por registro.
- Formatos JPG, PNG ou WebP, com no máximo 5 MB cada.
- Não fotografe pessoas nem nomes em túmulos.

## 2.7 Usar a localização do celular

Quando você estiver no próprio local, o celular pode marcar o ponto automaticamente.

1. Abra o GeoCorrente no navegador do celular. O mapa aparece no alto e o painel logo abaixo.
2. Toque em **Usar minha localização**.
3. Quando o navegador perguntar, toque em **Permitir**.
4. O mapa se aproxima da sua posição e o formulário **Novo registro** é aberto.
5. Preencha os campos como nas seções 2.5 ou 2.6 e envie.

![GeoCorrente aberto no celular](capturas/06-celular.png)

Para mais precisão, ative o GPS e fique ao ar livre. Se a localização não for obtida, toque no mapa para marcar o ponto manualmente.

## 2.8 Mensagens do sistema

| Mensagem | O que significa | O que fazer |
|---|---|---|
| Registro enviado. Ele aparecerá no mapa depois da análise da equipe. | O envio deu certo. | Nada. O ponto aparece depois de aprovado. |
| A coordenada está fora de Corrente (PI) e dos municípios vizinhos. | O ponto marcado fica fora da área atendida. | Clique em um local dentro dos municípios aceitos. |
| Revise os campos destacados. | Algum campo tem problema. | Corrija os campos com texto em vermelho. |
| Selecione no máximo 5 fotos. / Cada foto deve ter no máximo 5 MB. | Fotos acima do limite. | Escolha menos fotos ou imagens menores. |
| Sem conexão com o servidor. Tente novamente. | Falha de internet ou servidor fora do ar. | Verifique a conexão e envie de novo. |
| Não foi possível carregar os pontos do mapa. | O mapa não conseguiu buscar os pontos. | Clique em **Tentar novamente**. |
| Não foi possível obter sua localização. | O GPS foi negado ou não respondeu. | Permita a localização ou marque o ponto no mapa. |

---

# Perguntas frequentes

**Preciso criar uma conta para enviar um ponto?**
Não. O envio é aberto ao público. Existe apenas um limite de envios por conexão para evitar abusos.

**Por que meu ponto ainda não aparece no mapa?**
Todo envio entra como pendente. Ele só aparece depois que um moderador confere as informações e as fotos.

**Posso corrigir um ponto que já enviei?**
Ainda não há essa opção para o público. Envie um novo registro explicando a correção na descrição, e a moderação tratará o anterior como duplicata.

**Sou da equipe: onde aprovo os pontos enviados?**
No painel administrativo, em **Mapeamento › Registros**. Marque o ponto, escolha a ação **Aprovar os registros selecionados** e clique em **Ir**. O passo a passo completo está na seção [1.9](#19-moderar-os-pontos-enviados). Se você entra no painel mas não vê a seção **Registros**, sua conta precisa ser **Membro da equipe** e estar no grupo `moderadores` (seções [1.6](#16-conferir-o-grupo-moderadores) e [1.7](#17-cadastrar-um-moderador)).

**Esqueci a senha do painel administrativo. E agora?**
Peça a alguém com acesso ao servidor para executar `docker compose exec backend python manage.py changepassword <usuário>`.

**Quem pode ver os dados enviados?**
Apenas pontos aprovados ficam públicos no mapa. Dados de moderação, como motivo de rejeição e quem aprovou, nunca são exibidos ao público.
