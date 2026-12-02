#!/usr/bin/env python3
"""Gera e embute nos diagramas os subconjuntos tipográficos usados no portfólio.

Uso:
    python ferramentas/embutir_fontes.py            # regrava os SVGs
    python ferramentas/embutir_fontes.py --check    # só confere; sai com 1 se algo divergir

Requisitos: Python 3.10+ e ``pip install "fonttools[woff]"`` (inclui brotli).

O que o script faz em cada SVG de ``estudos/*/diagramas/**``:

1. Normaliza a tipografia: famílias passam a ser "Diagrama Sans" ou "Diagrama Mono"
   (com alternativas genéricas) e todos os pesos passam a ser 400 ou 600, tanto em
   regras CSS quanto em atributos de apresentação.
2. Resolve o estilo efetivo de cada ``<text>``/``<tspan>`` seguindo a cascata do SVG
   (atributo de apresentação < regra CSS por especificidade < ``style`` inline,
   com herança) e anota os caracteres usados por face (família e peso).
3. Para cada face usada, gera a partir das fontes originais em ``ferramentas/fontes``
   uma instância estática do peso, com só os glifos daquele SVG, renomeada para não
   usar os nomes reservados pela OFL ("Mona" e "Cascadia Code") e com os metadados
   de autoria, marca e licença preservados.
4. Substitui o bloco ``<style id="fontes-embutidas">`` do SVG pelo novo.

O WOFF2 é gravado com o carimbo de data original, e ``--check`` compara as tabelas
depois de decodificar as duas versões pelo mesmo caminho: o resultado independe da
versão do brotli usada para comprimir.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.ttLib.woff2 import WOFF2FlavorData
from fontTools.varLib import instancer

RAIZ = Path(__file__).resolve().parent.parent
FONTES = RAIZ / 'ferramentas' / 'fontes'
SVG_GLOB = 'estudos/*/diagramas/**/*.svg'
NS = '{http://www.w3.org/2000/svg}'
ET.register_namespace('', NS[1:-1])

PESOS = (400, 600)


@dataclass(frozen=True, eq=False)
class Familia:
    chave: str
    nome: str            # nome da família modificada (sem nomes reservados)
    nome_ps: str
    pilha: str           # font-family usado nos SVGs
    origem: str          # arquivo original em ferramentas/fontes
    sha256: str          # do arquivo original
    eixos_fixos: dict    # eixos além de wght, fixados no valor padrão da fonte
    descricao: str
    reservados: tuple    # nomes reservados pela licença
    reconhece: re.Pattern  # famílias de origem que mapeiam para esta


SANS = Familia(
    chave='sans', nome='Diagrama Sans', nome_ps='DiagramaSans',
    pilha='"Diagrama Sans", "Segoe UI", system-ui, sans-serif',
    origem='MonaSans-VF.woff2',
    sha256='62e40f6e14e5bbb97132b4513a4d97319ab6aaa46996cf46c7a9f357edadb662',
    eixos_fixos={'opsz': None},
    descricao=('Subconjunto modificado da Mona Sans 2.027 (GitHub, SIL OFL 1.1), gerado por '
               'ferramentas/embutir_fontes.py do engineering-portfolio. Não é a Mona Sans original.'),
    reservados=('Mona',),
    reconhece=re.compile(r'Diagrama Sans|Mona Sans|Arial|Helvetica|Segoe UI', re.I),
)
MONO = Familia(
    chave='mono', nome='Diagrama Mono', nome_ps='DiagramaMono',
    pilha='"Diagrama Mono", Consolas, Menlo, monospace',
    origem='CascadiaCode.woff2',
    sha256='3ec1f7e7250c055d35504a1500e8a9ba12b26f25214a86da6537e28abc60dccc',
    eixos_fixos={},
    descricao=('Subconjunto modificado da Cascadia Code 2407.24 (Microsoft, SIL OFL 1.1), gerado por '
               'ferramentas/embutir_fontes.py do engineering-portfolio. Não é a Cascadia Code original.'),
    reservados=('Cascadia Code',),
    reconhece=re.compile(r'Diagrama Mono|Cascadia|DejaVu Sans Mono|Consolas|Menlo|monospace', re.I),
)
FAMILIAS = (MONO, SANS)  # mono primeiro: pilhas mono também citam fontes genéricas

# Campos de nome que identificam a família e não podem conter nomes reservados.
NOMES_DA_FAMILIA = (1, 2, 3, 4, 6, 16, 17, 18, 21, 22, 25)
# Campos de autoria e licença preservados como na fonte original.
NOMES_PRESERVADOS = (0, 5, 7, 8, 9, 11, 12, 13, 14)


# ----------------------------------------------------------------------------- CSS

def _decls(texto: str) -> dict:
    out = {}
    for d in texto.split(';'):
        if ':' in d:
            k, v = d.split(':', 1)
            out[k.strip()] = v.strip()
    return out


def regras_css(svg: ET.Element) -> list:
    """Regras das folhas de estilo do SVG, exceto o bloco de fontes embutidas."""
    regras, ordem = [], 0
    for st in svg.iter(NS + 'style'):
        if st.get('id') == 'fontes-embutidas':
            continue
        css = re.sub(r'/\*.*?\*/', '', st.text or '', flags=re.S)
        for seletores, corpo in re.findall(r'([^{}@]+)\{([^}]*)\}', css):
            for sel in seletores.split(','):
                sel = sel.strip()
                m = re.fullmatch(r'(text|tspan)?((?:\.[\w-]+)*)', sel)
                if not m or not sel:
                    raise ValueError(f'seletor CSS não suportado: {sel!r}')
                tag, classes = m.group(1), [c for c in m.group(2).split('.') if c]
                espec = (len(classes), 1 if tag else 0)
                regras.append((espec, ordem, tag, set(classes), _decls(corpo)))
                ordem += 1
    return regras


PROPS = ('font-family', 'font-weight', 'font-size')


def estilo(el: ET.Element, regras: list, herdado: dict) -> dict:
    s = dict(herdado)
    for p in PROPS:                                   # atributos de apresentação
        if el.get(p) is not None:
            s[p] = el.get(p)
    tag = el.tag.replace(NS, '')
    classes = set((el.get('class') or '').split())
    aplicaveis = [r for r in regras if (r[2] in (None, tag)) and r[3] <= classes]
    for _, _, _, _, decl in sorted(aplicaveis, key=lambda r: (r[0], r[1])):
        s.update({k: v for k, v in decl.items() if k in PROPS})
    s.update({k: v for k, v in _decls(el.get('style') or '').items() if k in PROPS})
    return s


def face_de(s: dict) -> tuple:
    fam = s.get('font-family', '')
    familia = next((f for f in FAMILIAS if f.reconhece.search(fam)), None)
    if familia is None:
        raise ValueError(f'família não reconhecida: {fam!r}')
    peso = s.get('font-weight', '400')
    if peso not in ('400', '600'):
        raise ValueError(f'peso fora do padrão 400/600: {peso!r}')
    return familia, int(peso)


def faces_usadas(svg: ET.Element) -> dict:
    """{(Familia, peso): set(caracteres)} a partir do estilo efetivo de cada texto."""
    regras = regras_css(svg)
    usados: dict = {}

    def anota(s, texto):
        if texto:
            usados.setdefault(face_de(s), set()).update(texto)

    def visita(el, herdado):
        s = estilo(el, regras, herdado)
        tag = el.tag.replace(NS, '')
        if tag in ('text', 'tspan'):
            anota(s, el.text)
        for filho in el:
            visita(filho, s)
            if tag in ('text', 'tspan'):
                anota(s, filho.tail)              # texto após um tspan é do pai

    visita(svg, {})
    return usados


# ----------------------------------------------------------------------- normalização

def _peso_padrao(v: str) -> str:
    v = v.strip().lower()
    if v in ('bold', 'bolder'):
        return '600'
    if v in ('normal', 'lighter'):
        return '400'
    return '600' if int(v) >= 550 else '400'


def _pilha(v: str) -> str:
    for f in FAMILIAS:
        if f.reconhece.search(v):
            return f.pilha
    raise ValueError(f'família não reconhecida: {v!r}')


def normaliza(texto_svg: str) -> str:
    """Famílias e pesos padronizados, em CSS e em atributos (edição textual mínima)."""
    def css(m):
        bloco = m.group(0)
        if 'id="fontes-embutidas"' in m.group(1):
            return bloco
        corpo = re.sub(r'\s*@font-face\s*\{[^}]*\}', '', m.group(2))     # restos de versões anteriores
        corpo = re.sub(r'(font-weight\s*:\s*)([\w]+)', lambda x: x.group(1) + _peso_padrao(x.group(2)), corpo)
        corpo = re.sub(r'(font-family\s*:\s*)([^;}]+)', lambda x: x.group(1) + _pilha(x.group(2)), corpo)
        return f'<style{m.group(1)}>{corpo}</style>'
    texto_svg = re.sub(r'<style([^>]*)>(.*?)</style>', css, texto_svg, flags=re.S)
    texto_svg = re.sub(r'font-weight="([\w]+)"', lambda m: f'font-weight="{_peso_padrao(m.group(1))}"', texto_svg)
    texto_svg = re.sub(r"font-family=(\"|')((?:(?!\1).)*)\1",
                       lambda m: "font-family='" + _pilha(m.group(2)) + "'", texto_svg)
    texto_svg = re.sub(r'\n?<!-- Mona Sans ©[^>]*-->', '', texto_svg)             # comentário antigo
    return texto_svg


# --------------------------------------------------------------------------- fontes

_cache_origem: dict = {}


def origem(f: Familia) -> bytes:
    if f.chave not in _cache_origem:
        dados = (FONTES / f.origem).read_bytes()
        if hashlib.sha256(dados).hexdigest() != f.sha256:
            raise SystemExit(f'{f.origem}: sha256 diferente do esperado; a fonte original foi alterada')
        _cache_origem[f.chave] = dados
    return _cache_origem[f.chave]


def _estilo_nome(peso: int) -> str:
    return {400: 'Regular', 600: 'SemiBold'}[peso]


def renomeia(fonte: TTFont, f: Familia, peso: int, versao: str) -> None:
    nome = fonte['name']
    estilo_nome = _estilo_nome(peso)
    ps = f'{f.nome_ps}-{estilo_nome}'
    for nid in NOMES_DA_FAMILIA + (10,):
        nome.removeNames(nameID=nid)
    if peso == 400:
        campos = {1: f.nome, 2: 'Regular'}
    else:
        campos = {1: f'{f.nome} {estilo_nome}', 2: 'Regular', 16: f.nome, 17: estilo_nome}
    campos.update({3: f'{versao};{ps};subconjunto', 4: f'{f.nome} {estilo_nome}', 6: ps, 10: f.descricao})
    for nid, valor in campos.items():
        nome.setName(valor, nid, 3, 1, 0x409)
    # Registros de STAT/fvar remanescentes não podem carregar o nome reservado.
    for r in list(nome.names):
        if r.nameID in NOMES_PRESERVADOS or r.nameID == 10:
            continue
        texto = r.toUnicode()
        if any(res.lower() in texto.lower() for res in f.reservados):
            raise ValueError(f'nome reservado remanescente (nameID {r.nameID}): {texto!r}')
    fonte['OS/2'].usWeightClass = peso
    fonte['OS/2'].fsSelection = (fonte['OS/2'].fsSelection & ~0b1100001) | 0b1000000  # REGULAR, sem BOLD/ITALIC
    fonte['head'].macStyle = 0
    if 'CFF ' in fonte:
        raise ValueError('fontes CFF não previstas')


def subconjunto(f: Familia, peso: int, caracteres: set) -> bytes:
    fonte = TTFont(io.BytesIO(origem(f)), recalcTimestamp=False)
    versao = fonte['name'].getDebugName(5).split(';')[0].replace('Version ', '')
    eixos = dict(f.eixos_fixos, wght=peso)
    fonte = instancer.instantiateVariableFont(fonte, eixos, updateFontNames=False)
    opcoes = subset.Options()
    opcoes.layout_features = ['kern']
    opcoes.name_IDs = ['*']
    opcoes.name_languages = [0x409]
    opcoes.notdef_outline = True
    opcoes.hinting = False
    opcoes.glyph_names = False
    opcoes.recalc_timestamp = False
    sub = subset.Subsetter(opcoes)
    sub.populate(text=''.join(sorted(caracteres)))
    sub.subset(fonte)
    faltam = [c for c in caracteres if ord(c) not in fonte.getBestCmap() and not c.isspace()]
    if faltam:
        raise ValueError(f'{f.origem} não cobre: {faltam}')
    renomeia(fonte, f, peso, versao)
    fonte.flavor = 'woff2'
    fonte.flavorData = WOFF2FlavorData()  # transformações padrão: o Chrome não aceita glyf sem transformação
    buf = io.BytesIO()
    fonte.save(buf, reorderTables=True)
    return buf.getvalue()


def tabelas(woff2: bytes) -> dict:
    fonte = TTFont(io.BytesIO(woff2))
    return {tag: fonte.reader[tag] for tag in sorted(fonte.reader.keys())}


# ---------------------------------------------------------------------------- bloco

LICENCA = ('Fontes embutidas geradas por ferramentas/embutir_fontes.py. '
           'Diagrama Sans: subconjunto modificado da Mona Sans, Copyright 2022 The Mona Sans Project Authors '
           '(https://github.com/github/mona-sans), com Reserved Font Name "Mona". '
           'Diagrama Mono: subconjunto modificado da Cascadia Code, Copyright (c) 2019 - Present, Microsoft '
           'Corporation, com Reserved Font Name Cascadia Code. '
           'Ambas sob a SIL Open Font License 1.1; texto integral em ferramentas/fontes/.')


def bloco(faces: dict) -> str:
    regras = []
    for (f, peso) in sorted(faces, key=lambda k: (k[0].chave, k[1])):
        b64 = base64.b64encode(faces[(f, peso)]).decode('ascii')
        regras.append(f'    @font-face {{ font-family: "{f.nome}"; font-style: normal; font-weight: {peso}; '
                      f'src: url(data:font/woff2;base64,{b64}) format("woff2"); }}')
    return (f'<style id="fontes-embutidas">\n    /* {LICENCA} */\n' + '\n'.join(regras) + '\n  </style>')


RE_BLOCO = re.compile(r'\n?\s*<style id="fontes-embutidas">.*?</style>', re.S)
RE_FACE = re.compile(r'font-family: "([^"]+)"; font-style: normal; font-weight: (\d+); '
                     r'src: url\(data:font/woff2;base64,([A-Za-z0-9+/=]+)\)')


def processa(caminho: Path, conferir: bool) -> list:
    original = caminho.read_text(encoding='utf-8')
    texto = normaliza(RE_BLOCO.sub('', original))
    raiz = ET.fromstring(texto)
    usados = faces_usadas(raiz)
    faces = {k: subconjunto(k[0], k[1], v) for k, v in usados.items()}
    novo_bloco = bloco(faces)
    # o bloco entra logo depois de <desc> (ou da abertura do <svg>)
    m = re.search(r'</desc>', texto) or re.search(r'<svg[^>]*>', texto)
    final = texto[:m.end()] + '\n  ' + novo_bloco + texto[m.end():]
    problemas = []
    if conferir:
        if normaliza(RE_BLOCO.sub('', original)) != RE_BLOCO.sub('', original):
            problemas.append('tipografia fora do padrão (famílias ou pesos)')
        embutidas = {(n, int(p)): base64.b64decode(b) for n, p, b in RE_FACE.findall(original)}
        esperadas = {(k[0].nome, k[1]): v for k, v in faces.items()}
        if set(embutidas) != set(esperadas):
            problemas.append(f'faces embutidas {sorted(embutidas)} ≠ usadas {sorted(esperadas)}')
        else:
            for k in esperadas:
                if tabelas(embutidas[k]) != tabelas(esperadas[k]):
                    problemas.append(f'subconjunto desatualizado: {k[0]} {k[1]}')
    elif final != original:
        caminho.write_text(final, encoding='utf-8')
    resumo = ', '.join(f'{f.nome} {p}: {len(usados[(f, p)])} car., {len(faces[(f, p)]) / 1024:.1f} KB'
                       for (f, p) in sorted(faces, key=lambda k: (k[0].chave, k[1])))
    print(f'{"ERRO " if problemas else "ok   "} {caminho.relative_to(RAIZ)}  [{resumo}]')
    for p in problemas:
        print(f'        - {p}')
    return problemas


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--check', action='store_true', help='só confere, sem gravar')
    args = ap.parse_args()
    arquivos = sorted(RAIZ.glob(SVG_GLOB))
    if not arquivos:
        print('nenhum SVG encontrado', file=sys.stderr)
        return 1
    problemas = sum((processa(a, args.check) for a in arquivos), [])
    print(f'{len(arquivos)} SVGs, {len(problemas)} problema(s)')
    return 1 if problemas else 0


if __name__ == '__main__':
    sys.exit(main())
