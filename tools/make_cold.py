#!/usr/bin/env python3
"""Холодный вариант сайта: перекрашивает бордовые оттенки в стальные тона с фото Карины.

Запуск из корня репо: python3 tools/make_cold.py  ->  папка cold/ с тремя страницами.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "cold")

HEX = {
    "#720E26": "#3D4B57",   # бордо -> сталь
    "#861530": "#46565F",
    "#4E0015": "#1E2328",   # глубокий бордо -> графит
    "#9E243F": "#536470",   # светлый бордо -> сизый
    "#B02B4A": "#627683",
    "#FFDADB": "#DDE4E8",   # розовый тинт -> морозный
    "#FF8795": "#A9B8C0",   # коралл -> серебристо-голубой
    "#F5F4F2": "#F2F4F5",
    "#0C0C0E": "#0D1115",
    "#0B0B0D": "#0C1014",
    "#0E0E10": "#0F1317",
    "#121215": "#12171C",
    "#141416": "#14191E",
    "#1C1C1F": "#1B2127",
}
RGB = {
    (114, 14, 38): (61, 75, 87),
    (158, 36, 63): (83, 100, 112),
    (78, 0, 21): (30, 35, 40),
    (20, 0, 8): (14, 20, 26),
    (255, 178, 185): (201, 211, 216),
    (255, 135, 149): (169, 184, 192),
    (18, 18, 22): (17, 22, 27),
}


def recolor(s):
    for a, b in HEX.items():
        s = re.sub(re.escape(a), b, s, flags=re.I)
    for a, b in RGB.items():
        s = re.sub(r"rgba\(\s*%d,\s*%d,\s*%d," % a, "rgba(%d, %d, %d," % b, s)
    return s


def paths(s):
    s = s.replace("images/logo-mark.svg", "images/logo-mark-cold.svg")
    s = re.sub(r'(src|srcset|href)="(images|fonts)/', r'\1="../\2/', s)
    s = s.replace('url("fonts/', 'url("../fonts/')
    return s


os.makedirs(OUT, exist_ok=True)
for f in ("index.html", "cases.html", "contacts.html"):
    s = open(os.path.join(ROOT, f), encoding="utf-8").read()
    s = paths(recolor(s))
    s = s.replace("<title>", "<title>[Холодный вариант] ", 1)
    open(os.path.join(OUT, f), "w", encoding="utf-8").write(s)
    left = re.findall(r"#(?:720E26|9E243F|FF8795)|rgba\(114, 14, 38", s, flags=re.I)
    print(f, "осталось бордо:", len(left))
