<sub>[← Portfólio](../../README.md)</sub>

# Validação de interface em um ambiente isolado

Gabriel Rodrigues Ribeiro · Novembro de 2026<br>
Python, Django, HTMX e Playwright<br>
[Versão em PDF](validacao-de-interface.pdf) · 2 páginas

Em novembro de 2026, abri um pull request que refatora a camada de apresentação de uma aplicação interna de gestão de amostras: um único shell, tokens visuais compartilhados e o mesmo padrão de tela para solicitação, operação, recebimento, movimentação e retenção. Uma mudança desse alcance costuma quebrar coisas que os testes unitários não percebem, como uma tabela que transborda no celular, um erro de validação que aparece como lista vazia ou um foco de teclado escondido atrás do cabeçalho.

O objetivo era comparar a versão anterior com a nova de forma reproduzível, sem depender de um ambiente compartilhado e sem utilizar dados reais.

## Um preview que não grava nada

O pull request incluiu um harness local que renderiza os templates de cada checkout com fixtures fictícias. Uma asserção na inicialização exige o banco *dummy* do Django, as integrações apontam para um domínio `.invalid` e qualquer método diferente de GET ou HEAD é rejeitado antes de chegar à view. O navegador de teste usava um perfil temporário, sem service workers, e o roteamento só deixava passar as duas origens locais. Dentro desses limites, um teste malfeito produz uma captura errada, não um registro gravado.

<p align="center">
  <picture>
    <source media="(max-width: 700px)" srcset="diagramas/estreito/ambiente-isolado.svg">
    <img width="100%" src="diagramas/ambiente-isolado.svg" alt="Diagrama: dentro de um ambiente loopback isolado, o Playwright, com perfil temporário, acessa a versão anterior (commit fixado, origem A) e a versão candidata (commit fixado, origem B). As duas usam dados fictícios: banco dummy, integrações .invalid e escrita respondida com 405. Qualquer outra origem é bloqueada pelo roteamento.">
  </picture>
  <br>
  <sub><i>Isolamento do preview. Diagrama reconstruído; não representa a arquitetura da aplicação.</i></sub>
</p>

## Duas versões, o mesmo roteiro

A versão anterior e a candidata foram fixadas por commit em checkouts descartáveis e servidas lado a lado. O mesmo roteiro Playwright percorreu as duas em larguras do celular ao monitor amplo, nos temas claro, escuro e do sistema, nos estados de bloqueio, conflito, filtro inválido, lista vazia e serviço indisponível, além da navegação por teclado e do modo de alto contraste. As animações eram desligadas antes de cada captura, para que as imagens pudessem ser comparadas.

Cada execução gravou arquivos estruturados ao lado das capturas: medidas de layout, códigos HTTP por estado, resultado das interações e o percurso do foco. As capturas também foram inspecionadas uma a uma, porque medir larguras não diz se uma mensagem ficou legível.

## Alto contraste: um problema que já existia

No modo de alto contraste do sistema operacional (`forced-colors: active`), o navegador troca o fundo do cabeçalho pela cor do sistema. A marca, um bitmap branco, sumia no esquema claro, e o item de navegação ativo perdia o destaque, deixando a página sem indicação de onde o usuário estava.

O mesmo comportamento aparecia na versão anterior. Não era regressão da refatoração: era um defeito antigo, que só foi notado porque o roteiro passou a cobrir esse modo.

<p align="center">
  <picture>
    <source media="(max-width: 700px)" srcset="diagramas/estreito/alto-contraste.svg">
    <img width="100%" src="diagramas/alto-contraste.svg" alt="Ilustração: o problema já estava presente na versão anterior, a candidata tinha o mesmo comportamento e a correção o resolveu. Antes: a marca branca some sobre o fundo do sistema e o item ativo fica sem destaque. Depois: fundo escuro só atrás da imagem e item ativo sublinhado; o resto segue as cores do sistema.">
  </picture>
  <br>
  <sub><i>Ilustração esquemática reconstruída. Rótulos genéricos; não é captura da aplicação.</i></sub>
</p>

A correção ficou no CSS: `forced-color-adjust: none` aplicado só à imagem da marca, sobre um fundo escuro restrito a ela, e sublinhado nos links ativos. O resto da interface continua usando as cores do sistema. O diff da correção se limita à folha de estilo, à versão do asset e do cache do shell, e ao teste de cache correspondente.

## Depois da correção

As capturas dos temas comuns foram comparadas por pixel com as anteriores. As diferenças residuais se limitaram ao antialiasing de contornos, sem mudança de geometria, texto ou controles. Os testes web focados e os testes de paridade de formulários entre as versões rodaram de novo. A suíte completa não foi repetida para uma alteração restrita a CSS e cache, e essa escolha ficou registrada no relatório.

## O alcance da comparação

A comparação reduz o risco de regressão visual, mas não prova que ela não existe. Ela cobre as telas, os estados e as larguras do roteiro, no Chromium e com dados fictícios. Persistência, permissões reais, integrações, outros navegadores e o comportamento em produção ficaram fora desse escopo.

---

<sub>Diagramas reconstruídos. Código, telas e registros originais são privados.</sub>

[Portfólio](../../README.md) · [Outbox transacional →](../outbox-transacional/README.md)
