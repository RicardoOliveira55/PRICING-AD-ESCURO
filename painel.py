import datetime as dt
import hashlib
import html
import io

import pandas as pd
import streamlit as st

import armazenamento
import execucoes as ex
import tema_preto as tp

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

STATUS = {
    "executando": ("Executando", "run"),
    "concluida": ("Concluída", "ok"),
    "alertas": ("Com alertas", "warn"),
    "erro": ("Erro", "err"),
}
CORES_OP = {
    "NOVO": "#f3f4f6",
    "REFINANCIAMENTO": "#aab4c5",
    "PORTABILIDADE": "#6f7a8f",
    "REFIN DA PORTABILIDADE": "#444c5b",
}
PALETA = ["#f3f4f6", "#aab4c5", "#6f7a8f", "#444c5b", "#2b303a", "#1d2128"]

PAGINAS = [
    ("Nova execução", ":material/play_circle:"),
    ("Acompanhamento", ":material/monitoring:"),
    ("Arquivos", ":material/folder_open:"),
    ("Relatórios", ":material/assessment:"),
]

# ----------------------------------------------------------------------
# Estilo (mesma paleta do login)
# ----------------------------------------------------------------------
ESTILO = """
#MainMenu, footer, [data-testid="stToolbarActions"], [data-testid="stMainMenu"],
[data-testid="stAppDeployButton"], [data-testid="stDeployButton"] {display: none !important;}

header[data-testid="stHeader"] {background: transparent; pointer-events: none; height: 2.6rem;}
header[data-testid="stHeader"] button, [data-testid="stExpandSidebarButton"],
[data-testid="collapsedControl"] {pointer-events: auto; color: #ffffff;}

.stApp {
    background:
        radial-gradient(circle at 88% 92%, rgba(88, 51, 160, 0.18) 0%, transparent 40%),
        radial-gradient(circle at 12% 10%, #12203d 0%, #060913 55%, #04060d 100%);
    color: #ffffff;
}
.block-container {padding-top: 2.6rem; padding-bottom: 1rem; max-width: 1400px;}
[data-testid="stVerticalBlock"] {gap: 0.7rem;}

/* ---------- SIDEBAR ---------- */
[data-testid="stSidebar"] {background: #0a1020; border-right: 1px solid #1e293b;}
[data-testid="stSidebarHeader"] {
    position: absolute; top: .7rem; right: .4rem; z-index: 20;
    padding: 0; height: auto; background: transparent;
}
[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapseButton"] button {
    opacity: 1 !important; visibility: visible !important; color: #94a3b8;
}
[data-testid="stSidebarUserContent"] {padding-top: 1.1rem;}

.brand {display: flex; align-items: center; gap: .7rem; margin-bottom: .6rem;}
.logo-box {
    background-color: #131b2e; padding: 9px 11px; border-radius: 13px;
    border: 1px solid #1e293b; display: flex; gap: 2px;
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.45);
}
.logo-box svg {display: block; width: 28px; height: 26px; background: #00e5ff;}
.logo-box svg:first-child {border-radius: 5px 0 0 5px;}
.logo-box svg:last-child {border-radius: 0 5px 5px 0;}
.brand-nome {font-weight: 700; font-size: 1rem; line-height: 1.1;}
.brand-sub {color: #64748b; font-size: .7rem; margin-top: 2px;}

[data-testid="stSidebar"] .stButton > button {
    width: 100%; justify-content: flex-start; background: transparent;
    border: 1px solid transparent; color: #94a3b8; border-radius: 10px;
    padding: .55rem .8rem; font-weight: 500; box-shadow: none;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(148, 163, 184, .08); color: #ffffff; border-color: transparent;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"],
[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(90deg, rgba(59, 130, 246, .25), rgba(139, 92, 246, .10));
    border: 1px solid rgba(59, 130, 246, .40); color: #ffffff;
}
.side-foot {margin-top: 1.2rem; color: #64748b; font-size: .72rem; line-height: 1.5;}

/* ---------- CABEÇALHO DA PÁGINA ---------- */
.page-title {font-size: 1.55rem; font-weight: 700; line-height: 1.2; margin: 0;}
.page-sub {color: #8ba3c7; font-size: .85rem; margin: .15rem 0 0 0;}
.user-chip {display: flex; align-items: center; gap: .55rem; justify-content: flex-end;
            color: #cbd5e1; font-size: .85rem; height: 40px;}
.user-chip .av {
    width: 30px; height: 30px; border-radius: 50%; color: #060913; font-weight: 800;
    background: linear-gradient(135deg, #22d3ee, #8b5cf6);
    display: flex; align-items: center; justify-content: center;
}

/* ---------- CARTÕES ---------- */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: #0c1222; border: 1px solid #1e293b !important; border-radius: 16px;
    box-shadow: 0 12px 30px rgba(0, 0, 0, .35);
}
.st-key-card_entrada, .st-key-card_resultado, .st-key-card_detalhe {position: relative; overflow: hidden;}
.st-key-card_entrada::before, .st-key-card_resultado::before, .st-key-card_detalhe::before {
    content: ""; position: absolute; top: 0; left: 0; right: 0; height: 3px; z-index: 2;
    background: linear-gradient(90deg, #3b82f6 0%, #8b5cf6 50%, #10b981 100%);
}
.card-titulo {font-size: .72rem; letter-spacing: .12em; text-transform: uppercase;
              color: #64748b; font-weight: 700;}
.sec {font-size: .72rem; letter-spacing: .1em; text-transform: uppercase; color: #64748b;
      font-weight: 700; margin: .2rem 0 -.2rem 0;}

/* ---------- CHIPS, KPIs, BARRA DE OPERAÇÕES ---------- */
.chip {display: inline-flex; align-items: center; gap: .4rem; padding: .22rem .7rem;
       border-radius: 999px; font-size: .78rem; font-weight: 600; border: 1px solid;}
.chip::before {content: ""; width: 7px; height: 7px; border-radius: 50%; background: currentColor;}
.chip.ok {background: rgba(16, 185, 129, .12); color: #34d399; border-color: rgba(16, 185, 129, .35);}
.chip.warn {background: rgba(245, 158, 11, .12); color: #fbbf24; border-color: rgba(245, 158, 11, .35);}
.chip.err {background: rgba(244, 63, 94, .12); color: #fb7185; border-color: rgba(244, 63, 94, .35);}
.chip.run {background: rgba(59, 130, 246, .12); color: #60a5fa; border-color: rgba(59, 130, 246, .35);}

.res-top {display: flex; align-items: center; gap: .7rem; flex-wrap: wrap;}
.res-meta {color: #e2e8f0; font-size: .9rem;}
.res-meta2 {color: #64748b; font-size: .8rem; margin-left: auto;}
.res-file {color: #64748b; font-size: .75rem; margin-top: -.25rem;
           white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}

.kpis {display: grid; grid-template-columns: repeat(var(--n, 4), 1fr); gap: .6rem;}
.kpi {position: relative; background: #0f172a; border: 1px solid #1e293b; border-radius: 12px;
      padding: .7rem .85rem .6rem; overflow: hidden;}
.kpi::before {content: ""; position: absolute; left: 0; top: 0; right: 0; height: 3px; background: var(--c);}
.kl {color: #8ba3c7; font-size: .72rem; font-weight: 600;}
.kv {font-size: 1.65rem; font-weight: 700; line-height: 1.15; margin-top: .15rem;}

.ops-bar {display: flex; height: 10px; border-radius: 999px; overflow: hidden; background: #0f172a; gap: 2px;}
.ops-bar span {display: block; height: 100%;}
.ops-leg {display: flex; flex-wrap: wrap; gap: .35rem 1.1rem; margin-top: .55rem;
          font-size: .78rem; color: #94a3b8;}
.ops-leg i {display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: .35rem;}
.ops-leg b {color: #ffffff;}

.msg {border-radius: 12px; padding: .8rem 1rem; font-size: .88rem; border: 1px solid;}
.msg.err {background: rgba(244, 63, 94, .10); color: #fda4af; border-color: rgba(244, 63, 94, .35);}
.msg.warn {background: rgba(245, 158, 11, .10); color: #fcd34d; border-color: rgba(245, 158, 11, .35);}
.msg.info {background: rgba(59, 130, 246, .10); color: #93c5fd; border-color: rgba(59, 130, 246, .30);}

.vazio {text-align: center; padding: 3.2rem 1rem; color: #64748b;}
.vazio svg {width: 46px; height: 46px; margin-bottom: .6rem;}
.vazio b {display: block; color: #cbd5e1; font-size: 1rem; margin-bottom: .25rem;}

.run-bar {height: 6px; border-radius: 999px; background: #0f172a; overflow: hidden;
          position: relative; margin-top: .6rem;}
.run-bar::after {content: ""; position: absolute; inset: 0; width: 40%;
                 background: linear-gradient(90deg, #3b82f6, #8b5cf6, #10b981);
                 animation: mover 1.1s ease-in-out infinite;}
@keyframes mover {0% {transform: translateX(-100%);} 100% {transform: translateX(260%);}}

.fn {font-size: .68rem; color: #64748b; white-space: nowrap; overflow: hidden;
     text-overflow: ellipsis; margin-top: -.45rem;}

/* ---------- CAMPOS (todas as camadas na mesma cor) ---------- */
[data-testid="stWidgetLabel"] p, label p {color: #94a3b8 !important; font-size: .82rem !important; font-weight: 600 !important;}
[data-testid="stTextInputRootElement"], [data-baseweb="input"], [data-baseweb="base-input"],
[data-baseweb="input"] > div, [data-baseweb="select"] > div, [data-testid="stDateInputField"] {
    background-color: #0f172a !important;
}
[data-baseweb="input"], [data-baseweb="select"] > div {
    border: 1px solid #1e293b !important; border-radius: 10px !important;
}
[data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within {
    border-color: #3b82f6 !important; box-shadow: 0 0 0 1px #3b82f6 !important;
}
[data-baseweb="input"] input, [data-baseweb="select"] input {color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important; font-weight: 500;}
[data-baseweb="popover"] ul, [data-baseweb="menu"] {background-color: #0f172a !important;}

[data-testid="stFileUploaderDropzone"] {
    background-color: #0f172a; border: 1px dashed #334155; border-radius: 12px; padding: .6rem .8rem;
}

/* ---------- BOTÕES ---------- */
.stButton > button, [data-testid="stDownloadButton"] > button, [data-testid="stPopover"] > button {
    width: 100%; border-radius: 10px; border: 1px solid #1e293b; background-color: #0f172a;
    color: #ffffff; padding: .5rem 1rem; font-weight: 500;
}
.stButton > button:hover, [data-testid="stDownloadButton"] > button:hover,
[data-testid="stPopover"] > button:hover {border-color: #3b82f6; color: #ffffff;}
.stButton > button:disabled {opacity: .45;}
[data-testid="stMain"] .stButton > button[kind="primary"],
[data-testid="stMain"] .stButton > button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(90deg, #3b82f6, #1d4ed8); border: none; font-weight: 700;
    box-shadow: 0 6px 20px rgba(37, 99, 235, .40);
}
.st-key-btn_sair button {background: transparent; color: #cbd5e1;}
.st-key-btn_sair button:hover {border-color: #f43f5e; color: #fda4af;}

[data-testid="stElementContainer"]:has(> [data-testid="stButton"]),
[data-testid="stElementContainer"]:has(> [data-testid="stDownloadButton"]),
[data-testid="stDownloadButton"], div[data-testid="stButton"] {width: 100% !important;}

/* ---------- ABAS / TABELAS ---------- */
.stTabs [data-baseweb="tab-list"] {gap: .4rem; border-bottom: 1px solid #1e293b;}
.stTabs [data-baseweb="tab"] {color: #94a3b8; padding: .5rem 1rem;}
.stTabs [aria-selected="true"] {color: #ffffff;}
[data-testid="stDataFrame"] {border: 1px solid #1e293b; border-radius: 12px; overflow: hidden;}

@media (max-width: 900px) {.kpis {grid-template-columns: repeat(2, 1fr);}}
"""

OVERRIDE = r"""

/* ======================= TEMA PRETO (discreto) ======================= */
.stApp {
    background:
        radial-gradient(circle at 50% 42%, rgba(40, 48, 62, .12) 0%, transparent 55%),
        url("__ANEIS__") center center / cover no-repeat fixed,
        #000000 !important;
}
[data-testid="stSidebar"] {background: #000000; border-right: 1px solid #14171c;}
.logo-box {background: #000000; border: 1px solid #2a2f38; box-shadow: none;}
.logo-box svg {background: #000000; box-shadow: inset 0 0 0 1px #343a46;}
.logo-box svg polyline, .logo-box svg path {stroke: #f3f4f6;}
.brand-sub, .side-foot, .card-titulo, .sec, .res-meta2, .res-file, .fn {color: #5f6672;}
.page-sub, .kl {color: #8a909c;}
.user-chip {color: #c9ced6;}
.user-chip .av {background: #e5e7eb; color: #000000;}

[data-testid="stSidebar"] .stButton > button {color: #8a909c;}
[data-testid="stSidebar"] .stButton > button:hover {background: rgba(255, 255, 255, .05); color: #ffffff;}
[data-testid="stSidebar"] .stButton > button[kind="primary"],
[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"] {
    background: rgba(255, 255, 255, .06); border: 1px solid rgba(255, 255, 255, .16); color: #ffffff;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(7, 8, 10, .92); border: 1px solid #1a1d23 !important;
    border-radius: 14px; box-shadow: none;
}
.st-key-card_entrada::before, .st-key-card_resultado::before, .st-key-card_detalhe::before {
    height: 1px; background: linear-gradient(90deg, transparent, rgba(255, 255, 255, .40), transparent);
}

.kpi {background: #0a0b0e; border: 1px solid #1a1d23;}
.kpi::before {height: 1px; background: linear-gradient(90deg, rgba(255, 255, 255, .50), transparent);}
.ops-bar {background: #0a0b0e;}
.ops-leg {color: #8a909c;}
.chip.ok {background: rgba(127, 200, 160, .08); color: #86c9a5; border-color: rgba(127, 200, 160, .28);}
.chip.warn {background: rgba(214, 178, 102, .08); color: #d6b266; border-color: rgba(214, 178, 102, .28);}
.chip.err {background: rgba(217, 138, 149, .08); color: #d98a95; border-color: rgba(217, 138, 149, .28);}
.chip.run {background: rgba(157, 176, 208, .08); color: #9db0d0; border-color: rgba(157, 176, 208, .28);}
.msg.err {background: rgba(217, 138, 149, .07); color: #e3a6af; border-color: rgba(217, 138, 149, .28);}
.msg.warn {background: rgba(214, 178, 102, .07); color: #e0c585; border-color: rgba(214, 178, 102, .28);}
.msg.info {background: rgba(255, 255, 255, .04); color: #aab4c5; border-color: #23272f;}
.run-bar {background: #0a0b0e;}
.run-bar::after {background: linear-gradient(90deg, transparent, #e5e7eb, transparent);}

[data-testid="stWidgetLabel"] p, label p {color: #8a909c !important;}
[data-testid="stTextInputRootElement"], [data-baseweb="input"], [data-baseweb="base-input"],
[data-baseweb="input"] > div, [data-baseweb="select"] > div, [data-testid="stDateInputField"] {
    background-color: #0a0b0e !important;
}
[data-baseweb="input"], [data-baseweb="select"] > div {border: 1px solid #1f232b !important;}
[data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within {
    border-color: #8fa0bf !important; box-shadow: 0 0 0 1px #8fa0bf !important;
}
[data-baseweb="popover"] ul, [data-baseweb="menu"] {background-color: #0a0b0e !important;}
[data-testid="stFileUploaderDropzone"] {background-color: #0a0b0e; border: 1px dashed #2a2f38;}

.stButton > button, [data-testid="stDownloadButton"] > button, [data-testid="stPopover"] > button {
    background-color: #0a0b0e; border: 1px solid #1f232b; color: #e5e7eb;
}
.stButton > button:hover, [data-testid="stDownloadButton"] > button:hover,
[data-testid="stPopover"] > button:hover {border-color: #8fa0bf; color: #ffffff;}
[data-testid="stMain"] .stButton > button[kind="primary"],
[data-testid="stMain"] .stButton > button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(90deg, #46536c 0%, #6a7893 55%, #4b5973 100%);
    border: 1px solid rgba(255, 255, 255, .22); font-weight: 600;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, .22);
}
.st-key-btn_sair button:hover {border-color: #d98a95; color: #e3a6af;}
.stTabs [data-baseweb="tab-list"] {border-bottom: 1px solid #1a1d23;}
.stTabs [data-baseweb="tab"] {color: #8a909c;}
[data-testid="stDataFrame"] {border: 1px solid #1a1d23;}
"""

LOGO = """
<div class="brand">
  <div class="logo-box">
    <svg viewBox="0 0 40 37" xmlns="http://www.w3.org/2000/svg">
      <polyline points="12.5,26 20,11 27.5,26" fill="none" stroke="#0a1424"
                stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    <svg viewBox="0 0 40 37" xmlns="http://www.w3.org/2000/svg">
      <path d="M14 11 H20 A7.5 7.5 0 0 1 20 26 H14 Z" fill="none" stroke="#0a1424"
            stroke-width="3.6" stroke-linejoin="round"/>
    </svg>
  </div>
  <div><div class="brand-nome">PRICING AD</div><div class="brand-sub">Gestão de bancos</div></div>
</div>
"""

ICONE_UPLOAD = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="#8a909c" stroke-width="1.6" '
    'stroke-linecap="round" stroke-linejoin="round"><path d="M12 16V4m0 0L7 9m5-5 5 5"/>'
    '<path d="M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/></svg>'
)


# ----------------------------------------------------------------------
# Auxiliares
# ----------------------------------------------------------------------
_e = html.escape


def _seguro(fn, *args, **kw):
    """Chama o widget com os parâmetros novos e recua se a versão do Streamlit não os tiver."""
    for retirar in ((), ("width",), ("width", "icon")):
        try:
            return fn(*args, **{k: v for k, v in kw.items() if k not in retirar})
        except TypeError:
            continue
    return fn(*args)


def _card(key):
    try:
        return st.container(border=True, key=key)
    except TypeError:
        return st.container(border=True)


def _dt(iso):
    return dt.datetime.fromisoformat(iso) if iso else None


def _fmt_dh(iso):
    d = _dt(iso)
    return d.strftime("%d/%m/%Y %H:%M") if d else "-"


def _fmt_data(iso):
    return dt.date.fromisoformat(iso).strftime("%d/%m/%Y") if iso else "-"


def _fmt_dur(s):
    if s is None:
        return "-"
    return f"{s:.1f}s" if s < 60 else f"{int(s // 60)}min {int(s % 60)}s"


def _fmt_tam(b):
    if not b:
        return "-"
    return f"{b / 1024:.0f} KB" if b < 1024 * 1024 else f"{b / 1024 / 1024:.1f} MB"


def _n_prob(meta):
    r = meta.get("resumo") or {}
    return r.get("n_problemas", len(r.get("problemas") or []))


def _kpis(itens, colunas=4):
    """itens: [(rótulo, valor, cor)]"""
    cel = "".join(
        f'<div class="kpi" style="--c:{c}"><div class="kl">{_e(str(l))}</div>'
        f'<div class="kv">{_e(str(v))}</div></div>' for l, v, c in itens)
    st.markdown(f'<div class="kpis" style="--n:{colunas}">{cel}</div>', unsafe_allow_html=True)


def _ops(por_op):
    total = sum(por_op.values()) or 1
    segs, leg = [], []
    for i, (op, n) in enumerate(por_op.items()):
        cor = CORES_OP.get(op, PALETA[(i + 4) % len(PALETA)])
        segs.append(f'<span style="width:{n / total * 100:.2f}%;background:{cor}"></span>')
        leg.append(f'<span><i style="background:{cor}"></i>{_e(op.title())} <b>{n}</b></span>')
    st.markdown(f'<div class="ops-bar">{"".join(segs)}</div><div class="ops-leg">{"".join(leg)}</div>',
                unsafe_allow_html=True)


def _vazio(titulo, texto):
    st.markdown(f'<div class="vazio">{ICONE_UPLOAD}<b>{_e(titulo)}</b>{_e(texto)}</div>',
                unsafe_allow_html=True)


def _rotulo(m):
    rot = STATUS.get(m["status"], (m["status"], ""))[0]
    return f"{_fmt_dh(m['inicio'])} · {m['script']} · {m['convenio']} · {rot}"


@st.cache_data(show_spinner=False)
def _analisar(chave, nome, conteudo):
    return ex.analisar_planilha(chave, nome, conteudo)


# ----------------------------------------------------------------------
# Painel de resultado (compacto, cabe na tela)
# ----------------------------------------------------------------------
def _painel(meta, ctx):
    rot, cls = STATUS.get(meta["status"], (meta["status"], "run"))
    st.markdown(
        f'<div class="res-top"><span class="chip {cls}">{rot}</span>'
        f'<span class="res-meta"><b>{_e(meta["script"])}</b> · {_e(meta["convenio"])} · '
        f'vigência {_fmt_data(meta["vigencia"])}</span>'
        f'<span class="res-meta2">{_fmt_dh(meta["inicio"])} · {_fmt_dur(meta.get("duracao_s"))}</span></div>'
        f'<div class="res-file">{_e(meta["arquivo_origem"])}</div>',
        unsafe_allow_html=True,
    )

    if meta["status"] == "executando":
        st.markdown('<div class="run-bar"></div>', unsafe_allow_html=True)
        return
    if meta["status"] == "erro":
        st.markdown(f'<div class="msg err">{_e(meta.get("erro", "Erro desconhecido."))}</div>',
                    unsafe_allow_html=True)
        if meta.get("traceback"):
            with st.popover("Detalhes técnicos"):
                st.code(meta["traceback"])
        return

    r = meta.get("resumo") or {}
    _kpis([
        ("Linhas na origem", r.get("linhas_origem", 0), "#22d3ee"),
        ("Regras", r.get("regras", 0), "#3b82f6"),
        ("Entidade", r.get("entidade", 0), "#8b5cf6"),
        ("Tabela", r.get("tabela", 0), "#10b981"),
    ])
    if r.get("por_op"):
        _ops(r["por_op"])

    n = _n_prob(meta)
    if n:
        with st.popover(f"⚠ {n} ponto(s) para verificar"):
            if r.get("erros"):
                st.markdown(f'<div class="msg err">{r["erros"]} linha(s) com erro foram gravadas com 0 '
                            'em todos os campos. Corrija ou remova antes de importar.</div>',
                            unsafe_allow_html=True)
            for p in (r.get("problemas") or [])[:30]:
                st.markdown(f"- {p}")
            if n > len(r.get("problemas") or []):
                st.caption(f"... e mais {n - len(r.get('problemas') or [])}")
    else:
        st.markdown('<span class="chip ok">Validações OK, sem pendências</span>', unsafe_allow_html=True)

    disp = ex.arquivos_disponiveis(meta)
    if disp:
        st.markdown('<div class="sec">Arquivos gerados</div>', unsafe_allow_html=True)
        cols = st.columns(2)
        for i, (tipo, nome) in enumerate(disp.items()):
            dados = ex.ler_arquivo(meta["usuario"], meta["id"], nome)
            with cols[i % 2]:
                _seguro(st.download_button, tipo, dados, file_name=nome, mime=XLSX,
                        key=f"dl_{ctx}_{meta['id']}_{tipo}", icon=":material/download:", width="stretch")
                st.markdown(f'<div class="fn" title="{_e(nome)}">{_e(nome)}</div>', unsafe_allow_html=True)
        z1, z2 = st.columns(2)
        with z1:
            _seguro(st.download_button, "Baixar todos (.zip)", ex.zip_bytes(meta["usuario"], meta["id"]),
                    file_name=f"{meta['script']}_{meta['convenio']}_{meta['id']}.zip".replace(" ", "_"),
                    mime="application/zip", key=f"zip_{ctx}_{meta['id']}",
                    icon=":material/folder_zip:", width="stretch")
        with z2:
            orig = ex.ler_origem_bytes(meta["usuario"], meta["id"])
            if orig:
                _seguro(st.download_button, "Planilha original", orig, file_name=meta["arquivo_origem"],
                        key=f"orig_{ctx}_{meta['id']}", icon=":material/description:", width="stretch")
    elif meta.get("arquivos"):
        st.markdown('<div class="msg info">Os arquivos desta execução expiraram no servidor. '
                    'Os dados continuam no histórico e nos relatórios.</div>', unsafe_allow_html=True)


# ----------------------------------------------------------------------
# Cabeçalho
# ----------------------------------------------------------------------
def _cabecalho(titulo, subtitulo, usuario, sair):
    c1, c2, c3 = st.columns([6, 2.4, 1.2], vertical_alignment="center")
    c1.markdown(f'<div class="page-title">{_e(titulo)}</div><div class="page-sub">{_e(subtitulo)}</div>',
                unsafe_allow_html=True)
    c2.markdown(f'<div class="user-chip"><div class="av">{_e(usuario[:1].upper())}</div>'
                f'<span>{_e(usuario)}</span></div>', unsafe_allow_html=True)
    with c3:
        if _seguro(st.button, "Sair", icon=":material/logout:", key="btn_sair", width="stretch"):
            sair()


# ----------------------------------------------------------------------
# Página: Nova execução
# ----------------------------------------------------------------------
def pagina_executar(usuario, sair):
    _cabecalho("Nova execução", "Importe a planilha do banco e gere os arquivos de importação", usuario, sair)

    if "uploader_key" not in st.session_state:
        st.session_state.uploader_key = 0

    col_e, col_r = st.columns([5, 7], gap="medium")

    with col_r:
        with _card("card_resultado"):
            st.markdown('<div class="card-titulo">Resultado</div>', unsafe_allow_html=True)
            slot = st.empty()

    with col_e:
        with _card("card_entrada"):
            st.markdown('<div class="card-titulo">Entrada</div>', unsafe_allow_html=True)
            chave = st.selectbox("Script / Banco", list(ex.SCRIPTS))
            arquivo = st.file_uploader(
                "Planilha do banco (.xlsx)", type=["xlsx", "xlsm"],
                key=f"up_{st.session_state.uploader_key}",
            )

            convenio, vigencia, info = "", dt.date.today(), None
            if arquivo is not None:
                conteudo = arquivo.getvalue()
                sha = hashlib.md5(conteudo).hexdigest()[:10]
                try:
                    info = _analisar(chave, arquivo.name, conteudo)
                except Exception as e:  # noqa
                    st.markdown(f'<div class="msg err">Não foi possível ler a planilha: {_e(str(e))}</div>',
                                unsafe_allow_html=True)
                if info:
                    padrao = info["convenios"][0] if info["convenios"] else ""
                    p1, p2 = st.columns(2)
                    with p1:
                        convenio = st.text_input("Convênio", value=padrao, key=f"conv_{sha}").strip()
                    with p2:
                        vigencia = st.date_input("Data (vigência)", value=dt.date.today(),
                                                 format="DD/MM/YYYY", key=f"vig_{sha}")
                    txt = f"{info['linhas']} linhas lidas"
                    if info["data_arquivo"]:
                        txt += f" · Início no arquivo do banco: {info['data_arquivo']:%d/%m/%Y}"
                    st.caption(txt)
                    if len(info["convenios"]) > 1:
                        st.caption(f"⚠ A planilha tem {len(info['convenios'])} empregadores "
                                   f"({', '.join(info['convenios'][:4])}); todas as linhas serão gravadas "
                                   "com o convênio informado.")

            b1, b2 = st.columns([3, 2])
            with b1:
                pronto = bool(arquivo is not None and info and convenio)
                executar = _seguro(st.button, "Executar conversão", type="primary", key="btn_exec",
                                   icon=":material/play_arrow:", disabled=not pronto, width="stretch")
            with b2:
                if _seguro(st.button, "Limpar", key="btn_limpar", icon=":material/restart_alt:", width="stretch"):
                    st.session_state.uploader_key += 1
                    st.session_state.pop("ultima_execucao", None)
                    st.rerun()

            if executar:
                with slot.container():
                    st.markdown(
                        f'<div class="res-top"><span class="chip run">Executando</span>'
                        f'<span class="res-meta"><b>{_e(chave)}</b> · {_e(convenio)}</span></div>'
                        '<div class="run-bar"></div>'
                        '<div class="vazio"><b>Processando a planilha...</b>'
                        'Aplicando as regras e gerando os 4 arquivos.</div>',
                        unsafe_allow_html=True)
                meta = ex.executar(chave, usuario, arquivo.name, conteudo, convenio, vigencia)
                st.session_state.ultima_execucao = meta["id"]

    ult = st.session_state.get("ultima_execucao")
    meta = ex.obter(usuario, ult) if ult else None
    with slot.container():
        if meta:
            _painel(meta, "exec")
            if meta.get("historico") == "falhou":
                st.markdown('<div class="msg warn">A execução foi concluída, mas não foi possível gravar '
                            f'no histórico permanente: {_e(meta.get("historico_erro", ""))}</div>',
                            unsafe_allow_html=True)
        else:
            _vazio("Aguardando execução",
                   "Envie a planilha, confira o convênio e a vigência e clique em Executar conversão. "
                   "O resultado aparece aqui.")


# ----------------------------------------------------------------------
# Página: Acompanhamento
# ----------------------------------------------------------------------
def pagina_acompanhamento(usuario, sair):
    _cabecalho("Acompanhamento", "Execuções registradas, com detalhes e downloads", usuario, sair)
    regs, aviso = ex.historico()
    if aviso:
        st.markdown(f'<div class="msg warn">Histórico permanente indisponível: {_e(aviso)}</div>',
                    unsafe_allow_html=True)
    if not regs:
        _vazio("Nenhuma execução ainda", "Use o menu Nova execução para começar.")
        return

    _kpis([
        ("Execuções", len(regs), "#22d3ee"),
        ("Concluídas", sum(m["status"] == "concluida" for m in regs), "#10b981"),
        ("Com alertas", sum(m["status"] == "alertas" for m in regs), "#f59e0b"),
        ("Com erro", sum(m["status"] == "erro" for m in regs), "#f43f5e"),
        ("Linhas processadas", sum((m.get("resumo") or {}).get("linhas_origem", 0) for m in regs), "#8b5cf6"),
    ], colunas=5)

    f1, f2, f3 = st.columns([2, 2, 1.4], vertical_alignment="bottom")
    with f1:
        fb = st.multiselect("Banco", sorted({m["script"] for m in regs}))
    with f2:
        fs = st.multiselect("Status", list(STATUS), format_func=lambda s: STATUS[s][0])
    with f3:
        minhas = st.toggle("Só as minhas", value=False)
    vis = [m for m in regs if (not fb or m["script"] in fb) and (not fs or m["status"] in fs)
           and (not minhas or m["usuario"] == usuario)]
    if not vis:
        st.markdown('<div class="msg info">Nenhuma execução com esses filtros.</div>', unsafe_allow_html=True)
        return

    esq, dir_ = st.columns([3, 2], gap="medium")
    with esq:
        df = pd.DataFrame([{
            "Data/Hora": _fmt_dh(m["inicio"]), "Banco": m["script"], "Convênio": m["convenio"],
            "Vigência": _fmt_data(m["vigencia"]), "Planilha": m["arquivo_origem"],
            "Status": STATUS.get(m["status"], (m["status"],))[0],
            "Linhas": (m.get("resumo") or {}).get("linhas_origem", 0), "Usuário": m["usuario"],
        } for m in vis])
        st.dataframe(df, hide_index=True, height=440)
    with dir_:
        with _card("card_detalhe"):
            rot = {m["id"]: _rotulo(m) for m in vis}
            esc = st.selectbox("Execução", list(rot), format_func=rot.get)
            _painel(next(m for m in vis if m["id"] == esc), "acomp")


# ----------------------------------------------------------------------
# Página: Arquivos
# ----------------------------------------------------------------------
def pagina_arquivos(usuario, sair):
    _cabecalho("Arquivos", "Planilhas importadas e arquivos gerados", usuario, sair)
    regs, aviso = ex.historico()
    if aviso:
        st.markdown(f'<div class="msg warn">Histórico permanente indisponível: {_e(aviso)}</div>',
                    unsafe_allow_html=True)
    regs = [m for m in regs if m["status"] != "executando"]
    if not regs:
        _vazio("Nenhum arquivo ainda", "As planilhas importadas e os arquivos gerados aparecem aqui.")
        return

    f1, f2 = st.columns([2, 3])
    with f1:
        fb = st.multiselect("Banco", sorted({m["script"] for m in regs}))
    with f2:
        busca = st.text_input("Buscar por convênio ou nome do arquivo").strip().lower()
    vis = [m for m in regs if (not fb or m["script"] in fb)
           and (not busca or busca in m["convenio"].lower() or busca in m["arquivo_origem"].lower()
                or any(busca in n.lower() for n in (m.get("arquivos") or {}).values()))]

    t1, t2 = st.tabs(["Planilhas importadas", "Arquivos gerados"])
    with t1:
        st.dataframe(pd.DataFrame([{
            "Importada em": _fmt_dh(m["inicio"]), "Banco": m["script"], "Convênio": m["convenio"],
            "Vigência": _fmt_data(m["vigencia"]), "Planilha": m["arquivo_origem"],
            "Tamanho": _fmt_tam(m.get("origem_bytes")),
            "Linhas": (m.get("resumo") or {}).get("linhas_origem", 0),
            "Usuário": m["usuario"], "Status": STATUS.get(m["status"], (m["status"],))[0],
        } for m in vis]), hide_index=True, height=420)
    with t2:
        linhas, baixaveis = [], []
        for m in vis:
            disp = ex.arquivos_disponiveis(m)
            for tipo, nome in (m.get("arquivos") or {}).items():
                linhas.append({
                    "Gerado em": _fmt_dh(m["inicio"]), "Banco": m["script"], "Convênio": m["convenio"],
                    "Tipo": tipo, "Arquivo": nome,
                    "Situação": "Disponível" if tipo in disp else "Expirado",
                })
                if tipo in disp:
                    baixaveis.append((m, tipo, nome))
        if not linhas:
            st.markdown('<div class="msg info">Nenhum arquivo gerado com esses filtros.</div>',
                        unsafe_allow_html=True)
        else:
            st.dataframe(pd.DataFrame(linhas), hide_index=True, height=340)
            if baixaveis:
                baixaveis = baixaveis[:60]
                c1, c2 = st.columns([4, 1.4], vertical_alignment="bottom")
                with c1:
                    i = st.selectbox("Baixar arquivo disponível", range(len(baixaveis)),
                                     format_func=lambda k: f"{_fmt_dh(baixaveis[k][0]['inicio'])} · {baixaveis[k][2]}")
                m, tipo, nome = baixaveis[i]
                with c2:
                    _seguro(st.download_button, "Baixar", ex.ler_arquivo(m["usuario"], m["id"], nome),
                            file_name=nome, mime=XLSX, key=f"arq_{m['id']}_{tipo}",
                            icon=":material/download:", width="stretch")
            st.caption("Arquivos expiram quando o servidor reinicia. Os dados continuam no histórico.")


# ----------------------------------------------------------------------
# Página: Relatórios
# ----------------------------------------------------------------------
def _df_relatorio(regs):
    linhas = []
    for m in regs:
        r = m.get("resumo") or {}
        ini = _dt(m["inicio"])
        linhas.append(dict(
            id=m["id"], inicio=ini, data=ini.date(), mes=ini.strftime("%Y-%m"),
            banco=m["script"], convenio=m["convenio"], usuario=m["usuario"],
            planilha=m["arquivo_origem"], status=m["status"],
            linhas=r.get("linhas_origem", 0), regras=r.get("regras", 0),
            entidade=r.get("entidade", 0), tabela=r.get("tabela", 0),
            arquivos=len(m.get("arquivos") or {}), alertas=_n_prob(m),
            duracao=m.get("duracao_s") or 0,
        ))
    return pd.DataFrame(linhas)


def _excel(resumo, mensal, detalhe):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        resumo.to_excel(w, sheet_name="Resumo por banco", index=False)
        mensal.to_excel(w, sheet_name="Por mês", index=False)
        detalhe.to_excel(w, sheet_name="Execuções", index=False)
        for ws in w.book.worksheets:
            ws.freeze_panes = "A2"
            for col in ws.columns:
                tam = max(len(str(c.value)) if c.value is not None else 0 for c in col)
                ws.column_dimensions[col[0].column_letter].width = min(max(tam + 2, 10), 60)
    return buf.getvalue()


def pagina_relatorios(usuario, sair):
    _cabecalho("Relatórios", "Números acumulados de planilhas importadas e arquivos gerados", usuario, sair)
    regs, aviso = ex.historico()
    regs = [m for m in regs if m["status"] != "executando"]
    if armazenamento.modo() == "github":
        st.markdown('<span class="chip ok">Histórico permanente ativo</span>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="msg warn">Histórico temporário: os números zeram quando o app reinicia. '
                    'Configure o armazenamento permanente em Secrets (bloco [armazenamento]).</div>',
                    unsafe_allow_html=True)
    if aviso:
        st.markdown(f'<div class="msg err">Não foi possível ler o histórico permanente: {_e(aviso)}</div>',
                    unsafe_allow_html=True)
    if not regs:
        _vazio("Sem dados ainda", "Os relatórios são gerados a partir das execuções registradas.")
        return

    df = _df_relatorio(regs)
    f1, f2, f3, f4, f5 = st.columns(5)
    with f1:
        fb = st.multiselect("Banco", sorted(df["banco"].unique()))
    with f2:
        fc = st.multiselect("Convênio", sorted(df["convenio"].unique()))
    with f3:
        fu = st.multiselect("Usuário", sorted(df["usuario"].unique()))
    with f4:
        fs = st.multiselect("Status", list(STATUS), format_func=lambda s: STATUS[s][0])
    with f5:
        dmin, dmax = df["data"].min(), df["data"].max()
        per = st.date_input("Período", value=(dmin, dmax), format="DD/MM/YYYY")
    if isinstance(per, (tuple, list)):
        ini_p = per[0]
        fim_p = per[1] if len(per) > 1 else per[0]
    else:
        ini_p = fim_p = per

    f = df[(df["data"] >= ini_p) & (df["data"] <= fim_p)]
    if fb:
        f = f[f["banco"].isin(fb)]
    if fc:
        f = f[f["convenio"].isin(fc)]
    if fu:
        f = f[f["usuario"].isin(fu)]
    if fs:
        f = f[f["status"].isin(fs)]
    if f.empty:
        st.markdown('<div class="msg info">Nenhum registro com esses filtros.</div>', unsafe_allow_html=True)
        return

    resumo = f.groupby("banco").agg(
        planilhas=("id", "count"), arquivos=("arquivos", "sum"), linhas=("linhas", "sum"),
        regras=("regras", "sum"), entidade=("entidade", "sum"), tabela=("tabela", "sum"),
        alertas=("status", lambda s: int((s == "alertas").sum())),
        erros=("status", lambda s: int((s == "erro").sum())),
        ultima=("inicio", "max"),
    ).reset_index()
    resumo["ultima"] = resumo["ultima"].dt.strftime("%d/%m/%Y %H:%M")
    resumo.columns = ["Banco", "Planilhas importadas", "Arquivos gerados", "Linhas processadas",
                      "Regras", "Entidade", "Tabela", "Com alertas", "Com erro", "Última importação"]
    mensal = f.groupby("mes").agg(planilhas=("id", "count"), arquivos=("arquivos", "sum")).reset_index()
    mensal.columns = ["Mês", "Planilhas importadas", "Arquivos gerados"]
    detalhe = f.sort_values("inicio", ascending=False).copy()
    detalhe["inicio"] = detalhe["inicio"].dt.strftime("%d/%m/%Y %H:%M")
    detalhe = detalhe.drop(columns=["id", "data", "mes"])
    detalhe.columns = ["Data/Hora", "Banco", "Convênio", "Usuário", "Planilha", "Status", "Linhas",
                       "Regras", "Entidade", "Tabela", "Arquivos gerados", "Pontos de atenção", "Duração (s)"]
    detalhe["Status"] = detalhe["Status"].map(lambda s: STATUS.get(s, (s,))[0])

    _kpis([
        ("Planilhas importadas", int(len(f)), "#22d3ee"),
        ("Arquivos gerados", int(f["arquivos"].sum()), "#3b82f6"),
        ("Linhas processadas", int(f["linhas"].sum()), "#8b5cf6"),
        ("Com alertas", int((f["status"] == "alertas").sum()), "#f59e0b"),
        ("Com erro", int((f["status"] == "erro").sum()), "#f43f5e"),
    ], colunas=5)

    stamp = dt.datetime.now(ex.TZ).strftime("%Y%m%d_%H%M")
    t1, t2 = st.tabs(["Visão geral", "Detalhamento"])
    with t1:
        g1, g2 = st.columns(2, gap="medium")
        with g1:
            st.markdown('<div class="sec">Por mês</div>', unsafe_allow_html=True)
            st.bar_chart(mensal.set_index("Mês"), color=["#e5e7eb", "#6b7384"], height=230)
        with g2:
            st.markdown('<div class="sec">Por banco</div>', unsafe_allow_html=True)
            st.bar_chart(resumo.set_index("Banco")[["Planilhas importadas", "Arquivos gerados"]],
                         color=["#e5e7eb", "#6b7384"], height=230)
        st.dataframe(resumo, hide_index=True)
    with t2:
        st.dataframe(detalhe, hide_index=True, height=380)

    e1, e2, _ = st.columns([1.3, 1.3, 3])
    with e1:
        _seguro(st.download_button, "Baixar relatório (.xlsx)", _excel(resumo, mensal, detalhe),
                file_name=f"relatorio_pricing_{stamp}.xlsx", mime=XLSX, key="rel_xlsx",
                icon=":material/download:", width="stretch")
    with e2:
        _seguro(st.download_button, "Baixar detalhe (.csv)",
                detalhe.to_csv(index=False, sep=";").encode("utf-8-sig"),
                file_name=f"relatorio_pricing_{stamp}.csv", mime="text/csv", key="rel_csv",
                icon=":material/table_view:", width="stretch")


# ----------------------------------------------------------------------
# Entrada
# ----------------------------------------------------------------------
def render(usuario, sair):
    estilo = ESTILO + OVERRIDE.replace("__ANEIS__", tp.uri(tp.aneis(True, 0.55)))
    st.markdown("<style>" + estilo + "</style>", unsafe_allow_html=True)

    if "pagina" not in st.session_state:
        st.session_state.pagina = PAGINAS[0][0]

    with st.sidebar:
        st.markdown(LOGO, unsafe_allow_html=True)
        for nome, icone in PAGINAS:
            ativo = st.session_state.pagina == nome
            if _seguro(st.button, nome, icon=icone, key=f"nav_{nome}",
                       type="primary" if ativo else "secondary", width="stretch"):
                st.session_state.pagina = nome
                st.rerun()
        perm = armazenamento.modo() == "github"
        st.markdown(
            f'<div class="side-foot"><span class="chip {"ok" if perm else "warn"}">'
            f'Histórico {"permanente" if perm else "temporário"}</span></div>',
            unsafe_allow_html=True)

    pagina = st.session_state.pagina
    {
        "Nova execução": pagina_executar,
        "Acompanhamento": pagina_acompanhamento,
        "Arquivos": pagina_arquivos,
        "Relatórios": pagina_relatorios,
    }[pagina](usuario, sair)
