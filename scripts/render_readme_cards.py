#!/usr/bin/env python3
"""
Render Ayush Anand's dark-mode editorial profile README cards as animated SVGs into cards/.

Obsidian editorial design (Instrument Serif + Italic, Geist, Geist Mono; deep obsidian #0d1016,
warm ivory #f3f2ee, jewel accents: electric cobalt #5b7cff, emerald #34d399, warm coral #fb7185).
Every card is a standalone SVG shown through <img>: inline CSS animations, SMIL, and subsetted
SIL-OFL WOFF fonts embedded as base64 data URIs (no JS, no external requests).
"""
from __future__ import annotations

import base64
import datetime
import json
import os
import re
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "contributions.json"
OUT = ROOT / "cards"
FONTS = ROOT / "fonts"
PORTRAIT = ROOT / "assets" / "ayush-ascii.svg"

# ---- dark-mode editorial tokens (distinctly Ayush's own) --------------------
SURFACE = "#0d1016"
SURFACE_ELEV = "#131823"
BORDER = "#232a3b"
RULE = "#1e2536"
IVORY = "#f3f2ee"
INK_SOFT = "#a1a7b5"
MUTED = "#6d768a"

COBALT = "#5b7cff"
COBALT_SOFT = "#8ea4ff"
EMERALD = "#34d399"
CORAL = "#fb7185"
AMBER = "#f59e0b"

W = 880

SERIF = "'Instrument Serif', Georgia, serif"
SANS = "Geist, system-ui, -apple-system, sans-serif"
MONO = "'Geist Mono', ui-monospace, SFMono-Regular, Menlo, monospace"

FONT_FILES = {
    "serif": ("Instrument Serif", "normal", 400, "serif-400.woff"),
    "serif-i": ("Instrument Serif", "italic", 400, "serif-italic.woff"),
    "sans": ("Geist", "normal", 400, "geist-400.woff"),
    "sans-b": ("Geist", "normal", 600, "geist-600.woff"),
    "mono": ("Geist Mono", "normal", 400, "geistmono-400.woff"),
}

BASE_CSS = """
@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes pop{0%{opacity:0;transform:scale(.35)}70%{opacity:1;transform:scale(1.12)}100%{opacity:1;transform:none}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.28}}
@keyframes nudge{0%,100%{transform:none}50%{transform:translateX(4px)}}
@keyframes nudgeup{0%,100%{transform:none}50%{transform:translate(3px,-3px)}}
@keyframes tilein{0%{opacity:0;transform:translateY(34px) scale(.94)}65%{opacity:1;transform:translateY(-3px) scale(1.01)}100%{opacity:1;transform:none}}
@keyframes slidein{from{opacity:0;transform:translateX(-18px)}to{opacity:1;transform:none}}
@keyframes roll{from{transform:translateY(52px)}to{transform:none}}
@keyframes sheen{0%{transform:translateX(-260px) skewX(-20deg)}24%,100%{transform:translateX(420px) skewX(-20deg)}}
.r{opacity:0;animation:rise .75s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box}
.f{opacity:0;animation:fade .85s ease-out both}
.g{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow .8s cubic-bezier(.2,.7,.2,1) both}
.p{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .4s ease-out both}
.live{animation:pulse 1.8s ease-in-out infinite}
.n{transform-box:fill-box;animation:nudge 1.8s ease-in-out infinite}
.nu{transform-box:fill-box;animation:nudgeup 1.8s ease-in-out infinite}
.ti{opacity:0;transform-box:fill-box;transform-origin:50% 60%;animation:tilein .85s cubic-bezier(.2,.8,.2,1) both}
.sl{opacity:0;transform-box:fill-box;animation:slidein .55s cubic-bezier(.2,.7,.2,1) both}
.ro{transform-box:fill-box;animation:roll .75s cubic-bezier(.15,.8,.2,1) both}
.sh{animation:sheen 5.6s ease-in-out infinite}
@media (prefers-reduced-motion: reduce){.r,.f,.g,.p,.live,.n,.nu,.ti,.sl,.ro{animation:none!important;opacity:1!important;transform:none!important}.sh{display:none}}
"""


def font_face(keys: list[str]) -> str:
    out = []
    for k in keys:
        fam, style, weight, fn = FONT_FILES[k]
        b64 = base64.b64encode((FONTS / fn).read_bytes()).decode("ascii")
        out.append(
            f"@font-face{{font-family:'{fam}';font-style:{style};font-weight:{weight};"
            f"src:url(data:font/woff;base64,{b64}) format('woff')}}"
        )
    return "".join(out)


BOTTOM = 12


def svg(w: float, h: float, body: str, fonts: list[str], label: str, left: float = 0, right: float = 0, bottom: float = BOTTOM) -> str:
    if left:
        body = f'<g transform="translate({left:.3f} 0)">{body}</g>'
    tw, th = w + left + right, h + bottom
    css = font_face(fonts) + BASE_CSS
    if os.environ.get("STATIC") == "1":
        css += ".r,.f,.g,.p,.live,.n,.nu,.ti,.sl,.ro{animation:none!important;opacity:1!important;transform:none!important}.sh{display:none}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{tw:.3f}" height="{th}" viewBox="0 0 {tw:.3f} {th}" '
        f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>'
        f"<style>{css}</style>{body}</svg>"
    )


def write(name: str, content: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ET.fromstring(content)
    dest = OUT / name
    dest.write_text(content, encoding="utf-8")
    print(f"wrote cards/{name} ({dest.stat().st_size // 1024} KB)")


def d(s: float) -> str:
    return f'style="animation-delay:{s:.2f}s"'


def wrap(text: str, n: int) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > n:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return lines + [line] if line else lines


def text_lines(x: float, y: float, lines: list[str], lh: float, attrs: str) -> str:
    return "".join(
        f'<text x="{x}" y="{y + i * lh}" {attrs}>{escape(l)}</text>' for i, l in enumerate(lines)
    )


def fmt_stars(n: int) -> str:
    if n >= 1000:
        val = n / 1000.0
        return f"{val:.1f}k" if val < 100 else f"{int(round(val))}k"
    return str(n)


# ---- 1 · hero (dark editorial + silver-on-obsidian ASCII portrait) -----------
def hero() -> None:
    h = 420
    src = PORTRAIT.read_text(encoding="utf-8")
    rows = re.findall(r'<text xml:space="preserve"[^>]*\by="([\d.]+)"[^>]*>(.*?)</text>', src, re.S)
    portrait = []
    for i, (y, txt) in enumerate(rows):
        portrait.append(
            f'<text class="f" style="animation-delay:{0.22 + i * 0.017:.3f}s;animation-duration:.35s" '
            f'xml:space="preserve" x="20" y="{y}" fill="#dce2ee" font-size="7.2" '
            f'textLength="800" lengthAdjust="spacing">{txt}</text>'
        )
    s = 0.42
    static_mode = os.environ.get("STATIC") == "1"
    if static_mode:
        shine_grad = f"""
  <linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="44" y1="0" x2="290" y2="0">
    <stop offset="0" stop-color="{IVORY}"/><stop offset=".16" stop-color="{IVORY}"/>
    <stop offset=".34" stop-color="{COBALT_SOFT}"/><stop offset=".52" stop-color="{IVORY}"/>
    <stop offset="1" stop-color="{IVORY}"/>
  </linearGradient>"""
    else:
        shine_grad = f"""
  <linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="600" y2="0">
    <stop offset="0" stop-color="{IVORY}"/><stop offset=".42" stop-color="{IVORY}"/>
    <stop offset=".5" stop-color="{COBALT_SOFT}"/><stop offset=".58" stop-color="{IVORY}"/>
    <stop offset="1" stop-color="{IVORY}"/>
    <animateTransform attributeName="gradientTransform" type="translate" values="-600 0;600 0;600 0"
      keyTimes="0;.45;1" dur="7s" begin="1.6s" repeatCount="indefinite"/>
  </linearGradient>"""

    body = f"""
<defs>{shine_grad}
  <radialGradient id="heroGlowL" cx="12%" cy="12%" r="55%">
    <stop offset="0%" stop-color="{COBALT}" stop-opacity="0.16"/>
    <stop offset="100%" stop-color="{COBALT}" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="heroGlowR" cx="80%" cy="45%" r="42%">
    <stop offset="0%" stop-color="{EMERALD}" stop-opacity="0.09"/>
    <stop offset="100%" stop-color="{EMERALD}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="topRim" x1="0%" y1="0%" x2="100%" y2="0%">
    <stop offset="0%" stop-color="{COBALT}" stop-opacity="0.85"/>
    <stop offset="50%" stop-color="{EMERALD}" stop-opacity="0.45"/>
    <stop offset="100%" stop-color="{CORAL}" stop-opacity="0.25"/>
  </linearGradient>
  <clipPath id="heroClip"><rect width="{W}" height="{h}" rx="16"/></clipPath>
</defs>
<g clip-path="url(#heroClip)">
  <rect width="{W}" height="{h}" rx="16" fill="{SURFACE}"/>
  <rect width="{W}" height="{h}" fill="url(#heroGlowL)"/>
  <rect width="{W}" height="{h}" fill="url(#heroGlowR)"/>
  <rect width="{W}" height="2" fill="url(#topRim)"/>

  <g class="f" {d(0)}>
    <rect class="live" x="48" y="48" width="8" height="8" rx="2" fill="{EMERALD}"/>
    <text x="66" y="56" font-family="{MONO}" font-size="11.5" letter-spacing="1.1" fill="{INK_SOFT}">FULL STACK &amp; AI INFRASTRUCTURE ENGINEER</text>
  </g>

  <text class="r" {d(0.14)} x="44" y="190" font-family="{SERIF}" font-size="116" letter-spacing="-2.5" fill="{IVORY}">Ayush</text>
  <text class="r" {d(0.28)} x="44" y="290" font-family="{SERIF}" font-style="italic" font-size="116" letter-spacing="-2.5" fill="url(#shine)">Anand</text>

  <g class="r" {d(0.52)}>
    {text_lines(48, 338, ["I build LLM gateways, production RAG pipelines,", "and high-throughput backend systems."], 27, f'font-family="{SANS}" font-size="17.5" fill="{INK_SOFT}"')}
  </g>

  <g class="f" {d(0.76)}>
    <text x="48" y="396" font-family="{MONO}" font-size="12.5" fill="{IVORY}">portfolio-website-master-wxeo.vercel.app</text>
    <text class="nu" x="364" y="396" font-family="{MONO}" font-size="13" fill="{COBALT_SOFT}">&#8599;</text>
  </g>

  <!-- Silver-on-obsidian etched portrait from Ayush's GitHub avatar -->
  <g transform="translate(506 42) scale({s}) translate(-20 -37)" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace">
    {"".join(portrait)}
  </g>
</g>
<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="16" fill="none" stroke="{BORDER}" stroke-width="1"/>
"""
    write("hero.svg", svg(W, h, body, ["serif", "serif-i", "sans", "mono"],
                          "Ayush Anand. Full Stack and AI Infrastructure Engineer. I build LLM gateways, production RAG pipelines, and high-throughput backend systems."))


# ---- 2 · contribution heatmap (dark editorial cobalt ramp) -------------------
HEAT = ["#151a26", "#1f2b4d", "#2c4485", "#4363cc", COBALT, "#9db4ff"]


def level_for(c: int) -> int:
    return 0 if c == 0 else 1 if c <= 1 else 2 if c <= 3 else 3 if c <= 6 else 4 if c <= 12 else 5


def heatmap(data: dict) -> None:
    weeks = data["contributions"]["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])
    first = datetime.date.fromisoformat(days[0]["date"])
    lead = (first.weekday() + 1) % 7
    cell, step, gx, gy = 12, 15, 44, 96
    cells, months, seen = [], [], set()
    for i, day in enumerate(days):
        col, row = divmod(i + lead, 7)
        date = datetime.date.fromisoformat(day["date"])
        if date.day <= 7 and (date.year, date.month) not in seen:
            seen.add((date.year, date.month))
            months.append((col, date.strftime("%b")))
        cnt = day["contributionCount"]
        delay = 0.85 + col * 0.024 + row * 0.015
        cells.append(
            f'<rect class="p" style="animation-delay:{delay:.2f}s" x="{gx + col * step}" y="{gy + row * step}" '
            f'width="{cell}" height="{cell}" rx="3" fill="{HEAT[level_for(cnt)]}">'
            f'<title>{day["date"]}: {cnt} contribution{"s" if cnt != 1 else ""}</title></rect>'
        )
    ncols = (len(days) + lead + 6) // 7
    right = gx + ncols * step - 3
    labels = "".join(
        f'<text x="{gx + col * step}" y="{gy + 7 * step + 16}" font-family="{MONO}" font-size="11" fill="{MUTED}">{m}</text>'
        for col, m in months if col < ncols - 12
    )
    legend_x = right - len(HEAT) * 14
    legend = "".join(
        f'<rect x="{legend_x + i * 14}" y="{gy + 7 * step + 6}" width="11" height="11" rx="2.5" fill="{c}"/>'
        for i, c in enumerate(HEAT)
    )
    h = gy + 7 * step + 44
    body = f"""
<rect width="{W}" height="{h}" rx="16" fill="{SURFACE}"/>
<text class="r" {d(0.75)} x="42" y="62" font-family="{SERIF}" font-size="34" fill="{IVORY}">52 weeks of <tspan font-style="italic" fill="{COBALT_SOFT}">shipping</tspan></text>
<g class="f" {d(0.8)}>
  <rect x="{right - 138}" y="42" width="138" height="24" rx="12" fill="{SURFACE_ELEV}" stroke="{BORDER}" stroke-width="1"/>
  <circle class="live" cx="{right - 124}" cy="54" r="3" fill="{EMERALD}"/>
  <text x="{right - 12}" y="58" text-anchor="end" font-family="{MONO}" font-size="10.5" letter-spacing="0.8" fill="{INK_SOFT}">REFRESHED DAILY</text>
</g>
{"".join(cells)}
<g class="f" {d(2.1)}>{labels}
<text x="{legend_x - 8}" y="{gy + 7 * step + 16}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{MUTED}">less</text>
{legend}
<text x="{legend_x + len(HEAT) * 14 + 2}" y="{gy + 7 * step + 16}" font-family="{MONO}" font-size="11" fill="{MUTED}">more</text></g>
<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="16" fill="none" stroke="{BORDER}" stroke-width="1"/>
"""
    write("heatmap.svg", svg(W, h, body, ["serif", "serif-i", "mono"],
                             f'52 weeks of shipping: {data["contributions"]["total"]:,} contributions in the last year'))


# ---- 3 · activity (monthly bars + dark editorial KPIs) -----------------------
def activity(data: dict) -> None:
    h = 340
    c = data["contributions"]
    stats = c["stats"]
    monthly = stats["monthly"][-12:]
    best = max(monthly[:-1] or monthly, key=lambda m: m["count"])
    top = max(best["count"], 1)
    x0, x1, base, maxh, gap = 40, 600, 292, 138, 10
    bw = (x1 - x0 - gap * (len(monthly) - 1)) / len(monthly)
    bars = []
    # Subtle dashed gridlines
    for frac in (0.35, 0.7, 1.0):
        gy = base - maxh * frac
        bars.append(f'<line x1="{x0}" y1="{gy:.1f}" x2="{x1}" y2="{gy:.1f}" stroke="{RULE}" stroke-width="1" stroke-dasharray="3 4"/>')

    for i, m in enumerate(monthly):
        partial = i == len(monthly) - 1
        is_best = m["month"] == best["month"]
        bh = max(6, round(m["count"] / top * maxh))
        x = x0 + i * (bw + gap)
        fill = "url(#peakBar)" if is_best else ("#263047" if partial else "url(#stdBar)")
        label = m["label"]
        bars.append(
            f'<rect class="g" style="animation-delay:{1.8 + i * 0.06:.2f}s" x="{x:.1f}" y="{base - bh}" '
            f'width="{bw:.1f}" height="{bh}" rx="5" fill="{fill}"><title>{label}: {m["count"]:,}</title></rect>'
            f'<text class="f" style="animation-delay:{1.8 + i * 0.06:.2f}s" x="{x + bw / 2:.1f}" y="{base + 22}" '
            f'text-anchor="middle" font-family="{MONO}" font-size="11" fill="{IVORY if is_best else MUTED}">{label}</text>'
        )
        if is_best:
            bars.append(
                f'<text class="p" style="animation-delay:2.65s" x="{x + bw / 2:.1f}" y="{base - bh - 10}" '
                f'text-anchor="middle" font-family="{MONO}" font-size="11.5" fill="{COBALT_SOFT}">{m["count"]:,}</text>'
            )

    cs = stats["current_streak"]
    ls = stats["longest_streak"]
    streak_note = "current streak, and the longest" if cs >= ls else f"current streak, longest {ls}"
    total_days = stats["total_days"]
    stat_rows = [
        (f'{cs} <tspan font-style="italic" fill="{EMERALD}">days</tspan>', streak_note),
        (f'{stats["active_days"]}<tspan fill="{MUTED}"> / {total_days}</tspan>', "days with a commit"),
        (f'{stats["busiest_day"]["count"]}', "on the busiest day"),
    ]
    side = []
    for i, (big, small) in enumerate(stat_rows):
        y = 104 + i * 92
        side.append(
            f'<g class="r" {d(2.1 + i * 0.14)}>'
            f'<text x="650" y="{y}" font-family="{SERIF}" font-size="40" fill="{IVORY}">{big}</text>'
            f'<text x="650" y="{y + 24}" font-family="{SANS}" font-size="13" fill="{MUTED}">{small}</text></g>'
        )
        if i < 2:
            side.append(f'<rect class="f" {d(2.1)} x="650" y="{y + 44}" width="190" height="1" fill="{RULE}"/>')

    body = f"""
<defs>
  <linearGradient id="stdBar" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#3c4a6b"/>
    <stop offset="100%" stop-color="#1e2638"/>
  </linearGradient>
  <linearGradient id="peakBar" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="{COBALT_SOFT}"/>
    <stop offset="100%" stop-color="{COBALT}"/>
  </linearGradient>
</defs>
<rect width="{W}" height="{h}" rx="16" fill="{SURFACE}"/>
<text class="f" {d(1.6)} x="40" y="58" font-family="{MONO}" font-size="11.5" letter-spacing="1" fill="{MUTED}">THE LAST 12 MONTHS ON GITHUB</text>
<text class="r" {d(1.7)} x="38" y="114" font-family="{SERIF}" font-size="52" fill="{IVORY}">{c["total"]:,} <tspan font-style="italic" fill="{COBALT_SOFT}">contributions</tspan></text>
{"".join(bars)}
<line x1="626" y1="42" x2="626" y2="302" stroke="{RULE}" stroke-width="1"/>
{"".join(side)}
<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="16" fill="none" stroke="{BORDER}" stroke-width="1"/>
"""
    write("activity.svg", svg(W, h, body, ["serif", "serif-i", "sans", "mono"],
                              f'{c["total"]:,} contributions in the last year, {cs}-day streak'))


# ---- 4 · dark-editorial highlight tiles (rich jewel-tinted gradients) --------
TILE_W, TILE_H = 880 / 3 - 8, 214


def count_up(num: str, word: str, x: float, y: float, attrs: str, accent: str, begin: float, dur: float = 1.0, frames: int = 16) -> str:
    m = re.match(r"([\d.]+)(.*)", num)
    val, suf = float(m.group(1)), m.group(2)
    dec = len(m.group(1).split(".")[1]) if "." in m.group(1) else 0
    tail = f' <tspan font-style="italic" fill="{accent}">{escape(word)}</tspan>'
    if os.environ.get("STATIC") == "1":
        return f'<text x="{x}" y="{y}" {attrs}>{escape(num)}{tail}</text>'
    out = []
    for i in range(frames + 1):
        e = 1 - (1 - i / frames) ** 3
        txt = num if i == frames else f"{val * e:.{dec}f}{suf}"
        on = begin + dur * i / frames
        off = "" if i == frames else f'<set attributeName="opacity" to="0" begin="{begin + dur * (i + 1) / frames:.3f}s"/>'
        out.append(f'<text x="{x}" y="{y}" {attrs} opacity="0">{escape(txt)}{tail}'
                   f'<set attributeName="opacity" to="1" begin="{on:.3f}s"/>{off}</text>')
    return "".join(out)


def tile(name: str, label: str, accent: str, tint: str, num: str, word: str, blurb: str, delay: float, pos: int) -> None:
    lines = wrap(blurb, 33)
    blurb_svg = "".join(
        f'<text class="r" {d(delay + 0.55 + i * 0.08)} x="24" y="{148 + i * 20}" font-family="{SANS}" '
        f'font-size="13.5" fill="{INK_SOFT}">{escape(l)}</text>'
        for i, l in enumerate(lines)
    )
    body = f"""
<defs>
  <clipPath id="card"><rect width="{TILE_W}" height="{TILE_H}" rx="16"/></clipPath>
  <clipPath id="slot"><rect x="0" y="60" width="{TILE_W}" height="64"/></clipPath>
  <radialGradient id="tg" cx="15%" cy="0%" r="85%">
    <stop offset="0%" stop-color="{tint}" stop-opacity="0.28"/>
    <stop offset="100%" stop-color="{SURFACE}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="gl" x1="0" x2="1">
    <stop offset="0" stop-color="{accent}" stop-opacity="0"/>
    <stop offset=".5" stop-color="{accent}" stop-opacity=".16"/>
    <stop offset="1" stop-color="{accent}" stop-opacity="0"/>
  </linearGradient>
</defs>
<g class="ti" {d(delay)}>
  <g clip-path="url(#card)">
    <rect width="{TILE_W}" height="{TILE_H}" fill="{SURFACE}"/>
    <rect width="{TILE_W}" height="{TILE_H}" fill="url(#tg)"/>
    <rect width="{TILE_W}" height="2.5" fill="{accent}" opacity="0.85"/>
    <rect class="sh" style="animation-delay:{delay + 1.2:.2f}s" x="0" y="-20" width="90" height="{TILE_H + 40}" fill="url(#gl)" transform="translate(-260 0)"/>
  </g>
  <rect x="0.5" y="0.5" width="{TILE_W - 1}" height="{TILE_H - 1}" rx="16" fill="none" stroke="{BORDER}" stroke-width="1"/>
  <rect class="sl" {d(delay + 0.25)} x="24" y="29" width="7" height="7" rx="2" fill="{accent}"/>
  <text class="sl" {d(delay + 0.25)} x="39" y="37" font-family="{MONO}" font-size="11.5" letter-spacing="1.1" fill="{accent}">{label}</text>
  <text class="n" style="animation-delay:{delay + 1.1:.2f}s" x="252" y="37" font-family="{MONO}" font-size="14" fill="{MUTED}">&#8594;</text>
  <g clip-path="url(#slot)"><g class="ro" {d(delay + 0.35)}>
    {count_up(num, word, 22, 110, f'font-family="{SERIF}" font-size="44" fill="{IVORY}"', accent, delay + 0.35)}
  </g></g>
  {blurb_svg}
</g>
"""
    write(f"{name}.svg", svg(TILE_W, TILE_H, body, ["serif", "serif-i", "sans", "mono"],
                             f"{label}: {num} {word}. {blurb}", left=4 * pos, right=8 - 4 * pos))


# ---- 5 · adaptive section title & 3 project cards ----------------------------
def section_title(text: str, italic: str, theme: str) -> None:
    fg = IVORY if theme == "dark" else "#111111"
    acc = COBALT_SOFT if theme == "dark" else "#2f55ff"
    body = (
        f'<text class="r" {d(3.2)} x="2" y="46" font-family="{SERIF}" font-size="34" fill="{fg}">{escape(text)} '
        f'<tspan font-style="italic" fill="{acc}">{escape(italic)}</tspan></text>'
    )
    write(f"title-building-{theme}.svg", svg(W, 64, body, ["serif", "serif-i"], f"{text} {italic}", bottom=0))


REPO_W, REPO_H = 880 / 3 - 8, 178
REPOS = [
    ("smartroute", "SmartRoute AI", "OpenAI-compatible LLM gateway over 6 providers with pgvector cache and Redis breakers.", "Python · FastAPI · pgvector", COBALT_SOFT),
    ("smartspidy", "SmartSpidy", "Production RAG over 100+ client docs lifting outreach conversion by 5-10%.", "Python · RAG · Next.js", CORAL),
    ("outreach", "Gmail Outreach", "High-volume outbound engine sending 3,000-5,000 emails/day with warm-up and reply detection.", "TypeScript · Node.js · Redis", EMERALD),
]


def repo_card(i: int, slug: str, name: str, desc: str, meta: str, color: str) -> None:
    delay = 3.4 + i * 0.12
    body = f"""
<rect width="{REPO_W}" height="{REPO_H}" rx="16" fill="{SURFACE}"/>
<g class="r" {d(delay)}>
  <rect x="24" y="30" width="8" height="8" rx="2" fill="{color}"/>
  <text x="40" y="39" font-family="{SANS}" font-weight="600" font-size="17.5" fill="{IVORY}">{escape(name)}</text>
  {text_lines(24, 72, wrap(desc, 33), 21, f'font-family="{SANS}" font-size="13.5" fill="{INK_SOFT}"')}
  <text x="24" y="{REPO_H - 22}" font-family="{MONO}" font-size="11.5" fill="{MUTED}">{escape(meta)}</text>
</g>
<rect x="0.5" y="0.5" width="{REPO_W - 1}" height="{REPO_H - 1}" rx="16" fill="none" stroke="{BORDER}" stroke-width="1"/>
"""
    write(f"repo-{slug}.svg", svg(REPO_W, REPO_H, body, ["sans", "sans-b", "mono"], f"{name}: {desc}",
                                  left=4 * i, right=8 - 4 * i))


# ---- 6 · bonus upgrade over Avi's: Merged Open Source & Core Stack -----------
def oss_and_stack(data: dict) -> None:
    h = 270
    prs = data["oss_merged_prs"][:5]
    pr_short_map = {
        "axios/axios": "Stop leaking socket destroy listeners on keep-alive",
        "docling-project/docling": "Parent image captions with pictures in Markdown export",
        "huggingface/sentence-transformers": "Preserve CrossEncoder positional args after device",
        "optuna/optuna": "Skip NaN targets in optimization history error bars",
        "strands-agents/harness-sdk": "Map Gemini structured_output 429s to throttled error",
    }

    pr_rows = []
    py = 82
    for idx, pr in enumerate(prs):
        repo = pr["repo"]
        num = pr["number"]
        stars = fmt_stars(pr["stars"])
        desc = pr_short_map.get(repo, pr["title"][:48])
        pr_rows.append(
            f'<g class="r" {d(3.75 + idx * 0.06)}>'
            f'<circle cx="42" cy="{py - 4}" r="3.5" fill="{EMERALD}"/>'
            f'<text x="54" y="{py}" font-family="{MONO}" font-size="11.5" fill="{IVORY}">{escape(repo)}<tspan fill="{COBALT_SOFT}"> #{num}</tspan></text>'
            f'<text x="488" y="{py}" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{AMBER}">&#9733; {stars}</text>'
            f'<text x="54" y="{py + 15}" font-family="{SANS}" font-size="11.5" fill="{MUTED}">{escape(desc)}</text>'
            f'</g>'
        )
        py += 36

    stack_groups = [
        ("LANGUAGES", ["TypeScript", "Python", "Java", "C++"]),
        ("FRONTEND", ["React", "Next.js", "Tailwind"]),
        ("BACKEND", ["FastAPI", "Node.js", "Express", "Celery"]),
        ("DATA & INFRA", ["Postgres", "pgvector", "Redis", "Docker", "AWS"]),
    ]
    stack_rows = []
    sy = 84
    for gi, (lbl, items) in enumerate(stack_groups):
        stack_rows.append(
            f'<text class="f" {d(3.8 + gi * 0.08)} x="536" y="{sy}" font-family="{MONO}" font-size="9.5" letter-spacing="0.8" fill="{MUTED}">{escape(lbl)}</text>'
        )
        px = 536.0
        pill_y = sy + 8
        for item in items:
            pw = max(44.0, len(item) * 6.5 + 14.0)
            stack_rows.append(
                f'<g class="r" {d(3.82 + gi * 0.08)}>'
                f'<rect x="{px:.1f}" y="{pill_y}" width="{pw:.1f}" height="21" rx="6" fill="{SURFACE_ELEV}" stroke="{BORDER}" stroke-width="1"/>'
                f'<text x="{px + pw / 2:.1f}" y="{pill_y + 14}" text-anchor="middle" font-family="{MONO}" font-size="10" fill="{IVORY}">{escape(item)}</text>'
                f'</g>'
            )
            px += pw + 6.0
        sy += 44

    body = f"""
<rect width="{W}" height="{h}" rx="16" fill="{SURFACE}"/>
<text class="r" {d(3.65)} x="38" y="48" font-family="{SERIF}" font-size="30" fill="{IVORY}">Merged <tspan font-style="italic" fill="{EMERALD}">open source</tspan></text>
<text class="f" {d(3.7)} x="488" y="46" text-anchor="end" font-family="{MONO}" font-size="10.5" letter-spacing="0.8" fill="{EMERALD}">{len(prs)} PRS · 226K+ &#9733;</text>
{"".join(pr_rows)}

<line x1="512" y1="30" x2="512" y2="{h - 26}" stroke="{RULE}" stroke-width="1"/>

<text class="r" {d(3.65)} x="536" y="48" font-family="{SERIF}" font-size="30" fill="{IVORY}">Core <tspan font-style="italic" fill="{COBALT_SOFT}">stack</tspan></text>
{"".join(stack_rows)}
<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="16" fill="none" stroke="{BORDER}" stroke-width="1"/>
"""
    write("oss-and-stack.svg", svg(W, h, body, ["serif", "serif-i", "sans", "mono"],
                                   "Merged open source pull requests and core engineering stack"))


if __name__ == "__main__":
    data = json.loads(DATA.read_text(encoding="utf-8"))
    prs = data["oss_merged_prs"]
    hero()
    heatmap(data)
    activity(data)
    tile("tile-smartroute", "GATEWAY", COBALT_SOFT, COBALT, "6", "providers",
         "SmartRoute AI. OpenAI-compatible LLM gateway with pgvector cache and Redis breakers.", 2.6, 0)
    tile("tile-smartspidy", "RAG", CORAL, CORAL, "100+", "docs",
         "SmartSpidy. Production RAG over client docs, lifting outreach conversion by 5-10%.", 2.8, 1)
    tile("tile-oss", "OPEN SOURCE", EMERALD, EMERALD, str(len(prs)), "merged PRs",
         "Merged fixes in axios, docling, sentence-transformers, optuna, and strands-agents.", 3.0, 2)
    section_title("What I'm", "building", "dark")
    section_title("What I'm", "building", "light")
    for i, (slug, name, desc, meta, color) in enumerate(REPOS):
        repo_card(i, slug, name, desc, meta, color)
    oss_and_stack(data)
