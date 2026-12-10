# Deploy no Render

## Web Service

1. No Render, crie um novo Web Service a partir do repositorio.
2. Selecione runtime Docker.
3. Use o Dockerfile em `./Dockerfile`.
4. Nao crie PostgreSQL no Render; use o Neon ja configurado.
5. Configure health check em `/health`.

## Variaveis

Obrigatorias no Render:

- `APP_ENV=production`
- `DEBUG=false`
- `DATABASE_URL`: URL do Neon.
- `SECRET_KEY`: segredo forte da sessao.
- `DRAW_API_URL=https://apiteams-q4s3.onrender.com`
- `DRAW_API_TIMEOUT=20`
- `LOG_LEVEL=INFO`
- `SESSION_COOKIE_SECURE=true`
- `ROOM_API_URL=https://apiteams-q4s3.onrender.com` e `ROOM_API_TIMEOUT=45` para salas.
- `ROOM_TOKEN_ENCRYPTION_KEY`: chave Fernet estável, necessária para criar e gerenciar salas.

Gere a chave uma única vez no ambiente virtual com `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. Configure o resultado como segredo no ambiente ou no painel Render, preservando uma cópia segura. Não versione a chave nem a gere na inicialização. Trocar ou perder a chave impede descriptografar os tokens já armazenados; a rotação requer migração controlada desses tokens. Para Compose local, exporte a variável ou configure-a em arquivo `.env` não versionado antes de iniciar.

Gere `SECRET_KEY` com valor aleatorio forte e configure somente no painel do Render. Nao versionar esse valor.

## Neon

Use a connection string do Neon em `DATABASE_URL`. A aplicacao normaliza `postgresql://` para `postgresql+psycopg://`.

## Primeiro deploy

1. Confirme que as migracoes ja foram aplicadas no Neon.
2. Acione o deploy pelo Render.
3. Valide os logs do build e da inicializacao.
4. Acesse `/health` e confirme HTTP 200.
5. Crie o primeiro usuario no ambiente de producao com `python -m app.cli.users create ...` usando shell/job apropriado do provedor.

## Migracoes futuras

Nao rodam automaticamente no `CMD` do container. Execute `alembic upgrade head` manualmente antes de publicar versoes que dependam de novas migracoes.

Para a feature 0001, a revisão `20261210_0003` adiciona modo, jogos e `championship_rooms`; ela não altera a tabela externa `rooms`. A autogeração Alembic também ignora essa tabela externa. Após autorização e backup, configure `DATABASE_DIRECT_URL` com a conexão direta Neon no ambiente e execute `alembic heads`, `alembic current`, `alembic upgrade head` e novamente `alembic upgrade head`. Não registre URLs ou credenciais em logs. O downgrade remove dados locais de campeonato e vínculos e exige avaliação prévia; salas remotas não são removidas.

## Validação manual do campeonato

1. Verifique que um encontro antigo permanece casual; crie outro no modo campeonato, marque presenças e sorteie pelo menos dois times.
2. Registre, corrija e exclua resultados; confira classificação e bloqueio de novo sorteio enquanto houver jogos.
3. Crie uma sala, copie o código e consulte os dados publicados. Confira a classificação e os jogos, recarregue a página e confira o vínculo.
4. Registre e corrija resultados e confira a atualização automática. Simule indisponibilidade da API: o resultado local deve permanecer salvo e indicar publicação pendente; restabeleça e use Republicar.
5. Confirme o encerramento e a consulta da sala encerrada; confira os estados e a responsividade no celular. Não exponha o token ao inspecionar a interface ou logs.

Envios ocorrem em segundo plano. Se o processo parar ou houver falha, use Republicar para retomar a versão pendente. Uma resposta perdida na criação pode gerar sala órfã: uma nova tentativa cria outra sala e a anterior expira conforme a API. Um conflito de versão é conciliado por consulta pública e exige republicação manual. A chave deve permanecer a mesma entre reinicializações e deploys.

## Rollback

Use rollback para uma versao anterior pelo painel do Render. Se houver migracao incompatibilizante, valide plano manual de downgrade antes de reverter codigo.

## Limitacoes do plano gratuito

O servico pode dormir por inatividade, ter cold start e recursos limitados. O banco de producao permanece no Neon.
