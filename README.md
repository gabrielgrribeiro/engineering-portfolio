# Gabriel Rodrigues Ribeiro

Desenvolvimento de software · Backend, integrações e IA aplicada

[LinkedIn](https://www.linkedin.com/in/gabrielgrribeiro/) · [GitHub](https://github.com/gabrielgrribeiro)

Sou Analista de Inovação Júnior e trabalho no desenvolvimento de sistemas internos. Este portfólio reúne cinco estudos sobre decisões de implementação, testes e os limites do que foi verificado, em trabalhos realizados entre setembro e dezembro de 2026.

## Estudos de engenharia

### Validação de interface

Comparação de duas versões de uma aplicação Django e HTMX em um ambiente isolado, com dados fictícios. O roteiro incluiu navegação por teclado e alto contraste, onde encontrou um defeito que já existia antes da refatoração.

[Ler estudo](estudos/validacao-de-interface/README.md) · [PDF · 2 páginas](estudos/validacao-de-interface/validacao-de-interface.pdf)

### Outbox transacional

Registro de uma operação e da intenção de envio na mesma transação PostgreSQL. O estudo acompanha o processamento pelo worker, a confirmação por leitura e a suspensão do despacho quando o resultado externo fica incerto ou é rejeitado.

[Ler estudo](estudos/outbox-transacional/README.md) · [PDF · 2 páginas](estudos/outbox-transacional/outbox-transacional.pdf)

### Regressão por impacto

Separação de uma plataforma da estrutura do experimento em que nasceu, com conferência dos contratos existentes. A seleção de testes considera o diff e recorre à suíte integral quando o impacto é transversal ou desconhecido.

[Ler estudo](estudos/regressao-por-impacto/README.md) · [PDF · 2 páginas](estudos/regressao-por-impacto/regressao-por-impacto.pdf)

### Contexto para agentes de IA

Um serviço MCP somente leitura que fornece fatos, fontes, lacunas e limites em um contrato definido. O estudo distingue o que está implementado das decisões de arquitetura ainda propostas e explica como a disponibilidade é calculada.

[Ler estudo](estudos/contexto-para-agentes/README.md) · [PDF · 2 páginas](estudos/contexto-para-agentes/contexto-para-agentes.pdf)

### Testes de invariantes e falhas

Erros de rede, concorrência controlada e encerramento de processo usados para verificar regras que precisam continuar válidas. O estudo também reúne testes de autorização, isolamento e um caso em que a mutação mostrou que o teste passava por um motivo diferente do esperado.

[Ler estudo](estudos/testes-de-invariantes/README.md) · [PDF · 2 páginas](estudos/testes-de-invariantes/testes-de-invariantes.pdf)

---

Os PDFs apresentam cada estudo em duas páginas. Código, dados e registros originais são privados; diagramas e exemplos foram reconstruídos para esta apresentação.
