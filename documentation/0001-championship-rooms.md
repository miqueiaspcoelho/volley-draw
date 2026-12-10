# Especificação 0001 — Salas de campeonato

Status: implementada; pendentes validação manual e teste em PostgreSQL isolado.

## Contexto e objetivo

O encontro atual (`Match`) registra presença e sorteios, mas não jogos entre times, placares ou classificação. Permitir organizar campeonato no encontro e publicar seu estado pela API externa, preservando o modo casual.

## Escopo e requisitos

1. Escolher modo casual ou campeonato ao criar o encontro; encontros existentes permanecem casuais. Reutilizar os times do sorteio como participantes.
2. No campeonato, registrar jogos entre dois times distintos e placares inteiros não negativos, corrigir ou excluir resultados e consultar classificação calculada dos jogos finalizados. Proposta: proibir empates; três pontos por vitória e zero por derrota; ordenar por pontos, saldo, pontos marcados e nome do time, nessa ordem, para desempate determinístico.
3. Preservar identidade visual, navegação e responsividade; incluir apenas controles para jogos, classificação e sala. Não implementar grupos, eliminatórias ou painel público.
4. Criar, consultar, publicar e encerrar sala exclusivamente pelos quatro endpoints externos indicados. Mostrar código, estado, última publicação, dados publicados e ações de republicação e encerramento confirmado. O token pertence somente ao backend e nunca deve aparecer em respostas, interface ou logs.
5. Persistir vínculo, estado de sincronização e informações necessárias à recuperação após reinício. Proteger o token em repouso com chave de configuração exclusiva, sem registrá-lo em arquivos versionados; definir formato e estratégia de rotação após verificar dependências e contrato.
6. Após alterações relevantes confirmadas localmente, publicar o snapshot mais recente, com versões crescentes e idempotência segundo o contrato externo. Falhas ou lentidão externa não revertem dados oficiais; sinalizar pendência e permitir republicação. Serializar publicações por sala e tratar resposta perdida e concorrência sem sobrescrever versão mais recente; solução final depende das garantias da API.
7. Usar configuração por ambiente e manter a conexão Neon existente. Não consultar nem alterar diretamente a tabela externa `rooms`; proteger a autogeração Alembic contra remoção de tabelas externas.

## Critérios de aceitação e testes

- Encontros existentes e casuais preservam o comportamento atual.
- Classificação inclui posição, time, jogos, vitórias, derrotas, pontos marcados e sofridos, saldo e pontuação; reflete inclusão, correção e exclusão.
- Vínculo sobrevive a recarga e reinício; operações respeitam o contrato externo e seus estados, inclusive expiração.
- Publicações automáticas e manuais respeitam versões, idempotência, concorrência e recuperação de falhas, sem perda de dados locais ou exposição do token.
- Testes de comportamento, HTTP simulado e regressão cobrem os fluxos acima, indisponibilidade e segurança; validar PostgreSQL quando disponível e executar `pytest`.

## Decisões e pendências

- Contrato confirmado no código local da API `apiTimes/models/room_model.py` e nas regras fornecidas: objetos de time têm `id`, `name`, `players`; jogos têm `id`, `team_ids`, `status`, `result.scores`; classificação tem `team_id`, `position`, `points`. Schemas permitem campos JSON adicionais.
- Bloquear novo sorteio enquanto houver jogos registrados.
- Criação da sala com resposta perdida pode produzir sala órfã; a recuperação depende da idempotência oferecida pela API.
- Proteger o token com Fernet e chave estável `ROOM_TOKEN_ENCRYPTION_KEY`; perda ou troca não coordenada pode impedir a gestão das salas existentes. Não gerar chave na inicialização.
- API usa Bearer para atualização e encerramento, versões crescentes e repetição idêntica idempotente; GET retorna 404 após expiração e encerramento mantém consulta por 24 horas. Limites informados: 262144 bytes por snapshot, 120 leituras e 20 escritas por IP/minuto/processo; validade ativa padrão 168 horas.
- Nenhuma alteração remota de banco será executada sem autorização específica.

## Fora do escopo

Alterações da API externa ou Android, novo frontend ou layout, acesso direto a `rooms`, WebSockets, Redis, filas externas e modalidades avançadas.

## Resultado da implementação

Implementados modo campeonato, jogos e classificação, integração das quatro operações de salas, token Fernet, vínculo e snapshots pendentes persistidos, envio em segundo plano e controles na tela existente. Alterações locais são confirmadas antes do envio. Um lease no banco coordena workers, sem transações abertas durante HTTP; versões e snapshot reservado permanecem persistidos após falha e o reenvio idêntico é idempotente. Em conflito 409, consulta-se a versão pública e a republicação manual usa uma versão superior. Depois de reinício ou falha, pendências exigem republicação manual. Criação interrompida pode deixar sala órfã, pois o token é retornado somente uma vez; nova tentativa é explícita.

Validação: `pytest -q` com 63 testes aprovados (um aviso de descontinuação do TestClient), uma Alembic head e geração SQL offline. A migração foi aplicada ao Neon com autorização, e `alembic current` confirmou `20261210_0003`; o health check local retornou 200. Concorrência em PostgreSQL isolado, interface real e API publicada ainda requerem validação. Docker não está disponível neste ambiente; deploy não realizado. Consulte `documentation/deploy.md` para configuração e chave.
