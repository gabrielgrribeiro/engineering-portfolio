# Refatoração estrutural e seleção de testes por impacto

*Python, pytest, PostgreSQL e GitHub Actions em uma plataforma analítica interna. Dezembro de 2026. O pull request estava aberto e em revisão em 1º de dezembro.*

Gabriel Rodrigues Ribeiro · Versão em PDF: [impact-based-regression.pdf](impact-based-regression.pdf)

A plataforma começou dentro da pasta de um experimento. Com o tempo, código, SQL, manifestos, testes e instalação continuaram ali, e a release, a CI e a configuração passaram a depender desse layout. Abri um pull request que move tudo para uma raiz própria. A condição era manter o que os consumidores já usam: imports, a API v1, a CLI, o servidor MCP, os papéis SQL e as chaves de configuração dos ambientes instalados, que continuam aceitas ao lado do novo prefixo.

## Conferir o que foi movido

Além da suíte, a mudança foi conferida por conteúdo. Os arquivos movidos foram comparados byte a byte com a base. Mapas de identidade, o hash de código de um componente e os digests de um registro sintético também bateram antes e depois, assim como as migrações SQL. A instalação editável com lock passou no `pip check`, e um wheel instalado a partir de uma árvore sem a pasta do experimento mostrou que a dependência estrutural tinha sido de fato removida. Os pacotes de release foram extraídos e validados por manifesto.

Essas conferências cobrem os arquivos e artefatos escolhidos e a suíte integrada. Elas não provam que todo comportamento foi preservado, e as instalações nos servidores não foram verificadas.

## Regressão escolhida pelo diff

Com a plataforma em uma raiz própria, passou a ser possível escolher a regressão pelo que mudou. Reduzir a execução, porém, só é aceitável se a dúvida sempre levar à suíte completa. A solução foi um seletor em Python que lê o diff confirmado do PR e classifica cada caminho numa lista fechada e revisada:

```
# pseudocódigo, reescrito para este texto
para cada (status, caminho) no diff:
    status diferente de adicionado/modificado → desconhecido
    caminho compartilhado ou transversal       → transversal
    caminho em um recorte revisado             → aquele recorte
    qualquer outro caminho                     → desconhecido
mais de um recorte → transversal;  nenhum → sem impacto
evento que não é PR, ou merge com pais inesperados → desconhecido
```

`desconhecido` e `transversal` rodam a suíte integral e os testes de contrato. Um check de gate só aprova quando o recorte escolhido rodou e passou, e recusa os casos de seletor com falha, suíte integral omitida ou recorte reprovado. Duas buscas no repositório evitam reduções indevidas. Se outro teste passar a citar a ferramenta de release, o recorte *release* vira `desconhecido`. Um pacote só é tratado como sem impacto quando a busca comprova que ninguém o consome.

A segurança do seletor depende de a lista estar certa. Um arquivo classificado no recorte errado reduziria a cobertura sem aviso. As buscas e a regra de cair em `desconhecido` diminuem esse risco, mas não substituem a revisão da lista a cada mudança de estrutura.

## O que já foi verificado

A política tem testes unitários próprios, que também rodam no GitHub Actions. Uma simulação com o diff real de outro PR devolveu `sem impacto`, como esperado. A suíte integrada rodou localmente em Linux, com PostgreSQL efêmero, assim como os comandos de cada recorte. No PR, todos os checks do Actions passaram, incluindo a matriz Linux e Windows.

Há uma limitação que vem do próprio desenho. Como o PR altera a CI, o seletor o classificou como transversal e a suíte integral rodou. Por isso, a execução reduzida e o caminho sem impacto foram exercitados em testes e em simulação, mas ainda não em um PR real com diff elegível. Na data deste texto, o PR seguia aberto, sem merge.

---

Diagramas e pseudocódigo reconstruídos. Código, nomes de módulos e registros originais são privados.
