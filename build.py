#!/usr/bin/env python3
"""Builds index.html and one page per ready story from stories.json. Run: python3 build.py
A story joins the lists on its date, and the newest leads the homepage. Every ready story must have a working source link."""
import json, html, os, pathlib, datetime
here = pathlib.Path(__file__).parent
D = json.loads((here / "stories.json").read_text())
V = "11"  # raise after changing css or js, so browsers fetch the new file
e = lambda s: html.escape(str(s), quote=True)
TOPICS = {"news": ("The News", "Deals, approvals and trial results, and who wins or loses."),
          "how": ("How It Works", "The business side explained: funding, pricing, patents, deal terms."),
          "wild": ("Wild Bets", "Startups trying things that sound impossible, and what has to go right.")}
# LF_TODAY lets daily.py and tests build the site as it should look on another day
TODAY = os.environ.get("LF_TODAY") or datetime.date.today().isoformat()
every = sorted((s for s in D["stories"] if s["ready"]), key=lambda s: s["date"], reverse=True)
# ready = stories whose day has come. The others keep a working page, but no list links to them and they show no date
ready = [s for s in every if s["date"] <= TODAY]
is_out = lambda s: s["date"] <= TODAY
# Sign-up and visitor counter stay off until these are filled in stories.json:
#   signup  = the "action" web address inside Kit's HTML form   counter = the GoatCounter site code   contact = public email for privacy requests
SIGNUP, COUNTER, CONTACT = (D.get(k, "") for k in ("signup", "counter", "contact"))
EXTRA = bool(SIGNUP or COUNTER)
assert not SIGNUP or SIGNUP.startswith("https://"), "signup must be a full https:// address"
assert not COUNTER or COUNTER.replace("-", "").isalnum(), "counter is only the code, not the whole address"
assert not EXTRA or "@" in CONTACT, "The privacy page needs a public contact email before sign-up or counting goes on"
# address = lines of a postal address where letters reach Amruth. Turns on impressum.html and its footer link
ADDRESS = D.get("address", [])
assert not ADDRESS or (isinstance(ADDRESS, list) and len(ADDRESS) >= 2 and "@" in CONTACT), "address needs at least two lines (street, town) and a contact email"
for s in every:
    assert any(u.startswith("https://") for _, u in s["sources"]), s["slug"] + " has no source link"

UPDATED = {k: max(d for d, j, _ in D["corrections"] if j == k) for _, k, _ in D["corrections"]}

def meta(s):
    words = len(" ".join([s["title"], s["intro"], s["why"], s["take"]] + [t for p in s["body"] for t in p]).split())
    d = datetime.date.fromisoformat(s["date"])
    when = f'<time datetime="{s["date"]}">{d.day} {d:%b %Y}</time>' if is_out(s) else ""
    return f'<p class="meta"><b>{TOPICS[s["pillar"]][0]}</b>{when}<span>{max(1, round(words / 220))} min read</span></p>'

def why(s): return "" if not s["why"] else f'<p class="matters"><b>Why it matters</b> {e(s["why"])}</p>'

def fuse(f):
    # "done" = how many steps have already happened. The spark sits between the last one done and the next.
    n = len(f["steps"])
    if "span" in f:
        a, b = f["span"]
        line = f'<div class="line plain"><i class="span" style="left:{a*100}%;width:{(b-a)*100}%"></i></div>'
    else:
        k = f["done"]
        spot = lambda i: 0 if i == 0 else 1 if i == n - 1 else (i + .5) / n
        at = 1 if k == n else (spot(k - 1) + spot(k)) / 2
        down = 1 if k == n else (k - .3) / n
        line = f'<div class="line" style="--at:{at:.3f};--down:{down:.3f}"><i class="rest"></i><i class="spark"></i></div>'
    steps = "".join(f'<li><b>{e(t)}</b>{f"<span>{e(d)}</span>" if d else ""}</li>' for t, d in f["steps"])
    return f'<section class="journey"><h2>{e(f["title"])}</h2>{line}<ol>{steps}</ol><p>{e(f["note"])}</p></section>'

def now(f):
    # Homepage only: where the story is today, in one line. The full timeline is on the story page
    # "home": false in stories.json hides it, for a timeline about something other than the headline (like insulin under a malaria story)
    if f.get("home") is False: return ""
    k, st = f["done"], f["steps"]
    ends = [("So far", st[k - 1])] + ([("Next", st[k])] if k < len(st) else [])
    cells = "".join(f'<p><b>{w}: {e(t)}</b>{e(d)}</p>' for w, (t, d) in ends)
    return f'<div class="now"><div class="line" style="--at:{.5 if k < len(st) else 1}" aria-hidden="true"><i class="rest"></i><i class="spark"></i></div><div class="ends">{cells}</div></div>'

def chart(c):
    top = max(v + x for _, v, x in c["rows"])
    def money(n):
        n = round(n, 2)
        return c["unit"] + (f"{n:g}" if c["suffix"] or n == int(n) else f"{n:.2f}") + c["suffix"]
    rows = "".join(f'<div class="bar"><span>{e(l)}</span><b>{money(v+x)}</b><div class="tube" aria-hidden="true"><i style="width:{v/top*100:.1f}%"></i>'
                   + (f'<i class="x" style="width:{x/top*100:.1f}%"></i>' if x else "") + "</div></div>" for l, v, x in c["rows"])
    return f'<figure class="chart"><figcaption>{e(c["caption"])}</figcaption>{rows}<p class="key">{"<i></i>" if any(x for _, _, x in c["rows"]) else ""}{e(c["key"])}</p></figure>'

ICON = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%230B1220'/%3E%3Cpath d='M4 16h12' stroke='%235B6474' stroke-width='3' stroke-linecap='round'/%3E%3Cpath d='M20 16h8' stroke='white' stroke-width='3' stroke-linecap='round'/%3E%3Ccircle cx='17' cy='16' r='5' fill='%233DDC97'/%3E%3C/svg%3E"
# Google Search Console checks this on the homepage. Removing it ends our access there
GOOGLE = '\n<meta name="google-site-verification" content="DuUKHpxDLscwSrGB3uzA3lu4HQUC2WPHMxhrac0OMNM">'
WHAT = "Health science, from lab to market."
LEDE = ("Short videos and explainers" if any(s["video"] for s in ready) else "Short explainers") + " on biotech, medtech, pharma and supplements, with every source linked."

def head(root):
    if not EXTRA: return ""
    # The referrer line lets the email service see which tagged link a sign-up came from
    return f'\n<meta name="referrer" content="no-referrer-when-downgrade">\n<link rel="stylesheet" href="{root}css/signup.css?v={V}">'

def tail(root):
    out = f'\n<script src="{root}js/signup.js?v={V}"></script>' if SIGNUP else ""
    return out + (f'\n<script data-goatcounter="https://{COUNTER}.goatcounter.com/count" async src="{root}js/count.js?v={V}"></script>' if COUNTER else "")

# Browsers only run code and load files from this site. The one outside address is the visitor counter's.
# js/count.js is our own copy of GoatCounter's script, so nobody else can change what runs here.
# No form-action rule on purpose: Kit's sign-up can pass through its own pages, and a wrong rule would block sign-ups.
_gc = f" https://{COUNTER}.goatcounter.com" if COUNTER else ""
SAFE = (f"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:{_gc}; "
        f"connect-src 'self'{_gc}; object-src 'none'; base-uri 'self'")

def page(root, title, desc, img, path, main, extra=""):
    home = root or "./"  # not index.html: Google counts that as a second homepage
    ig = e(D["instagram"])
    li = f' <a href="{e(D["linkedin"])}" target="_blank" rel="noopener">LinkedIn</a>' if D.get("linkedin") else ""
    yt = f' <a href="{e(D["youtube"])}" target="_blank" rel="noopener">YouTube</a>' if D.get("youtube") else ""
    wrong = f"mailto:{e(CONTACT)}?subject=Mistake%20on%20Long%20Fuse" if CONTACT else e(D["message"])
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{SAFE}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{D["site"]}/{path}">{GOOGLE if path == "" else ""}
<meta name="theme-color" media="(prefers-color-scheme: light)" content="#F7F6F1">
<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#0B1220">
<meta property="og:site_name" content="Long Fuse">
<meta property="og:type" content="{"article" if path.startswith("stories/") and path != "stories/" else "website"}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{D["site"]}/{path}">
<meta property="og:image" content="{D["site"]}/img/{img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(title)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{ICON}">
<link rel="apple-touch-icon" href="{root}img/icon-180.png">
<link rel="preload" href="{root}fonts/bricolage-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{root}fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}css/style.css?v={V}">{head(root)}{extra}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="nav">
  <a class="logo" href="{home}">Long Fuse</a>
  <nav aria-label="Main">
    <a href="{root}stories/">Stories</a>
    <a href="{home}#about">About</a>
    {f'<a class="follow" data-join href="{root}join/">Sign up</a>' if SIGNUP else f'<a class="follow" href="{ig}" target="_blank" rel="noopener">Follow</a>'}
  </nav>
  <div class="burnline" aria-hidden="true"><i class="rest"></i><i class="spark"></i></div>
</header>
<main id="main">
{main}
</main>
<footer class="foot">
  <div class="wrap">
    <p class="big">Long Fuse</p>
    <div class="foot-row">
      <p>From lab to market</p>
      <p><a href="{ig}" target="_blank" rel="noopener">Instagram</a>{li}{yt} <a href="{root}coming-up.html">Coming up</a> <a href="{root}how-i-check.html">How I check things</a> <a href="{wrong}">Report a mistake</a>{f' <a href="{root}privacy.html">Privacy</a>' if EXTRA else ""}{f' <a href="{root}impressum.html">Impressum</a>' if ADDRESS else ""}</p>
      <p>© {TODAY[:4]}</p>
    </div>
    <p class="fine">For information only. Not medical or investment advice.</p>
  </div>
</footer>
<script src="{root}js/main.js?v={V}"></script>{tail(root)}
</body>
</html>
'''

NOINDEX = '\n<meta name="robots" content="noindex">'

def about(s):
    # Tells search engines the headline, dates and author
    data = {"@context": "https://schema.org", "@type": "Article", "headline": s["title"], "description": s["intro"], "datePublished": s.get("first", s["date"]), "dateModified": max(s.get("first", s["date"]), UPDATED.get(s["slug"], "")),
            "image": f'{D["site"]}/img/{s["slug"]}.png', "mainEntityOfPage": f'{D["site"]}/stories/{s["slug"]}.html',
            "author": {"@type": "Person", "name": "Amruth Arun Belawadi", "url": D["site"] + "/#about"}, "publisher": {"@type": "Organization", "name": "Long Fuse", "url": D["site"]}}
    return '\n<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>"

def signup(root, uid):
    # Plain form, no code from the email service. Kit reads the address from "email_address"
    return f'''<section class="signup" aria-labelledby="{uid}-t"><h2 id="{uid}-t">One email every two weeks</h2>
  <p>What moved from lab to market, who paid for it, and what’s due next. About three minutes, with every source linked.</p>
  <form action="{e(SIGNUP)}" method="post"><label for="{uid}">Your email</label><input id="{uid}" type="email" name="email_address" autocomplete="email" required><button class="btn" type="submit">Sign up free</button></form>
  <p class="small">You’ll get an email asking you to confirm. Unsubscribe any time. <a href="{root}privacy.html">Privacy</a></p></section>'''

def join():
    return f'''<section class="page wrap"><h1>Get Long Fuse by email</h1>{signup("../", "join-email")}</section>'''

def check():
    return '''<section class="page wrap"><h1>Check your inbox</h1><div class="body"><p>I’ve sent you an email with a button to confirm. You’re not on the list until you press it.</p><p>Can’t find it? Look in your spam or promotions folder.</p><p><a href="../stories/">Read a story while you wait</a></p></div></section>'''

def welcome():
    return '''<section class="page wrap"><h1>You’re in</h1><div class="body"><p>Thanks for confirming. You’ll get one email every two weeks from me.</p><p>If it lands in spam, mark it as “not spam” so the next one reaches you.</p><p><a href="../stories/">Read the latest stories</a></p></div></section>'''

def privacy():
    mail = f'<a href="mailto:{e(CONTACT)}">{e(CONTACT)}</a>'
    news = """<h2>If you sign up for the email</h2><p>I collect your email address, when you signed up and confirmed, and which page or link brought you here. I use it to send you the Long Fuse email and to see which links bring readers. The emails can also show me whether they were opened and which links were clicked.</p>
<p>I only send it because you asked for it and confirmed. You can stop at any time with the unsubscribe link in every email. That doesn’t affect anything sent before.</p>
<p>The list is kept by Kit, an email company in the United States (<a href="https://kit.com/privacy" target="_blank" rel="noopener">Kit’s privacy policy</a>). I don’t sell or swap it. After you unsubscribe, your address stays on record only so you aren’t emailed again. Ask me and I’ll delete it.</p>""" if SIGNUP else ""
    count = """<h2>Counting visits</h2><p>I use GoatCounter to see how many people read each page, which site they came from, and their rough location, browser and screen size. It sets no cookies and doesn’t store your IP address (<a href="https://www.goatcounter.com/help/privacy" target="_blank" rel="noopener">GoatCounter’s privacy policy</a>). I do this to learn which stories are useful.</p>""" if COUNTER else ""
    return f'''<section class="page wrap"><h1>Privacy</h1><div class="body"><p>Long Fuse is run by Amruth Arun Belawadi. For anything about your data, write to {mail}.</p>
{news}{count}
<h2>What loading the site involves</h2><p>The site is hosted by GitHub, which receives your IP address when a page loads, because that’s how the page reaches you.</p>
<h2>Your rights</h2><p>You can ask to see, correct or delete what I hold about you, or object to how I use it. You can also complain to the data protection authority where you live.</p>
<p>Last changed 24 December 2026.</p></div></section>'''

by_slug = {s["slug"]: s for s in every}
day = lambda iso: (lambda d: f"{d.day} {d:%B %Y}")(datetime.date.fromisoformat(iso))

def coming():
    # Dates come from the stories, so every one has a source there. Remove a line once it has happened
    rows = "".join(f'<li><b>{e(when)}</b><span>{e(what)}</span>' + (f'<a href="stories/{k}.html" aria-label="Read the story: {e(by_slug[k]["title"])}">Read the story</a>' if is_out(by_slug[k]) else "") + "</li>" for when, what, k in D["coming"])
    return f'''<section class="page wrap"><h1>Coming up</h1><div class="body"><p>The next dates in the stories I follow. Most are the companies’ own plans, so they can slip.</p><ol class="dates">{rows}</ol><p class="small">Last checked {day(D["coming_checked"])}.</p></div></section>'''

def checks():
    mail = f'<a href="mailto:{e(CONTACT)}">email me</a>' if CONTACT else f'<a href="{e(D["message"])}" target="_blank" rel="noopener">message me</a>'
    return f'''<section class="page wrap"><h1>How I check things</h1><div class="body">
<h2>Sources</h2><p>Every story links to its sources, starting with the original document where there is one. A company’s announcement is the company’s side of the story, so I say when a claim comes from the company.</p>
<h2>Numbers</h2><p>Numbers come from the sources linked in the story. If I’ve worked one out myself, I say so.</p>
<h2>Opinions</h2><p>“Why it matters” and “My read” are my opinion. I won’t tell you what to buy, sell or take.</p>
<h2>AI</h2><p>I use AI tools to help with research, drafting and building this site. The opinions under “My read” are my own, and I’m responsible for everything published here.</p>
<h2>Mistakes</h2><p>If I’ve got something wrong, {mail}. I’ll fix it and say so at the end of the story.</p></div></section>'''

def impressum():
    # Shown in English with the German legal terms, so both readers and German authorities recognise it
    lines = "<br>".join(e(x) for x in ["Amruth Arun Belawadi"] + ADDRESS)
    return f'''<section class="page wrap"><h1>Impressum</h1><div class="body"><p>Legal notice for Long Fuse (Angaben gemäß § 5 DDG).</p>
<h2>Who runs this site</h2><p>{lines}</p>
<h2>Contact</h2><p><a href="mailto:{e(CONTACT)}">{e(CONTACT)}</a></p>
<h2>Responsible for the content</h2><p>Verantwortlich gemäß § 18 Abs. 2 MStV:</p><p>{lines}</p></div></section>'''

def ask(s):
    line = "This one isn’t finished. Follow along to see how it ends." if s["fuse"].get("done", 99) < len(s["fuse"]["steps"]) else "Follow along for the next one."
    if SIGNUP: return f'''<aside class="ask"><div class="wrap stack">{signup("../", "story-email")}<p class="also">Or <a href="{e(D["instagram"])}" target="_blank" rel="noopener">follow on Instagram</a>.</p></div></aside>'''
    return f'''<aside class="ask"><div class="wrap"><p>{line}</p><a class="btn" href="{e(D["instagram"])}" target="_blank" rel="noopener">Follow Long Fuse</a></div></aside>'''

def photo(p):
    # Real photos only, with permission or a free licence. The credit and licence always show under the photo
    assert all(p.get(k) for k in ("alt", "caption", "credit", "source", "license")) and (here / "img" / p["file"]).exists(), p["file"] + " needs alt, caption, credit, source, license and the image file"
    lic = f'<a href="{e(p["license_url"])}" target="_blank" rel="noopener">{e(p["license"])}</a>' if p.get("license_url") else e(p["license"])
    ch = ", " + e(p["changes"]) if p.get("changes") else ""
    return f'<figure class="photo"><img src="../img/{e(p["file"])}" width="{p["width"]}" height="{p["height"]}" alt="{e(p["alt"])}" loading="lazy" decoding="async"><figcaption>{e(p["caption"])} <span>Photo: <a href="{e(p["source"])}" target="_blank" rel="noopener">{e(p["credit"])}</a>, {lic}{ch}</span></figcaption></figure>'

def fixes(s):
    # Changes to facts only, not typos. One quiet line per change under the sources
    # No date when the fix is older than the day the story was featured, as that would look wrong
    return "".join(f'<p style="margin-top:12px;font-size:15px;line-height:1.5;color:var(--mute)">Corrected{" " + day(d) if d >= s["date"] else ""}: {e(what)}</p>' for d, k, what in D["corrections"] if k == s["slug"])

def story(s, i):
    nxt = ready[(i + 1) % len(ready)] if is_out(s) else ready[0]
    # shape: "sections" or "questions" (headed), "essay" (plain paragraphs), "list" (numbered), "chartfirst" (chart first, a few lines)
    if s["shape"] == "list": body = "<ol>" + "".join(f"<li><b>{e(h)}</b> {e(t)}</li>" for h, t in s["body"]) + "</ol>"
    else:
        # photo["after"] = the paragraph number the photo follows
        ph = s.get("photo")
        body = "".join((f"<h2>{e(h)}</h2>" if h else "") + f"<p>{e(t)}</p>" + (photo(ph) if ph and ph["after"] == n else "") for n, (h, t) in enumerate(s["body"], 1))
    # Amruth's own words only. Shows once "take" is filled in
    if s["take"]: body += f'<p class="take"><b>My read</b> {e(s["take"])}</p>'
    video = f'<p><a class="btn" href="{e(s["video"])}" target="_blank" rel="noopener">Watch the video</a></p>' if s["video"] else ""
    src = "".join(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(n)}</a>' for n, u in s["sources"])
    more = f'''<a class="next wrap" href="{nxt["slug"]}.html"><span>Read next</span><b>{e(nxt["title"])}</b></a>''' if nxt is not s else ""
    return f'''<article class="story wrap">
  {meta(s)}
  <h1>{e(s["title"])}</h1>
  <p class="intro">{e(s["intro"])}</p>
  {why(s)}{video}
  {fuse(s["fuse"]) if s.get("fuse") else ""}
  <div class="story-in {s["shape"]}"><div class="text">{body}</div>{chart(s["chart"]) if s.get("chart") else ""}<div class="end"><p class="sources"><span>Source{"s" if len(s["sources"]) > 1 else ""}</span>{src}</p>{fixes(s)}
  <button class="share" type="button" hidden>Copy link to this story</button></div></div>
</article>
{ask(s)}
{more}'''

def item(s, root, h):
    return f'<article class="item">{meta(s)}<{h}><a href="{root}stories/{s["slug"]}.html">{e(s["title"])}</a></{h}><p class="intro">{e(s["intro"])}</p></article>'

def home():
    # News first: one small line says what this is, then the latest story leads. The full list lives on /stories/
    first, rest = ready[0], ready[1:9]
    rows = "".join(f'<article class="row">{meta(s)}<h3><a href="stories/{s["slug"]}.html">{e(s["title"])}</a></h3></article>' for s in rest[2:])
    earlier = f'<h2>Earlier</h2><div class="plain">{rows}</div>' if rows else ""
    topics = "<ul>" + "".join(f'<li><a href="topics/{k}.html"><b>{n}</b><span>{d}</span></a></li>' for k, (n, d) in TOPICS.items()) + "</ul>"
    cta = '<a class="btn" data-join href="join/">Get the email</a>' if SIGNUP else f'<a class="btn" href="{e(D["instagram"])}" target="_blank" rel="noopener">Follow on Instagram</a>'
    box = f'\n<div class="wrap home-signup">{signup("", "home-email")}</div>' if SIGNUP else ""
    return f'''<div class="wrap"><h1 class="what">{WHAT}</h1></div>
<section class="lead wrap" aria-label="Latest story">
  <article class="latest">
    {meta(first)}
    <h2><a href="stories/{first["slug"]}.html">{e(first["title"])}</a></h2>
    <p class="intro">{e(first["intro"])}</p>
    {now(first["fuse"])}
    <p class="go" aria-hidden="true">Read the story</p>
  </article>
</section>
<section class="wrap list"><h2>More stories</h2>{"".join(item(s, "", "h3") for s in rest[:2])}</section>{box}
<section class="wrap list earlier">{earlier}<p class="more"><a href="stories/">All stories</a><a href="coming-up.html">Coming up: dates to watch</a></p></section>
<section class="topics wrap"><h2>What I cover</h2>{topics}</section>
<section class="about" id="about"><div class="wrap about-in">
  <h2>Who’s writing this</h2>
  <div>
    <p>Hi, I’m Amruth Arun Belawadi. I’m doing a master’s in synthetic biology.</p>
    <p>In 2026 I was part of TUcanSense, a student team that built a device to monitor Parkinson’s for the SensUs competition. It was my introduction to the other half of the job: who pays, who approves it, and how it reaches a patient. Long Fuse is where I follow that half.</p>
    <h3>Why “Long Fuse”?</h3>
    <p>Drugs that make it take 10.5 years on average to get from their first human trial to approval (<a href="https://go.bio.org/rs/490-EHZ-999/images/ClinicalDevelopmentSuccessRates2011_2020.pdf" target="_blank" rel="noopener">BIO, 2011–2020</a>). That’s a long fuse. I follow it.</p>
    <h3>Can you trust it?</h3>
    <p>Every story links to its sources, and mistakes are fixed in public. I won’t tell you what to buy, sell or take. <a href="how-i-check.html">How I check things</a></p>
    <p class="cta">{cta}</p>
  </div>
</div></section>'''

def all_stories():
    tabs = "".join(f'<a href="../topics/{k}.html">{n}</a>' for k, (n, _) in TOPICS.items())
    return f'''<section class="wrap list topic all"><h1>All stories</h1><p class="others top"><span>By topic</span>{tabs}</p>{"".join(item(s, "../", "h2") for s in ready)}</section>'''

def lost():
    return '''<section class="page wrap"><h1>This page isn’t here</h1><div class="body"><p>The link may be old or mistyped. The stories are all in one place:</p><p><a href="/stories/">See all stories</a></p></div></section>'''

def topic(k):
    # One page per topic, listing every story in it, newest first
    rows = "".join(f'<article class="item">{meta(s)}<h2><a href="../stories/{s["slug"]}.html">{e(s["title"])}</a></h2><p class="intro">{e(s["intro"])}</p></article>' for s in ready if s["pillar"] == k)
    if not rows:
        soon = [s["date"] for s in every if s["pillar"] == k]
        rows = f'<p class="intro">The first story here is coming on {day(min(soon))}.</p>' if soon else '<p class="intro">The first story here is on its way.</p>'
    others = "".join(f'<a href="{o}.html">{n}</a>' for o, (n, _) in TOPICS.items() if o != k)
    return f'''<section class="wrap list topic"><h1>{TOPICS[k][0]}</h1><p class="lede">{TOPICS[k][1]}</p>{rows}<p class="others"><span>Also on Long Fuse</span>{others}<a href="../stories/">All stories</a></p></section>'''

(here / "topics").mkdir(exist_ok=True)
for k, (n, d) in TOPICS.items():
    (here / "topics" / f"{k}.html").write_text(page("../", n + " · Long Fuse", d, "share.png", f"topics/{k}.html", topic(k)))
(here / "stories").mkdir(exist_ok=True)
for old in (here / "stories").glob("*.html"): old.unlink()
for i, s in enumerate(ready + [s for s in every if not is_out(s)]):
    (here / "stories" / f'{s["slug"]}.html').write_text(page("../", s["title"] + " · Long Fuse", s["intro"], s["slug"] + ".png", f'stories/{s["slug"]}.html', story(s, i), about(s)))
(here / "stories" / "index.html").write_text(page("../", "All stories · Long Fuse", LEDE, "share.png", "stories/", all_stories()))
(here / "index.html").write_text(page("", "Long Fuse: health science from lab to market", LEDE, "share.png", "", home()))
# GitHub shows 404.html at any wrong address, so its links start from the top of the site
(here / "404.html").write_text(page("/", "Page not found · Long Fuse", LEDE, "share.png", "404.html", lost(), NOINDEX))
for f, on, body, title in (("join/index.html", SIGNUP, join, "Get Long Fuse by email"), ("join/check.html", SIGNUP, check, "Check your inbox"), ("join/welcome.html", SIGNUP, welcome, "You’re in"), ("privacy.html", EXTRA, privacy, "Privacy"), ("impressum.html", ADDRESS, impressum, "Impressum"), ("coming-up.html", D["coming"], coming, "Coming up"), ("how-i-check.html", True, checks, "How I check things")):
    out = here / f
    if on:
        out.parent.mkdir(exist_ok=True)
        root = "../" if "/" in f else ""
        out.write_text(page(root, title + " · Long Fuse", "One free email every two weeks from Long Fuse." if f[0] == "j" else "Who runs Long Fuse and how to reach them." if f[0] == "i" else "The next dates to watch in biotech, medtech and pharma, from Long Fuse’s stories." if f[0] == "c" else "How Long Fuse uses sources, marks opinions and corrects mistakes." if f[0] == "h" else "What Long Fuse collects and why.", "share.png", f.replace("index.html", ""), body(), NOINDEX if f in ("join/check.html", "join/welcome.html") else ""))
        # Keep the postal address out of search results. The footer link on every page still leads to it
        if f == "impressum.html": out.write_text(out.read_text().replace("</head>", '<meta name="robots" content="noindex">\n</head>', 1))
    elif out.exists(): out.unlink()
urls = ["", "stories/"] + [f'stories/{s["slug"]}.html' for s in ready] + [f"topics/{k}.html" for k in TOPICS] + ["coming-up.html", "how-i-check.html"] + (["join/"] if SIGNUP else []) + (["privacy.html"] if EXTRA else [])
(here / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f'<url><loc>{D["site"]}/{u}</loc></url>\n' for u in urls) + "</urlset>\n")
(here / "robots.txt").write_text(f'User-agent: *\nAllow: /\nSitemap: {D["site"]}/sitemap.xml\n')
print("Built", len(every), "stories,", len(ready), "listed on", TODAY)
