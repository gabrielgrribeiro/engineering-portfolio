# Engineering portfolio

Gabriel Rodrigues Ribeiro · Analista de Inovação Júnior

Cinco estudos sobre trabalhos em sistemas internos entre setembro e dezembro de 2026. Cada um descreve o problema, as decisões técnicas e o que de fato foi verificado, incluindo o que ficou de fora. O código e os registros originais são privados; diagramas e exemplos são reconstruções.

1. [Validação visual de uma refatoração de interface em um preview isolado](01-isolated-ui-validation/README.md): Python, Django, HTMX e Playwright, com comparação entre versões e um problema de alto contraste que já existia antes da refatoração.
2. [Outbox transacional para efeitos em um sistema externo](02-transactional-outbox/README.md): Django e PostgreSQL, com intenção gravada na mesma transação, worker com lock consultivo, confirmação por leitura e contenção de falhas.
3. [Refatoração estrutural e seleção de testes por impacto](03-impact-based-regression/README.md): Python e GitHub Actions, com conferência de contratos e seleção de testes que recorre à suíte integral sempre que o impacto não é conhecido.
4. [Um serviço MCP somente leitura para dar contexto verificável a agentes de IA](04-knowledge-for-ai-agents/README.md): PostgreSQL, MCP e OAuth, com contrato de resposta, proveniência e limites declarados.
5. [Testes automatizados de invariantes e cenários de falha](05-invariant-and-failure-testing/README.md): Python, pytest e PostgreSQL, com falhas injetadas, concorrência controlada, queda real de processo, suíte de contrato testada contra um executor errado e mutação.
