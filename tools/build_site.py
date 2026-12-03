#!/usr/bin/env python3
"""Builds the static blog and everything the old server did with rules, so the whole site can be served as plain files
(GitHub Pages). Run from anywhere:  python3 tools/build_site.py

It reads blog_src/ and writes:
- blog/                 the blog: index, one folder per article at its WordPress address, categories, the About page,
                        assets/blog.css, feed.xml, sitemaps
- book/, word-search/   the addresses printed in the books as QR codes (blog_src/redirects.json): each a small page that
                        sends the reader on. A static host cannot answer "301", so these pages do it in the browser.
- sitemap.xml, robots.txt, 404.html, .nojekyll in the root

The home page (index.html) and the two tools (sudoku.html, sudoku_techniques.html) are written by hand and not touched.
Every address of the WordPress blog is kept as it was: Google and readers' links keep working.

A new article: add its text as blog_src/content/<slug>.html, an entry in blog_src/posts.json, its pictures under
blog/wp-content/uploads/, and run this script again.
"""
import datetime
import html
import json
import os
import re
import shutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = os.path.join(ROOT, "blog_src")
SITE = "https://brainifybooks.com"

BLOG_TITLE = "Brainify Books Blog"
BLOG_DESCRIPTION = "Puzzle books for everybody"
#: The Google tag the blog had on WordPress (Site Kit), kept so its statistics continue.
GOOGLE_TAG = "GT-TQVFB7XG"
#: Search Console proof of ownership of the /blog property (it was added by the Site Kit plugin).
GOOGLE_SITE_VERIFICATION = "LSZRd3zlRlOKaG2x2BmCO0SYLnQVYaG8oJ-38fQp-IA"
#: MailerLite account of the newsletter pop-up (the public id of its embed script).
MAILERLITE_ACCOUNT = "1356999"
WISDOM_URL = "https://www.wisdomeffectapp.com"

e = html.escape


def load(name):
    with open(os.path.join(SRC, name), encoding="utf-8") as f:
        return json.load(f)


def write(path, text):
    """Writes a file of the site; `path` is its address ("/blog/" → blog/index.html)."""
    rel = path.lstrip("/")
    if path.endswith("/") or rel == "":
        rel = os.path.join(rel, "index.html")
    target = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        f.write(text)
    return rel


def day(iso):
    return datetime.datetime.fromisoformat(iso)


def long_date(iso):
    d = day(iso)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def shorten(text, limit=170):
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",.;:") + "…"


# ----------------------------------------------------------------------------------------------------------------------
# The frame of every page
# ----------------------------------------------------------------------------------------------------------------------

THEME_BOOT = """<script>
      // The reader's light or dark choice (shared with the home page), applied before the page is drawn.
      try { var t = localStorage.getItem("theme"); if (t) document.documentElement.setAttribute("data-theme", t); } catch (e) {}
    </script>"""

THEME_TOGGLE = """<script>
      (function () {
        var button = document.getElementById("theme-toggle");
        var root = document.documentElement;
        function label(theme) { button.textContent = theme === "dark" ? "☀️ Light Mode" : "🌙 Dark Mode"; }
        label(root.getAttribute("data-theme"));
        button.addEventListener("click", function () {
          var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
          root.setAttribute("data-theme", next);
          try { localStorage.setItem("theme", next); } catch (e) {}
          label(next);
        });
      })();
    </script>"""

ANALYTICS = f"""<script async src="https://www.googletagmanager.com/gtag/js?id={GOOGLE_TAG}"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag() {{ dataLayer.push(arguments); }}
      gtag("js", new Date());
      gtag("config", "{GOOGLE_TAG}");
    </script>"""

MAILERLITE = f"""<!-- MailerLite Universal: the newsletter pop-up -->
    <script>
      (function(w,d,e,u,f,l,n){{w[f]=w[f]||function(){{(w[f].q=w[f].q||[]).push(arguments);}},l=d.createElement(e),l.async=1,l.src=u,
      n=d.getElementsByTagName(e)[0],n.parentNode.insertBefore(l,n);}})(window,document,'script','https://assets.mailerlite.com/js/universal.js','ml');
      ml('account', '{MAILERLITE_ACCOUNT}');
      ml('enablePopups', true);
    </script>"""

HEADER = """<header class="site-header">
      <a class="logo-title" href="/">
        <img src="/apple-touch-icon.png" alt="Brainify Books logo" />
        <span class="logo-text">Brainify Books</span>
      </a>
      <nav aria-label="Main">
        <ul>
          <li><a href="/#premium-books">Books</a></li>
          <li><a href="/#free-books">Free</a></li>
          <li><a href="/blog/"{blog_current}>Blog</a></li>
          <li><a href="/#contact">Contact</a></li>
          <li><button id="theme-toggle" type="button">🌙 Dark Mode</button></li>
        </ul>
      </nav>
    </header>"""

FOOTER = """<footer class="site-footer">
      <div class="social-links">
        <a href="https://www.instagram.com/brainifybooks/" target="_blank" rel="noopener"><img src="/icons/instagram-logo.png" alt="Instagram" width="30" height="30" /></a>
        <a href="https://www.tiktok.com/@brainify_books" target="_blank" rel="noopener"><img src="/icons/tiktok-logo.svg" alt="TikTok" width="30" height="30" /></a>
      </div>
      <p><a href="/blog/about-brainify-books/">About Brainify Books</a></p>
      <p><a href="/sudoku_techniques.html">Sudoku Technique Visualizer</a></p>
      <p><a href="/sudoku.html">Play Sudoku</a></p>
      <p>&copy; 2025-2026 Brainify Books. All rights reserved.</p>
    </footer>

    <div id="cookie-banner" style="display: none">
      <p>To improve your experience, we use cookies. You can change your selection at any time.</p>
      <div class="cookie-actions">
        <button id="cookie-decline" class="cookie-btn cookie-btn-secondary">Reject</button>
        <button id="cookie-accept" class="cookie-btn cookie-btn-primary">Accept</button>
      </div>
    </div>"""


def page(*, path, title, description, body, kind="website", image=None, main_class="", extra_head="", robots=None, blog_current=True):
    """One whole HTML page of the blog. `path` is its address, used for the canonical link."""
    url = SITE + path
    image_url = SITE + image if image else SITE + "/apple-touch-icon.png"
    robots = robots or "index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1"
    return f"""<!doctype html>
<html lang="en" data-theme="light">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{e(title)}</title>
    <meta name="description" content="{e(description)}" />
    <meta name="robots" content="{robots}" />
    <link rel="canonical" href="{e(url)}" />
    <meta name="google-site-verification" content="{GOOGLE_SITE_VERIFICATION}" />

    <meta property="og:type" content="{kind}" />
    <meta property="og:site_name" content="{e(BLOG_TITLE)}" />
    <meta property="og:locale" content="en_US" />
    <meta property="og:title" content="{e(title)}" />
    <meta property="og:description" content="{e(description)}" />
    <meta property="og:url" content="{e(url)}" />
    <meta property="og:image" content="{e(image_url)}" />
    <meta name="twitter:card" content="summary" />
    <meta name="twitter:title" content="{e(title)}" />
    <meta name="twitter:description" content="{e(description)}" />
    <meta name="twitter:image" content="{e(image_url)}" />
    {extra_head}
    <link rel="alternate" type="application/rss+xml" title="{e(BLOG_TITLE)}" href="{SITE}/blog/feed.xml" />
    <link rel="icon" type="image/png" href="/favicon-96x96.png" sizes="96x96" />
    <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
    <link rel="shortcut icon" href="/favicon.ico" />
    <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png" />
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap" rel="stylesheet" />
    <link rel="stylesheet" href="/blog/assets/blog.css" />
    {THEME_BOOT}
    {ANALYTICS}
    {MAILERLITE}
  </head>
  <body>
    {HEADER.format(blog_current=' aria-current="page"' if blog_current else '')}

    <main{f' class="{main_class}"' if main_class else ''}>
{body}
    </main>

    {FOOTER}
    {THEME_TOGGLE}
    <script src="/cookies.js"></script>
  </body>
</html>
"""


# ----------------------------------------------------------------------------------------------------------------------
# The parts of the blog
# ----------------------------------------------------------------------------------------------------------------------

def card(post, heading="h2"):
    image = post["image"] or "/apple-touch-icon.png"
    # An article without a picture of its own shows the logo: whole, not cropped to the card.
    logo = " logo" if image.endswith(("/icon.png", "/apple-touch-icon.png")) else ""
    return f"""        <li class="post-card">
          <a class="thumb{logo}" href="{e(post['path'])}" tabindex="-1" aria-hidden="true"><img src="{e(image)}" alt="" loading="lazy" /></a>
          <div class="body">
            <p class="meta"><time datetime="{post['published'][:10]}">{long_date(post['published'])}</time></p>
            <{heading}><a href="{e(post['path'])}">{e(post['title'])}</a></{heading}>
            <p>{e(shorten(post['description'] or post['excerpt']))}</p>
            <a class="more" href="{e(post['path'])}" aria-label="Read: {e(post['title'])}">Read the article →</a>
          </div>
        </li>"""


def chips(categories, current=None):
    items = "\n".join(
        f'        <li><a href="{e(c["path"])}"{" aria-current=" + chr(34) + "page" + chr(34) if c["slug"] == current else ""}>{e(c["name"])}</a></li>'
        for c in categories)
    return f'      <ul class="chips" aria-label="Topics">\n{items}\n      </ul>'


def listing(*, path, title, heading, intro, posts, categories, current=None):
    cards = "\n".join(card(p) for p in posts)
    crumb = "" if current is None else '      <p class="breadcrumb"><a href="/blog/">Blog</a> / ' + e(heading) + "</p>\n"
    body = f"""{crumb}      <div class="page-head">
        <h1>{e(heading)}</h1>
        <p>{e(intro)}</p>
      </div>
{chips(categories, current)}
      <ul class="post-list">
{cards}
      </ul>"""
    return page(path=path, title=title, description=intro, body=body)


def article(post, content, category_of, others):
    cats = [category_of[s] for s in post["categories"] if s in category_of]
    cat_links = " ".join(f'<a class="chip" href="{e(c["path"])}">{e(c["name"])}</a>' for c in cats)
    crumb_cat = f' / <a href="{e(cats[0]["path"])}">{e(cats[0]["name"])}</a>' if cats else ""
    tool = post["wisdomTool"]
    related = [p for p in others if set(p["categories"]) & set(post["categories"])][:3]
    related_html = ""
    if related:
        related_html = f"""
        <section class="related" aria-labelledby="related-title">
          <h2 id="related-title">Keep reading</h2>
          <ul class="post-list">
{chr(10).join(card(p, 'h3') for p in related)}
          </ul>
        </section>"""
    updated = ""
    if post["modified"][:10] > post["published"][:10]:
        updated = f'<span>Updated <time datetime="{post["modified"][:10]}">{long_date(post["modified"])}</time></span>'
    json_ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": post["title"],
        "description": post["description"],
        "datePublished": post["published"],
        "dateModified": post["modified"],
        "mainEntityOfPage": SITE + post["path"],
        "image": SITE + (post["image"] or "/apple-touch-icon.png"),
        "author": {"@type": "Organization", "name": "Brainify Books", "url": SITE + "/"},
        "publisher": {"@type": "Organization", "name": "Brainify Books", "logo": {"@type": "ImageObject", "url": SITE + "/apple-touch-icon.png"}},
    }, ensure_ascii=False)
    extra_head = "\n    ".join(
        [f'<meta property="article:published_time" content="{post["published"]}" />',
         f'<meta property="article:modified_time" content="{post["modified"]}" />']
        + ([f'<meta property="article:section" content="{e(cats[0]["name"])}" />'] if cats else [])
        + [f'<meta property="article:tag" content="{e(t)}" />' for t in post["tags"]]
        + [f'<script type="application/ld+json">{json_ld}</script>'])
    body = f"""      <article class="post">
        <p class="breadcrumb"><a href="/blog/">Blog</a>{crumb_cat}</p>
        <h1>{e(post['title'])}</h1>
        <p class="post-meta"><time datetime="{post['published'][:10]}">{long_date(post['published'])}</time>{updated}{cat_links}</p>
        <div class="content">
{content}
        </div>

        <aside class="made-with" aria-labelledby="made-with-title">
          <h2 id="made-with-title">How our puzzles are made</h2>
          <p>
            Every Brainify Books puzzle is generated and laid out in
            <a href="{WISDOM_URL}" target="_blank" rel="noopener">Wisdom Effect</a>, the puzzle book generator built by the maker of these books.
            Want a fresh puzzle to practise on? Try its <a href="{e(tool['url'])}" target="_blank" rel="noopener">{e(tool['label'])}</a>.
          </p>
        </aside>
{related_html}
        <a class="back" href="/blog/">← All articles</a>
      </article>"""
    return page(path=post["path"], title=post["seoTitle"], description=post["description"], body=body, kind="article",
                image=post["image"] or None, main_class="narrow", extra_head=extra_head)


def plain_page(info, content):
    body = f"""      <article class="post">
        <p class="breadcrumb"><a href="/blog/">Blog</a></p>
        <h1>{e(info['title'])}</h1>
        <div class="content">
{content}
        </div>

        <aside class="made-with" aria-labelledby="made-with-title">
          <h2 id="made-with-title">How our books are made</h2>
          <p>
            Every Brainify Books title is generated, laid out and prepared for print in
            <a href="{WISDOM_URL}" target="_blank" rel="noopener">Wisdom Effect</a>, the puzzle book generator built by the maker of these books.
            Dreaming of publishing a puzzle book of your own? You can use the same tool.
          </p>
        </aside>

        <a class="back" href="/blog/">← All articles</a>
      </article>"""
    return page(path=info["path"], title=info["seoTitle"], description=info["description"], body=body, main_class="narrow")


def redirect_page(target, label=None):
    """A page that sends the reader on at once (a static host has no server redirects). Not for search engines to keep."""
    t = e(target, quote=True)
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Redirecting…</title>
    <meta name="robots" content="noindex" />
    <link rel="canonical" href="{t}" />
    <meta http-equiv="refresh" content="0; url={t}" />
    <script>location.replace({json.dumps(target)});</script>
  </head>
  <body>
    <p>Redirecting to <a href="{t}">{e(label or target)}</a>…</p>
  </body>
</html>
"""


def sitemap(entries):
    rows = "\n".join(
        f"  <url>\n    <loc>{e(SITE + path)}</loc>" + (f"\n    <lastmod>{lastmod[:10]}</lastmod>" if lastmod else "") + "\n  </url>"
        for path, lastmod in entries)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}\n</urlset>\n'


def feed(posts):
    def rfc822(iso):
        return day(iso).strftime("%a, %d %b %Y %H:%M:%S +0000")
    items = "\n".join(f"""    <item>
      <title>{e(p['title'])}</title>
      <link>{e(SITE + p['path'])}</link>
      <guid isPermaLink="true">{e(SITE + p['path'])}</guid>
      <pubDate>{rfc822(p['published'])}</pubDate>
      <description>{e(p['description'] or p['excerpt'])}</description>
    </item>""" for p in posts)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{e(BLOG_TITLE)}</title>
    <link>{SITE}/blog/</link>
    <description>{e(BLOG_DESCRIPTION)}</description>
    <language>en-US</language>
    <atom:link href="{SITE}/blog/feed.xml" rel="self" type="application/rss+xml" />
{items}
  </channel>
</rss>
"""


NOT_FOUND = """      <div class="page-head">
        <h1>Page not found</h1>
        <p>This address does not exist. The books are on the home page and the articles on the blog.</p>
      </div>
      <ul class="chips">
        <li><a href="/">Home</a></li>
        <li><a href="/blog/">Blog</a></li>
        <li><a href="/sudoku.html">Play Sudoku</a></li>
      </ul>"""


def main():
    posts = sorted(load("posts.json"), key=lambda p: p["published"], reverse=True)
    pages = load("pages.json")
    categories = load("categories.json")
    redirects = load("redirects.json")
    category_of = {c["slug"]: c for c in categories}
    written = []

    os.makedirs(os.path.join(ROOT, "blog", "assets"), exist_ok=True)
    shutil.copyfile(os.path.join(SRC, "blog.css"), os.path.join(ROOT, "blog", "assets", "blog.css"))

    def body_of(slug):
        with open(os.path.join(SRC, "content", slug + ".html"), encoding="utf-8") as f:
            return f.read().rstrip()

    written.append(write("/blog/", listing(path="/blog/", title=BLOG_TITLE, heading=BLOG_TITLE, intro=BLOG_DESCRIPTION, posts=posts, categories=categories)))
    for c in categories:
        own = [p for p in posts if c["slug"] in p["categories"]]
        written.append(write(c["path"], listing(path=c["path"], title=c["seoTitle"], heading=c["name"], intro=c["description"] or BLOG_DESCRIPTION,
                                                 posts=own, categories=categories, current=c["slug"])))
    for post in posts:
        others = [p for p in posts if p["slug"] != post["slug"]]
        written.append(write(post["path"], article(post, body_of(post["slug"]), category_of, others)))
    for info in pages:
        written.append(write(info["path"], plain_page(info, body_of(info["slug"]))))

    # The addresses WordPress also answered and the static blog does not have: each sends the reader to the blog.
    internal = {"/blog/page/2/": "/blog/", "/blog/feed/": "/blog/feed.xml", "/blog/nezarazene/": "/blog/",
                "/blog/author/brainifybooks/": "/blog/about-brainify-books/", "/blog/tag/": "/blog/"}
    for post in posts:
        year, month = post["path"].split("/")[2:4]
        internal[f"/blog/{year}/"] = "/blog/"
        internal[f"/blog/{year}/{month}/"] = "/blog/"
    for tag in load("tags.json") if os.path.exists(os.path.join(SRC, "tags.json")) else []:
        internal[f"/blog/tag/{tag}/"] = "/blog/"
    for path, target in internal.items():
        written.append(write(path, redirect_page(SITE + target)))

    # The addresses printed in the books (QR codes) and their targets.
    for r in redirects:
        written.append(write(r["path"], redirect_page(r["target"], r["book"])))

    blog_entries = [("/blog/", posts[0]["modified"])] + [(p["path"], p["modified"]) for p in posts] \
        + [(i["path"], i["modified"]) for i in pages] + [(c["path"], None) for c in categories]
    blog_map = sitemap(blog_entries)
    # WordPress (SEOPress) served its sitemap at /blog/sitemaps.xml, with /blog/sitemap.xml and /blog/wp-sitemap.xml leading to it.
    for name in ("sitemaps.xml", "sitemap.xml", "wp-sitemap.xml"):
        written.append(write("/blog/" + name, blog_map))
    written.append(write("/sitemap.xml", sitemap([("/", None), ("/sudoku_techniques.html", None), ("/sudoku.html", None)] + blog_entries)))
    written.append(write("/blog/feed.xml", feed(posts)))
    written.append(write("/robots.txt", f"User-agent: *\nDisallow: /arc/\nDisallow: /blog_src/\nDisallow: /tools/\n\nSitemap: {SITE}/sitemap.xml\n"))
    written.append(write("/404.html", page(path="/404.html", title="Page not found | Brainify Books", description="This address does not exist.",
                                           body=NOT_FOUND, robots="noindex", blog_current=False)))
    # GitHub Pages: serve the files as they are (no Jekyll).
    written.append(write("/.nojekyll", ""))

    print(f"articles {len(posts)} | categories {len(categories)} | pages {len(pages)} | book addresses {len(redirects)} | "
          f"other redirects {len(internal)} | files written {len(written)}")


if __name__ == "__main__":
    main()
