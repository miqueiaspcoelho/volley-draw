# 0004 — Modernização visual

## Contexto e objetivo
A interface usa templates Jinja, Tailwind via CDN e HTMX. A paleta atual combina ciano, amarelo e coral intensos. Modernizar a identidade do Volley Draw com aparência esportiva, adulta e consistente.

## Escopo e requisitos
- Revisar visualmente todas as telas, incluindo login, início, jogadores, partidas, campeonatos, histórico e compartilhamento, além de estados e fragmentos HTMX.
- Aplicar paleta de azul-marinho, neutros claros e acento terracota; melhorar tipografia, hierarquia, espaçamento, componentes e responsividade.
- Preservar fluxos, regras, contratos, seletores de comportamento, integrações e dependências.
- Intervenção nível 2: refinamento visual e organização de interface sem alterar a experiência funcional.

## Critérios de aceitação
- Identidade coerente e legível em desktop e dispositivos móveis; ações e estados distinguíveis, com foco visível e contraste adequado.
- Formulários, navegação, tabelas, mensagens e fluxos existentes continuam funcionando.
- Telas e fragmentos compartilham padrões visuais consistentes.

## Estratégia de testes
Executar pytest e verificar visualmente telas e fluxos principais em desktop e celular quando o ambiente permitir; registrar limitações.

## Decisões e limites
Sem alterações de API, banco, regras de negócio ou dependências. Mudanças de interação exigem aprovação específica.

## Resultado
Aguardando aprovação da proposta.

Implementação aplicada aos templates e à documentação da paleta. Suíte: 67 testes aprovados. Validação visual em navegador e responsividade não realizadas; critérios visuais permanecem pendentes de conferência.
