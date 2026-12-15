"""Elementos gráficos do tema preto (experimento): anéis de fundo e logo AD."""

import math
from urllib.parse import quote

CX, CY = 672, 378  # centro do desenho (1344 x 756)


def uri(svg: str) -> str:
    """SVG -> data URI para usar em CSS (url(...))."""
    return "data:image/svg+xml," + quote(svg, safe="")


def _arco(r, a0, a1):
    x0, y0 = CX + r * math.cos(math.radians(a0)), CY + r * math.sin(math.radians(a0))
    x1, y1 = CX + r * math.cos(math.radians(a1)), CY + r * math.sin(math.radians(a1))
    grande = 1 if abs(a1 - a0) > 180 else 0
    sentido = 1 if a1 > a0 else 0
    return f"M{x0:.1f} {y0:.1f} A{r} {r} 0 {grande} {sentido} {x1:.1f} {y1:.1f}"


def _pt(r, ang):
    return CX + r * math.cos(math.radians(ang)), CY + r * math.sin(math.radians(ang))


def aneis(escuro=True, k=1.0):
    """Anéis concêntricos estilo HUD. k escala a intensidade (0..1+)."""
    base = "#ffffff" if escuro else "#0b0e14"
    azul = "#8fb0e6" if escuro else "#3d5f99"

    def o(v):
        return f"{min(1.0, v * k):.3f}"

    p = []

    def circ(r, op, w=1.0, cor=base, pontilhado=None):
        ex = f' stroke-dasharray="{pontilhado}" stroke-linecap="round"' if pontilhado else ""
        p.append(f'<circle cx="{CX}" cy="{CY}" r="{r}" fill="none" stroke="{cor}" '
                 f'stroke-opacity="{o(op)}" stroke-width="{w}"{ex}/>')

    def arco(r, a0, a1, op, w=1.4, cor=base):
        p.append(f'<path d="{_arco(r, a0, a1)}" fill="none" stroke="{cor}" '
                 f'stroke-opacity="{o(op)}" stroke-width="{w}" stroke-linecap="round"/>')

    def ponto(x, y, r, op, cor=base):
        p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{cor}" fill-opacity="{o(op)}"/>')

    # linhas de mira
    p.append(
        '<defs><linearGradient id="h" x1="0" x2="1" y1="0" y2="0">'
        f'<stop offset="0" stop-color="{base}" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{base}" stop-opacity="{o(.16)}"/>'
        f'<stop offset="1" stop-color="{base}" stop-opacity="0"/></linearGradient></defs>')
    p.append(f'<line x1="{CX}" y1="0" x2="{CX}" y2="756" stroke="{base}" stroke-opacity="{o(.07)}"/>')
    p.append(f'<rect x="300" y="{CY}" width="744" height="1" fill="url(#h)"/>')
    for x in (362, 982):
        p.append(f'<path d="M{x - 5} {CY}H{x + 5}M{x} {CY - 5}V{CY + 5}" stroke="{base}" '
                 f'stroke-opacity="{o(.35)}" fill="none"/>')

    # anéis
    circ(478, .20)
    circ(337, .14)
    circ(283, .12)
    circ(256, .36, 1.4, pontilhado="0.1 6")
    circ(240, .22, 1.2, pontilhado="0.1 9")
    circ(219, .50, 1.2, azul)

    # trechos em destaque e nós
    for a0, a1 in ((-150, -114), (-66, -30), (114, 150), (30, 66)):
        arco(337, a0, a1, .55)
    for ang in (-114, -66, 114, 66):
        x, y = _pt(337, ang)
        ponto(x, y, 3, .75)
    arco(277, 168, 192, .65, 1.3)
    arco(277, -12, 12, .65, 1.3)
    for ang in (180, 0):
        x, y = _pt(283, ang)
        ponto(x, y, 2.6, .8)
    for ang in (-141, -39, 150, 30):
        x, y = _pt(219, ang)
        ponto(x, y, 2.6, .8, azul)

    # detalhes pequenos
    for x in (360, 368, 376):
        ponto(x, 326, 1.3, .45)
    for x in (965, 973, 981):
        ponto(x, 428, 1.3, .45)
    for x, y in ((1053, 202), (452, 552), (285, 590), (1090, 640), (230, 160)):
        ponto(x, y, 1.1, .45)

    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1344" height="756" viewBox="0 0 1344 756">'
            + "".join(p) + "</svg>")


def logo_notch(escuro=True):
    """Aba do topo com o logo AD em preto (HTML pronto, posição fixa)."""
    if escuro:
        barra, barra_b = "#0b0d10", "#1b2028"
        aba, aba_b, linha = "#07090c", "#2b313b", "#ffffff"
    else:
        barra, barra_b = "#e6e8ec", "#d3d7de"
        aba, aba_b, linha = "#ffffff", "#cfd3da", "#000000"
    svg = f"""
<svg viewBox="0 0 360 56" width="360" height="56" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="le" x1="0" x2="1"><stop offset="0" stop-color="{linha}" stop-opacity="0"/>
      <stop offset="1" stop-color="{linha}" stop-opacity=".35"/></linearGradient>
    <linearGradient id="ld" x1="1" x2="0"><stop offset="0" stop-color="{linha}" stop-opacity="0"/>
      <stop offset="1" stop-color="{linha}" stop-opacity=".35"/></linearGradient>
  </defs>
  <rect x="40" y="24" width="78" height="1" fill="url(#le)"/>
  <rect x="78" y="32" width="40" height="1" fill="url(#le)" opacity=".7"/>
  <rect x="242" y="24" width="78" height="1" fill="url(#ld)"/>
  <rect x="242" y="32" width="40" height="1" fill="url(#ld)" opacity=".7"/>
  <path d="M122 0 L136 41 Q138 49 146 49 L214 49 Q222 49 224 41 L238 0 Z"
        fill="{aba}" stroke="{aba_b}"/>
  <rect x="152" y="12" width="26" height="24" rx="4" fill="#000" stroke="#5a616f"/>
  <rect x="182" y="12" width="26" height="24" rx="4" fill="#000" stroke="#5a616f"/>
  <polyline points="158.5,30 165,17 171.5,30" fill="none" stroke="#f3f4f6" stroke-width="2.6"
            stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M189 17 H194 A6.5 6.5 0 0 1 194 30 H189 Z" fill="none" stroke="#f3f4f6"
        stroke-width="2.6" stroke-linejoin="round"/>
</svg>"""
    return (f'<div class="topo"><div class="topo-barra" style="background:{barra};'
            f'border-bottom:1px solid {barra_b}"></div>{svg}</div>')


ICONE_USUARIO = ("<svg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' "
                 "fill='none' stroke='{c}' stroke-width='1.8' stroke-linecap='round' "
                 "stroke-linejoin='round'><circle cx='12' cy='8' r='4'/>"
                 "<path d='M4 21c0-4.4 3.6-8 8-8s8 3.6 8 8'/></svg>")
ICONE_CADEADO = ("<svg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' "
                 "fill='none' stroke='{c}' stroke-width='1.8' stroke-linecap='round' "
                 "stroke-linejoin='round'><rect x='5' y='11' width='14' height='9' rx='2'/>"
                 "<path d='M8 11V8a4 4 0 0 1 8 0v3'/></svg>")
