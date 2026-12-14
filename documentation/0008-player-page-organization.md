# 0008 — Organização da página de jogadores

## Problema e comportamento atual
A página apresenta importação e formulário de cadastro permanentemente abertos antes do elenco; os cartões aparecem sem uma área que os reúna visualmente.

## Objetivo e escopo
- Destacar o elenco como conteúdo principal, reunindo busca e cartões em uma seção visualmente delimitada, sem alterar os cartões.
- Oferecer ações separadas “Novo jogador” e “Importar CSV” que abrem seus respectivos painéis na mesma página, inicialmente fechados.
- Na edição ou em erro de validação, manter o formulário pertinente aberto e os dados informados disponíveis; permitir cancelar ou fechar.
- Preservar busca, edição, ativação, importação, rotas, regras e compatibilidade com HTMX; adaptar a organização para telas pequenas e teclado.

## Critérios de aceitação
Ao abrir a página, o elenco fica em evidência e cadastro e importação ficam recolhidos. Cada ação permite acessar e fechar seu painel. Edição e erros permanecem compreensíveis e utilizáveis. Cartões, gráfico e notas não mudam. Fluxos existentes e testes passam.

## Fora do escopo
Alterar cartões, dados, regras de negócio, API ou adicionar dependências.

## Estratégia de testes
Testar abertura inicial, edição, erros e fluxos existentes; executar pytest e, quando possível, verificar desktop, celular e teclado no navegador.

## Decisão técnica
Preferir elementos nativos expansíveis para dispensar dependências; verificar comportamento após respostas HTMX. Importação e cadastro mantêm seus contratos atuais.

## Resultado
Aguardando aprovação.

## Complemento aprovado para análise — filtro de status
Adicionar filtro com as opções Todos, Ativos e Inativos, combinado com a busca por nome ou apelido. O estado inicial mostra todos; quando não houver correspondência, apresentar mensagem clara. Preservar os cartões e as ações existentes. Testar as combinações de busca e status, inclusive ausência de resultados.

Implementado: painéis expansíveis para cadastro e importação, seção do elenco e filtro de status combinado à busca. Testes: 70 aprovados. Não validado em navegador: responsividade, teclado e interação real dos filtros e HTMX.
