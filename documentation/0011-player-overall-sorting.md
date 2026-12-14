# 0011 — Ordenação de jogadores por média

## Contexto e objetivo
A lista atualmente é carregada por nome e permite busca e filtro de status. Incluir ordenação para identificar jogadores com médias maiores ou menores.

## Escopo e critérios de aceitação
- Adicionar seletor junto aos filtros: ordem original por nome, maior média primeiro e menor média primeiro.
- Combinar ordenação com busca por nome/apelido e filtro Todos/Ativos/Inativos; manter estado vazio e ações dos cartões.
- Ordenar pela média exibida no cartão, com desempate pela ordem original por nome. Preservar cálculo de média, cartões, rotas e persistência.
- A ordenação inicial permanece por nome; funcionamento em desktop e celular.

## Fora do escopo
Alterar notas, cálculo do overall, regras, banco, API ou dependências.

## Estratégia de testes
Verificar ordenação crescente e decrescente, empate e combinação de filtros, além da suíte pytest; conferir interação em navegador quando disponível.

## Decisão técnica
Ordenação local dos cartões já carregados, sem novas chamadas ao servidor. Usar a mesma precisão de uma casa decimal mostrada na interface para evitar ordem aparentemente incorreta em valores iguais.

## Resultado
Aguardando aprovação.

Implementado seletor por nome e média, com desempate pela ordem original e filtros combinados. Ajustado o ícone de adição conforme solicitado. Testes: pytest 70 aprovados; execução isolada do JavaScript verificou ordenação, empate e filtros. Validação visual em navegador pendente.
