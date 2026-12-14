# 0016 — Tela inicial e identidade Volley Draw

## Contexto e objetivo
A página inicial contém apenas o nome, descrição curta e três acessos. Criar uma apresentação mais viva e inspiradora, coerente com uma possível evolução do Volley Draw como produto.

## Escopo e requisitos
- Criar uma área principal com nome, mensagem inspiradora relacionada à união e ao vôlei e breve explicação da aplicação.
- Desenvolver um símbolo original simples de vôlei em SVG para compor a identidade visual da página, alinhado à paleta atual.
- Valorizar visualmente os acessos existentes a jogadores, partidas e histórico, com descrições claras e hierarquia consistente.
- Preservar rotas, autenticação e comportamento; garantir responsividade e legibilidade nos modos claro e escuro.
- Não adicionar dependências, dados inventados, métricas fictícias ou recursos fora do escopo.

## Critérios de aceitação
A tela tem mensagem e identidade visual reconhecíveis, oferece os três acessos existentes, mantém boa leitura e foco de teclado nos dois temas e adapta-se a desktop e celular. A suíte aplicável passa.

## Estratégia de testes
Verificar conteúdo e links renderizados e executar pytest. Validar visualmente os dois temas e tamanhos quando possível, registrando limitações.

## Decisão técnica
Usar SVG local no template, sem serviço externo ou bibliotecas adicionais; manter a estrutura existente da aplicação.

## Resultado
Aguardando aprovação.

## Complemento — tela de login
Aplicar a mesma identidade e símbolo à tela de login, com mensagem acolhedora, formulário bem destacado e apresentação responsiva nos dois temas. Preservar POST `/login`, campos `username` e `pin`, autocomplete, mensagens de erro e autenticação. Verificar login e erro existentes, foco e contraste.

Implementado: tela inicial com mensagem, símbolo SVG reutilizado e acessos destacados; login com a mesma identidade e formulário preservado. pytest: 70 aprovados. Não validado visualmente em navegador nos temas e tamanhos previstos.
