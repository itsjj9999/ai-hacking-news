"""Rebuild index.html from src/page.html. 

python3 tools/build.py yourdomain.com              your own domain
python3 tools/build.py name.github.io/repository   the free GitHub address
python3 tools/build.py                             same address as last time
"""
import base64, hashlib, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
saved = root / "src/address.txt"
domain = (sys.argv[1] if len(sys.argv) > 1 else saved.read_text()).strip()
if not re.fullmatch(r"([a-z0-9-]+\.)+[a-z]{2,}(/[a-z0-9-]+)?", domain):
    sys.exit("Give an address without https://, such as example.com")
page = (root / "src/page.html").read_text(encoding="utf-8")
page = re.sub(r"<title>.*?</title>\n|<meta name=\"claude:[^>]*>\n|<link href=\"https://fonts[^>]*>\n", "", page)
style, rest = re.search(r"<style>(.*?)</style>(.*)", page, re.S).groups()
body, script = re.search(r"(.*)<script>(.*?)</script>", rest, re.S).groups()
faces = "".join(
    f'@font-face{{font-family:"Libre Franklin";src:url(fonts/libre-franklin-{name}-wght-normal.woff2) format("woff2");'
    f"font-weight:100 900;font-display:swap;unicode-range:{chars}}}\n"
    for name, chars in (
        ("latin-ext", "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+1E00-1E9F,U+1EF2-1EFF,U+20A0-20AB,U+20AD-20C0,U+2C60-2C7F,U+A720-A7FF"),
        ("latin", "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"),
    )
)
style = "body{margin:0}[hidden]{display:none!important}\n" + faces + style
digest = lambda text: "'sha256-" + base64.b64encode(hashlib.sha256(text.encode()).digest()).decode() + "'"
policy = (f"default-src 'none'; script-src {digest(script)}; style-src {digest(style)}; font-src 'self'; "
          "connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'")
title, about = "AI hacking brief", "Daily news on hacking that involves AI. What happened, how sure it is, and what defenders can do."
icon = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath fill='%23990f3d' d='M1 9h4v6H1zM6 5h4v10H6zM11 1h4v14h-4z'/%3E%3C/svg%3E"
out = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{policy}">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{about}">
<link rel="canonical" href="https://{domain}/">
<link rel="icon" href="{icon}">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{about}">
<meta property="og:url" content="https://{domain}/">
<meta property="og:image" content="https://{domain}/preview.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<style>{style}</style>
</head>
<body>{body}<script>{script}</script>
</body>
</html>
"""
(root / "index.html").write_text(out, encoding="utf-8")
saved.write_text(domain + "\n")  # GitHub writes the CNAME file itself when the domain is set there
print("built for", domain)
