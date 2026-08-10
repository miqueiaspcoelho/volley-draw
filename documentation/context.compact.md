# Volley Draw - Contexto Compacto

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
