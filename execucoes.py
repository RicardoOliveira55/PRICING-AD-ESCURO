"""Execução dos scripts e histórico (acompanhamento) em disco.

Cada execução fica em  data/execucoes/<usuario>/<id>/
    meta.json    -> status, parâmetros, resumo e nomes dos arquivos
    origem.xlsx  -> planilha enviada
    saida/       -> arquivos gerados pelo script

Atenção: no Streamlit Community Cloud o disco é temporário (some ao reiniciar
ou republicar o app). Os ARQUIVOS expiram, mas os DADOS de cada execução são
copiados para o histórico permanente (armazenamento.py) e alimentam os relatórios.
"""

import datetime as dt
import hashlib
import importlib
import io
import json
import re
import shutil
import tempfile
import time
import traceback
import uuid
import zipfile
from pathlib import Path
from zoneinfo import ZoneInfo

import armazenamento

BASE = Path(__file__).parent / "data" / "execucoes"
TZ = ZoneInfo("America/Sao_Paulo")
ID_RE = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{6}$")
TIPOS = ("REGRAS", "ENTIDADE", "TABELA", "PRECIFICAÇÃO")

# Para incluir outro banco: copie o script para conversores/ e registre aqui.
# O módulo precisa ter: ler_origem, valores_distintos, data_inicio_arquivo,
# destinos e processar (mesma assinatura do DIGIO).
SCRIPTS = {
    "DIGIO": {"modulo": "conversores.digio", "descricao": "..."},
    "DAYCOVAL": {"modulo": "conversores.daycoval", "descricao": "..."},
}
        "descricao": "Converte a planilha de condições comerciais da DIGIO em "
                     "REGRAS, ENTIDADE, TABELA e PRECIFICAÇÃO.",
    },
}


def agora():
    return dt.datetime.now(TZ)


def carregar(chave):
    return importlib.import_module(SCRIPTS[chave]["modulo"])


def _slug(usuario):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", usuario or "anonimo")


def _pasta_usuario(usuario):
    return BASE / _slug(usuario)


def _pasta_exec(usuario, exec_id):
    if not ID_RE.match(exec_id or ""):
        raise ValueError("Identificador de execução inválido.")
    return _pasta_usuario(usuario) / exec_id


def _gravar_meta(pasta, meta):
    tmp = pasta / "meta.json.tmp"
    tmp.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(pasta / "meta.json")


def analisar_planilha(chave, nome, conteudo):
    """Lê a planilha só para sugerir convênio/data (não gera arquivos)."""
    mod = carregar(chave)
    tmp = Path(tempfile.mkdtemp())
    try:
        caminho = tmp / "origem.xlsx"
        caminho.write_bytes(conteudo)
        origem = mod.ler_origem(str(caminho))
        data = mod.data_inicio_arquivo(origem)
        if isinstance(data, dt.datetime):
            data = data.date()
        return dict(
            convenios=mod.valores_distintos(origem, "empregador"),
            data_arquivo=data,
            linhas=len(origem["linhas"]),
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def executar(chave, usuario, nome_origem, conteudo, convenio, vigencia):
    """Roda o script e registra a execução. Nunca levanta exceção: o erro vai no meta."""
    mod = carregar(chave)
    inicio = agora()
    exec_id = f"{inicio:%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}"
    pasta = _pasta_exec(usuario, exec_id)
    saida = pasta / "saida"
    saida.mkdir(parents=True)
    (pasta / "origem.xlsx").write_bytes(conteudo)

    meta = dict(
        id=exec_id, usuario=usuario, script=chave, arquivo_origem=nome_origem,
        convenio=convenio, vigencia=vigencia.isoformat(), inicio=inicio.isoformat(),
        fim=None, duracao_s=None, status="executando", arquivos={}, resumo={},
        origem_bytes=len(conteudo), origem_sha=hashlib.sha256(conteudo).hexdigest()[:16],
    )
    _gravar_meta(pasta, meta)

    t0 = time.perf_counter()
    try:
        vig = dt.datetime.combine(vigencia, dt.time())
        res = mod.processar(str(pasta / "origem.xlsx"), convenio, vig, str(saida))
        meta["arquivos"] = {tipo: Path(p).name for tipo, p in res["arquivos"].items()}
        meta["resumo"] = {k: res[k] for k in
                          ("linhas_origem", "regras", "entidade", "tabela",
                           "por_op", "flat2", "erros", "problemas")}
        meta["resumo"]["n_problemas"] = len(res["problemas"])
        meta["status"] = "alertas" if res["problemas"] else "concluida"
    except Exception as e:  # noqa
        meta["status"] = "erro"
        meta["erro"] = str(e) or e.__class__.__name__
        meta["traceback"] = traceback.format_exc()[-3000:]
    meta["fim"] = agora().isoformat()
    meta["duracao_s"] = round(time.perf_counter() - t0, 2)
    _gravar_meta(pasta, meta)
    try:  # histórico permanente (não pode derrubar a execução)
        armazenamento.registrar(compactar(meta))
        meta["historico"] = armazenamento.modo()
    except Exception as e:  # noqa
        meta["historico"] = "falhou"
        meta["historico_erro"] = str(e)[:300]
    _gravar_meta(pasta, meta)
    return meta


def compactar(meta):
    """Versão enxuta da execução, guardada no histórico permanente."""
    rec = {k: meta.get(k) for k in (
        "id", "usuario", "script", "arquivo_origem", "origem_bytes", "origem_sha",
        "convenio", "vigencia", "inicio", "fim", "duracao_s", "status", "arquivos")}
    r = dict(meta.get("resumo") or {})
    r["problemas"] = (r.get("problemas") or [])[:20]
    rec["resumo"] = r
    if meta.get("erro"):
        rec["erro"] = str(meta["erro"])[:300]
    return rec


def obter(usuario, exec_id):
    try:
        return json.loads((_pasta_exec(usuario, exec_id) / "meta.json").read_text("utf-8"))
    except Exception:  # noqa
        return None


def _listar_locais():
    metas = []
    if BASE.exists():
        for du in BASE.iterdir():
            if not du.is_dir():
                continue
            for d in du.iterdir():
                if d.is_dir() and ID_RE.match(d.name):
                    try:
                        m = json.loads((d / "meta.json").read_text("utf-8"))
                    except Exception:  # noqa
                        continue
                    # execução que ficou "executando" por muito tempo foi interrompida
                    if m.get("status") == "executando":
                        ini = dt.datetime.fromisoformat(m["inicio"])
                        if (agora() - ini).total_seconds() > 1800:
                            m["status"] = "erro"
                            m["erro"] = "Execução interrompida."
                    metas.append(m)
    return metas


def historico():
    """(registros, aviso): histórico permanente + execuções locais, mais recentes primeiro."""
    reg, aviso = armazenamento.listar()
    por_id = {r["id"]: dict(r) for r in reg}
    for m in _listar_locais():
        base = por_id.get(m["id"], {})
        base.update(m)  # o registro local tem mais detalhes
        por_id[m["id"]] = base
    lista = list(por_id.values())
    for m in lista:
        m["_disp"] = bool(arquivos_disponiveis(m))
    return sorted(lista, key=lambda m: m["inicio"], reverse=True), aviso


def arquivos_disponiveis(meta):
    """{tipo: nome} dos arquivos que ainda existem no disco do servidor."""
    saida = _pasta_usuario(meta.get("usuario")) / meta["id"] / "saida"
    return {t: n for t, n in (meta.get("arquivos") or {}).items()
            if (saida / Path(n).name).exists()}


def ler_arquivo(usuario, exec_id, nome):
    """Bytes de um arquivo gerado (só nomes registrados no meta)."""
    meta = obter(usuario, exec_id)
    if not meta or nome not in meta.get("arquivos", {}).values():
        return None
    p = _pasta_exec(usuario, exec_id) / "saida" / Path(nome).name
    return p.read_bytes() if p.exists() else None


def ler_origem_bytes(usuario, exec_id):
    p = _pasta_exec(usuario, exec_id) / "origem.xlsx"
    return p.read_bytes() if p.exists() else None


def zip_bytes(usuario, exec_id):
    meta = obter(usuario, exec_id)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for nome in (meta or {}).get("arquivos", {}).values():
            dados = ler_arquivo(usuario, exec_id, nome)
            if dados is not None:
                z.writestr(nome, dados)
    return buf.getvalue()


def excluir(usuario, exec_id):
    shutil.rmtree(_pasta_exec(usuario, exec_id), ignore_errors=True)
