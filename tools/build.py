"""Rebuild the website from src/page.html and news.json. Run it after every change to either.

python3 tools/build.py                             same address as last time
python3 tools/build.py yourdomain.com              your own domain
python3 tools/build.py name.github.io/repository   the free GitHub address

Writes index.html, run/, one page per day in brief/, 404.html, style.css, site.js, sitemap.xml,
robots.txt, .well-known/security.txt and feed.xml. The pages hold the full text, so they also work without JavaScript.
"""
import json, pathlib, re, sys
from datetime import date, timedelta
from html import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAVED = ROOT / "src/address.txt"
domain = (sys.argv[1] if len(sys.argv) > 1 else SAVED.read_text()).strip()
if not re.fullmatch(r"([a-z0-9-]+\.)+[a-z]{2,}(/[a-z0-9-]+)?", domain):
    sys.exit("Give an address without https://, such as example.com")
SITE = f"https://{domain}/"
NAME = "AI hacking brief"
HOME_TITLE = "AI hacking brief: daily news on AI cyberattacks"
ABOUT = "Daily news on AI hacking: attackers using AI, attacks on AI systems and flaws found by AI. With sources, and what defenders can do."
BEATS = ["Attackers using AI", "Attacks on AI systems", "AI-found vulnerability"]

news = json.loads((ROOT / "news.json").read_text(encoding="utf-8"))
days = sorted(news["days"], key=lambda d: d["date"], reverse=True)
items = news["items"]
of = lambda d: [i for i in items if i["day"] == d["date"]]
# A brief also covers the days since the one before it, at most a week, so a missed day leaves no hole in the dates.
for d, before in zip(days, days[1:] + [None]):
    end = date.fromisoformat(d["date"])
    d["from"] = max(date.fromisoformat(before["date"]) + timedelta(1), end - timedelta(6)) if before else end
    d["span"] = (end - d["from"]).days + 1


def write(path, text):
    path = ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# --- small pieces -------------------------------------------------------------------------------
plain = lambda d: f"{d.day} {d:%B %Y}"
long = lambda s: f"{date.fromisoformat(s):%A} {plain(date.fromisoformat(s))}"
def when(d):
    a, b = d["from"], date.fromisoformat(d["date"])
    if a == b: return long(d["date"])
    return f"{a.day}–{plain(b)}" if a.month == b.month else f"{plain(a)} – {plain(b)}"


def tick(d):
    a, b = d["from"], date.fromisoformat(d["date"])
    return (f"{b.day}" if a == b else f"{a.day}–{b.day}") + f"\n{b:%b}"


many = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
beat = lambda i: f"b{BEATS.index(i['beat'])}"
nice = lambda t: escape(re.sub(r"\b\d{4}-\d{2}-\d{2}\b", lambda m: plain(date.fromisoformat(m[0])), str(t)))


def short(text, limit=155):
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:.") + "…"


def links(sources):
    good = [s for s in sources or [] if s["u"].startswith("https://")]
    return ", ".join(f'<a href="{escape(s["u"])}" rel="noopener noreferrer">{escape(s["n"])}</a>' for s in good)


def article(i):
    text = i.get("what") or i.get("ai") or i.get("impact") or ""
    rows = [(k, i.get(f)) for k, f in (("Who", "actor"), ("Named by", "by"), ("Target", "target"), ("When", "when"),
            ("How AI was used", "ai"), ("Method", "how"), ("Impact", "impact"), ("Response", "response"), ("Note", "note"))]
    rows = [(k, v) for k, v in rows if v and v != text]
    rows += [(f"Update, {plain(date.fromisoformat(u['d']))}", u["t"]) for u in i.get("log", [])]
    facts = "".join(f"<div><dt>{k}</dt><dd>{nice(v)}</dd></div>" for k, v in rows)
    defend = f'<div class="do"><b>What defenders can do</b>{escape(i["defend"])}</div>' if i.get("defend") else ""
    return (f'<article class="item" id="{i["id"]}"><div class="meta"><strong>{i["level"]}</strong>'
            f'<span class="beat"><i class="{beat(i)}"></i>{i["beat"]}</span><span class="soft">{i["id"]}</span></div>'
            f'<div class="body"><h3>{escape(i["title"])}</h3><p>{nice(text)}</p>{defend}<dl>{facts}</dl>'
            f'<p class="src"><strong>Sources: </strong>{links(i["sources"])}</p></div></article>')


def top(d, front=False):
    dated = f'<time datetime="{d["date"]}">{when(d)}</time>'
    first, title = (f"The big story, {dated}", f'<h2 class="big">{escape(d["headline"])}</h2>') if front else (f"{dated}, " + (f"day {d['n']}" if d["span"] == 1 else f"days {d['n'] - d['span'] + 1}–{d['n']}"), f"<h1>{escape(d['headline'])}</h1>")
    lead = f'<p class="lead">{escape(d["lead"])}</p>' if d.get("lead") else ""
    minute = "".join(f"<li>{escape(m)}</li>" for m in d.get("minute", []))
    return (f'<p class="date">{first}</p>{title}{lead}' + (f"<ul>{minute}</ul>" if minute else ""))


def updates(d, root):
    known = {i["id"]: i for i in items}
    rows = "".join(f'<li><a href="{root}brief/{known[u["id"]]["day"]}/#{u["id"]}">{escape(known[u["id"]]["title"])}</a>: '
                   f'{escape(u["t"])} ({links(u["sources"])})</li>' for u in d.get("updates", []))
    return f"<h2>Updates on earlier incidents</h2><ul>{rows}</ul>" if rows else ""


def terms(d):
    rows = "".join(f'<div class="word"><dt>{escape(t["w"])}</dt><dd>{escape(t["m"])}</dd></div>' for t in d.get("terms", []))
    return f"<h2>Words used today</h2><dl>{rows}</dl>" if rows else ""


def about(d):
    return short(d["lead"] if d.get("lead") else f"{plain(date.fromisoformat(d['date']))}: " + "; ".join(i["title"] for i in of(d)))


# --- the source page ----------------------------------------------------------------------------
source = (ROOT / "src/page.html").read_text(encoding="utf-8")
style, rest = re.search(r"<style>\n?(.*?)</style>(.*)", source, re.S).groups()
header = re.search(r"<header.*?</header>", rest, re.S)[0]
home = re.search(r'<main id="view-news">(.*?)</main>', rest, re.S)[1]
run = re.search(r'<main id="view-run" hidden>(.*?)</main>', rest, re.S)[1]
script = re.search(r"<script>\n?(.*?)</script>", rest, re.S)[1]
notice = re.search(r'<p class="notice">.*?</p>', home, re.S)[0]
footer = re.search(r"<footer.*?</footer>", home, re.S)[0]

faces = "".join(
    f'@font-face{{font-family:"Libre Franklin";src:url(fonts/libre-franklin-{name}-wght-normal.woff2) format("woff2");'
    f"font-weight:100 900;font-display:swap;unicode-range:{chars}}}\n"
    for name, chars in (
        ("latin-ext", "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+1E00-1E9F,U+1EF2-1EFF,U+20A0-20AB,U+20AD-20C0,U+2C60-2C7F,U+A720-A7FF"),
        ("latin", "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"),
    )
)
write("style.css", "body{margin:0}[hidden]{display:none!important}\n" + faces + style)
write("site.js", script)

POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; "
          "img-src 'self'; base-uri 'none'; form-action 'none'")
PUBLISHER = {"@type": "Organization", "name": NAME, "url": SITE, "logo": {"@type": "ImageObject", "url": SITE + "icon.png"}}


def page(path, root, title, description, body, tab="", kind="website", data=None, extra="", index=True, js=True, social=""):
    """root is the way back to the front page: "" there, "../" one folder down."""
    url = SITE + path
    top_bar = header.replace('href="#news" id="tab-news"', f'href="{root or "./"}"' + (' aria-current="page"' if tab == "news" else ""))
    top_bar = top_bar.replace('href="#run" id="tab-run"', f'href="{root}run/"' + (' aria-current="page"' if tab == "run" else ""))
    if index:
        head = (f'<link rel="canonical" href="{url}">\n<meta name="robots" content="max-image-preview:large">\n'
                f'<meta property="og:type" content="{kind}">\n<meta property="og:site_name" content="{NAME}">\n'
                f'<meta property="og:title" content="{escape(social or title)}">\n<meta property="og:description" content="{escape(description)}">\n'
                f'<meta property="og:url" content="{url}">\n<meta property="og:image" content="{SITE}preview.png">\n'
                '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
                f'<meta property="og:image:alt" content="{NAME}: daily news on hacking that involves AI">\n'
                '<meta name="twitter:card" content="summary_large_image">\n' + extra)
    else:
        head = '<meta name="robots" content="noindex">\n'
    if data:
        head += '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>\n"
    file = path if path.endswith(".html") else path + "index.html"
    write(file, f"""<!doctype html>
<html lang="en" data-site>
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{POLICY}">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
{head}<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{root}icon.png">
<link rel="alternate" type="application/rss+xml" title="{NAME}" href="{root}feed.xml">
<link rel="preload" href="{root}fonts/libre-franklin-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}style.css">
</head>
<body>
{top_bar}
<main>{body}</main>
{f'<script src="{root}site.js"></script>' + chr(10) if js else ''}</body>
</html>
""")


# --- front page: the same text the script shows, so that every reader and search engine gets it ---
def fill(html, old, new):
    assert html.count(old) == 1, f"src/page.html changed, cannot find: {old}"
    return html.replace(old, new)


today = days[0]
fresh = of(today)
last = days[:14][::-1]
shown = [i for d in last for i in of(d)]
bars = "".join('<div class="col">' + "".join(
    f'<a class="{beat(i)}" href="#{i["id"]}" title="{escape(i["title"])}" aria-label="{escape(i["title"])}"></a>'
    for i in sorted(of(d), key=beat)) + "</div>" for d in last)
axis = "".join("<span>" + ("" if len(last) > 8 and (len(last) - 1 - n) % 2 else tick(d)) + "</span>" for n, d in enumerate(last))
key = "".join(f'<li><i class="b{n}"></i>{b}<b>{sum(i["beat"] == b for i in shown)}</b></li>' for n, b in enumerate(BEATS))
chart = (f'<h2>{many(len(shown), "incident")} logged in {many(sum(d["span"] for d in last), "day")}</h2>'
         '<p class="soft">Each block is one incident. Select one to read it.</p>'
         f'<div class="plot">{bars}</div><div class="axis" aria-hidden="true">{axis}</div><ul class="key">{key}</ul>')
archive = "".join(
    f'<section class="day"><h3><span>{when(d)}</span><a href="brief/{d["date"]}/">{escape(d["headline"])}</a></h3>'
    + ("<ul>" + "".join(f'<li><a href="brief/{d["date"]}/#{i["id"]}">{escape(i["title"])}</a></li>' for i in of(d)) + "</ul>"
       if n < 14 and of(d) else "") + "</section>" for n, d in enumerate(days))
body = fill(home, '<h2 class="big">Loading today’s brief</h2>', top(today, front=True))
body = fill(body, '<figure id="chart"></figure>', f'<figure id="chart">{chart}</figure>')
body = fill(body, 'id="today" hidden', 'id="today"')
body = fill(body, '<div id="new"></div>', '<div id="new">' + ("".join(re.sub(r' id="AIH-\d+"', "", article(i)) for i in fresh) or "<p>No new incidents met the rules today.</p>") + "</div>")
if updates(today, "") or terms(today):
    body = fill(body, 'id="extra" hidden', 'id="extra"')
body = fill(body, '<div id="updates"></div><div id="terms"></div>', f'<div id="updates">{updates(today, "")}</div><div id="terms">{terms(today)}</div>')
body = fill(body, 'id="archive" hidden', 'id="archive"')
body = fill(body, 'id="find"', 'id="find" hidden')
body = fill(body, '<div id="list"></div>', f'<div id="list">{archive}</div>')
page("", "", HOME_TITLE, ABOUT, body, tab="news",
     data={"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "alternateName": domain, "url": SITE,
           "description": ABOUT, "inLanguage": "en", "publisher": PUBLISHER})

# --- one page per day ---------------------------------------------------------------------------
for n, d in enumerate(days):
    mine, path = of(d), f"brief/{d['date']}/"
    changed = max([d["date"]] + [i.get("updated", d["date"]) for i in mine])
    around = [(days[n + 1], "Day before"), (days[n - 1], "Next day")] if 0 < n < len(days) - 1 else \
             [(days[n + 1], "Day before")] if n == 0 and len(days) > 1 else [(days[n - 1], "Next day")] if n else []
    turn = "".join(f'<a href="../{o["date"]}/"><b>{w}</b>{escape(o["headline"])}</a>' for o, w in around)
    news_part = "".join(map(article, mine)) or "<p>No new incidents met the rules on this day.</p>"
    more = "".join(f"<div>{x}</div>" for x in (updates(d, "../../"), terms(d)) if x)
    body = (f'\n<section class="band first"><div class="in hero"><div>{top(d)}\n{notice}</div></div></section>\n'
            f'<section class="band paper"><div class="in"><h2>{many(len(mine), "incident")} logged</h2>{news_part}</div></section>\n'
            + (f'<section class="band"><div class="in two">{more}</div></section>\n' if more else "")
            + (f'<nav class="band" aria-label="Other days"><div class="in turn">{turn}</div></nav>\n' if turn else "") + footer)
    data = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": short(d["headline"], 110), "description": about(d),
            "datePublished": d["date"], "dateModified": changed, "inLanguage": "en", "isAccessibleForFree": True,
            "image": [SITE + "preview.png"], "mainEntityOfPage": SITE + path, "author": {"@type": "Organization", "name": NAME, "url": SITE},
            "publisher": PUBLISHER, "citation": list(dict.fromkeys(s["u"] for i in mine for s in i["sources"]))}
    page(path, "../../", f"{d['headline']} | {NAME}", about(d), body, kind="article", data=data, js=False, social=d["headline"],
         extra=f'<meta property="article:published_time" content="{d["date"]}">\n<meta property="article:modified_time" content="{changed}">\n')
    d["changed"] = changed

# --- the rest -----------------------------------------------------------------------------------
page("run/", "../", "Run your own daily news brief: open-source AI tool",
     "Free, open-source tool that searches the news every day on a subject you choose and writes a brief with sources. Runs on your computer with your own API key.",
     run, tab="run")
page("404.html", SITE, "Page not found | " + NAME, "This page does not exist.",
     f'<section class="band first"><div class="in hero"><div><h1>This page does not exist</h1><p class="lead"><a href="{SITE}">Read today’s brief</a></p></div></div></section>',
     index=False, js=False)
entry = lambda path, day="": f"<url><loc>{SITE}{path}</loc>" + (f"<lastmod>{day}</lastmod>" if day else "") + "</url>\n"
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + entry("", max(d["changed"] for d in days)) + entry("run/") + "".join(entry(f"brief/{d['date']}/", d["changed"]) for d in days) + "</urlset>\n")
write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n")
# The end date is required. It moves on with every daily brief, so it only passes if the site is abandoned.
write(".well-known/security.txt", "Contact: https://github.com/itsjj9999/ai-hacking-news/issues\n"
      f"Expires: {date.fromisoformat(days[0]['date']) + timedelta(180)}T00:00:00Z\nPreferred-Languages: en\nCanonical: {SITE}.well-known/security.txt\n")
write("feed.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>\n'
      f'<title>{NAME}</title><link>{SITE}</link><description>{escape(ABOUT)}</description><language>en</language>\n'
      f'<atom:link href="{SITE}feed.xml" rel="self" type="application/rss+xml"/>\n'
      + "".join(f"<item><title>{escape(d['headline'])}</title><link>{SITE}brief/{d['date']}/</link><guid>{SITE}brief/{d['date']}/</guid>"
                f"<pubDate>{date.fromisoformat(d['date']):%a, %d %b %Y} 07:00:00 GMT</pubDate><description>{escape(about(d))}</description></item>\n" for d in days[:30])
      + "</channel></rss>\n")
write("favicon.svg", "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'><path fill='#990f3d' d='M1 9h4v6H1zM6 5h4v10H6zM11 1h4v14h-4z'/></svg>\n")
SAVED.write_text(domain + "\n")  # GitHub writes the CNAME file itself when the domain is set there
print(f"built for {domain}: {many(len(days), 'day')}, {many(len(items), 'incident')}")
