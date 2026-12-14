# 0005 — Cartões e busca de jogadores

## Problema e comportamento atual
A lista de jogadores é uma tabela larga, com notas abreviadas e rolagem horizontal em telas pequenas. Não existe busca na página.

## Comportamento esperado e requisitos
- Substituir a tabela por cartões responsivos com identidade visual esportiva adulta.
- Exibir nome, apelido, média, status e ações existentes de editar e ativar/desativar.
- Exibir gráfico radar com as cinco habilidades existentes (saque, recepção, levantamento, ataque e bloqueio), em escala de 0 a 5. Como há cinco habilidades, o gráfico terá cinco eixos; não inventar uma sexta nota.
- Mostrar em cada cartão os nomes e valores numéricos das cinco habilidades, sempre visíveis e legíveis independentemente do gráfico.
- Adicionar busca por nome ou apelido, sem diferenciar maiúsculas e acentos, com mensagem quando não houver resultados.
- Preservar cadastro, importação, edição, status, regras e contratos atuais.

## Aceitação
Busca filtra os jogadores corretamente; valores numéricos e gráfico refletem as notas cadastradas; cartões funcionam em desktop e celular; ações e estados vazios continuam acessíveis; a suíte existente e testes relevantes passam.

## Fora do escopo
Alterar cálculo de média, habilidades, persistência, API, dependências ou demais telas.

## Estratégia de testes
Cobrir conteúdo, valores e ações dos cartões e busca; executar pytest. Conferir visualmente desktop e celular quando possível.

## Resultado
Aguardando aprovação.

Implementado: cartões com radar de cinco eixos, valores em texto, busca local e ações existentes. pytest: 68 aprovados. Validação visual e execução interativa da busca em navegador não realizadas.
