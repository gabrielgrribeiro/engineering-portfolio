# Ferramentas dos diagramas

Os diagramas em `estudos/*/diagramas/` são SVGs com texto real. Como um SVG exibido em `<img>` não carrega fontes externas, cada arquivo leva embutidas as fontes que usa, com só os glifos daquele diagrama.

## Regenerar as fontes embutidas

```
pip install "fonttools[woff]"
python ferramentas/embutir_fontes.py            # regrava os SVGs
python ferramentas/embutir_fontes.py --check    # só confere (código de saída 1 se algo divergir)
```

Rode o script depois de editar qualquer texto de um diagrama. Ele:

- padroniza famílias e pesos (400 e 600), em regras CSS e em atributos;
- resolve o estilo efetivo de cada `<text>`/`<tspan>` e anota os caracteres por face;
- gera, a partir dos originais abaixo, uma instância estática por peso com só esses glifos;
- substitui o bloco `<style id="fontes-embutidas">` de cada SVG.

Nunca edite o base64 à mão. O `--check` compara as tabelas decodificadas das fontes, então o resultado não depende da versão do brotli.

## Validar a renderização

```
pip install playwright
python ferramentas/validar_diagramas.py --chrome /caminho/do/chrome
```

Abre cada SVG como imagem num Chrome sem fontes do sistema e confere: carregamento das faces embutidas, fonte efetiva de cada texto, sobreposição de textos, texto fora das caixas e tamanho mínimo de leitura nas larguras de desktop e celular.

## Fontes de origem

| Arquivo | Origem | Versão | SHA-256 |
|---|---|---|---|
| `fontes/MonaSans-VF.woff2` | [github/mona-sans](https://github.com/github/mona-sans), copiado sem alteração de `cls-central-amostras` (`src/central_amostras/web/static/web/fonts/`) | 2.027 | `62e40f6e…adb662` |
| `fontes/CascadiaCode.woff2` | [microsoft/cascadia-code](https://github.com/microsoft/cascadia-code), release `v2407.24`, arquivo `woff2/CascadiaCode.woff2` | 2407.24 | `3ec1f7e7…0dccc` |

O script recusa a geração se o SHA-256 de um original mudar.

## Licenças e nomes reservados

As duas fontes são distribuídas sob a SIL Open Font License 1.1. Os textos integrais ficam ao lado dos originais:

- `fontes/OFL-MonaSans.txt` e `fontes/AUTHORS-MonaSans.txt`: Reserved Font Name "Mona".
- `fontes/OFL-CascadiaCode.txt`: Reserved Font Name "Cascadia Code".

Um subconjunto é uma versão modificada, e a OFL proíbe que versões modificadas usem os nomes reservados. Por isso as fontes embutidas se chamam **Diagrama Sans** (da Mona Sans) e **Diagrama Mono** (da Cascadia Code), nos metadados e no CSS. Copyright, marca, designer, fabricante, URLs e o texto da licença são mantidos como nos originais. Cada SVG também traz um comentário com a autoria e a licença.
