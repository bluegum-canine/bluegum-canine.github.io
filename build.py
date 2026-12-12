#!/usr/bin/env python3
"""Build the Bluegum Canine site.

Content lives as body fragments in _src/. This script wraps each one in the
shared shell (head, nav, footer, structured data) and writes the finished
HTML to the repo root, which is what GitHub Pages serves.

    python3 build.py

No dependencies, no toolchain. Edit a fragment, run this, commit.
"""
import base64
import datetime
import hashlib
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "_src")

# --------------------------------------------------------------- identity
# One place to change the trading name. See online-presence-plan.md,
# "Decision 0" — if the name changes, this is the edit.
BRAND = "Bluegum Canine"
# First name only, deliberately. The business is the brand; the person is the
# face. This feeds the About title, the meta descriptions, the {{PERSON}} page
# placeholder and the LocalBusiness founder field, so it is the single edit for
# all of them. It is deliberately NOT in the footer strapline any more — the
# name was doing no work beside "Behaviour practice, Co. Sligo" when it already
# appears in the email address, on the About page and in the credentials.
PERSON = "Mark"
# The domain the business will launch on. Registered at Blacknight on
# 24 Aug 2026 along with bluegumcanine.com, which forwards here — .ie leads
# because to a local buyer it reads as *here*. Not yet pointed at GitHub and
# deliberately so: SERVE_ORIGIN below is what canonical and og:url actually
# use, and it stays on github.io until launch. See Decisions D-18.
DOMAIN = "https://bluegumcanine.ie"
PHONE_DISPLAY = "085 738 6848"
PHONE_E164 = "+353857386848"
# wa.me takes digits only — a leading + makes the link fail rather than
# open a chat, so the WhatsApp link uses this and tel: uses the E.164 form.
PHONE_WA = PHONE_E164.lstrip("+")
# On every page, in the footer and in the LocalBusiness structured data.
# Live since 25 Aug 2026 — Titan mailbox at Blacknight, sending and receiving
# both tested. MX, SPF and DKIM are published; DMARC is still to be added.
# Matches the primary domain deliberately: mark@bluegumcanine.com would work
# too, but mixing the two across the site invites mistyping.
EMAIL = "mark@bluegumcanine.ie"
AREA = "Sligo, the North West & beyond"
# Social accounts, set up 27 Sep 2026. Footer "Get in touch" column and the
# LocalBusiness sameAs.
INSTAGRAM = "https://www.instagram.com/bluegum_canine/"
FACEBOOK = "https://www.facebook.com/BluegumCanine"
# Mark, 19 Nov 2026: the Facebook page is not in use yet. Set True to bring the
# footer icon and the schema link back.
SHOW_FACEBOOK = False

# Case studies shelved 12 Dec 2026 until there is local work to write up
# (Mark's call: Chloe, Stevie and Luke were all trained in the US). The page
# sources stay in _src/case-studies.html and _src/case-studies/. While this is
# False the menu entry goes, the pages are not built, and their old addresses
# redirect to the "dogs I have worked with" section of the about page.
# WHEN YOU SET THIS BACK TO True, also restore the two links that were taken
# out of the copy: "See also the case studies" on
# _src/services/residential-training.html and the last item of the "Related"
# line on _src/services/behaviour-consultation.html.
SHOW_CASES = False
FB_LINK = '''
            <a href="%s" target="_blank" rel="noopener noreferrer"
               aria-label="Facebook (opens in a new tab)"><svg viewBox="0 0 24 24"
               width="22" height="22" aria-hidden="true" fill="currentColor"><path
               d="M13.5 21v-7.5h2.6l.4-3h-3V8.6c0-.9.3-1.5 1.5-1.5h1.6V4.4c-.3 0-1.2-.1-2.3-.1-2.3 0-3.8 1.4-3.8 3.9v2.3H7.9v3h2.6V21z"/></svg></a>''' % FACEBOOK if SHOW_FACEBOOK else ""
# Registered Business Name number, CRO Ireland — granted 7 Sep 2026 under the
# Registration of Business Names Act 1963. Goes in the footer of every page and
# in the structured data, the way a company number would. See the business plan,
# "05 Compliance, Legal and Insurance". Registering the name is not registering
# the business: sole-trader registration with Revenue (Form TR1) is separate and
# is not claimed anywhere on the site.
RBN = "792747"
# The registered person's true name, exactly as it reads on the CRO certificate
# for RBN 792747. Section 14 of the Registration of Business Names Act 1963
# requires an individual trading under a registered business name to state their
# true name on business letters, trade catalogues, circulars and order forms,
# and the CRO applies the same to websites. This is deliberately NOT PERSON:
# PERSON stays first-name-only for the brand voice and feeds the masthead, the
# About title, the meta descriptions and the founder field. Only the statutory
# footer line uses the full name, so the two can differ without a ripple.
PROPRIETOR = "Mark Rabel"
# Shown at the foot of privacy.html. Change it whenever that page's substance
# changes, not on every rebuild.
PRIVACY_UPDATED = "23 September 2026"

# --------------------------------------------------------------- milestones
# The site was written from a future vantage point: it described the Master
# Trainer certificate as held and the practice as trading, neither of which
# was true when the pages were first built. Rather than write it twice and
# have to remember to come back, the two dates are declared here and the
# copy around them is chosen at build time. Rebuild after either date and
# the tense corrects itself.
#
# Anything asserting the certificate or a client caseload goes through a
# token below — do not hard-code either claim into a fragment.
CERT_DATE = datetime.date(2026, 12, 18)   # last day at Highland Canine
CLIENTS_FROM = datetime.date(2027, 1, 1)  # first client dogs taken

TODAY = datetime.date.today()
QUALIFIED = TODAY >= CERT_DATE
TRADING = TODAY >= CLIENTS_FROM

# Pre-launch dressing. While the practice is not yet taking dogs, the root URL
# is a standalone splash ("opening early 2027 — come in and see what's
# coming"), the real home page moves to /home.html, and every other page
# carries a slim banner saying the same. Both switch off by themselves on
# CLIENTS_FROM; set either to False to drop it sooner.
LAUNCH_SPLASH = not TRADING
OPENING_BANNER = not TRADING
HOME = "/home.html" if LAUNCH_SPLASH else "/"
# Email only until trading: no calls can be taken while away. Swaps the
# header button, footer, every "Start here" band and the contact page over to
# email; fragments mark phone-only copy <!--phone-->...<!--/phone--> and the
# stand-in <!--email-first-->...<!--/email-first-->.
EMAIL_FIRST = not TRADING
EMAIL_CTA = """<p style="margin-top:1.4rem">Until the new year the best way to
      reach me is by email. Tell me the whole story: what your dog does,
      when it started and what you have tried, and I will write back.</p>
    <div class="btn-row">
      <a class="btn btn-solid" href="mailto:{{EMAIL}}">Email {{EMAIL}}</a>
    </div>"""

# About — the paragraph that carries the programme itself.
CERT_STATUS = (
    "The certificate is dated 18 December 2026."
    if QUALIFIED else
    "I am on the programme as I write this. It finishes on 18 December 2026 "
    "and the certificate is dated that day, so if you are reading this before "
    "then, take it as work in progress rather than a qualification I already "
    "hold."
)
# Homepage — the short About panel.
CERT_SENTENCE = (
    "Master Trainer, Highland Canine School for Dog Trainers, North Carolina, "
    "six months residential, 960 hours on campus, completed December "
    "2026."
    if QUALIFIED else
    "Currently completing the Master Trainer Program at the Highland Canine "
    "School for Dog Trainers, North Carolina, six months residential, "
    "960 hours on campus, finishing December 2026."
)
# About — the credentials list.
CERT_TAG = ("Completed December 2026." if QUALIFIED
            else "In progress; finishes 18 December 2026.")
# Qualification page — the opening statement of fact.
CERT_LINE = (
    "Certificate dated 18 December 2026."
    if QUALIFIED else
    "The programme finishes on 18 December 2026 and the certificate is dated "
    "that day. Until then this is what I am in the middle of, not something "
    "I have finished."
)
# Homepage — the common problems. Before the first client dogs there is no
# caseload to generalise from, so the claim is about the trade, not about me.
CALLS = ("A dozen or so problems account for most of the calls I get."
         if TRADING else
         "A dozen or so problems account for most of what people ring a dog "
         "trainer about.")
DOGS = ("Most of the dogs I see are not a first attempt"
        if TRADING else
        "Most dogs that reach a trainer are not a first attempt")
# Used in the meta descriptions, which cannot carry markup.
CRED_META = ("a Master Trainer and full IACP member" if QUALIFIED
             else "a full IACP member completing a Master Trainer programme")

# --------------------------------------------------------------- visibility
# PRIVATE = True builds a site that is reachable by anyone holding the link
# but is kept out of search results. It does three things: puts a noindex
# robots meta on every page, writes a robots.txt that refuses the scrapers
# outright while still letting the real search engines in (they have to be
# able to crawl the page in order to READ the noindex — block them in
# robots.txt and they can end up listing the bare URL instead), and skips
# the sitemap, which exists purely to invite indexing.
#
# This is obscurity, not a lock. Anyone with the URL can open it.
# Set to False on launch day and rebuild.
PRIVATE = True

# Where the build is actually served from, right now. A GitHub *project*
# page lives under a subpath, so BASE prefixes every root-relative link and
# asset — without it each /assets/... and /services.html 404s. The fonts in
# site.css use ../fonts/ relative paths so they survive any BASE.
#
# On launch: SERVE_ORIGIN = DOMAIN, BASE = "", rename CNAME.disabled back.
# Served on bluegumcanine.ie from 15 Nov 2026 (CNAME file at the repo root).
# bluegumcanine.com forwards here via bluegum-canine/bluegumcanine-com-redirect,
# and github.io redirects here too.
SERVE_ORIGIN = DOMAIN
BASE = ""

# The origin used for canonical, og:url, og:image and the structured data.
# It has to be somewhere that actually resolves or link previews break, so
# it follows the real serving location rather than the eventual domain.
SITE = SERVE_ORIGIN + BASE

NAV = [
    ("Services", "/services.html"),
    ("The method", "/method.html"),
    ("Common problems", "/problems/"),
    ("Case studies", "/case-studies.html"),
    ("Useful info", "/articles/"),
    ("About", "/about.html"),
    ("Contact", "/contact.html"),
]
if not SHOW_CASES:
    NAV = [n for n in NAV if n[1] != "/case-studies.html"]

# --------------------------------------------------------------- structured data
# Feeds Google's local results. Keep this in step with the Google Business
# Profile — conflicting details there and here is worse than neither.
LD = {
    "@context": "https://schema.org",
    "@type": "LocalBusiness",
    "additionalType": "https://schema.org/ProfessionalService",
    "name": BRAND,
    "founder": {"@type": "Person", "name": PERSON},
    "identifier": {
        "@type": "PropertyValue",
        "name": "Registered Business Name (CRO Ireland)",
        "value": RBN,
    },
    "url": SITE,
    "telephone": PHONE_E164,
    "email": EMAIL,
    "sameAs": [INSTAGRAM, FACEBOOK] if SHOW_FACEBOOK else [INSTAGRAM],
    "image": SITE + "/assets/img/og.jpg",
    "priceRange": "€€",
    "address": {
        "@type": "PostalAddress",
        "addressRegion": "Co. Sligo",
        "addressCountry": "IE",
    },
    # Drive-time rings from the base in south Co. Sligo near Boyle, not a
    # fixed region. See the rings on the About page. The counties are
    # the one-to-one catchment; residential and assessment work is taken
    # nationally, hence Ireland on the end. (Assistance dog training is not
    # offered, and nor is working-dog work — information and guidance only, by
    # email.)
    "areaServed": [
        {"@type": "AdministrativeArea", "name": n}
        for n in ["County Sligo", "County Leitrim", "County Roscommon",
                  "County Longford", "County Mayo", "County Cavan",
                  "County Westmeath", "County Galway", "County Donegal"]
    ] + [{"@type": "Country", "name": "Ireland"}],
    "knowsAbout": [
        "dog training", "dog behaviour", "puppy training", "recall training",
        "lead pulling", "separation anxiety", "livestock worrying",
        "residential dog training",
    ],
}

# Search engines are deliberately ALLOWED here. They have to fetch the page
# to see the noindex meta tag on it; a blanket Disallow would stop them
# reading it, and Google will then sometimes list the bare URL anyway.
# The bots that are refused outright are the ones that copy content rather
# than index it. All of this is advisory — robots.txt is a request, not a
# fence, and a crawler that ignores it will simply ignore it.
PRIVATE_ROBOTS = """# This site is unfinished and is not to appear in search results.
# Every page also carries <meta name="robots" content="noindex">.

# --- search engines: allowed to crawl, so they can read the noindex ---
User-agent: Googlebot
User-agent: Googlebot-Image
User-agent: Bingbot
User-agent: DuckDuckBot
User-agent: Applebot
User-agent: Slurp
User-agent: Baiduspider
User-agent: YandexBot
Allow: /
Disallow: /_src/

# --- link previews: allowed, so a shared link still shows a card ---
User-agent: facebookexternalhit
User-agent: WhatsApp
User-agent: Twitterbot
User-agent: LinkedInBot
User-agent: TelegramBot
User-agent: Slackbot-LinkExpanding
Allow: /

# --- everything else, including AI training and SEO scrapers ---
User-agent: GPTBot
User-agent: OAI-SearchBot
User-agent: ChatGPT-User
User-agent: ClaudeBot
User-agent: Claude-Web
User-agent: anthropic-ai
User-agent: Google-Extended
User-agent: Applebot-Extended
User-agent: CCBot
User-agent: PerplexityBot
User-agent: Bytespider
User-agent: Amazonbot
User-agent: meta-externalagent
User-agent: cohere-ai
User-agent: Diffbot
User-agent: ImagesiftBot
User-agent: Omgilibot
User-agent: YouBot
User-agent: AhrefsBot
User-agent: SemrushBot
User-agent: MJ12bot
User-agent: DotBot
User-agent: dataforseoBot
User-agent: *
Disallow: /
"""

ROBOTS_META = (
    '<meta name="robots" content="noindex, nofollow, noarchive, nosnippet, '
    'noimageindex">\n'
    '<meta name="googlebot" content="noindex, nofollow, noarchive, nosnippet, '
    'noimageindex">\n'
) if PRIVATE else ""

SHELL = """<!doctype html>
<html lang="en-IE">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{robotsmeta}<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{brand}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{domain}/assets/img/og.jpg">
<meta property="og:locale" content="en_IE">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/assets/img/favicon.png" type="image/png">
<link rel="preload" href="/assets/fonts/Fraunces-Variable.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/CrimsonPro-Regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/css/site.css?v={cssv}">
<script type="application/ld+json">{ld}</script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{banner}
<header class="masthead">
  <div class="wrap masthead-in">
    <a class="wordmark" href="{home}">
      <!-- Rendered from bluegum-seal.pdf, the vector traced from the 6000px
           t-shirt master. One-colour line art rather than the earlier tonal
           version: the greys went muddy against the paper ground at footer
           size, and this is half the file size at a higher resolution. -->
      <img class="wordmark-mark" src="/assets/img/logo/seal-paper.png"
           width="512" height="512" alt="">
      <span class="wordmark-text">
        <span class="wordmark-name">{brand}</span>
        <span class="wordmark-sub">Behaviour practice &middot; Co. Sligo</span>
      </span>
    </a>
    <details class="navtoggle">
      <summary aria-label="Menu">Menu</summary>
    </details>
    <nav class="nav" aria-label="Main">
      {nav}
    </nav>
    {headcall}
  </div>
</header>

<main id="main">
{body}
</main>

<footer class="foot">
  <div class="wrap">
    <div class="foot-grid">
      <div class="foot-brand">
        <img class="foot-seal" src="/assets/img/logo/seal-moss.png"
             width="512" height="512" loading="lazy" alt="">
        <p class="display foot-name">{brand}</p>
        <p class="label">Behaviour practice &middot; Co. Sligo</p>
        <p class="foot-note">Calm, methodical training for dogs that have to
           live in the real world.</p>
        <span class="foot-badges">
{highlandbadge}          <a href="https://iacpdogs.org/" target="_blank" rel="noopener noreferrer"
             aria-label="International Association of Canine Professionals (opens in a new tab)"><img
             class="foot-badge" src="/assets/img/iacp-logo.png"
             alt="International Association of Canine Professionals" width="180"
             height="54" loading="lazy"></a>
        </span>
      </div>
      <div class="foot-col">
        <p class="label">Get in touch</p>
        <ul class="plain">
          {footphone}          <li><a href="mailto:{email}">{email}</a></li>
          <li>{area}</li>
          <li class="foot-social">
            <a href="{instagram}" target="_blank" rel="noopener noreferrer"
               aria-label="Instagram (opens in a new tab)"><svg viewBox="0 0 24 24"
               width="22" height="22" aria-hidden="true" fill="none"
               stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18"
               height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.3"
               cy="6.7" r="1.1" fill="currentColor" stroke="none"/></svg></a>{fblink}
          </li>
        </ul>
      </div>
      <div class="foot-col">
        <p class="label">Services</p>
        <ul class="plain">
          {footservices}
        </ul>
      </div>
      <div class="foot-col">
        <p class="label">Pages</p>
        <ul class="plain">
          {footnav}
        </ul>
      </div>
    </div>
    <p class="foot-fine">Fully insured &middot; a written plan after every
       consultation &middot; an honest assessment, always</p>
    <p class="foot-fine">{brand} is a registered business name, no. {rbn},
       Companies Registration Office, Ireland. Proprietor: {proprietor}.
       <a href="/privacy.html">Privacy policy</a>.</p>
    <p class="foot-fine">&copy; {year} {brand}. Site built on
       <a href="https://pages.github.com/">GitHub Pages</a>.</p>
  </div>
</footer>
{cfbeacon}</body>
</html>
"""


# The splash at the root while LAUNCH_SPLASH is on. Same <head> as every other
# page, but no masthead, nav or footer: one screen, one way in.
SPLASH_SHELL = SHELL[:SHELL.index("<body>")] + """<body class="splash-body">
{body}
{cfbeacon}</body>
</html>
"""


def css_version():
    """Short content hash on the stylesheet URL, so a redeploy is never served
    against a browser's cached copy of the old CSS."""
    p = os.path.join(ROOT, "assets", "css", "site.css")
    with open(p, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()[:8]


CSSV = None

# --------------------------------------------------- visitor statistics
# Cloudflare Web Analytics. Empty string means no beacon is emitted AND the
# privacy page says there is no tracking; paste the site token to turn both
# on in the same build, so the page can never be making a promise the site
# is breaking. Cloudflare state that the product "does not use any
# client-side state, such as cookies or localStorage, to collect usage
# metrics" and does not fingerprint by IP or user agent, which is why this
# needs no consent banner. It reports country, path, referrer, device type,
# browser and OS — never an IP address and never a town.
CF_BEACON_TOKEN = "8101312471524fba84a422dc803566b1"

# The privacy page moves with the switch above, in the same build.
ANALYTICS_PARA = ("""      <p><strong>This site sets no cookies and does no advertising
        tracking.</strong> It does count visits, using <a
        href="https://www.cloudflare.com/web-analytics/" target="_blank"
        rel="noopener noreferrer">Cloudflare Web Analytics</a>, and I want to
        be exact about what that means. I can see how many pages were looked
        at, which ones, which country a visit came from, whether it was a
        phone or a computer, which browser, and which site sent the visitor
        here if any.</p>
      <p><strong>I cannot see who you are.</strong> No IP address is reported
        to me, no town, nothing that identifies a person, and I cannot follow
        one visitor from page to page or tell a returning visitor from a new
        one. Cloudflare state that it &ldquo;does not use any client-side
        state, such as cookies or localStorage, to collect usage
        metrics&rdquo; and does not fingerprint people by IP address or
        browser. That is why there is no cookie banner on this site: there is
        no cookie to ask you about.</p>
      <p>There are no advertising tags and no social media widgets, the fonts
        are served from this site rather than from Google, and there are no
        forms, so nothing you type is collected.</p>"""
    if CF_BEACON_TOKEN else
    """      <p><strong>This site sets no cookies and does no tracking.</strong>
        There are no analytics, no advertising tags and no social media
        widgets, and the fonts are served from this site rather than from
        Google. There are no forms, so nothing you type is collected.</p>""")

CF_BEACON = ('<script defer src="https://static.cloudflareinsights.com/'
             'beacon.min.js" data-cf-beacon=\'{"token": "%s"}\'></script>\n'
             % CF_BEACON_TOKEN) if CF_BEACON_TOKEN else ""


def asset_version(relpath):
    """Same trick as css_version, for any asset. The hero photograph gets
    re-cropped from time to time under the same filename, and without this a
    visitor who has seen the old one keeps seeing it."""
    p = os.path.join(ROOT, relpath)
    try:
        with open(p, "rb") as f:
            return hashlib.sha1(f.read()).hexdigest()[:8]
    except OSError:
        return "0"


def nav_html(current):
    out = []
    for label, href in NAV:
        cur = ' aria-current="page"' if href == current else ""
        out.append('<a href="%s"%s>%s</a>' % (href, cur, label))
    return "\n      ".join(out)


def footnav_html():
    return "\n          ".join(
        '<li><a href="%s">%s</a></li>' % (h, l)
        for l, h in NAV + [("Qualification", "/qualification.html"),
                           ("Policies", "/policies.html"),
                           ("Privacy", "/privacy.html")])


BANNER = """<div class="opening-banner" role="note">
  <div class="wrap opening-banner-in">
    <span class="opening-banner-tag">Opening early 2027</span>
    <span class="opening-banner-text">Taking first dogs in the new year:
      <a href="mailto:%s?subject=Opening%%202027">email now to be first on the
      list</a></span>
  </div>
</div>
""" % EMAIL if OPENING_BANNER else ""


HIGHLAND_BADGE = """          <a href="https://highlandcanine.com/" target="_blank" rel="noopener noreferrer"
             aria-label="Highland Canine Training (opens in a new tab)"><img
             class="foot-badge" src="/assets/img/highland.png"
             alt="Highland Canine Training, LLC" width="180" height="37"
             loading="lazy"></a>
"""


def render(fragment_path, out_path, title, desc, current="", shell=None):
    with open(fragment_path) as f:
        body = f.read()
    page = (shell or SHELL).format(
        banner=BANNER, home=HOME,
        headcall=('<a class="masthead-call" href="mailto:%s">Email me</a>'
                  % EMAIL) if EMAIL_FIRST else
                 '<a class="masthead-call" href="tel:%s">%s</a>'
                 % (PHONE_E164, PHONE_DISPLAY),
        # The school's mark belongs where the qualification is set out and
        # argued for, not in the footer of every page on the site. IACP is
        # different: that is a membership body Bluegum belongs to, and it
        # stands on every page.
        cfbeacon=CF_BEACON,
        highlandbadge=HIGHLAND_BADGE if out_path == "qualification.html" else "",
        footphone="" if EMAIL_FIRST else
                  '<li><a href="tel:%s">%s</a></li>\n' % (PHONE_E164,
                                                           PHONE_DISPLAY),
        title=html.escape(title), desc=html.escape(desc),
        canonical=SITE + "/" + out_path.replace("index.html", "").lstrip("/"),
        brand=BRAND, domain=SITE,
        phone_e164=PHONE_E164, phone_display=PHONE_DISPLAY,
        email=EMAIL, area=AREA, instagram=INSTAGRAM, fblink=FB_LINK, year=2026, rbn=RBN, proprietor=PROPRIETOR,
        ld=json.dumps(LD, separators=(",", ":")),
        nav=nav_html(current), footnav=footnav_html(),
        footservices="\n          ".join(
            '<li><a href="/services/%s.html">%s</a></li>' % (s, short)
            for s, _, short, _ in OFFERED),
        cssv=CSSV, body=body, robotsmeta=ROBOTS_META,
    )
    page = page.replace("{{SERVICES_NAV}}", subnav_html(
        [(s, short) for s, _, short, _ in OFFERED], "/services/", out_path,
        "Services"))
    page = page.replace("{{ABOUT_NAV}}", subnav_html(
        ABOUT_PAGES, "/", out_path, "About"))
    page = page.replace("{{CASES_NAV}}", subnav_html(
        [(s, name) for s, name, _, _ in CASES], "/case-studies/", out_path,
        "Case studies"))
    if EMAIL_FIRST:
        page = re.sub(r"<!--phone-->.*?<!--/phone-->", "", page, flags=re.S)
        page = re.sub(
            r'(<section class="section cta">.*?)<p style="margin-top:1\.4rem">'
            r'.*?</p>\s*<div class="btn-row">.*?</div>',
            lambda m: m.group(1) + EMAIL_CTA, page, flags=re.S)
    else:
        page = re.sub(r"<!--email-first-->.*?<!--/email-first-->", "", page,
                      flags=re.S)
    # Let fragments use {{PHONE}}, {{EMAIL}} etc. without escaping headaches.
    for k, v in [("PHONE", PHONE_DISPLAY), ("PHONE_E164", PHONE_E164),
                 ("PHONE_WA", PHONE_WA),
                 ("EMAIL", EMAIL), ("BRAND", BRAND), ("PERSON", PERSON),
                 ("AREA", AREA),
                 ("CERT_STATUS", CERT_STATUS), ("CERT_SENTENCE", CERT_SENTENCE),
                 ("CERT_TAG", CERT_TAG), ("CERT_LINE", CERT_LINE),
                 ("HEROV", asset_version("assets/img/hero-dogs.jpg")),
                 ("ANALYTICS_PARA", ANALYTICS_PARA),
                 ("ARTICLE_LIST", article_list_html()),
                 ("CALLS", CALLS), ("DOGS", DOGS),
                 ("PROPRIETOR", PROPRIETOR), ("RBN", RBN),
                 ("PRIVACY_UPDATED", PRIVACY_UPDATED)]:
        page = page.replace("{{%s}}" % k, v)
    if BASE:
        page = re.sub(r'\b(href|src)="/(?!/)', r'\1="%s/' % BASE.rstrip("/"),
                      page)
    full = os.path.join(ROOT, out_path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as f:
        f.write(page)
    return len(page)



# --------------------------------------------------------------- about
# About and the qualification page are one topic split in two; this is the
# strip that joins them. The qualification page is otherwise only reachable
# from a link near the bottom of About.
ABOUT_PAGES = [
    ("about", "About me"),
    ("qualification", "The qualification"),
    ("training-tools", "Training tools"),
    ("dog-health", "Your dog\u2019s health"),
]

# --------------------------------------------------------------- services
# One page per service under /services/, with services.html as the hub. The
# order here is the order of the sub-navigation strip and the footer list, and
# should match the numbering on the hub. Fragments are in _src/services/.
SERVICES = [
    ("puppy-training", "Puppy foundations", "Puppy training",
     "Puppy training in your own home in Co. Sligo, from the week your puppy "
     "comes home: socialisation, handling, lead work and toilet training. "
     "\u20ac400 for three home visits."),
    ("one-to-one", "One-to-one training", "One-to-one",
     "One-to-one dog obedience training at your home across Sligo, Leitrim, "
     "Roscommon, Longford, Mayo and Cavan: recall, settle, loose lead and "
     "stopping on command. \u20ac150 a session, or \u20ac765 for six."),
    # Group classes shelved 28 Nov 2026 until there is a hall to run
    # them in (Open Questions Q-88). The page source is kept at
    # _src/services/group-classes.shelved.html; re-add this entry and
    # rename the file to bring it back. WHEN YOU DO, remind Mark to put the
    # group course option back in the Training Agreement (Schedule A), and
    # restore the group payment line and cancellation terms on policies.html.
    ("behaviour-consultation", "Behaviour consultation",
     "Behaviour consultation",
     "Reactivity, aggression, anxiety and livestock worrying: an assessment "
     "where the behaviour happens, a written plan and a follow-up visit, "
     "\u20ac350. Co. Sligo and "
     "the North West."),
    ("residential-training", "Residential training", "Residential",
     "Residential board-and-train in Co. Sligo: three weeks on lead, three "
     "weeks off lead, or six weeks together. From \u20ac2,100, with a handover "
     "lesson and two follow-ups."),
    ("assistance-dog-training", "Assistance dogs", "Assistance dogs",
     "Assistance dog training is not a service offered right now. Information and "
     "gentle guidance on assistance dogs, candidate dogs and public access, "
     "by email."),
    ("working-dogs", "Working dogs", "Working dogs",
     "Working dogs: single-purpose dogs that search, and dual-purpose dogs "
     "that add operational protection work. Not a service offered right now. "
     "Information, and questions by email."),
]

# Assistance dogs and working dogs keep pages under /services/, but neither is
# a service offered, so they stay out of the Services strip and the footer's
# Services list.
OFFERED = [s for s in SERVICES
           if s[0] not in ("assistance-dog-training", "working-dogs")]

# --------------------------------------------------------------- case studies
# Short articles under /articles/. Keep this list oldest first and add new
# ones at the bottom: the hub shows it reversed, newest at the top, and each
# article keeps its own number. articles/index.html is
# the hub. Added 2 Dec 2026. In the top menu since 9 Dec 2026, and linked
# from the common problems page. To add one: write _src/articles/<slug>.html and add
# a line here. (slug, title, date shown, one-line summary)
ARTICLES = [
    ("why-training-stalls", "Why training stalls around week three",
     "July 2026",
     "The first fortnight goes well, and then nothing. Four ordinary reasons, "
     "none of which is the dog's limit."),
    ("living-with-a-deaf-dog", "Living with a deaf dog",
     "August 2026",
     "A deaf dog is not harder to train. It has to be looking at you before "
     "you can tell it anything."),
    ("your-dog-does-not-have-to-like-other-dogs",
     "Your dog does not have to like other dogs",
     "September 2026",
     "Being selective is normal in an adult dog. What a pet dog needs is "
     "tolerance, "
     "not friendship."),
    ("what-to-film", "What to film before you contact a trainer",
     "October 2026",
     "A minute of video tells me more than ten minutes of description. What "
     "to capture, and what is not worth the risk."),
    ("what-the-click-means", "What the click actually means",
     "November 2026",
     "A clicker does one job. What a click promises, how to teach it, and "
     "the mistakes most people make."),
    ("getting-a-dog-to-like-its-crate", "Getting a dog to like its crate",
     "December 2026",
     "The first lesson should teach the dog that going in pays. The dog "
     "walks in; you do not put it in."),
]


def article_list_html():
    return "\n".join(
        '      <li><span class="num">%02d</span>\n'
        '        <div><a href="/articles/%s.html">\n'
        '          <h3>%s</h3>\n'
        '          <p>%s <span class="quiet">%s</span></p></a></div></li>'
        % (i, slug, html.escape(title), html.escape(desc), date)
        for i, (slug, title, date, desc)
        in reversed(list(enumerate(ARTICLES, 1))))


# One page per case under /case-studies/, with case-studies.html as the hub.
CASES = [
    ("chloe", "Chloe", "Chloe: the dog with nothing to pay her with",
     "A stray Doodle with a bite history who would not take food or play, "
     "taught a reliable off-lead recall in seven days. The problem, the plan, "
     "how long it took and what this case does not claim."),
    ("stevie", "Stevie", "Stevie: the window that closed too early",
     "A two-year-old Great Dane made fearful by missed socialisation, growling "
     "at anyone who caught her eye. Several weeks of desensitisation, most of "
     "it done by her owner."),
    ("luke", "Luke", "Luke: the dog who bit to get his way",
     "A two-year-old small dog surrendered to be put down after repeatedly "
     "biting his owner. Assessed as a missing education rather than fear, and "
     "still in progress."),
]


def subnav_html(items, base, current, label):
    """The strip of sibling links at the top of each service or case page."""
    links = []
    for slug, short in items:
        href = "%s%s.html" % (base, slug)
        cur = ' aria-current="page"' if current == href.lstrip("/") else ""
        links.append('<a href="%s"%s>%s</a>' % (href, cur, short))
    return ('<nav class="subnav" aria-label="%s">\n      %s\n    </nav>'
            % (label, "\n      ".join(links)))


# --------------------------------------------------------------- problems
PROBLEMS = [
    ("pulling-on-the-lead", "Pulling on the lead",
     "How to stop a dog pulling on the lead: why it happens, why the usual "
     "fixes stall, and what actually works."),
    ("recall", "Poor recall",
     "A dog that will not come back. Why recall breaks down, and how to "
     "rebuild it so you can let your dog off the lead again."),
    ("growling-snapping-biting", "Growled at, snapped at or bitten someone",
     "A dog that has growled at, snapped at or bitten a person. What to do "
     "tonight, why you should never punish a growl, what is usually behind "
     "aggression, and how it is assessed and worked. Co. Sligo."),
    ("nervous-around-people", "Nervous around people",
     "Barking, hiding or shrinking when visitors call. What fear-based "
     "behaviour actually is, and how it is changed."),
    ("velcro-dogs", "The velcro dog",
     "A dog that follows you room to room and cannot settle alone. "
     "Over-attachment, separation anxiety, and the difference between them."),
    ("destructive-behaviour", "Destructive at home",
     "Chewing, digging and damage while you are out: what it usually means "
     "and how to fix it properly."),
    ("livestock-worrying", "Livestock worrying",
     "The most serious problem a dog can have in the west of Ireland. What "
     "the law says, and what training can and cannot do."),
    ("reactive-to-other-dogs", "Barking and lunging at other dogs",
     "Barking, lunging and aggression toward other dogs on the lead. Why "
     "\u201creactive\u201d is not a diagnosis, and how the distance is rebuilt."),
    ("resource-guarding", "Guarding food and toys",
     "Growling over the food bowl or guarding toys. Why punishing the growl "
     "is the worst thing you can do, and what works instead."),
    ("barking-at-visitors", "Barking at every visitor",
     "A dog that erupts at the doorbell. Alerting, excitement or fear: "
     "they look alike and need different plans."),
    ("noise-fear", "Frightened of thunder and fireworks",
     "Shaking, hiding and bolting at storms and bangs. Why you cannot spoil a "
     "frightened dog, and the work that has to be done out of season."),
    ("car-travel", "Refuses to get in the car",
     "A dog that plants itself at the boot or travels badly. Loading, travel "
     "sickness and why the car has come to mean the vet."),
    ("repetitive-behaviour", "Spinning, pacing and chasing shadows",
     "Spinning, tail chasing, fence pacing, shadow and light chasing and lick "
     "sores: where compulsive behaviour comes from, and why never to use "
     "a laser pen with a dog."),
]


def write_vcard():
    """The "Save my contact" file. vCard 3.0 is what both iPhone and Android
    read reliably. The photo is the engraved seal."""
    with open(os.path.join(ROOT, "assets/img/contact-photo.jpg"), "rb") as f:
        photo = base64.b64encode(f.read()).decode()
    first, last = PROPRIETOR.split(" ", 1)
    lines = ["BEGIN:VCARD", "VERSION:3.0", "N:%s;%s;;;" % (last, first),
             "FN:%s" % PROPRIETOR, "ORG:%s" % BRAND, "TITLE:Master Dog Trainer"]
    if not EMAIL_FIRST:
        lines.append("TEL;TYPE=CELL,VOICE:%s" % PHONE_E164)
    lines += ["EMAIL;TYPE=WORK,INTERNET:%s" % EMAIL, "URL:%s" % DOMAIN,
              "ADR;TYPE=WORK:;;;;Co. Sligo;;Ireland",
              "PHOTO;ENCODING=b;TYPE=JPEG:" + photo, "END:VCARD"]
    out = ""
    for l in lines:  # lines fold at 75, continuations start with a space
        out += l[:74] + "\r\n"
        for i in range(74, len(l), 73):
            out += " " + l[i:i + 73] + "\r\n"
    with open(os.path.join(ROOT, "CARD", "bluegum-canine.vcf"), "w",
              newline="") as f:
        f.write(out)


def main():
    global CSSV
    CSSV = css_version()
    pages = [
        ("index.html", "home.html" if LAUNCH_SPLASH else "index.html",
         "%s | Dog Training & Behaviour, Co. Sligo" % BRAND,
         "Calm, methodical dog training from Co. Sligo across Connacht and the "
         "midlands. Obedience, recall, reactivity and residential training with "
         "%s, %s." % (PERSON, CRED_META), ""),
        ("services.html", "services.html",
         "Services | %s" % BRAND,
         "Puppy foundations, one-to-one obedience training, behaviour "
         "consultation and residential board-and-train, from Co. Sligo.",
         "/services.html"),
        ("method.html", "method.html",
         "The method | %s" % BRAND,
         "Freedom through obedience. A balanced, bespoke approach built on "
         "five steps: assessment first, then teaching, reinforcing, proofing "
         "and maintaining.",
         "/method.html"),
        ("about.html", "about.html",
         "About %s | %s" % (PERSON, BRAND),
         "Extensive experience with dogs, and %s at the Highland Canine "
         "School for Dog Trainers, North Carolina - a six-month residential "
         "programme, 960 hours. Full member of the International Association "
         "of Canine Professionals since 2025."
         % ("a Master Trainer certificate" if QUALIFIED
            else "completing the Master Trainer Program"),
         "/about.html"),
        ("qualification.html", "qualification.html",
         "The qualification | %s" % BRAND,
         "960 hours across 34 modules at Highland Canine, North Carolina, a "
         "six-month residential Master Trainer programme. The full module list, "
         "published.",
         "/about.html"),
        # Shelved 24 Aug 2026 for naming prong and electronic collars
        # directly; published 8 Nov 2026 on Mark's instruction, on the view
        # that being plain about the tools is worth more than avoiding the
        # argument. The IACP prong collar assessment is named on it.
        ("training-tools.html", "training-tools.html",
         "Training tools | %s" % BRAND,
         "The clicker and markers, and the prong and electronic collars "
         "people argue about: where I stand, what usually goes wrong, and "
         "the cases where they are the kinder answer. Plus the IACP Prong "
         "Collar Knowledge Assessment.",
         "/training-tools.html"),
        # Added 19 Nov 2026 after the kennel health and first aid lectures:
        # "not a vet, but I know what to look for". Fourth tab of the About
        # strip. Nothing on it may read as diagnosis or treatment advice.
        ("dog-health.html", "dog-health.html",
         "Your dog\u2019s health | %s" % BRAND,
         "I am a dog trainer, not a vet. What I am trained to notice in a "
         "dog that is unwell, what I do about it, the first aid I know, and "
         "what I will never do with somebody else\u2019s dog.",
         "/about.html"),
        ("assistance-dogs.html", "assistance-dogs.html",
         "Assistance dogs and the law | %s" % BRAND,
         "What the law actually says about assistance dogs in Ireland and the "
         "UK, compared with the American rules. Access rights, owner-trained "
         "dogs, and which kinds of dog the legislation names.",
         "/assistance-dogs.html"),
        ("case-studies.html", "case-studies.html",
         "Case studies | %s" % BRAND,
         "Chloe: a stray Doodle with a bite history who would not take food or "
         "play, taught a reliable off-lead recall in seven days. Stevie: a "
         "Great Dane made fear aggressive by missed socialisation, growling at "
         "anyone who caught her eye. The problem, the plan, how long it took "
         "and where each dog ended up.",
         "/case-studies.html"),
        ("contact.html", "contact.html",
         "Contact | %s" % BRAND,
         "Ring, message on WhatsApp or email. Sligo, Leitrim, Roscommon, "
         "Longford, Mayo and Cavan as standard. Residential training taken "
         "from anywhere in Ireland.",
         "/contact.html"),
        ("policies.html", "policies.html",
         "Policies | %s" % BRAND,
         "Who I work with, vaccinations, payment by bank transfer, Revolut or "
         "cheque, cancellations, refunds, the 14-day right to cancel, and what "
         "I can and cannot promise.",
         "/policies.html"),
        ("privacy.html", "privacy.html",
         "Privacy | %s" % BRAND,
         "What information I keep about you and your dog, why, who sees it, "
         "how long it is kept, and your rights under Irish data protection "
         "law. No cookies, no tracking.",
         "/privacy.html"),
        ("puppy-housetraining.html", "puppy-housetraining.html",
         "Housetraining your puppy | %s" % BRAND,
         "A one-page guide to housetraining a puppy: schedule, toilet spot, "
         "crate, accidents, and what to avoid. Download the PDF.",
         "/services.html"),
        ("articles/index.html", "articles/index.html",
         "Useful info | %s" % BRAND,
         "Short pieces on everyday questions about living with and training "
         "a dog: stalled training, deaf dogs, other dogs, and what to film.",
         "/articles/"),
        ("problems/index.html", "problems/index.html",
         "Common problems | %s" % BRAND,
         "Pulling on the lead, poor recall, nervousness, velcro dogs, "
         "destruction at home and livestock worrying. Every one is workable.",
         "/problems/"),
    ]

    total = 0
    home_copy = os.path.join(ROOT, "home.html")
    if LAUNCH_SPLASH:
        total += render(os.path.join(SRC, "splash.html"), "index.html",
                        "%s | Opening early 2027" % BRAND,
                        "Calm, methodical dog training and behaviour help from "
                        "Co. Sligo, opening early 2027.", shell=SPLASH_SHELL)
        print("  %-28s %s" % ("index.html", "splash — opening early 2027"))
    elif os.path.exists(home_copy):
        # Launched: the home page is back at the root, so drop the copy.
        os.remove(home_copy)
    if not SHOW_CASES:
        pages = [p for p in pages if p[1] != "case-studies.html"]
    for src_name, out, title, desc, cur in pages:
        total += render(os.path.join(SRC, src_name), out, title, desc, cur)
        print("  %-28s %s" % (out, title[:52]))


    # The contact page a QR code can open. The folder is in capitals because
    # an all-capitals address packs into a smaller QR code; 404.html forwards
    # any other spelling. Call appears, and the number goes into the contact
    # card, once EMAIL_FIRST is off.
    total += render(os.path.join(SRC, "card.html"), "CARD/index.html",
                    "%s | Contact" % BRAND,
                    "Save the contact details for %s, dog training and "
                    "behaviour in Co. Sligo." % BRAND, shell=SPLASH_SHELL)
    write_vcard()
    total += render(os.path.join(SRC, "404.html"), "404.html",
                    "Page not found | %s" % BRAND, "Page not found.",
                    shell=SPLASH_SHELL)
    print("  %-28s %s" % ("CARD/index.html", "contact card"))

    # Everyday obedience was merged into the one-to-one page on 15 Nov 2026.
    # The old address stays as a forwarder so links already out there work.
    with open(os.path.join(ROOT, "services", "obedience.html"), "w") as f:
        f.write('<!doctype html>\n<html lang="en-IE"><head><meta charset="utf-8">\n'
                '<meta name="robots" content="noindex">\n'
                '<title>%s</title>\n'
                '<link rel="canonical" href="%s/services/one-to-one.html">\n'
                '<meta http-equiv="refresh" content="0; url=%s/services/one-to-one.html">\n'
                '</head><body><p><a href="%s/services/one-to-one.html">'
                'Everyday obedience is now part of one-to-one training</a>.</p>'
                '</body></html>\n' % (BRAND, SITE, BASE, BASE))

    for slug, title, _, desc in SERVICES:
        out = "services/%s.html" % slug
        total += render(os.path.join(SRC, out), out,
                        "%s | %s" % (title, BRAND), desc, "/services.html")
        print("  %-28s %s" % (out, title))

    for slug, title, _, desc in ARTICLES:
        out = "articles/%s.html" % slug
        total += render(os.path.join(SRC, out), out,
                        "%s | %s" % (title, BRAND), desc, "/articles/")
        print("  %-28s %s" % (out[:28], title[:52]))

    for slug, _, title, desc in CASES:
        out = "case-studies/%s.html" % slug
        if not SHOW_CASES:
            continue
        total += render(os.path.join(SRC, out), out,
                        "%s | %s" % (title, BRAND), desc, "/case-studies.html")
        print("  %-28s %s" % (out, title[:52]))
    if not SHOW_CASES:
        # Old addresses keep working: send them to the about page section.
        stub = ('<!doctype html>\n<meta charset="utf-8">\n'
                '<title>Moved | %s</title>\n'
                '<meta name="robots" content="noindex, nofollow">\n'
                '<link rel="canonical" href="%s/about.html">\n'
                '<meta http-equiv="refresh" content="0; url=/about.html#dogs">\n'
                '<p>The case studies are not on the site at the moment. '
                '<a href="/about.html#dogs">See a few of the dogs I have '
                'worked with</a>.</p>\n' % (BRAND, DOMAIN))
        for out in ["case-studies.html"] + ["case-studies/%s.html" % c[0]
                                            for c in CASES]:
            with open(os.path.join(ROOT, out), "w") as f:
                f.write(stub)
        print("  case studies shelved: %d redirect stubs" % (len(CASES) + 1))

    # one page per problem
    for slug, title, desc in PROBLEMS:
        total += render(os.path.join(SRC, "problems", slug + ".html"),
                        "problems/%s.html" % slug,
                        "%s | %s" % (title, BRAND), desc, "/problems/")
        print("  %-28s %s" % ("problems/%s.html" % slug, title))

    # robots + sitemap
    urls = ["/"] + (["/home.html"] if LAUNCH_SPLASH else []) + [
            "/services.html", "/method.html", "/about.html",
            "/qualification.html", "/training-tools.html", "/dog-health.html",
            "/assistance-dogs.html", "/puppy-housetraining.html",
            "/contact.html", "/policies.html", "/privacy.html", "/problems/"] + \
           ["/problems/%s.html" % s for s, _, _ in PROBLEMS] + \
           ["/services/%s.html" % s for s, _, _, _ in SERVICES] + \
           (["/case-studies.html"] +
            ["/case-studies/%s.html" % s for s, _, _, _ in CASES]
            if SHOW_CASES else []) + \
           ["/articles/"] + ["/articles/%s.html" % a[0] for a in ARTICLES]
    sitemap = os.path.join(ROOT, "sitemap.xml")
    if PRIVATE:
        # A sitemap is an invitation. Don't publish one, and remove any
        # left behind by an earlier public build.
        if os.path.exists(sitemap):
            os.remove(sitemap)
        with open(os.path.join(ROOT, "robots.txt"), "w") as f:
            f.write(PRIVATE_ROBOTS)
    else:
        with open(sitemap, "w") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
            for u in urls:
                f.write("  <url><loc>%s%s</loc></url>\n" % (DOMAIN, u))
            f.write("</urlset>\n")
        with open(os.path.join(ROOT, "robots.txt"), "w") as f:
            f.write("User-agent: *\nAllow: /\nDisallow: /_src/\n\n"
                    "Sitemap: %s/sitemap.xml\n" % DOMAIN)

    print("\n%d pages, %.1f KB of HTML" % (len(pages) + len(PROBLEMS)
                                          + len(SERVICES)
                                          + (len(CASES) if SHOW_CASES else 0)
                                          + len(ARTICLES),
                                           total / 1024.0))


if __name__ == "__main__":
    main()
