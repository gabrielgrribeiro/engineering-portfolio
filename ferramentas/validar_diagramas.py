#!/usr/bin/env python3
"""Valida a renderização dos diagramas num Chrome sem fontes do sistema.

Uso:
    python ferramentas/validar_diagramas.py --chrome /caminho/do/chrome \
        [--sentinela /caminho/DejaVuSerif.ttf] [--saida pasta]

Requisitos: ``pip install playwright`` e um Chrome/Chromium local.

Para cada SVG de ``estudos/*/diagramas/**`` confere:

- carregamento: todas as faces de ``<style id="fontes-embutidas">`` com status ``loaded``;
- fonte efetiva: o Chrome informa, por nó de texto, que fontes usou (DevTools Protocol,
  ``CSS.getPlatformFontsForNode``); só valem as faces embutidas;
- sobreposição: nenhum par de textos cuja tinta (limites reais dos glifos) se cruza;
- contenção: texto dentro da menor caixa (``rect``) que o contém e dentro do quadro;
- legibilidade: tamanho efetivo na largura em que o diagrama é exibido
  (horizontais: 830 px, coluna do README no desktop; verticais: 358 px, celular)
  e contraste WCAG do texto contra o fundo.

O Chrome roda com um fontconfig cuja única fonte é uma serifada "sentinela". Qualquer
glifo que não venha das faces embutidas cai nela, aparece serifado nas capturas e é
apontado pela verificação de fonte efetiva. (Com zero fontes instaladas o Chrome não
desenha texto algum em SVG exibido como imagem, por isso a sentinela.)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent.parent
LARGURA = {'horizontal': 830, 'estreito': 358}
TAMANHO_MINIMO = 11.0      # px efetivos
CONTRASTE_MINIMO = 4.5

JS_GEOMETRIA = r"""
() => {
  const svg = document.documentElement;
  const vb = svg.viewBox.baseVal;
  const area = vb.width * vb.height;
  const parseCor = c => { const m = c.match(/\d+(\.\d+)?/g); return m ? m.slice(0,3).map(Number) : null; };
  const rects = [...svg.querySelectorAll('rect')].map(r => {
    const b = r.getBBox(); const cs = getComputedStyle(r);
    return {x: b.x, y: b.y, w: b.width, h: b.height, fill: cs.fill, fundo: b.width * b.height >= 0.9 * area};
  });
  // Caixa de tinta: horizontal pelo getBBox; vertical pelos limites reais dos glifos
  // (measureText com a mesma fonte), a partir da linha de base do <text>.
  const ctx = document.createElementNS('http://www.w3.org/1999/xhtml', 'canvas').getContext('2d');
  const tinta = (el, texto) => {
    const cs = getComputedStyle(el);
    ctx.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
    const m = ctx.measureText(texto);
    return [m.actualBoundingBoxAscent, m.actualBoundingBoxDescent];
  };
  const textos = [...svg.querySelectorAll('text')].map((t, i) => {
    const b = t.getBBox(); const cs = getComputedStyle(t);
    const corridas = [[t, [...t.childNodes].filter(n => n.nodeType === 3).map(n => n.data).join('')],
                      ...[...t.querySelectorAll('tspan')].map(s => [s, s.textContent])].filter(c => c[1].trim());
    let asc = 0, desc = 0;
    for (const [el, tx] of corridas) { const [a, d] = tinta(el, tx); asc = Math.max(asc, a); desc = Math.max(desc, d); }
    const base = t.y.baseVal.length ? t.y.baseVal[0].value : b.y + b.height * 0.8;
    const tamanhos = [parseFloat(cs.fontSize), ...[...t.querySelectorAll('tspan')].map(s => parseFloat(getComputedStyle(s).fontSize))];
    return {i, texto: t.textContent.trim(), x: b.x, y: base - asc, w: b.width, h: asc + desc,
            tamanho: Math.min(...tamanhos), peso: cs.fontWeight, cor: parseCor(cs.fill)};
  });
  return {vb: [vb.x, vb.y, vb.width, vb.height], rects, textos};
}
"""


def luminancia(rgb):
    def canal(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (canal(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a, b):
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def cor(css):
    import re
    m = re.findall(r'\d+(?:\.\d+)?', css or '')
    return tuple(float(x) for x in m[:3]) if css and css.startswith('rgb') else None


def analisa(geo, escala):
    problemas, medidas = [], []
    rects = [r for r in geo['rects'] if not r['fundo']]
    fundo_padrao = next((cor(r['fill']) for r in geo['rects'] if r['fundo'] and cor(r['fill'])), (252, 251, 248))
    vx, vy, vw, vh = geo['vb']
    textos = [t for t in geo['textos'] if t['texto']]
    for t in textos:
        x0, y0, x1, y1 = t['x'], t['y'], t['x'] + t['w'], t['y'] + t['h']
        if x0 < vx - 0.5 or y0 < vy - 0.5 or x1 > vx + vw + 0.5 or y1 > vy + vh + 0.5:
            problemas.append(f'fora do quadro: "{t["texto"]}"')
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        contem = [r for r in rects if r['x'] <= cx <= r['x'] + r['w'] and r['y'] <= cy <= r['y'] + r['h']]
        contem.sort(key=lambda r: r['w'] * r['h'])
        if contem:
            r = contem[0]
            folga = 0.5
            if x0 < r['x'] - folga or x1 > r['x'] + r['w'] + folga or y0 < r['y'] - folga or y1 > r['y'] + r['h'] + folga:
                problemas.append(f'ultrapassa a caixa: "{t["texto"]}"')
        fundo = next((cor(r['fill']) for r in contem if cor(r['fill'])), fundo_padrao)
        efetivo = t['tamanho'] * escala
        c = contraste(t['cor'], fundo) if t['cor'] else None
        medidas.append({'texto': t['texto'], 'px': round(efetivo, 1), 'contraste': round(c, 2) if c else None})
        if efetivo < TAMANHO_MINIMO:
            problemas.append(f'{efetivo:.1f} px efetivos: "{t["texto"]}"')
        if c is not None and c < CONTRASTE_MINIMO:
            problemas.append(f'contraste {c:.2f}:1: "{t["texto"]}"')
    for i, a in enumerate(textos):
        for b in textos[i + 1:]:
            ix = min(a['x'] + a['w'], b['x'] + b['w']) - max(a['x'], b['x'])
            iy = min(a['y'] + a['h'], b['y'] + b['h']) - max(a['y'], b['y'])
            if ix > 0.5 and iy > 0.5:
                problemas.append(f'sobreposição: "{a["texto"]}" × "{b["texto"]}"')
    return problemas, medidas


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--chrome', required=True)
    ap.add_argument('--sentinela', default='/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',
                    help='única fonte "instalada" durante o teste; precisa ser serifada')
    ap.add_argument('--saida', default=None, help='pasta para relatorio.json e capturas')
    args = ap.parse_args()
    saida = Path(args.saida) if args.saida else None
    if saida:
        saida.mkdir(parents=True, exist_ok=True)

    tmp = Path(tempfile.mkdtemp())
    pasta = tmp / 'sentinela'
    pasta.mkdir()
    (pasta / Path(args.sentinela).name).write_bytes(Path(args.sentinela).read_bytes())
    conf = tmp / 'fonts.conf'
    conf.write_text(f'<?xml version="1.0"?><fontconfig><dir>{pasta}</dir><cachedir>{tmp}/cache</cachedir></fontconfig>')
    env = dict(os.environ, FONTCONFIG_FILE=str(conf))

    arquivos = sorted(RAIZ.glob('estudos/*/diagramas/**/*.svg'))
    relatorio, total = [], 0
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=args.chrome, env=env)
        pagina = nav.new_page()
        cdp = pagina.context.new_cdp_session(pagina)
        # controle: um texto pedindo Arial só pode cair na sentinela
        pagina.set_content('<p style="font-family:Arial,sans-serif" id="c">controle</p>')
        cdp.send('DOM.enable'); cdp.send('CSS.enable')
        raiz = cdp.send('DOM.getDocument')['root']['nodeId']
        no = cdp.send('DOM.querySelector', {'nodeId': raiz, 'selector': '#c'})['nodeId']
        controle = cdp.send('CSS.getPlatformFontsForNode', {'nodeId': no})['fonts']
        print(f'controle (texto em Arial): {[f["familyName"] for f in controle]}')

        for arq in arquivos:
            tipo = 'estreito' if 'estreito' in arq.parts else 'horizontal'
            pagina.goto(arq.as_uri())
            pagina.evaluate('document.fonts.ready.then(() => true)')
            faces = pagina.evaluate("[...document.fonts].map(f => ({familia: f.family.replace(/\"/g,''), peso: f.weight, status: f.status}))")
            cdp.send('DOM.enable'); cdp.send('CSS.enable')
            raiz = cdp.send('DOM.getDocument', {'depth': -1})['root']['nodeId']
            nos = cdp.send('DOM.querySelectorAll', {'nodeId': raiz, 'selector': 'text, tspan'})['nodeIds']
            usadas = {}
            for n in nos:
                for f in cdp.send('CSS.getPlatformFontsForNode', {'nodeId': n})['fonts']:
                    k = (f['familyName'], f.get('isCustomFont', False))
                    usadas[k] = usadas.get(k, 0) + f['glyphCount']
            geo = pagina.evaluate(JS_GEOMETRIA)
            escala = LARGURA[tipo] / geo['vb'][2]
            problemas, medidas = analisa(geo, escala)
            for f in faces:
                if f['status'] != 'loaded':
                    problemas.append(f'face não carregada: {f}')
            if not faces:
                problemas.append('nenhuma face embutida')
            for (familia, custom), n in usadas.items():
                if not custom or not familia.startswith('Diagrama '):
                    problemas.append(f'fonte fora das embutidas: {familia} ({n} glifos)')
            total += len(problemas)
            rel = arq.relative_to(RAIZ).as_posix()
            relatorio.append({'arquivo': rel, 'tipo': tipo, 'faces': faces,
                              'fontes_efetivas': [{'familia': k[0], 'embutida': k[1], 'glifos': v} for k, v in usadas.items()],
                              'textos': len(medidas), 'menor_px': min(m['px'] for m in medidas),
                              'menor_contraste': min(m['contraste'] for m in medidas if m['contraste']),
                              'problemas': problemas})
            efetivas = ', '.join(f'{k[0]}{"" if k[1] else " (SISTEMA)"}: {v}' for k, v in usadas.items())
            print(f'{"ERRO" if problemas else "ok  "} {rel}\n     faces {len(faces)} carregadas | {efetivas} | '
                  f'{len(medidas)} textos, menor {relatorio[-1]["menor_px"]} px, menor contraste {relatorio[-1]["menor_contraste"]}:1')
            for pr in problemas:
                print(f'     - {pr}')
            if saida:
                img = nav.new_page()
                img.set_viewport_size({'width': LARGURA[tipo] + 24, 'height': 100})
                pagina_img = saida / '_captura.html'   # file:// para poder carregar o SVG local
                pagina_img.write_text(f'<body style="margin:12px;background:#0d1117"><img src="{arq.as_uri()}" '
                                      f'style="width:{LARGURA[tipo]}px;display:block"></body>', encoding='utf-8')
                img.goto(pagina_img.as_uri())
                img.wait_for_function('document.images[0].complete && document.images[0].naturalWidth > 0')
                img.wait_for_timeout(300)
                img.screenshot(path=str(saida / (rel.replace('/', '__') + '.png')), full_page=True)
                img.close()
        nav.close()
    if saida:
        (saida / '_captura.html').unlink(missing_ok=True)
        (saida / 'relatorio.json').write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'{len(arquivos)} SVGs, {total} problema(s)')
    return 1 if total else 0


if __name__ == '__main__':
    sys.exit(main())
