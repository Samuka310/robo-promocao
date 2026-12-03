"""Robô Caça-Promoção de peças de PC.

Lê as peças e regras de config.xlsx, procura na Kabum e no Pelando,
e avisa no Telegram quando acha preço bom.

Uso:
  python robo.py                 -> faz uma varredura
  python robo.py --teste         -> manda mensagem de teste no Telegram
  python robo.py --seco          -> varre mas não manda nada (só mostra na tela)
"""
import csv
import html
import json
import os
import re
import statistics
import sys
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

import requests
from openpyxl import load_workbook

PASTA = Path(__file__).resolve().parent
CONFIG = PASTA / "config.xlsx"
DADOS = PASTA / "dados"
VISTOS = DADOS / "vistos.json"          # o que já foi avisado (não repetir)
PRECOS = DADOS / "precos_por_dia.json"  # menor preço de cada dia (aprende o "normal")
ALERTAS = DADOS / "alertas.csv"         # registro de tudo que foi avisado (abre no Excel)
RESULTADOS = DADOS / "resultados.json" # o que o painel mostra

BR = timezone(timedelta(hours=-3))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
SESSAO = requests.Session()
SESSAO.headers.update({"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9"})


# ---------------------------------------------------------------- utilidades
def normalizar(txt):
    txt = unicodedata.normalize("NFKD", str(txt or "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", txt.lower()).strip()


def moeda(v):
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def ler_json(arq, padrao):
    try:
        return json.loads(arq.read_text(encoding="utf-8"))
    except Exception:
        return padrao


def salvar_json(arq, dados):
    arq.parent.mkdir(exist_ok=True)
    arq.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")


def baixar(url):
    for tentativa in range(2):
        try:
            r = SESSAO.get(url, timeout=25)
            r.encoding = "utf-8"
            if r.status_code == 200:
                return r.text
            print(f"  ! {url} respondeu {r.status_code}")
            if r.status_code in (403, 404, 410):
                return None
        except Exception as e:
            print(f"  ! erro em {url}: {e}")
        time.sleep(3)
    return None


# ---------------------------------------------------------------- planilha
def ler_config():
    wb = load_workbook(CONFIG, data_only=True)

    pecas = []
    ws = wb["Pecas"]
    cab = [normalizar(c.value) for c in ws[1]]
    for linha in ws.iter_rows(min_row=2, values_only=True):
        d = dict(zip(cab, linha))
        if not d.get("peca") or normalizar(d.get("ativo")) not in ("sim", "s", "x", "1"):
            continue
        pecas.append({
            "nome": str(d["peca"]).strip(),
            "componente": str(d.get("componente") or "Outros").strip(),
            "busca": str(d.get("busca") or d["peca"]).strip(),
            "obrigatorio": [
                [normalizar(a) for a in grupo.split("|") if a.strip()]
                for grupo in str(d.get("palavras obrigatorias") or "").split(";") if grupo.strip()
            ],
            "proibido": [normalizar(p) for p in str(d.get("palavras proibidas") or "").split("|") if p.strip()],
            "teto": float(d.get("preco maximo (r$)") or 0),
            "desconto": float(d.get("desconto minimo vs normal (%)") or 10),
        })

    lojas = []
    for linha in wb["Lojas"].iter_rows(min_row=2, values_only=True):
        if linha and linha[0] and normalizar(linha[1] if len(linha) > 1 else "sim") in ("sim", "s", "x", "1"):
            lojas.append(normalizar(linha[0]))

    global CANAIS
    CANAIS = []
    if "Canais" in wb.sheetnames:
        for linha in wb["Canais"].iter_rows(min_row=2, values_only=True):
            if linha and linha[0] and normalizar(linha[2] if len(linha) > 2 else "sim") in ("sim", "s", "x", "1"):
                CANAIS.append((str(linha[0]).strip().lstrip("@"), str(linha[1] or "").strip()))
    return pecas, lojas


def peca_bate(peca, titulo):
    t = normalizar(titulo)
    if any(p in t for p in peca["proibido"]):
        return False
    return all(any(alt in t for alt in grupo) for grupo in peca["obrigatorio"])


def loja_confiavel(loja, lojas):
    n = normalizar(loja)
    return any(l in n for l in lojas)


# ---------------------------------------------------------------- fontes
def buscar_kabum(peca):
    termo = re.sub(r"\s+", "-", normalizar(peca["busca"]))
    url = f"https://www.kabum.com.br/busca/{quote(termo)}?page_size=100"
    pagina = baixar(url)
    if not pagina:
        return []
    m = re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', pagina, re.S)
    if not m:
        print("  ! Kabum mudou o formato da página")
        return []
    dados = json.loads(m.group(1))["props"]["pageProps"]["data"]
    if isinstance(dados, str):
        dados = json.loads(dados)
    agora = time.time()
    achados = []
    for p in dados.get("catalogServer", {}).get("data", []):
        if not p.get("available"):
            continue
        preco = p.get("priceWithDiscount") or p.get("price")
        oferta = p.get("offer") or {}
        if oferta and oferta.get("priceWithDiscount") and \
                oferta.get("startsAt", 0) <= agora <= oferta.get("endsAt", 9e12):
            preco = oferta["priceWithDiscount"]
        achados.append({
            "id": f"kabum-{p['code']}",
            "fonte": "Kabum",
            "titulo": p.get("name", ""),
            "loja": f"Kabum (vendido por {p.get('sellerName', '?')})",
            "vendedor": p.get("sellerName", ""),
            "preco": float(preco),
            "cupom": "",
            "extra": "Oferta relâmpago" if oferta else "",
            "link": f"https://www.kabum.com.br/produto/{p['code']}",
        })
    return achados


def _astro(v):
    """Decodifica as 'props' das páginas Astro do Pelando ([0, x] / [1, lista])."""
    if isinstance(v, list) and len(v) == 2 and isinstance(v[0], int):
        tipo, x = v
        if tipo == 1:
            return [_astro(i) for i in x]
        return _astro(x)
    if isinstance(v, dict):
        return {k: _astro(x) for k, x in v.items()}
    return v


def _achar_ofertas(obj, saida):
    if isinstance(obj, dict):
        if "title" in obj and "price" in obj and "status" in obj:
            saida.append(obj)
        for x in obj.values():
            _achar_ofertas(x, saida)
    elif isinstance(obj, list):
        for x in obj:
            _achar_ofertas(x, saida)


PELANDO_BLOQUEADO = False


def buscar_pelando(peca):
    global PELANDO_BLOQUEADO
    if PELANDO_BLOQUEADO:
        return []
    termo = re.sub(r"\s+", "-", normalizar(peca["busca"]))
    pagina = baixar(f"https://www.pelando.com.br/busca/{quote(termo)}")
    if not pagina:
        PELANDO_BLOQUEADO = True  # bloqueou: não tenta de novo nesta rodada
        return []
    ofertas = []
    for props in re.findall(r'<astro-island[^>]*?props="([^"]*)"', pagina):
        try:
            _achar_ofertas(_astro(json.loads(html.unescape(props))), ofertas)
        except Exception:
            continue
    limite = datetime.now(timezone.utc) - timedelta(days=3)
    achados, ja = [], set()
    for o in ofertas:
        if o.get("id") in ja or o.get("status") != "active" or not o.get("price"):
            continue
        ja.add(o.get("id"))
        try:
            criado = datetime.fromisoformat(str(o.get("createdAt")).replace("Z", "+00:00"))
            if criado < limite:
                continue
        except Exception:
            pass
        loja = (o.get("store") or {}).get("name", "")
        cupom = o.get("couponCode") or o.get("coupon") or ""
        if isinstance(cupom, dict):
            cupom = cupom.get("code", "")
        achados.append({
            "id": f"pelando-{o.get('id')}",
            "fonte": "Pelando",
            "titulo": o.get("title", ""),
            "loja": loja,
            "vendedor": loja,
            "preco": float(o["price"]),
            "cupom": str(cupom),
            "extra": f"🌡 {o.get('temperature', 0)}° no Pelando",
            "link": o.get("sourceUrl") or o.get("redirectUrl") or
                    f"https://www.pelando.com.br/busca/{termo}",
        })
    return achados


# ---- canais públicos de promoção do Telegram (t.me/s/canal)
CANAIS = []
_CACHE_CANAIS = None
LOJAS_CONHECIDAS = [
    ("kabum", "KaBuM"), ("pichau", "Pichau"), ("terabyte", "Terabyte"),
    ("amazon", "Amazon"), ("amzn", "Amazon"), ("mercadolivre", "Mercado Livre"),
    ("mercado livre", "Mercado Livre"), ("meli.la", "Mercado Livre"),
    ("magazineluiza", "Magazine Luiza"), ("magalu", "Magazine Luiza"),
    ("fastshop", "Fast Shop"), ("casasbahia", "Casas Bahia"), ("casas bahia", "Casas Bahia"),
    ("inpower", "Inpower"), ("aliexpress", "AliExpress"), ("shopee", "Shopee"),
]


def _preco_br(txt):
    txt = txt.strip().rstrip(".,")
    if "," in txt:
        txt = txt.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", txt):
        txt = txt.replace(".", "")
    return float(txt)


def _ler_post(texto, loja_padrao):
    linhas = [l.strip() for l in texto.splitlines() if l.strip()]
    # texto do produto = linhas sem preço e sem link; título = a maior delas
    antes = [l for l in linhas if "R$" not in l and "http" not in l]
    enfeite = re.compile(r"oferta|aproveit|corre|tempo limitado|cupo|estoque|madrugada|grupo|"
                         r"clique|publi|frete|moedas|parcel|sem juros|loja", re.I)
    candidatos = [l for l in antes if not enfeite.search(l) and len(l.split()) >= 3]
    titulo = max(candidatos, key=len) if candidatos else (antes or linhas or [""])[0]
    produto = " ".join(candidatos) or titulo
    preco = None
    for l in linhas:
        if re.search(r"\bde:|parcelad|\d+x de", l, re.I):
            continue
        m = re.search(r"R\$\s?([\d.]+(?:,\d{2})?)", l)
        if m:
            preco = _preco_br(m.group(1))
            break
    cupom = ""
    m = re.search(r"cupo[mn]s?\s*:?\s*([A-Z0-9][A-Z0-9_-]{3,})", texto, re.I)
    if m:
        cupom = m.group(1)
    m = re.search(r"loja\s*:\s*#?([\w ]+)", texto, re.I)
    loja = m.group(1).strip() if m else ""
    if not loja:
        t = normalizar(texto)
        loja = next((nome for chave, nome in LOJAS_CONHECIDAS if chave in t), loja_padrao or "")
    link = (re.findall(r"https?://\S+", texto) or [""])[0]
    return titulo, produto, preco, cupom, loja, link


def _ler_canais():
    global _CACHE_CANAIS
    if _CACHE_CANAIS is not None:
        return _CACHE_CANAIS
    _CACHE_CANAIS = []
    limite = datetime.now(timezone.utc) - timedelta(days=2)
    for canal, loja_padrao in CANAIS:
        pagina = baixar(f"https://t.me/s/{canal}")
        if not pagina:
            continue
        for bloco in pagina.split('data-post="')[1:]:
            pid = bloco.split('"', 1)[0]
            m = re.search(r'tgme_widget_message_text[^>]*>(.*?)</div>', bloco, re.S)
            if not m:
                continue
            texto = re.sub(r"<br\s*/?>", chr(10), m.group(1))
            texto = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>.*?</a>', r" \1 ", texto, flags=re.S)
            texto = html.unescape(re.sub(r"<[^>]+>", "", texto))
            d = re.search(r'<time datetime="([^"]+)"', bloco)
            try:
                if d and datetime.fromisoformat(d.group(1)) < limite:
                    continue
            except Exception:
                pass
            titulo, produto, preco, cupom, loja, link = _ler_post(texto, loja_padrao)
            if not preco:
                continue
            _CACHE_CANAIS.append({
                "id": f"tg-{pid}", "fonte": f"Telegram @{canal}", "titulo": titulo,
                "texto": produto, "loja": loja or "?", "vendedor": loja, "preco": preco,
                "cupom": cupom, "extra": "", "link": link or f"https://t.me/{pid}",
            })
        time.sleep(1)
    print(f"  ({len(_CACHE_CANAIS)} posts recentes lidos dos canais do Telegram)")
    return _CACHE_CANAIS


def buscar_telegram(peca):
    return [dict(p) for p in _ler_canais()]


FONTES = [buscar_kabum, buscar_pelando, buscar_telegram]


# ---------------------------------------------------------------- preço normal
def preco_normal(precos, nome):
    hoje = datetime.now(BR).date()
    dias = precos.get(nome, {})
    valores = [v for d, v in dias.items()
               if (hoje - datetime.fromisoformat(d).date()).days in range(1, 31)]
    return statistics.median(valores) if len(valores) >= 3 else None


def registrar_preco(precos, nome, valor):
    hoje = datetime.now(BR).date().isoformat()
    dia = precos.setdefault(nome, {})
    dia[hoje] = min(valor, dia.get(hoje, valor))
    corte = (datetime.now(BR).date() - timedelta(days=60)).isoformat()
    for d in [d for d in dia if d < corte]:
        del dia[d]


# ---------------------------------------------------------------- telegram
def telegram(texto):
    token, chat = os.getenv("TELEGRAM_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("  (Telegram não configurado, mensagem só na tela)\n" + texto)
        return False
    r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json={
        "chat_id": chat, "text": texto, "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }, timeout=20)
    if not r.ok:
        print("  ! Telegram falhou:", r.text)
    return r.ok


def montar_msg(peca, item, normal):
    fogo = "🔥" if (normal and item["preco"] <= normal * 0.85) else "✅"
    linhas = [f"{fogo} <b>{html.escape(peca['nome'])}</b> por <b>{moeda(item['preco'])}</b>"]
    ref = []
    if peca["teto"]:
        ref.append(f"teto {moeda(peca['teto'])}")
    if normal:
        ref.append(f"normal ~{moeda(normal)} ({(1 - item['preco'] / normal) * 100:.0f}% abaixo)")
    if ref:
        linhas.append("📊 " + " | ".join(ref))
    linhas.append(f"📦 {html.escape(item['titulo'][:150])}")
    linhas.append(f"🏪 {html.escape(item['loja'])}  •  fonte: {item['fonte']}")
    if item["cupom"]:
        linhas.append(f"🎟 Cupom: <code>{html.escape(item['cupom'])}</code>")
    if item["extra"]:
        linhas.append(item["extra"])
    linhas.append(f'👉 <a href="{html.escape(item["link"])}">Abrir oferta</a>')
    return "\n".join(linhas)


def registrar_alerta(peca, item, normal):
    novo = not ALERTAS.exists()
    ALERTAS.parent.mkdir(exist_ok=True)
    with ALERTAS.open("a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        if novo:
            w.writerow(["Data/hora", "Peça", "Preço", "Preço normal", "Loja", "Fonte", "Cupom", "Produto", "Link"])
        w.writerow([datetime.now(BR).strftime("%d/%m/%Y %H:%M"), peca["nome"],
                    f"{item['preco']:.2f}".replace(".", ","),
                    f"{normal:.2f}".replace(".", ",") if normal else "",
                    item["loja"], item["fonte"], item["cupom"], item["titulo"], item["link"]])


# ---------------------------------------------------------------- principal
def varrer(seco=False):
    pecas, lojas = ler_config()
    vistos = ler_json(VISTOS, {})
    precos = ler_json(PRECOS, {})
    anteriores = ler_json(RESULTADOS, {})
    hist_alertas = anteriores.get("alertas", [])
    painel = []
    enviados = 0

    for peca in pecas:
        print(f"\n🔎 {peca['nome']}")
        normal = preco_normal(precos, peca["nome"])
        itens = []
        for fonte in FONTES:
            try:
                itens += fonte(peca)
            except Exception as e:
                print(f"  ! {fonte.__name__} falhou: {e}")
            time.sleep(2)

        bons = [i for i in itens if peca_bate(peca, i.get("texto") or i["titulo"]) and loja_confiavel(i["vendedor"], lojas)]
        print(f"  {len(itens)} resultados, {len(bons)} são a peça certa em loja confiável")
        bloco = {
            "peca": peca["nome"], "componente": peca["componente"], "teto": peca["teto"],
            "desconto_min": peca["desconto"], "normal": normal,
            "menor": min((i["preco"] for i in bons), default=None),
            "total_encontrado": len(itens), "fontes_ok": bool(itens),
            "ofertas": [],
        }
        painel.append(bloco)
        if not bons:
            continue
        registrar_preco(precos, peca["nome"], min(i["preco"] for i in bons))
        for i in sorted(bons, key=lambda i: i["preco"])[:15]:
            bloco["ofertas"].append({
                "titulo": i["titulo"], "preco": i["preco"], "loja": i["loja"], "fonte": i["fonte"],
                "cupom": i["cupom"], "link": i["link"], "extra": i["extra"],
                "abaixo_teto": bool(peca["teto"] and i["preco"] <= peca["teto"]),
                "pct_normal": round((1 - i["preco"] / normal) * 100, 1) if normal else None,
            })

        for item in sorted(bons, key=lambda i: i["preco"]):
            abaixo_teto = peca["teto"] and item["preco"] <= peca["teto"]
            abaixo_normal = normal and item["preco"] <= normal * (1 - peca["desconto"] / 100)
            if not (abaixo_teto or abaixo_normal):
                continue
            anterior = vistos.get(item["id"])
            if anterior and item["preco"] >= anterior * 0.98:
                continue  # já avisado e não caiu mais
            print(f"  ➜ ALERTA: {item['titulo'][:70]} {moeda(item['preco'])}")
            if seco or telegram(montar_msg(peca, item, normal)):
                vistos[item["id"]] = item["preco"]
                registrar_alerta(peca, item, normal)
                hist_alertas.insert(0, {
                    "quando": datetime.now(BR).isoformat(timespec="minutes"),
                    "peca": peca["nome"], "componente": peca["componente"],
                    "preco": item["preco"], "normal": normal, "loja": item["loja"],
                    "fonte": item["fonte"], "cupom": item["cupom"],
                    "titulo": item["titulo"], "link": item["link"],
                })
                enviados += 1

    if not seco:
        salvar_json(VISTOS, vistos)
        salvar_json(PRECOS, precos)
        salvar_json(RESULTADOS, {
            "atualizado_em": datetime.now(BR).isoformat(timespec="minutes"),
            "pecas": painel,
            "alertas": hist_alertas[:200],
            "historico": precos,
        })
    print(f"\nFim. {enviados} aviso(s).")


if __name__ == "__main__":
    if "--teste" in sys.argv:
        ok = telegram("🤖 Robô Caça-Promoção ligado! Vou te avisar quando achar peça boa.")
        sys.exit(0 if ok else 1)
    varrer(seco="--seco" in sys.argv)
