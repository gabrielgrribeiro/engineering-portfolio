# Engineering portfolio

**Gabriel Rodrigues Ribeiro** · Analista de Inovação Júnior

Cinco estudos sobre trabalhos em sistemas internos entre setembro e dezembro de 2026. Cada um descreve o problema, as decisões técnicas e o que de fato foi verificado, incluindo o que ficou de fora. O código e os registros originais são privados; diagramas e exemplos são reconstruções.

## Estudos

| | Estudo | Stack | Período (2026) |
|:-:|---|---|---|
| **01** | **[Validação visual de uma refatoração de interface em um preview isolado](01-isolated-ui-validation/README.md)**<br>Comparação entre versões e um problema de alto contraste que já existia antes da refatoração. | `Python` `Django` `HTMX` `Playwright` | nov |
| **02** | **[Outbox transacional para efeitos em um sistema externo](02-transactional-outbox/README.md)**<br>Intenção gravada na mesma transação, worker com lock consultivo, confirmação por leitura e contenção de falhas. | `Python` `Django` `PostgreSQL` | set–nov |
| **03** | **[Refatoração estrutural e seleção de testes por impacto](03-impact-based-regression/README.md)**<br>Conferência de contratos e seleção de testes que recorre à suíte integral sempre que o impacto não é conhecido. | `Python` `pytest` `PostgreSQL` `GitHub Actions` | dez |
| **04** | **[Um serviço MCP somente leitura para dar contexto verificável a agentes de IA](04-knowledge-for-ai-agents/README.md)**<br>Contrato de resposta, proveniência e limites declarados. | `Python` `PostgreSQL` `MCP` `OAuth` | out–dez |
| **05** | **[Testes automatizados de invariantes e cenários de falha](05-invariant-and-failure-testing/README.md)**<br>Falhas injetadas, concorrência controlada, queda real de processo, suíte de contrato testada contra um executor errado e mutação. | `Python` `Django` `pytest` `PostgreSQL` | out–nov |

## Sistemas envolvidos

| Estudo | Gestão de amostras | Plataforma analítica | Apoio ao laboratório |
|---|:-:|:-:|:-:|
| 01 · Validação visual | ● | | |
| 02 · Outbox transacional | ● | | |
| 03 · Seleção de testes por impacto | | ● | |
| 04 · Contexto para agentes de IA | | ● | |
| 05 · Invariantes e cenários de falha | ● | ● | ● |

## Como cada estudo está organizado

```
NN-nome-do-estudo/
├── README.md     texto completo, com os diagramas
├── nome.pdf      a mesma versão em duas páginas
└── assets/       diagramas em SVG
```

Todos terminam com uma seção sobre o que foi verificado e o que ficou fora do escopo.
