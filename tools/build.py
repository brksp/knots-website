#!/usr/bin/env python3
"""Build the knot pages of the Düğüm · Knots website from the app's own data.

    python3 tools/build.py <knots repo> <site folder> [knot id ...]

Reads data/knots, locales/{tr,en} and anim/<id>.mp4 from the app repo and writes into the
site folder: the landing page (index.html), the two knot indexes (tr/dugumler/, en/knots/),
a page per free knot and language, the pictures and videos they use (media/<id>/) and
sitemap.xml. Paid knots are listed in the indexes by name and picture and link to the App
Store. The site's look is assets/site.css, written by hand. With knot ids, only those free
knots get pages, for a quick look; the indexes still list every knot.
"""

import html
import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SITE = "https://brksp.github.io/knots-website/"
STORE = "https://apps.apple.com/app/id6816004313"
CATEGORIES = ["loop", "hitch", "bend", "binding", "stopper", "whipping", "shortening", "stowing"]
MADE_NOT_TIED = {"whipping", "stowing", "shortening"}
# The free knots, in the order the landing page shows them
FREE_ORDER = ["bowline", "cleat-hitch", "clove-hitch", "round-turn-two-half-hitches",
              "figure-eight", "sheet-bend", "reef-knot", "rolling-hitch"]

T = {
    "tr": {
        "brand": "Düğüm",
        "hub": "tr/dugumler/",
        "knots": "Düğümler",
        "app": "Uygulama",
        "home": "Ana sayfa",
        "other": "en",
        "other_label": "EN",
        "privacy": "Gizlilik",
        "support": "Destek",
        "store": "App Store'dan indir",
        "title_tie": "{name} nasıl atılır?",
        "title_make": "{name} nasıl yapılır?",
        "aka": "Diğer adları: {names}.",
        "steps_n": "{n} adım",
        "secs": "{s} sn",
        "play": "Oynat",
        "pause": "Duraklat",
        "step": "Adım {n}",
        "steps": "Adım adım",
        "tip": "İpucu",
        "good": "Bilmen gerekenler",
        "warn": "Dikkat",
        "not_for": "Kullanma",
        "release": "Nasıl çözülür",
        "on_board": "Teknede nerede kullanılır?",
        "related": "İlgili düğümler",
        "in_app": "Uygulamada",
        "cta_kicker": "Uygulamada",
        "cta_title": "Adım adım, internetsiz",
        "cta_text": "Her adıma atla, yarı hızda izle ya da doğrudan sıkma anına geç. Gece vardiyasında kırmızı ışık; pratik ve aralıklı tekrarla da unutmazsın.",
        "hub_title": "Teknede kullanılan {n} düğüm",
        "hub_lead": "Her düğüm adım adım: ne işe yarar, nasıl atılır, nerede kullanılmaz ve nasıl çözülür.",
        "hub_note": "{free} düğüm bu sitede adım adım; hepsi uygulamada.",
        "hub_meta": "Teknede kullanılan {n} düğüm adım adım: izbarço, koç boynuzuna volta, kazık bağı, camadan bağı ve daha fazlası. Her düğümün ne işe yaradığı, nasıl atıldığı ve nasıl çözüldüğü.",
        "video_alt": "{name} animasyonu",
        "step_alt": "{name}, adım {n}",
    },
    "en": {
        "brand": "Knots",
        "hub": "en/knots/",
        "knots": "Knots",
        "app": "The app",
        "home": "Home",
        "other": "tr",
        "other_label": "TR",
        "privacy": "Privacy",
        "support": "Support",
        "store": "Download on the App Store",
        "title_tie": "How to tie {article} {name}",
        "title_make": "How to make {article} {name}",
        "aka": "Also known as {names}.",
        "steps_n": "{n} steps",
        "secs": "{s} s",
        "play": "Play",
        "pause": "Pause",
        "step": "Step {n}",
        "steps": "Step by step",
        "tip": "Tip",
        "good": "Good to know",
        "warn": "Watch out",
        "not_for": "Don't use for",
        "release": "How to untie",
        "on_board": "Where it's used on board",
        "related": "Related knots",
        "in_app": "In the app",
        "cta_kicker": "In the app",
        "cta_title": "Step by step, offline",
        "cta_text": "Jump to any step, watch at half speed or skip to the tightening. Red light for the night watch, and practice with spaced review so the knots stick.",
        "hub_title": "{n} knots used on board",
        "hub_lead": "Every knot step by step: what it's for, how to tie it, when not to use it and how to untie it.",
        "hub_note": "{free} knots are here step by step; all of them are in the app.",
        "hub_meta": "{n} knots sailors use, step by step: bowline, cleat hitch, clove hitch, reef knot and more. What each knot is for, how to tie it and how to untie it.",
        "video_alt": "{name} animation",
        "step_alt": "{name}, step {n}",
    },
}

NUMBERS = {"tr": {8: "Sekiz"}, "en": {8: "Eight"}}

LANDING = {
    "tr": {
        "kicker": "Teknede düğüm rehberi",
        "h1": "Teknede hangi iş için hangi düğüm?",
        "lead": "Yapacağın işi seç; doğru düğümü, neden o olduğunu ve nasıl atıldığını adım adım gör. İnternet gerekmez, hesap ve reklam yok.",
        "browse": "40 düğüme göz at",
        "feats": [
            ("33 durum", "Ne Yapmalıyım?", "“Usturmaça asacağım” yaz ya da teknede sık karşılaşılan 33 durumdan birine dokun; doğru düğüm ve nedeni karşına çıksın."),
            ("12 iş", "Adım adım işler", "İskeleye yanaşmaktan telsizle yardım çağırmaya on iki iş, hareketli şemalarla. İzle'ye bas, adımlar kendiliğinden ilerlesin."),
            ("40 düğüm", "Her düğüm adım adım", "Adıma atla, yarı hızda izle, sıkma anına geç. Solak modu animasyonları aynalar."),
            ("Gece", "Gece vardiyası", "Kırmızı ışıkta büyük video ve büyük düğmeler; gece görüşün bozulmaz."),
            ("Pratik", "Pratik ve aralıklı tekrar", "Tanı, Sırala ve Durum modları, kurs ve sınav listeleri. Öğrendiğin düğümler 1, 3, 7, 14 ve 30 gün sonra yeniden sorulur."),
            ("Çevrimdışı", "İnternet gerekmez", "Her şey uygulamanın içinde: koyda, açıkta, sinyalin olmadığı her yerde çalışır."),
        ],
        "jobs_h": "Adım adım işler",
        "jobs": ["İskeleye yanaşık bağlanmak", "İskeleden ayrılmak", "Kıçtan kara bağlanmak", "Şamandıraya bağlanmak",
                 "Demir atmak", "Koyda karaya halat vermek", "Camadan vurmak", "Fırtınaya hazırlanmak",
                 "Kıçtan yedeğe almak", "Yandan yedeğe almak", "Denize adam düştü", "Telsizle yardım çağırmak"],
        "knots_h": "En çok kullanılan düğümler",
        "knots_lead": "Uygulamada ücretsiz olan sekiz düğüm; hepsi adım adım.",
        "all": "Bütün düğümler (40)",
        "hero_alt": "İzbarço, bitmiş hâli",
    },
    "en": {
        "kicker": "A knot guide for the boat",
        "h1": "Which knot for which job on board?",
        "lead": "Pick the job and see the right knot, why it's the right one and how to tie it, step by step. Works offline, with no account and no ads.",
        "browse": "Browse 40 knots",
        "feats": [
            ("33 situations", "What Do I Need?", "Type “hang a fender” or tap one of 33 everyday situations on board to get the right knot, and why."),
            ("12 jobs", "Step-by-step jobs", "Twelve jobs from docking to a mayday call on the radio, with moving diagrams. Tap Play and the steps advance on their own."),
            ("40 knots", "Every knot, step by step", "Jump to a step, watch at half speed or skip to the tightening. Left-handed mode mirrors the animations."),
            ("Night", "Night watch", "A big video and big buttons in red light, so you keep your night vision."),
            ("Practice", "Practice and spaced review", "Identify, Order and Situation modes, and course and exam lists. Knots you learn come back after 1, 3, 7, 14 and 30 days."),
            ("Offline", "Works offline", "Everything is inside the app, so it works at anchor, offshore and anywhere without signal."),
        ],
        "jobs_h": "Step-by-step jobs",
        "jobs": ["Mooring alongside", "Leaving a berth", "Mooring stern-to", "Picking up a mooring buoy", "Anchoring",
                 "Taking a line ashore", "Reefing a sail", "Preparing for a storm", "Towing astern", "Towing alongside",
                 "Man overboard", "Calling for help on the radio"],
        "knots_h": "The knots used most",
        "knots_lead": "The eight knots that are free in the app, each step by step.",
        "all": "All knots (40)",
        "hero_alt": "A finished bowline",
    },
}

APPLE = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M16.4 12.6c0-2.6 2.1-3.8 '
         '2.2-3.9-1.2-1.8-3.1-2-3.8-2-1.6-.2-3.1.9-3.9.9-.8 0-2-.9-3.4-.9-1.7 0-3.3 1-4.2 2.6-1.8 3.1-.5 7.7 '
         '1.3 10.2.9 1.2 1.9 2.6 3.2 2.6 1.3-.1 1.8-.8 3.3-.8 1.6 0 2 .8 3.4.8 1.4 0 2.3-1.3 3.1-2.5 1-1.4 '
         '1.4-2.8 1.4-2.9-.1 0-2.6-1-2.6-4.1zM13.9 5c.7-.9 1.2-2 1.1-3.2-1 0-2.3.7-3 1.6-.7.8-1.2 2-1.1 3.1 '
         '1.2.1 2.3-.6 3-1.5z"/></svg>')
PLAY = ('<svg class="i-play" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" '
        'd="M8 5.5v13a1 1 0 0 0 1.5.86l10.5-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5z"/></svg>')
PAUSE = ('<svg class="i-pause" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" '
         'd="M7 5h3.5v14H7zM13.5 5H17v14h-3.5z"/></svg>')
LOCK = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M7 10V7a5 5 0 0 1 10 0v3h1a2 '
        '2 0 0 1 2 2v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h1zm2 0h6V7a3 3 0 0 0-6 0v3z"/></svg>')

# The play button on knot pages. Without scripts the video keeps the browser's own controls.
PLAYER_JS = """<script>
for (const f of document.querySelectorAll(".player")) {
  const v = f.querySelector("video"), b = f.querySelector(".play");
  v.controls = false;
  f.classList.add("js");
  const toggle = () => (v.paused ? v.play() : v.pause());
  b.addEventListener("click", toggle);
  v.addEventListener("click", toggle);
  v.addEventListener("play", () => { f.classList.add("playing"); b.setAttribute("aria-label", b.dataset.pause); });
  v.addEventListener("pause", () => { f.classList.remove("playing"); b.setAttribute("aria-label", b.dataset.play); });
}
</script>"""

TR_ASCII = str.maketrans({"ç": "c", "ğ": "g", "ı": "i", "İ": "i", "ö": "o", "ş": "s", "ü": "u",
                          "Ç": "c", "Ğ": "g", "Ö": "o", "Ş": "s", "Ü": "u", "â": "a", "î": "i", "û": "u"})
TR_ORDER = "abcçdefgğhıijklmnoöprsştuüvyz"


def sort_key(name):
    """Turkish alphabetical order; letters outside the Turkish alphabet sort after it."""
    low = name.replace("I", "ı").replace("İ", "i").lower()
    return [TR_ORDER.index(c) if c in TR_ORDER else 100 + ord(c) for c in low]


def e(text):
    return html.escape(str(text), quote=True)


def slug_tr(name):
    s = name.translate(TR_ASCII).lower()
    out, dash = [], False
    for ch in s:
        if ch.isalnum():
            out.append(ch)
            dash = False
        elif not dash:
            out.append("-")
            dash = True
    return "".join(out).strip("-")


def crop_box(frames, least=0.72, margin=0.08):
    """A square around the rope in every frame, so the knot fills the step pictures.

    The rope, its red whipping, posts and rings stand out from the pale backdrop by colour or
    darkness; the soft shadow does not. The square is at least `least` of the frame, so a small
    knot is not blown up, and it stays inside the frame.
    """
    w, h = frames[0].size
    mask = np.zeros((h // 4, w // 4), dtype=bool)
    for im in frames:
        a = np.asarray(im.resize((w // 4, h // 4)), dtype=np.float32) / 255
        mx, mn = a.max(axis=2), a.min(axis=2)
        sat = (mx - mn) / np.maximum(mx, 1e-6)
        mask |= (sat > 0.28) | (mx < 0.62)
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return (0, 0, w, h)
    x0, x1, y0, y1 = xs.min() * 4, xs.max() * 4 + 4, ys.min() * 4, ys.max() * 4 + 4
    side = max(x1 - x0, y1 - y0)
    side = int(min(max(side * (1 + 2 * margin), least * w), w))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    left = min(max(cx - side // 2, 0), w - side)
    top = min(max(cy - side // 2, 0), h - side)
    return (left, top, left + side, top + side)


class Site:
    def __init__(self, repo, out):
        self.repo = Path(repo)
        self.out = Path(out)
        self.knots = [json.loads(p.read_text()) for p in sorted((self.repo / "data/knots").glob("*.json"))]
        self.by_id = {k["id"]: k for k in self.knots}
        self.text = {l: json.loads((self.repo / f"locales/{l}/knots.json").read_text()) for l in T}
        self.ui = {l: json.loads((self.repo / f"locales/{l}/ui.json").read_text()) for l in T}
        self.uc = {l: json.loads((self.repo / f"locales/{l}/use-cases.json").read_text()) for l in T}
        self.pages = []

    # Names and paths

    def free(self, kid):
        return bool(self.by_id[kid].get("free"))

    def name(self, lang, kid):
        return self.text[lang][f"{kid}.name"]

    def path(self, lang, kid):
        slug = slug_tr(self.name("tr", kid)) if lang == "tr" else kid
        return f"{T[lang]['hub']}{slug}/"

    def title(self, lang, k):
        name = self.name(lang, k["id"])
        key = "title_make" if k["category"] in MADE_NOT_TIED else "title_tie"
        article = "an" if name[0].lower() in "aeiou" else "a"
        return T[lang][key].format(name=name, article=article)

    # Media

    @staticmethod
    def grab(src, t):
        """One frame of the video as a picture, at full size."""
        out = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(src), "-frames:v", "1",
                              "-f", "image2pipe", "-vcodec", "png", "-"], check=True, capture_output=True).stdout
        return Image.open(io.BytesIO(out)).convert("RGB")

    def frames(self, kid):
        """The last frame of every step: the shape the knot has when the step is done."""
        anim = self.by_id[kid]["anim"]
        src = self.repo / "anim" / anim["file"]
        ends = list(anim["markers"][1:]) + [anim["duration"]]
        return src, [self.grab(src, max(0.0, end - 0.1)) for end in ends]

    def media(self, kid):
        """Everything a knot page shows: step pictures, the card picture, the poster and the video."""
        src, frames = self.frames(kid)
        folder = self.out / "media" / kid
        folder.mkdir(parents=True, exist_ok=True)
        box = crop_box(frames)
        for n, im in enumerate(frames, 1):
            im.crop(box).resize((480, 480), Image.LANCZOS).save(folder / f"step-{n}.jpg", quality=82)
        frames[-1].crop(box).resize((320, 320), Image.LANCZOS).save(folder / "thumb.jpg", quality=82)
        frames[-1].resize((720, 720), Image.LANCZOS).save(folder / "poster.jpg", quality=82)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-an", "-vf", "scale=720:720",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "27", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", str(folder / f"{kid}.mp4")], check=True)

    def thumb(self, kid):
        """Only the card picture, for a knot that has no page."""
        src = self.repo / "anim" / self.by_id[kid]["anim"]["file"]
        if not src.exists():
            return
        _, frames = self.frames(kid)
        folder = self.out / "media" / kid
        folder.mkdir(parents=True, exist_ok=True)
        frames[-1].crop(crop_box(frames)).resize((320, 320), Image.LANCZOS).save(folder / "thumb.jpg", quality=82)

    # Page parts

    def head(self, lang, title, desc, here, alt=None, image=None):
        up = "../" * here.count("/")
        links = [f'<link rel="canonical" href="{SITE}{here}">']
        for l, p in (alt or {}).items():
            links.append(f'<link rel="alternate" hreflang="{l}" href="{SITE}{p}">')
        og = f'\n<meta property="og:image" content="{SITE}{image}">' if image else ""
        return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{chr(10).join(links)}
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">{og}
<meta name="apple-itunes-app" content="app-id=6816004313">
<link rel="stylesheet" href="{up}assets/site.css">
</head>
<body>"""

    def top(self, lang, up, other_href, current=""):
        t = T[lang]
        cur = ' aria-current="page"' if current == "hub" else ""
        return f"""
<header class="wrap top">
  <a class="brand" href="{up or './'}">Düğüm <span>· Knots</span></a>
  <nav>
    <a href="{up}{t['hub']}"{cur}>{t['knots']}</a>
    <a class="hide-s" href="{STORE}">{t['app']}</a>
    <a class="lang" href="{other_href}" hreflang="{t['other']}" lang="{t['other']}">{t['other_label']}</a>
  </nav>
</header>"""

    def foot(self, lang, up):
        t = T[lang]
        return f"""
<footer class="wrap foot">
  <a class="brand" href="{up or './'}">Düğüm · Knots</a>
  <span class="spacer"></span>
  <a href="{up}{t['hub']}">{t['knots']}</a>
  <a href="{up}privacy.html">{t['privacy']}</a>
  <a href="{up}support.html">{t['support']}</a>
  <span>© 2026</span>
</footer>
</body>
</html>
"""

    def cta(self, lang):
        t = T[lang]
        return f"""<aside class="cta">
  <p class="kicker">{t['cta_kicker']}</p>
  <h3>{t['cta_title']}</h3>
  <p>{t['cta_text']}</p>
  <a class="store" href="{STORE}">{APPLE}{t['store']}</a>
</aside>"""

    def card(self, lang, kid, up, sub="aka"):
        """A knot in a grid: its finished shape in a porthole and its name. A free knot links to
        its page; a paid one to the App Store, marked as being in the app."""
        t = T[lang]
        name = self.name(lang, kid)
        port = (f'<span class="port"><img src="{up}media/{kid}/thumb.jpg" alt="" loading="lazy" '
                f'width="92" height="92"></span>')
        if not self.free(kid):
            return f"""<a class="kcard locked" href="{STORE}">
  {port}
  <span><span class="kname">{e(name)}</span><span class="klabel">{LOCK}{t['in_app']}</span></span>
</a>"""
        if sub == "level":
            extra = f'<span class="klevel">{e(self.ui[lang]["difficulty." + str(self.by_id[kid]["difficulty"])])}</span>'
        else:
            aka = self.text[lang].get(f"{kid}.aka") or []
            extra = f'<span class="kaka">{e(aka[0])}</span>' if aka else ""
        return f"""<a class="kcard" href="{up}{self.path(lang, kid)}">
  {port}
  <span><span class="kname">{e(name)}</span>{extra}</span>
</a>"""

    # Pages

    def knot_page(self, lang, kid):
        k = self.by_id[kid]
        t = T[lang]
        tx = self.text[lang]
        name = tx[f"{kid}.name"]
        here = self.path(lang, kid)
        up = "../" * here.count("/")
        title = self.title(lang, k)
        purpose = tx[f"{kid}.purpose"]
        aka = tx.get(f"{kid}.aka") or []
        cat = self.ui[lang][f"category.{k['category']}"]
        level = self.ui[lang][f"difficulty.{k['difficulty']}"]
        n_steps = k["step_count"]
        steps = []
        for n in range(1, n_steps + 1):
            tip = tx.get(f"{kid}.step.{n}.tip")
            tip_html = f'<p class="tip"><span>{t["tip"]}</span>{e(tip)}</p>' if tip else ""
            steps.append(f"""<li class="step">
  <img src="{up}media/{kid}/step-{n}.jpg" alt="{e(t['step_alt'].format(name=name, n=n))}" loading="lazy" width="96" height="96">
  <div><p class="kicker">{t['step'].format(n=n)}</p><p>{e(tx[f'{kid}.step.{n}.text'])}</p>{tip_html}</div>
</li>""")
        notes = []
        warns = [tx[f"{kid}.warning.{i}"] for i in range(1, k.get("warning_count", 0) + 1)]
        if warns:
            items = "".join(f"<li>{e(w)}</li>" for w in warns)
            notes.append(f'<div class="note warn"><h3><span class="tape" aria-hidden="true"></span>{t["warn"]}</h3><ul>{items}</ul></div>')
        nots = [tx[f"{kid}.not_for.{i}"] for i in range(1, k.get("not_for_count", 0) + 1)]
        if nots:
            items = "".join(f"<li>{e(w)}</li>" for w in nots)
            notes.append(f'<div class="note"><h3>{t["not_for"]}</h3><ul>{items}</ul></div>')
        if tx.get(f"{kid}.release"):
            notes.append(f'<div class="note wide"><h3>{t["release"]}</h3><p>{e(tx[kid + ".release"])}</p></div>')
        notes_html = f'<h2>{t["good"]}</h2>\n<div class="notes">{"".join(notes)}</div>' if notes else ""
        uses = [self.uc[lang].get(f"{u}.label") for u in k.get("use_cases", [])]
        uses = [u for u in uses if u]
        uses_html = ""
        if uses:
            uses_html = f'<h2>{t["on_board"]}</h2>\n<ul class="chips">' + "".join(f"<li>{e(u)}</li>" for u in uses) + "</ul>"
        related = [r for r in k.get("related", []) if r in self.by_id][:3]
        related_html = ""
        if related:
            related_html = f'<h2>{t["related"]}</h2>\n<div class="related">' + "".join(
                self.card(lang, r, up) for r in related) + "</div>"
        aka_html = f'<p class="aka">{e(t["aka"].format(names=", ".join(aka)))}</p>' if aka else ""
        alt = {"tr": self.path("tr", kid), "en": self.path("en", kid), "x-default": self.path("en", kid)}
        data = {
            "@context": "https://schema.org", "@type": "HowTo", "name": title, "description": purpose,
            "image": f"{SITE}media/{kid}/poster.jpg", "inLanguage": lang,
            "step": [{"@type": "HowToStep", "position": n, "text": tx[f"{kid}.step.{n}.text"],
                      "image": f"{SITE}media/{kid}/step-{n}.jpg"} for n in range(1, n_steps + 1)],
        }
        secs = int(round(k["anim"]["duration"]))
        page = self.head(lang, f"{title} · {t['brand']}", purpose, here, alt, f"media/{kid}/poster.jpg")
        page += self.top(lang, up, up + self.path(t["other"], kid))
        page += f"""
<main class="wrap knot">
  <div class="knot-head">
    <p class="kicker"><a href="{up}{t['hub']}">{t['knots']}</a> · <a href="{up}{t['hub']}#{k['category']}">{e(cat)}</a> · {e(level)}</p>
    <h1>{e(title)}</h1>
    {aka_html}
    <p class="lead">{e(purpose)}</p>
  </div>
  <div class="knot-row">
    <figure class="player">
      <div class="screen">
        <video src="{up}media/{kid}/{kid}.mp4" poster="{up}media/{kid}/poster.jpg" controls muted loop playsinline preload="metadata" aria-label="{e(t['video_alt'].format(name=name))}"></video>
        <button class="play" type="button" aria-label="{t['play']}" data-play="{t['play']}" data-pause="{t['pause']}">{PLAY}{PAUSE}</button>
      </div>
      <figcaption><span>{t['steps_n'].format(n=n_steps)}</span><span>{t['secs'].format(s=secs)}</span></figcaption>
    </figure>
    <div class="knot-main">
      <h2>{t['steps']}</h2>
      <ol class="steps">
{chr(10).join(steps)}
      </ol>
      {self.cta(lang)}
      {notes_html}
      {uses_html}
      {related_html}
    </div>
  </div>
</main>
<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>
{PLAYER_JS}"""
        page += self.foot(lang, up)
        self.write(here + "index.html", page)

    def hub(self, lang, n_pages):
        t = T[lang]
        here = t["hub"]
        up = "../" * here.count("/")
        n = len(self.knots)
        title = t["hub_title"].format(n=n)
        sections = []
        for cat in CATEGORIES:
            ids = [k["id"] for k in self.knots if k["category"] == cat]
            if not ids:
                continue
            ids.sort(key=lambda i: (not self.free(i), self.by_id[i]["difficulty"], sort_key(self.name(lang, i))))
            cards = "\n".join(self.card(lang, i, up, sub="level") for i in ids)
            sections.append(f"""<section class="cat" id="{cat}">
  <h2>{e(self.ui[lang]['category.' + cat])} <small>{len(ids)}</small></h2>
  <div class="grid">
{cards}
  </div>
</section>""")
        free = NUMBERS[lang].get(n_pages, str(n_pages))
        alt = {"tr": T["tr"]["hub"], "en": T["en"]["hub"], "x-default": T["en"]["hub"]}
        page = self.head(lang, f"{title} · {t['brand']}", t["hub_meta"].format(n=n), here, alt)
        page += self.top(lang, up, up + T[t["other"]]["hub"], current="hub")
        page += f"""
<main class="wrap hub">
  <div class="hub-head">
    <p class="kicker"><a href="{up}">{t['home']}</a> · {t['knots']}</p>
    <h1>{e(title)}</h1>
    <p class="lead">{t['hub_lead']}</p>
    <p class="hub-note">{e(t['hub_note'].format(free=free))}</p>
  </div>
{chr(10).join(sections)}
  {self.cta(lang)}
</main>"""
        page += self.foot(lang, up)
        self.write(here + "index.html", page)

    def landing(self):
        """The bilingual front page: what the app does, the jobs and the free knots."""
        body = []
        for lang in ("tr", "en"):
            t, x = T[lang], LANDING[lang]
            feats = "\n".join(f'<div class="feat"><p class="kicker">{e(a)}</p><h3>{e(b)}</h3><p>{e(c)}</p></div>'
                              for a, b, c in x["feats"])
            jobs = "".join(f"<li>{e(j)}</li>" for j in x["jobs"])
            cards = "\n".join(self.card(lang, i, "") for i in FREE_ORDER if i in self.by_id)
            body.append(f"""
<section id="{lang}" lang="{lang}" class="land">
  <div class="hero">
    <div class="hero-text">
      <p class="kicker">{e(x['kicker'])}</p>
      <h1>{e(x['h1'])}</h1>
      <p class="lead">{e(x['lead'])}</p>
      <p class="hero-links"><a class="store" href="{STORE}">{APPLE}{t['store']}</a> <a href="{t['hub']}">{e(x['browse'])} →</a></p>
    </div>
    <span class="port"><img src="media/bowline/step-{self.by_id['bowline']['step_count']}.jpg" alt="{e(x['hero_alt'])}" width="240" height="240"></span>
  </div>
  <div class="feats">
{feats}
  </div>
  <h2>{e(x['jobs_h'])}</h2>
  <ul class="jobs">{jobs}</ul>
  <h2>{e(x['knots_h'])}</h2>
  <p class="aka">{e(x['knots_lead'])}</p>
  <div class="grid">
{cards}
  </div>
  <a class="more" href="{t['hub']}">{e(x['all'])} →</a>
</section>""")
        title = "Düğüm · Knots — teknede düğüm rehberi / a knot guide for the boat"
        desc = ("Teknede hangi iş için hangi düğüm? 40 düğüm, 33 durum ve 12 iş adım adım; internet gerekmez. "
                "· Which knot for which job on board? 40 knots, 33 situations and 12 jobs, step by step. Works offline.")
        page = self.head("tr", title, desc, "", None, "media/bowline/poster.jpg")
        page += f"""
<header class="wrap top">
  <a class="brand" href="./">Düğüm <span>· Knots</span></a>
  <nav>
    <a href="{T['tr']['hub']}">Düğümler</a>
    <a class="hide-s" href="{T['en']['hub']}" lang="en">Knots</a>
    <a class="lang" href="#en" hreflang="en" lang="en">EN</a>
  </nav>
</header>
<main class="wrap landing">{''.join(body)}
</main>"""
        page += self.foot("tr", "")
        self.write("index.html", page)

    def sitemap(self):
        urls = "".join(f"  <url><loc>{SITE}{p}</loc></url>\n" for p in self.pages)
        self.write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
                   f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')

    def write(self, rel, text):
        dst = self.out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(text)
        if rel.endswith("index.html"):
            self.pages.append(rel[: -len("index.html")])


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    repo, out = sys.argv[1], sys.argv[2]
    site = Site(repo, out)
    free = [k["id"] for k in site.knots if site.free(k["id"])]
    only = sys.argv[3:]
    unknown = [i for i in only if i not in free]
    if unknown:
        sys.exit(f"not free knots: {', '.join(unknown)}")
    ids = only or free
    for k in site.knots:
        if k["id"] in ids:
            site.media(k["id"])
        else:
            site.thumb(k["id"])
    site.landing()
    for lang in T:
        site.hub(lang, len(free))
    for kid in ids:
        for lang in T:
            site.knot_page(lang, kid)
    site.pages += ["privacy.html", "support.html"]
    site.sitemap()
    print(f"built {len(ids)} knot pages in two languages and {len(site.pages)} sitemap entries in {out}")


if __name__ == "__main__":
    main()
