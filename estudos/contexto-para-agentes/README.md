<sub>[← Portfólio](../../README.md)</sub>

# Contexto verificável para agentes de IA

Gabriel Rodrigues Ribeiro · Outubro a dezembro de 2026<br>
Python, PostgreSQL, MCP e OAuth<br>
[Versão em PDF](contexto-para-agentes.pdf) · 2 páginas

*As decisões de arquitetura citadas estão registradas como propostas.*

A plataforma analítica interna tinha bases SQLite derivadas e duplicadas, sem estado compartilhado de revisão humana. O que se sabia sobre ela própria (capacidades, contratos, maturidade, limites e pendências) estava espalhado em documentos, e não havia uma definição do que significava uma capacidade estar "disponível para consumo". Com agentes de IA começando a ser usados como interface, havia o risco de cada um acabar com uma cópia própria e desatualizada desse conhecimento.

## Onde fica o registro

A arquitetura proposta é híbrida. O PostgreSQL passa a ser o sistema de registro do que é compartilhado e revisado: proveniência das cargas, espelho do catálogo por snapshot e decisões humanas *append-only*, com tipos, chaves estrangeiras e `CHECK` declarados. O acervo original não migra. Os arquivos ficam identificados por hash, e o índice de busca existente vira um índice derivado, acessado só para leitura. Mover a busca para o PostgreSQL ficou condicionado a uma medição: o recall sobre um conjunto-ouro de decisões humanas precisa igualar ou superar o atual.

<p align="center">
  <picture>
    <source media="(max-width: 700px)" srcset="diagramas/estreito/camadas-do-servico.svg">
    <img width="100%" src="diagramas/camadas-do-servico.svg" alt="Diagrama de camadas: fontes (originais com hash), núcleo com PostgreSQL (regras determinísticas), API (contrato versionado), adaptador MCP (sem regra, sem SQL) e agente (fatos separados de interpretação).">
  </picture>
  <br>
  <sub><i>Camadas conceituais, reconstruídas a partir das decisões registradas. Não representa a implantação física.</i></sub>
</p>

## O formato da resposta

```
// exemplo fictício e simplificado
{ "contrato":   {"api": "v1", "versao": "x.y.z"},
  "capacidade": {"id": "...", "classe": "E"},
  "dados":      {"snapshot": "...", "digest": "..."},
  "fatos":      [...],
  "fontes":     [{"documento": "...", "hash": "..."}],
  "lacunas":    [{"codigo": "busca_sem_resultado"}],
  "limites":    "somente leitura; não é parecer",
  "disponibilidade": {"situacao": "ok"} }
```

Toda resposta declara a versão do contrato, a capacidade e sua classe de maturidade, o estado consultado, os fatos, as fontes de cada fato, as lacunas e os limites. O adaptador MCP só traduz chamadas: não tem SQL, cache nem regra própria.

O contrato também pede que o consumidor separe fatos, interpretação e lacunas, que não trate busca vazia como prova de ausência e que leia o texto recuperado como dado, não como instrução.

Esse último ponto exige cuidado. Um consumidor determinístico consegue implementar e testar essas regras. Um agente baseado em LLM recebe a estrutura e as instruções, mas nada garante que siga todas. Por isso a classe e os limites viajam dentro da própria resposta, e respostas de classes sintética ou experimental não servem de base para decisão institucional.

## Proveniência e disponibilidade

Um registro versionado descreve cada capacidade: identidade, classe, contrato, superfícies, autorizações exigidas e marcos com evidências datadas. Cada evidência aponta para um arquivo e um commit e carrega um trecho literal desse arquivo, que um teste automatizado confere. O trecho serve à verificação e não é exposto. O registro guarda só o que não pode ser derivado de outra fonte.

<p align="center">
  <picture>
    <source media="(max-width: 700px)" srcset="diagramas/estreito/disponibilidade-para-consumo.svg">
    <img width="100%" src="diagramas/disponibilidade-para-consumo.svg" alt="Diagrama: três camadas, que são o estado registrado (o que o repositório declara), a evidência histórica (marcos datados, com origem) e a execução efetiva (o serviço não observa). A disponibilidade para consumo é calculada a cada consulta: disponível (todas as condições cumpridas), indisponível (impeditivo comprovado) ou indeterminada (falta evidência ou a fonte está ilegível).">
  </picture>
  <br>
  <sub><i>“Disponível” não significa “em execução”, e “indeterminada” nunca libera o consumo.</i></sub>
</p>

O serviço distingue o que o repositório declara, os marcos históricos com sua origem e a execução efetiva, que ele não observa. A disponibilidade para consumo é calculada a cada consulta a partir dessas condições, nunca gravada. Na falta de evidência, a resposta é "indeterminada".

## O que sai, e para quem

O serviço só devolve campos de uma lista fechada por fonte. O corpo das decisões de arquitetura, por exemplo, não sai. Todo texto livre passa por um filtro que omite caminhos privados e locais, URLs, e-mails, IPs e sequências que parecem hashes. Esse filtro é uma defesa adicional baseada em padrões conhecidos e não substitui a curadoria do que entra no registro. No transporte stdio, a identidade é o usuário do sistema operacional, marcado como não autenticado. No perfil HTTP multiusuário, cada requisição valida o token OAuth da pessoa, e cada principal usa a própria credencial.

## Situação

O registro, o núcleo, o adaptador MCP, o filtro de exposição e o isolamento OAuth entre consumidores estão implementados, com testes na CI em Linux e Windows. As decisões de arquitetura e o contrato de integração continuam em situação de proposta. Exposição em rede, consumo institucional e uso de dados reais por agentes de terceiros não fazem parte do que foi validado.

---

<sub>Diagramas e exemplo reconstruídos. Código, contratos e registros originais são privados.</sub>

[← Regressão por impacto](../regressao-por-impacto/README.md) · [Portfólio](../../README.md) · [Testes de invariantes →](../testes-de-invariantes/README.md)
