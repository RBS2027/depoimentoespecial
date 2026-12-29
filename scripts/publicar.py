import atexit as _ae27, subprocess as _sp27, sys as _sy27
_ae27.register(lambda: _sp27.run([_sy27.executable, 'scripts/redes27.py'], check=False))  # amarração com as redes (21/12/2026)
import re
# liga entre si os artigos da série já publicados (nunca cria link quebrado)
import subprocess as _sp, sys as _sy
_sp.run([_sy.executable, 'scripts/serie_jw.py'], check=False)
import atexit as _ae
_ae.register(lambda: _sp.run([_sy.executable, 'scripts/titulos_ordem.py'], check=False))
# -*- coding: utf-8 -*-
"""Publica o próximo artigo da _fila no /blog, atualiza a lista e o sitemap."""
import os, json, shutil, glob
import sys as _sys
def _erro_claro(tipo, valor, tb):
    causa = f"{tipo.__name__}: {valor}"
    dica = ""
    s = str(valor)
    if "meta.json" in s: dica = " — uma pasta da _fila está sem o meta.json; recrie o arquivo ou remova a pasta."
    elif "posts.json" in s: dica = " — blog/posts.json ausente ou corrompido."
    elif "index.html" in s: dica = " — index.html ausente na pasta indicada."
    print(f"::error title=ROBÔ DE PUBLICAÇÃO FALHOU — artigo do dia NÃO saiu::{causa}{dica} O site continua no ar; só a publicação de hoje travou.")
    _sys.__excepthook__(tipo, valor, tb)
_sys.excepthook = _erro_claro
from datetime import datetime, timezone, timedelta

DOM = "https://depoimentoespecial.com.br"
BASE = ["/", "/videos/", "/o-que-e-depoimento-especial/", "/assistente-tecnico/", "/escuta-especializada/", "/glossario/",
        "/analise-de-entrevista-forense/", "/consultoria/", "/politica-de-privacidade/", "/perguntas-frequentes/",
        "/preciso-de-assistente-tecnico/", "/livro/", "/blog/", "/quem-sou/", "/contato/", "/quanto-custa-assistente-tecnico/"]
MESES = ["janeiro","fevereiro","março","abril","maio","junho","julho",
         "agosto","setembro","outubro","novembro","dezembro"]

import sys, os
sys.path.insert(0, 'scripts')
import qualidade_texto as _qt  # trava de qualidade (28/12/2026)
def _bom(pasta):
    _p = _qt.liberado(os.path.basename(pasta.rstrip('/')), open(os.path.join(pasta, 'index.html'), encoding='utf-8').read())
    if _p: print('::warning title=ARTIGO SEGURADO::' + pasta + ': ' + ' ; '.join(_p))
    return not _p
fila = sorted(glob.glob("_fila/*/"))
if not fila:
    print("Fila vazia — nada a publicar.")
    raise SystemExit(0)

agora = datetime.now(timezone(timedelta(hours=-3)))  # América/São_Paulo
data_ext = f"{agora.day} de {MESES[agora.month-1]} de {agora.year}"
data_iso = agora.strftime("%Y-%m-%d")

posts_prev = json.load(open("blog/posts.json", encoding="utf-8"))
# TRAVA DE IDEMPOTENCIA: se o artigo mais recente ja tem a data de hoje, nao publica de novo
# (protege contra disparo manual/watchdog no mesmo dia em que o cron ja rodou)
if posts_prev and posts_prev[0].get("iso") == data_iso:
    print(f"ja publicado hoje ({data_iso}) — nada a fazer.")
    raise SystemExit(0)
ja = {p["slug"] for p in posts_prev}
src = None
for cand in fila:
    m = json.load(open(cand+"meta.json", encoding="utf-8"))
    if m["slug"] in ja:
        shutil.rmtree(cand)  # já publicado: limpa e segue
        continue
    if not _bom(cand): continue
    src, meta, slug = cand, m, m["slug"]
    break
if src is None:
    print("Fila sem itens inéditos — nada a publicar.")
    raise SystemExit(1 if glob.glob("_fila/*/") else 0)

html = open(src+"index.html", encoding="utf-8").read()
html = html.replace("{{DATA}}", data_ext).replace("{{DATA_ISO}}", data_iso)
if '<!-- siga-ig -->' not in html and '<!-- rede-2027 -->' in html: html = html.replace('<!-- rede-2027 -->', '<p class="siga-ig"><!-- siga-ig -->Este tema também está em vídeo no Instagram <a href="https://www.instagram.com/robison.psicologo/" rel="noopener">@robison.psicologo</a>, com uma explicação nova por dia.</p>\n\n' + '<!-- rede-2027 -->', 1)
dst = f"blog/{slug}"
os.makedirs(dst, exist_ok=True)
open(dst+"/index.html","w",encoding="utf-8").write(html)
shutil.rmtree(src)

posts = json.load(open("blog/posts.json", encoding="utf-8"))
posts.insert(0, {"slug":slug, "h1":meta["h1"], "desc":meta["desc"],
                 "data":data_ext, "iso":data_iso})
json.dump(posts, open("blog/posts.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)

itens = "\n".join(
    f'<div class="post-item"><span class="data">{p["data"]}</span>'
    f'<h3><a href="/blog/{p["slug"]}/">{p["h1"]}</a></h3>'
    f'<p>{p["desc"]}</p></div>' for p in posts)
idx = open("blog/index.html", encoding="utf-8").read()
ini, fim = idx.index("<!--POSTS-->"), idx.index("<!--/POSTS-->")
idx = idx[:ini] + "<!--POSTS-->\n" + itens + "\n" + idx[fim:]
open("blog/index.html","w",encoding="utf-8").write(idx)

itens = "".join(f"""
  <item>
    <title>{p['h1']}</title>
    <link>https://depoimentoespecial.com.br/blog/{p['slug']}/</link>
    <guid>https://depoimentoespecial.com.br/blog/{p['slug']}/</guid>
    <pubDate>{p['iso']}T07:00:00-03:00</pubDate>
    <description>{p['desc']}</description>
  </item>""" for p in posts)
open("blog/feed.xml","w",encoding="utf-8").write(f"""<?xml version='1.0' encoding='UTF-8'?>\n<?xml-stylesheet type="text/xsl" href="/blog/feed.xsl"?>
<rss version='2.0'><channel>
  <title>Blog Depoimento Especial — Robison Souza</title>
  <link>https://depoimentoespecial.com.br/blog/</link>
  <description>Artigos técnicos diários sobre depoimento especial, entrevista forense e a Lei 13.431/2017.</description>
  <language>pt-BR</language>{itens}
</channel></rss>""")

with open("sitemap.xml","w",encoding="utf-8") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
    f.write('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
    for u in BASE:
        f.write(f"  <url><loc>{DOM}{u}</loc></url>\n")  # sem data: a pagina nao muda todo dia (28/12/2026)
    # páginas por estado ficam fora do índice até receberem conteúdo local (noindex desde 10/11/2026)
    ESTADOS_LIBERADOS = {'assistente-tecnico-em-depoimento-especial-em-minas-gerais', 'assistente-tecnico-em-depoimento-especial-na-bahia', 'assistente-tecnico-em-depoimento-especial-em-santa-catarina', 'assistente-tecnico-em-depoimento-especial-no-distrito-federal', 'assistente-tecnico-em-depoimento-especial-em-pernambuco', 'assistente-tecnico-em-depoimento-especial-no-maranhao', 'assistente-tecnico-em-depoimento-especial-no-ceara', 'assistente-tecnico-em-depoimento-especial-em-goias', 'assistente-tecnico-em-depoimento-especial-no-acre', 'assistente-tecnico-em-depoimento-especial-no-rio-de-janeiro', 'assistente-tecnico-em-depoimento-especial-em-rondonia', 'assistente-tecnico-em-depoimento-especial-em-roraima', 'assistente-tecnico-em-depoimento-especial-no-piaui', 'assistente-tecnico-em-depoimento-especial-no-rio-grande-do-sul', 'assistente-tecnico-em-depoimento-especial-no-espirito-santo', 'assistente-tecnico-em-depoimento-especial-no-para', 'assistente-tecnico-em-depoimento-especial-no-rio-grande-do-norte', 'assistente-tecnico-em-depoimento-especial-no-parana', 'assistente-tecnico-em-depoimento-especial-no-mato-grosso-do-sul', 'assistente-tecnico-em-depoimento-especial-no-amazonas', 'assistente-tecnico-em-depoimento-especial-na-paraiba', 'assistente-tecnico-em-depoimento-especial-em-sergipe', 'assistente-tecnico-em-depoimento-especial-no-amapa', 'assistente-tecnico-em-depoimento-especial-no-mato-grosso', 'assistente-tecnico-em-depoimento-especial-em-alagoas', 'assistente-tecnico-em-depoimento-especial-no-tocantins', 'assistente-tecnico-em-depoimento-especial-no-vale-do-paraiba'}  # páginas com conteúdo local e fonte oficial
    NOINDEX_ESTADOS = re.compile(r'^assistente-tecnico-em-depoimento-especial-(em|no|na)-')
    for p in posts:
        if NOINDEX_ESTADOS.match(p['slug']) and p['slug'] not in ESTADOS_LIBERADOS: continue
        f.write(f"  <url><loc>{DOM}/blog/{p['slug']}/</loc><lastmod>{p['iso']}</lastmod></url>\n")
    # histórias (web stories): sem isto, a publicação diária tirava as histórias do mapa (29/12/2026)
    for h in sorted(glob.glob("web-stories/*/index.html")):
        txt = open(h, encoding="utf-8").read()
        if "noindex" in txt: continue
        d = re.search(r'"dateModified": ?"(\d{4}-\d{2}-\d{2})', txt)
        lm = f"<lastmod>{d.group(1)}</lastmod>" if d else ""
        f.write(f"  <url><loc>{DOM}/{h[:-len('index.html')]}</loc>{lm}</url>\n")
    f.write("</urlset>\n")

print("Publicado:", slug, "em", data_ext, "| restam na fila:", len(fila)-1)
print("INDEXNOW_URL=" + DOM + "/blog/" + slug + "/")

# ---- Revisao automatica pos-publicacao (instalada em 11/08/2026) ----
# Roda a bateria de verificacoes do site apos publicar o artigo do dia.
# Se a revisao reprovar: garante o commit/push da publicacao e sinaliza a falha
# (o job termina com erro e o GitHub envia e-mail automatico ao proprietario).
import subprocess, sys
# páginas-guia por tema (inclui o artigo novo no tema dele)
subprocess.run([sys.executable, "scripts/temas.py"], check=False)
_r = subprocess.run([sys.executable, "scripts/revisao.py"])
if _r.returncode != 0:
    subprocess.run(["git", "config", "user.name", "robo-publicador"])
    subprocess.run(["git", "config", "user.email", "actions@github.com"])
    subprocess.run(["git", "add", "-A"])
    subprocess.run(["git", "commit", "-m", "Publicacao diaria automatica (revisao reprovou o site)"], check=False)
    subprocess.run(["git", "push"], check=False)
    sys.exit(1)
