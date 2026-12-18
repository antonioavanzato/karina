#!/usr/bin/env python3
"""Нарезает index.html и contacts.html на самостоятельные HTML-блоки для wfolio.

Запуск из корня репо:
    python3 wfolio/build.py                       # превью: пути относительные, работает в репо
    python3 wfolio/build.py --assets https://.../ --main / --cases /cases --contacts /contacts

Что делает:
  * у всех классов, id, CSS-переменных и анимаций появляется приставка kg-,
    чтобы стили не конфликтовали с темой wfolio;
  * правила для html/body/* переносятся на обёртку .kg-root через :where(),
    поэтому не трогают остальной сайт;
  * каждая секция становится отдельным файлом-блоком; стили и скрипт страницы —
    отдельными блоками;
  * ни одной внешней зависимости: шрифт и картинки берутся по адресу --assets.
"""
import argparse
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "wfolio")
P = "kg-"
USED = set()

ap = argparse.ArgumentParser()
ap.add_argument("--assets", default="../", help="адрес, где лежат папки images/ и fonts/")
ap.add_argument("--main", default="preview-main.html", help="адрес главной страницы на wfolio")
ap.add_argument("--cases", default="preview-cases.html", help="адрес страницы кейсов на wfolio")
ap.add_argument("--contacts", default="preview-contacts.html", help="адрес страницы контактов на wfolio")
args = ap.parse_args()


# ---------- CSS ----------
def strip_comments(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def t_selector(sel):
    sel = sel.strip()
    sel = re.sub(r"\.(-?[A-Za-z_][\w-]*)", lambda m: "." + P + m.group(1), sel)
    sel = re.sub(r"#([A-Za-z_][\w-]*)", lambda m: "#" + P + m.group(1), sel)
    if sel in (":root", "html", "body"):
        return ".kg-root"
    m = re.match(r"^(html|body)\s+(.*)$", sel)
    if m:
        return ":where(.kg-root) " + m.group(2)
    if re.match(r"^(\*|[a-z][a-z0-9]*)(?![\w-])", sel):
        return ":where(.kg-root) " + sel
    return sel


def t_css(css, keyframes):
    out, i = [], 0
    while i < len(css):
        j = css.find("{", i)
        k = css.find("}", i)
        if j == -1 or (k != -1 and k < j):
            out.append(css[i:] if k == -1 else css[i:k])
            break
        prelude = css[i:j].strip()
        depth, e = 1, j + 1
        while depth:
            if css[e] == "{":
                depth += 1
            elif css[e] == "}":
                depth -= 1
            e += 1
        body = css[j + 1:e - 1]
        if prelude.startswith(("@media", "@supports")):
            inner = t_css(body, keyframes)
            if inner.strip():
                out.append(f"{prelude} {{{inner}}}\n")
        elif prelude.startswith("@keyframes"):
            name = prelude.split()[1]
            out.append(f"@keyframes {P}{name} {{{body}}}\n")
        elif prelude.startswith("@"):
            out.append(f"{prelude} {{{body}}}\n")
        else:
            keep = [x for x in prelude.split(",") if set(re.findall(r"\.(-?[A-Za-z_][\w-]*)", x)) <= USED]
            if not keep:
                i = e
                continue
            sels = ", ".join(t_selector(x) for x in keep)
            if sels == ".kg-root":  # бывшие html/body: без растяжки на весь экран
                body = re.sub(r"\s*min-height:\s*100vh;", "", body)
            out.append(f"{sels} {{{body}}}\n")
        i = e
    return "".join(out)


def process_css(css):
    css = strip_comments(css)
    keyframes = set(re.findall(r"@keyframes\s+([\w-]+)", css))
    css = t_css(css, keyframes)
    for name in keyframes:  # ссылки на анимации в animation: ...
        css = re.sub(r"(?<![\w-])" + name + r"(?![\w-])", P + name, css)
    css = css.replace("@keyframes " + P + P, "@keyframes " + P)
    css = re.sub(r"(?<=[\s{;(,])--(?!kg-)([a-z][\w-]*)", r"--kg-\1", css)  # CSS-переменные
    css = css.replace('url("fonts/', 'url("' + args.assets + "fonts/")
    # компактнее: убираем лишние пробелы
    css = re.sub(r"\n\s*\n+", "\n", css)
    css = re.sub(r"[ \t]+", " ", css)
    return css.strip()


# ---------- HTML ----------
def t_html(html):
    html = re.sub(r'class="([^"]*)"', lambda m: 'class="' + " ".join(P + c for c in m.group(1).split()) + '"', html)
    for attr in ("id", "for", "aria-controls", "aria-labelledby"):
        html = re.sub(attr + r'="([^"]+)"', lambda m: f'{attr}="{P}{m.group(1)}"', html)
    html = re.sub(r'href="#([^"]+)"', lambda m: f'href="#{P}{m.group(1)}"', html)
    html = re.sub(r'href="index\.html#([^"]+)"', lambda m: f'href="{args.main}#{P}{m.group(1)}"', html)
    html = html.replace('href="index.html"', f'href="{args.main}"')
    html = html.replace('href="contacts.html"', f'href="{args.contacts}"')
    html = html.replace('href="cases.html"', f'href="{args.cases}"')
    html = re.sub(r'(src|srcset)="images/', lambda m: f'{m.group(1)}="{args.assets}images/', html)
    return html


# ---------- JS ----------
def sel_prefix(s):
    s = re.sub(r"\.(-?[A-Za-z_][\w-]*)", lambda m: "." + P + m.group(1), s)
    return re.sub(r"#([A-Za-z_][\w-]*)", lambda m: "#" + P + m.group(1), s)


def t_js(js):
    js = re.sub(r"getElementById\('([^']+)'\)", lambda m: f"getElementById('{P}{m.group(1)}')", js)
    js = re.sub(r"classList\.(add|remove|toggle|contains)\('([^']+)'",
                lambda m: f"classList.{m.group(1)}('{P}{m.group(2)}'", js)
    js = re.sub(r"(querySelector(?:All)?|closest)\('([^']+)'\)",
                lambda m: f"{m.group(1)}('{sel_prefix(m.group(2))}')", js)
    return js


def wrap(inner, extra_id=None, extra_cls=""):
    idattr = f' id="{P}{extra_id}"' if extra_id else ""
    cls = ("kg-root " + extra_cls).strip()
    return f'<div class="{cls}"{idattr}>\n{inner.strip()}\n</div>\n'


HEAD_NOTE = "<!-- Блок «{name}» для wfolio. Сгенерирован wfolio/build.py, правьте исходники index.html / contacts.html -->\n"


def build(page, src):
    s = open(os.path.join(ROOT, src), encoding="utf-8").read()
    css = re.search(r"<style>(.*?)</style>", s, re.S).group(1)
    global USED
    USED = set(c for m in re.findall(r'class="([^"]*)"', s) for c in m.split())
    USED |= set(re.findall(r"classList\.(?:add|remove|toggle|contains)\('([^']+)'", s))
    font_pre = re.findall(r'<link rel="preload"[^>]*>', s)
    js = re.search(r"<script>(.*?)</script>", s, re.S).group(1)
    body_tag = re.search(r"<body([^>]*)>", s).group(1)
    body_id = re.search(r'id="([^"]+)"', body_tag)
    body = s[s.index("<body"):s.index("<script>")]
    body = body[body.index(">") + 1:]

    blocks = []
    styles = "\n".join(t_html(l).replace('href="fonts/', f'href="{args.assets}fonts/') for l in font_pre)
    styles += f"\n<style>\n{process_css(css)}\n</style>\n"
    blocks.append(("00-styles", "Стили (вставить первым)", styles))

    mm = re.search(r"<main([^>]*)>", body)
    main_cls = re.search(r'class="([^"]+)"', mm.group(1))
    main_cls = " ".join(P + c for c in main_cls.group(1).split()) if main_cls else ""
    header = body[:mm.start()]
    blocks.append(("01-header-menu", "Логотип и меню-шторка (необязательный)",
                   wrap(t_html(header), body_id.group(1) if body_id else None)))

    main_inner = body[mm.end():body.index("</main>")]
    parts = [m.group(0) for m in re.finditer(r"(?ms)^    <(section|div)\b.*?^    </\1>", main_inner)]
    for n, sec in enumerate(parts, start=2):
        sid = re.search(r'id="([^"]+)"', sec.split(">")[0])
        cls = re.search(r'class="([^"]+)"', sec.split(">")[0]).group(1).split()[0]
        name = sid.group(1) if sid else cls.replace("-section", "").replace("-wrap", "")
        blocks.append((f"{n:02d}-{name}", f"Секция {name}", wrap(t_html(sec), extra_cls=main_cls)))

    footer = re.search(r"<footer.*?</footer>", body, re.S).group(0)
    blocks.append((f"{int(blocks[-1][0][:2])+1:02d}-footer", "Подвал", wrap(t_html(footer))))

    tail = body[body.index("</footer>") + len("</footer>"):]
    script = (wrap(t_html(tail)) if tail.strip() else "") + f"<script>{t_js(js)}</script>\n"
    blocks.append(("99-script", "Скрипт страницы (вставить последним)", script))

    d = os.path.join(OUT, page)
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    for fname, title, html in blocks:
        with open(os.path.join(d, fname + ".html"), "w", encoding="utf-8") as fh:
            fh.write(HEAD_NOTE.format(name=title) + html)

    # превью: все блоки подряд на пустой странице, как это будет на wfolio
    title = re.search(r"<title>(.*?)</title>", s).group(1)
    prev = (f'<!DOCTYPE html>\n<html lang="ru">\n<head>\n<meta charset="UTF-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
            f"<title>Превью wfolio · {title}</title>\n<style>body{{margin:0}}</style>\n</head>\n<body>\n"
            + "\n".join(h for _, _, h in blocks) + "</body>\n</html>\n")
    with open(os.path.join(OUT, f"preview-{page}.html"), "w", encoding="utf-8") as fh:
        fh.write(prev)
    print(page, [b[0] for b in blocks])


build("main", "index.html")
build("cases", "cases.html")
build("contacts", "contacts.html")
