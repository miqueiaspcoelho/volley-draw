# Volley Draw - Contexto Compacto

## Demanda atual — salas de campeonato

- Implementados modo, jogos, classificação, salas, Fernet e sincronização em segundo plano com lease persistido e reenvio do snapshot reservado. Reenvio pendente após reinício é manual; POST com resposta perdida pode deixar sala órfã.
- Migration `20261210_0003` aplicada ao Neon com autorização e confirmada por `alembic current`. Suíte: 63 testes passaram, um aviso do TestClient; health check local retornou 200. Docker indisponível; pendentes testes de concorrência no PostgreSQL isolado, API real e validação manual responsiva.

- Proposta numerada: `documentation/0001-championship-rooms.md`; análise e plano nos documentos correspondentes.
- Especificação e plano aprovados; implementar as regras complementares do usuário.
- Times estão no JSON do sorteio; jogos, placares e classificação foram implementados localmente.
- Schemas confirmados no código local `apiTimes/models/room_model.py`; API usa Bearer e PUT idempotente por versão/conteúdo. Não acessar diretamente a tabela externa `rooms`.
- Nenhuma mudança no banco remoto sem autorização. Empates proibidos; desempate por saldo, pontos marcados e nome; bloquear novo sorteio com jogos; Fernet via `ROOM_TOKEN_ENCRYPTION_KEY`.

## Proposito

Aplicacao web responsiva para substituir planilha no cadastro de jogadores, organizacao de partidas e sorteio equilibrado de times de volei.

## Stack

Python, FastAPI, Jinja2, HTMX, Tailwind CSS, PostgreSQL, SQLAlchemy, Alembic, HTTPX, Pytest e Docker Compose.

## Escopo Atual

MVP com jogadores, notas dos cinco fundamentos, media geral, partidas, presencas, integracao com API externa de sorteio, persistencia do resultado, texto para WhatsApp e historico.

## Entidades Principais

- Jogador.
- Partida.
- Presenca.
- Sorteio.

## Regras Fundamentais

- Notas de 0 a 5 com uma casa decimal.
- Media geral = media aritmetica de saque, recepcao, levantamento, ataque e bloqueio.
- Jogadores inativos nao aparecem por padrao na selecao de presenca.
- Historico deve preservar resultado de sorteios.

## Integracao Externa

API publica de sorteio: `https://apiteams-q4s3.onrender.com/api/doc`.

No MVP, consumir a API sem alterar seu contrato. Risco principal: API trabalha com nome/habilidades e nao com id interno. Usar nomes unicos inicialmente e avaliar evolucao futura com `player_id` ou `reference` opcional.

## Decisoes Confirmadas

- Nao reimplementar o algoritmo de sorteio inicialmente.
- Nao criar funcionalidades fora do MVP.
- Seguir desenvolvimento spec-driven por etapas autorizadas.
- Criar documentacao antes de codigo de producao.

## Restricoes

- Nao implementar etapas futuras sem autorizacao explicita.
- Sem alterar a API externa.
- Sem commits sem ordem expressa.

## Etapa Atual

Etapa 18 - Filtro de Presencas na Partida concluida em 2026-08-04.

Implementado:

- `force_together` e `force_apart` na tela de detalhe da partida agora devem usar checkboxes com o mesmo `name` por grupo.
- Motivo: o multiselect nativo removia a selecao anterior em cliques simples, enviando grupos incompletos para a API.
- Os blocos dos criterios avancados sao sincronizados no frontend por `ceil(presentes / players_per_team)`; blocos ocultos ficam com inputs desabilitados.
- Backend nao precisa mudar: `_advanced_groups` ja le multiplos valores urlencoded por campo.
- Implementado: cabecalho de partida com badges, card de sorteio refinado, criterios em chips selecionaveis, resultado mais escaneavel, WhatsApp e lista de presentes com estados visuais melhores.
- Etapa 17 foi puramente visual em templates de jogadores, sem alterar rotas, actions, names, validacoes, banco ou regras.
- Implementado: cabecalho com contador, importacao CSV refinada, formulario em card, badges de notas/media/status e acoes mais claras.
- Implementado filtro local por nome na lista de presencas da tela de partida, case insensitive e sem mudar rota/formularios de presenca.
- Correcao: filtro usa apenas `player.name`, normaliza maiusculas/minusculas e acentos, e reinicializa apos `htmx:afterSwap`.
- Testes passaram: focados `tests/test_draws.py tests/test_matches.py` e suite completa.

## Proximo Passo

Validar manualmente no navegador o filtro de presencas com muitos jogadores cadastrados.







## Etapa Atual

Etapa 19 - Presenca em Massa na Partida implementada em 2026-08-10.

Implementado:

- `app/services/matches.py`: `set_all_attendance` marca todos os jogadores ativos e remove todas as presencas quando `present=false`.
- `app/routers/match_pages.py`: endpoint `POST /partidas/{match_id}/presencas/todos`.
- `app/templates/matches/detail.html`: botao alterna entre `Marcar todos` e `Desmarcar todos` conforme todos os ativos estejam presentes, apenas quando nao ha sorteio salvo.
- `tests/test_matches.py`: testes de servico, fluxo HTML e bloqueio em partida ja sorteada.

Pendencia:

- Testes passaram: `pytest tests/test_matches.py` e `pytest`.
- Validacao manual na tela de partida ainda nao executada.

## Modernização visual
Objetivo: identidade esportiva adulta e consistente em todas as telas. Proposta: azul-marinho, neutros claros e terracota; nível 2, sem mudanças funcionais. Referência: `documentation/0004-visual-modernization.md`; templates em `app/templates`. Próximo passo: aguardar aprovação explícita antes de implementar.

Implementação visual aplicada; pytest: 67 aprovados. Pendente: conferência visual em desktop e celular e identificação da issue para commit.

## Cartões e busca de jogadores
Objetivo: lista em cartões esportivos com radar de cinco habilidades, notas numéricas visíveis e busca por nome/apelido. Referência: `documentation/0005-player-cards.md`. Próximo passo: aguardar aprovação explícita.

Cartões e busca implementados; pytest: 68 aprovados. Pendentes: validação visual e interativa em navegador e identificação da issue para commit.

## Issue 0006.2026 — Legendas do radar
Adicionados os nomes das cinco habilidades junto aos respectivos eixos do gráfico. Mantidos os cartões e as notas numéricas; a área interna do SVG foi ajustada para acomodar as legendas. Testes: 68 aprovados. Validação visual em navegador não realizada.

## Issue 0007.2026 — Legendas do gráfico
Gráfico usa iniciais e recupera escala; nomes das habilidades mostram as iniciais ao lado dos valores. Testes: 68 aprovados. Validação visual em navegador pendente.

## Organização da página de jogadores
Elenco como conteúdo principal; cadastro e importação em painéis abertos por ação, com edição e erros visíveis. Preservar cartões. Referência: `documentation/0008-player-page-organization.md`. Próximo passo: aprovação.

Complemento: filtro Todos/Ativos/Inativos combinado com busca; aguardando aprovação do conjunto.

Implementado e testado: 70 testes aprovados. Pendente conferência interativa em navegador, inclusive filtro combinado e HTMX.

## Issue 0009.2026 — Ações de jogadores
A edição agora navega diretamente ao formulário aberto por âncora, evitando a substituição da página inteira pelo HTMX. Cadastro ocupa a largura disponível com ícone de adição; importação fica no canto superior com ícone e painel próprio. Testes: 70 aprovados. A posição de rolagem e a aparência ainda dependem de validação no navegador.

## Issue 0010.2026 — Rolagem ao alterar status
A ação de ativar/desativar usa envio convencional e retorna ao cartão do jogador por âncora, evitando substituir o body via HTMX. Testes: 70 aprovados, incluindo redirecionamento e ambos os estados. Pendente validar a posição de rolagem no navegador.

## Ordenação de jogadores
Proposta: ordenar por nome, maior média ou menor média, combinando busca e status. Referência: `documentation/0011-player-overall-sorting.md`; aguarda aprovação.

Ordenação e ajuste do ícone implementados; pytest: 70 aprovados; ordenação e filtros exercitados em JavaScript isolado. Pendente validação visual em navegador.

## Issue 0012.2026 — Acentos na ordenação
Corrigidos os rótulos Maior média e Menor média no template UTF-8; teste verifica os textos renderizados. pytest: 70 aprovados. Conferência visual em navegador não realizada.

## Issue 0013.2026 — Filtros e rolagem ao salvar
Ordenação atualiza a grade em uma única operação com os mesmos cartões; filtro e ordenação combinados foram exercitados em JavaScript isolado, sem duplicação de elementos. Hipótese: a movimentação sucessiva dos cartões contribuía para a duplicação visual; não reproduzida em navegador. Cadastro e edição usam envio convencional, evitando substituição do body via HTMX após salvar. pytest: 70 aprovados. Pendente validação visual e de rolagem no navegador.

## Favicon e modo escuro
Proposta: favicon de vôlei, alternância acessível, preferência do sistema e escolha persistente, tema escuro nas telas e estados. Referência: `documentation/0014-favicon-dark-mode.md`; aguarda aprovação.

Favicon e modo escuro implementados; 70 testes aprovados, lógica de preferência e combinações principais de contraste verificadas. Pendente inspeção visual das telas e estados em navegador.

## Issue 0015.2026 — Contraste nas partidas
As listas de partidas e hist?rico usam fundo escuro ao passar o mouse no tema escuro. Contraste calculado: 7,31:1 para texto principal e 5,45:1 para texto secundário. pytest: 70 aprovados. Pendente conferência visual em navegador.

## Tela inicial e identidade
Proposta: destaque inspirador, símbolo SVG de vôlei e acessos existentes valorizados, com compatibilidade claro/escuro. Referência: `documentation/0016-home-identity.md`; aguardando aprovação.

Complemento: aplicar a mesma identidade na tela de login preservando autenticação e mensagens. Aguardando aprovação do conjunto.

Tela inicial e login atualizados; 70 testes aprovados. Pendente inspeção visual em navegador, nos dois temas e em desktop/celular.

## Issue 0017.2026 — Ícones da tela inicial
Substituídas as setas por ícones SVG de pessoa, placar e histórico, preservando links e layout. pytest: 70 aprovados. Conferência visual em navegador pendente.

## Ajuste visual do login
Área principal considera a altura disponível após o controle de tema; conteúdo é compacto em telas pequenas e símbolo compartilhado foi redesenhado. pytest: 70 aprovados. Pendente conferir proporções e rolagem em dispositivos reais; alturas extremas ou zoom podem exigir rolagem para manter formulário acessível. Aguardando identificador da issue para commit.

## Issue 0018.2026 — Dimensões da tela inicial
Tela inicial ocupa largura disponível e considera altura do cabeçalho, com composição compacta em celulares. pytest: 70 aprovados. Não validado visualmente em navegador; telas muito baixas ou zoom podem exigir rolagem para preservar conteúdo e acesso.

## Issue 0019.2026 — Símbolo e favicon
Redesenhada a bola do símbolo e do favicon com faixas curvas inspiradas na referência. pytest: 70 aprovados. Pendente conferir a aparência em navegador e no tamanho reduzido da aba. Imagens de referência permanecem não versionadas.

## Issue 0020.2026 — Transições de hover
Transições de destaque ajustadas para 300 ms em elementos com hover, respeitando preferência de movimento reduzido. pytest: 70 aprovados. Fluidez visual não validada em navegador.
