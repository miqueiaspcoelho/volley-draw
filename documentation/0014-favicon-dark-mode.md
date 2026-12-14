# 0014 — Ícone e modo escuro

## Contexto e objetivo
A aplicação não define favicon nem oferece alternância de tema. Os templates usam Tailwind via CDN e cores claras explícitas. Adicionar identidade à aba do navegador e permitir uso confortável em ambientes escuros.

## Escopo e requisitos
- Adicionar favicon SVG original e simples com referência ao vôlei e à identidade existente, disponível nas telas da aplicação.
- Acrescentar botão acessível para alternar entre modo claro e escuro, inclusive na tela de login e nas páginas compartilhadas quando aplicável.
- Usar inicialmente a preferência do sistema e guardar a escolha explícita no navegador, mantendo-a após navegação e recarga; funcionamento seguro quando armazenamento estiver indisponível.
- Aplicar tema escuro consistente a navegação, cartões, formulários, tabelas, gráficos, mensagens, estados e telas existentes, preservando o modo claro e os fluxos.
- Garantir contraste adequado de texto, controles, foco e estados nos dois temas, com validação objetiva das combinações relevantes; não alegar conformidade integral sem auditoria.
- Não adicionar dependências externas nem alterar regras, APIs ou banco.

## Critérios de aceitação
Favicon carrega; alternância funciona por clique e teclado; preferência persiste e preferência do sistema é respeitada quando não houver escolha; conteúdo, foco e estados permanecem legíveis nas principais telas e tamanhos; ações e fluxos existentes continuam funcionando.

## Estratégia de testes
Testes automatizados para favicon, presença dos controles e lógica de preferência, além de pytest; verificar contraste e inspecionar desktop e celular nos dois temas quando possível.

## Decisões técnicas e limites
Usar SVG local e mecanismo de tema compatível com a arquitetura atual; evitar dependência adicional. Alterações visuais limitadas aos temas e ao ícone. Validação visual depende do ambiente disponível.

## Resultado
Aguardando aprovação.

Implementado favicon SVG incorporado, alternância acessível e preferência persistente com escolha inicial pelo sistema. Tema escuro aplicado pelo layout base. pytest: 70 aprovados; preferência e falha de armazenamento verificadas em JavaScript isolado. Combinações principais de contraste calculadas entre 5,99:1 e 13,09:1. Não validado: inspeção visual e interação real em navegador, incluindo todos os estados e tamanhos; não foi feita auditoria integral de acessibilidade.
