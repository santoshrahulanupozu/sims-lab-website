#!/usr/bin/env python3
"""
Static site generator for the lab website.

No third-party dependencies - plain Python 3.8+.

    python build.py            # build into ./_site
    python build.py --serve    # build, then serve ./_site on http://localhost:8000

Content lives in ./content/*.json, layout in ./templates/base.html,
styling in ./assets. Nothing in ./_site should ever be edited by hand.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
TEMPLATES = ROOT / "templates"
ASSETS = ROOT / "assets"
OUT = ROOT / "_site"


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------

def load(name: str):
    path = CONTENT / f"{name}.json"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def e(text) -> str:
    """Escape a value for use in HTML text or an attribute."""
    return html.escape(str(text if text is not None else ""), quote=True)


def maybe(value, fmt: str) -> str:
    """Render `fmt` (containing a {v} placeholder) with the escaped value.

    Returns an empty string when the value is missing, so optional bits of
    markup can be dropped in without nested conditionals.
    """
    return fmt.format(v=e(value)) if value else ""


LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
EM_RE = re.compile(r"(?<!\*)\*([^*]+)\*(?!\*)")


def rich(text) -> str:
    """Escape text, then allow a tiny subset of Markdown: links, bold, italics."""
    out = e(text)
    out = LINK_RE.sub(
        lambda m: f'<a href="{m.group(2)}" rel="noopener">{m.group(1)}</a>', out
    )
    out = BOLD_RE.sub(r"<strong>\1</strong>", out)
    out = EM_RE.sub(r"<em>\1</em>", out)
    return out


def paragraphs(value) -> str:
    """A string or list of strings becomes a run of <p> elements."""
    if not value:
        return ""
    items = value if isinstance(value, list) else [value]
    return "\n".join(f"<p>{rich(p)}</p>" for p in items if str(p).strip())


def tag(name: str, inner: str, **attrs) -> str:
    bits = "".join(
        f' {k.rstrip("_").replace("_", "-")}="{e(v)}"'
        for k, v in attrs.items()
        if v not in (None, "", False)
    )
    return f"<{name}{bits}>{inner}</{name}>"


def section(title: str, body: str, *, id_: str = "", cls: str = "") -> str:
    if not body:
        return ""
    heading = f"<h2>{e(title)}</h2>" if title else ""
    return (
        f'<section class="section {e(cls)}"'
        + maybe(id_, ' id="{v}"')
        + f">{heading}{body}</section>"
    )


def img(src, alt, cls="", fallback_initials="") -> str:
    """An <img>, or a lettered placeholder circle when no photo is supplied."""
    if src:
        return (
            f'<img class="{e(cls)}" src="{e(src)}" alt="{e(alt)}" loading="lazy">'
        )
    initials = e(fallback_initials or "".join(w[0] for w in str(alt).split()[:2]).upper())
    return f'<div class="{e(cls)} avatar-placeholder" aria-hidden="true">{initials}</div>'


# --------------------------------------------------------------------------
# page renderers
# --------------------------------------------------------------------------

def _topic(h) -> str:
    """One research topic on the home page: a heading and a line about it."""
    return (
        '<div class="topic">'
        + f'<h3>{e(h.get("title"))}</h3>'
        + f'<p>{rich(h.get("text"))}</p>'
        + maybe(h.get("url"), '<a class="more" href="{v}">Read more</a>')
        + "</div>"
    )


def render_home(site) -> str:
    home = load("home")
    news = load("news").get("items", [])
    parts = []

    hero = home.get("hero", {})
    bg = hero.get("image", "")
    buttons = "".join(
        f'<a class="button{"" if i == 0 else " ghost-light"}" href="{e(b.get("url", "#about"))}">'
        f'{e(b.get("label"))}</a>'
        for i, b in enumerate(hero.get("buttons", []))
    )
    # The backdrop is a real image element rather than a CSS background: a
    # relative path then resolves against the page, which is what the
    # content files are written against, and the browser can prioritise it.
    parts.append(
        '<header class="hero">'
        + maybe(bg, '<img class="hero-bg" src="{v}" alt="" fetchpriority="high">')
        + '<div class="hero-inner">'
        + maybe(hero.get("logo"), '<img class="hero-logo" src="{v}" alt="Georgia Tech">')
        + maybe(hero.get("eyebrow"), '<p class="hero-eyebrow">{v}</p>')
        + f'<h1 class="hero-title">{e(hero.get("title", site.get("lab_name", "")))}</h1>'
        + maybe(hero.get("tagline"), '<p class="hero-tagline">{v}</p>')
        + (f'<p class="hero-actions">{buttons}</p>' if buttons else "")
        + "</div></header>"
    )

    # About, optionally beside a portrait of the PI.
    about_body = paragraphs(home.get("about"))
    portrait = home.get("about_portrait", {})
    if portrait.get("image"):
        about_body = (
            f'<div class="about-split"><div class="about-text">{about_body}'
            + maybe(portrait.get("link_url"), '<a class="more" href="{v}">')
            + e(portrait.get("link_label", ""))
            + ("</a>" if portrait.get("link_url") else "")
            + "</div><figure class='about-portrait'>"
            + img(portrait.get("image"), portrait.get("name", ""))
            + "<figcaption>"
            + maybe(portrait.get("name"), "<strong>{v}</strong>")
            + maybe(portrait.get("role"), "<span>{v}</span>")
            + "</figcaption></figure></div>"
        )
    parts.append(section(home.get("about_title", "About the lab"), about_body, id_="about"))

    highlights = home.get("highlights", [])
    if highlights:
        topics = "".join(_topic(h) for h in highlights)
        parts.append(
            section(
                home.get("highlights_title", "Research at a glance"),
                f'<div class="topics">{topics}</div>',
            )
        )

    if news:
        recent = "".join(
            f'<li><time>{e(n.get("date"))}</time><p>{rich(n.get("text"))}</p></li>'
            for n in news[: home.get("news_count", 4)]
        )
        parts.append(
            section(
                "Lab news",
                f'<ul class="news-list">{recent}</ul>'
                '<a class="more" href="news.html">All news &rarr;</a>',
            )
        )

    # Institutional affiliation strip.
    aff = home.get("affiliation", {})
    if aff.get("logo"):
        parts.append(
            '<section class="affiliation"><div class="affiliation-inner">'
            + maybe(aff.get("url"), '<a href="{v}">')
            + f'<img class="affiliation-logo" src="{e(aff.get("logo"))}" alt="{e(aff.get("alt", "Georgia Tech"))}">'
            + ("</a>" if aff.get("url") else "")
            + maybe(aff.get("text"), "<p>{v}</p>")
            + "</div></section>"
        )

    return "".join(parts)


def _member_card(m) -> str:
    """One person: the photograph on the left, everything else beside it.

    Interests and degrees are plain bulleted lists rather than anything
    styled, which is how the reference site sets them out.
    """
    details = "".join(f"<li>{rich(d)}</li>" for d in m.get("details", []))
    links = "".join(
        f'<a href="{e(l.get("url"))}" rel="noopener">{e(l.get("label"))}</a>'
        for l in m.get("links", [])
    )
    email = (
        f'<p class="member-email"><a href="mailto:{e(m.get("email"))}">{e(m.get("email"))}</a></p>'
        if m.get("email")
        else ""
    )
    interests = m.get("interests", [])
    if interests:
        topics = '<ul class="member-interests">' + "".join(
            f"<li>{rich(i)}</li>" for i in interests
        ) + "</ul>"
    else:
        topics = maybe(m.get("focus"), '<p class="member-focus">{v}</p>')
    project = maybe(m.get("project"), '<p class="member-project">{v}</p>')
    return f"""
<article class="member">
  {img(m.get('photo'), m.get('name', ''), cls='member-photo')}
  <div class="member-body">
    <h3>{e(m.get('name'))}</h3>
    <p class="member-role">{e(m.get('role'))}</p>
    {email}
    {project}
    {topics}
    <ul class="member-details">{details}</ul>
    {f'<p class="member-links">{links}</p>' if links else ''}
  </div>
</article>"""


def render_members(site) -> str:
    data = load("members")
    out = [page_header(data.get("title", "Members"), data.get("intro"))]
    for group in data.get("groups", []):
        people = group.get("people", [])
        if not people:
            continue
        cards = "".join(_member_card(m) for m in people)
        # Everyone is listed the same way, one person to a row.
        out.append(section(group.get("name", ""), f'<div class="members">{cards}</div>'))
    honors = data.get("honors", [])
    if honors:
        # A plain bulleted list, matching the recognition list on the Teaching
        # page, with the year in brackets after the award.
        rows = "".join(
            "<li>" + rich(h.get("text")) + maybe(h.get("year"), " ({v})") + "</li>"
            for h in honors
        )
        out.append(
            section(
                data.get("honors_title", "Honors and awards"),
                f'<ul class="awards">{rows}</ul>',
            )
        )

    alumni = data.get("alumni", [])
    if alumni:
        rows = "".join(
            f"<tr><td>{e(a.get('name'))}</td><td>{e(a.get('role'))}</td>"
            f"<td>{e(a.get('years'))}</td><td>{rich(a.get('now', ''))}</td></tr>"
            for a in alumni
        )
        out.append(
            section(
                data.get("alumni_title", "Alumni"),
                '<div class="table-wrap"><table class="table"><thead><tr>'
                "<th>Name</th><th>Role in the lab</th><th>Years</th><th>Currently</th>"
                f"</tr></thead><tbody>{rows}</tbody></table></div>",
            )
        )
    return "".join(out)


def render_research(site) -> str:
    data = load("research")
    out = [page_header(data.get("title", "Research"), data.get("intro"))]
    for i, area in enumerate(data.get("areas", [])):
        body = paragraphs(area.get("body"))
        bullets = "".join(f"<li>{rich(b)}</li>" for b in area.get("points", []))
        if bullets:
            body += f"<ul>{bullets}</ul>"
        out.append(
            f'<section class="section research-area" id="{e(area.get("id", f"area-{i+1}"))}">'
            f'<h2>{e(area.get("title"))}</h2>{body}</section>'
        )
    funding = data.get("funding", [])
    if funding:
        # A project without a sponsor or dates gets no byline line at all,
        # rather than an empty one that opens a gap above the description.
        def _row(f) -> str:
            byline = " &middot; ".join(
                e(f.get(k)) for k in ("sponsor", "years") if f.get(k)
            )
            return (
                f'<li><strong>{e(f.get("title"))}</strong>'
                + (f"<span>{byline}</span>" if byline else "")
                + (f'<p>{rich(f.get("role", ""))}</p>' if f.get("role") else "")
                + "</li>"
            )

        rows = "".join(_row(f) for f in funding)
        out.append(section(data.get("funding_title", "Funding"), f'<ul class="funding">{rows}</ul>'))
    return "".join(out)


def _instrument(item) -> str:
    """One instrument: the photograph beside its name and what it does."""
    name = e(item.get("name"))
    if item.get("url"):
        name = f'<a href="{e(item["url"])}" rel="noopener">{name}</a>'
    return (
        '<article class="instrument">'
        + (
            img(item.get("image"), item.get("name", ""), cls="instrument-photo")
            if item.get("image")
            else ""
        )
        + '<div class="instrument-body">'
        + f"<h3>{name}</h3>"
        + maybe(item.get("model"), '<p class="muted">{v}</p>')
        + f'<p>{rich(item.get("description"))}</p>'
        + "</div></article>"
    )


def render_equipment(site) -> str:
    """The facilities the lab works in, and the instruments inside them."""
    data = load("equipment")
    out = [page_header(data.get("title", "Equipment"), data.get("intro"))]
    for f in data.get("facilities", []):
        name = e(f.get("name"))
        if f.get("url"):
            name = f'<a href="{e(f["url"])}" rel="noopener">{name}</a>'
        body = [
            f'<p class="facility-org">{e(f.get("org"))}</p>' if f.get("org") else "",
            paragraphs(f.get("description")),
        ]
        items = f.get("items", [])
        if items:
            body.append(
                '<div class="instruments">'
                + "".join(_instrument(i) for i in items)
                + "</div>"
            )
        out.append(
            '<section class="section facility">'
            + f"<h2>{name}</h2>"
            + "".join(body)
            + "</section>"
        )
    return "".join(out)


def _pub_entry(p) -> str:
    authors = rich(p.get("authors", ""))
    title = e(p.get("title", ""))
    if p.get("url"):
        title = f'<a href="{e(p["url"])}" rel="noopener">{title}</a>'
    venue = f'<em>{e(p.get("venue"))}</em>' if p.get("venue") else ""
    extra = ", ".join(
        x for x in [p.get("volume"), p.get("pages"), str(p.get("year") or "")] if x
    )
    doi = (
        f' <a class="doi" href="https://doi.org/{e(p["doi"])}" rel="noopener">doi:{e(p["doi"])}</a>'
        if p.get("doi")
        else ""
    )
    badges = "".join(f'<span class="badge">{e(b)}</span>' for b in p.get("badges", []))
    return (
        f'<li class="pub"><p class="pub-title">{title}</p>'
        f'<p class="pub-meta">{authors}</p>'
        f'<p class="pub-venue">{venue}{", " + e(extra) if venue and extra else e(extra)}{doi}</p>'
        f"{badges}</li>"
    )


def render_publications(site) -> str:
    data = load("publications")
    out = [page_header(data.get("title", "Publications"), data.get("intro"))]
    links = data.get("profile_links", [])
    if links:
        # Inside a section, so the buttons line up with the content column
        # instead of sitting against the left edge of the window.
        out.append(
            '<section class="section"><p class="profile-links">'
            + "".join(
                f'<a class="button ghost" href="{e(l.get("url"))}" rel="noopener">{e(l.get("label"))}</a>'
                for l in links
            )
            + "</p></section>"
        )

    items = data.get("items", [])
    by_year: dict = {}
    for p in items:
        by_year.setdefault(str(p.get("year", "Other")), []).append(p)
    for year in sorted(by_year, reverse=True):
        entries = "".join(_pub_entry(p) for p in by_year[year])
        out.append(section(year, f'<ol class="pub-list">{entries}</ol>', cls="pub-year"))
    if not items:
        out.append('<section class="section"><p class="muted">Publication list coming soon.</p></section>')
    return "".join(out)


def _course(c) -> str:
    """One course: its number and title, the term, and a short description."""
    term = maybe(c.get("term"), " ({v})")
    return (
        '<div class="course">'
        + f'<h3>{e(c.get("code"))} {e(c.get("name"))}{term}</h3>'
        + paragraphs(c.get("description"))
        + maybe(c.get("url"), '<a class="more" href="{v}">Course page</a>')
        + "</div>"
    )


def render_teaching(site) -> str:
    data = load("teaching")
    out = [page_header(data.get("title", "Teaching"), data.get("intro"))]

    # The philosophy sets up the courses, so it comes before them and is set
    # in smaller type than the body text.
    philosophy = paragraphs(data.get("philosophy"))
    if philosophy:
        out.append(
            section(
                data.get("philosophy_title", ""),
                f'<div class="philosophy">{philosophy}</div>',
            )
        )

    for term in data.get("terms", []):
        listing = "".join(_course(c) for c in term.get("courses", []))
        if listing:
            out.append(section(term.get("name", ""), f'<div class="courses">{listing}</div>'))

    # Flat list, for when courses are not grouped by term. Each heading
    # carries its own term in brackets instead.
    flat = "".join(_course(c) for c in data.get("courses", []))
    if flat:
        out.append(section(data.get("courses_title", ""), f'<div class="courses">{flat}</div>'))

    return "".join(out)


def render_news(site) -> str:
    data = load("news")
    out = [page_header(data.get("title", "News"), data.get("intro"))]
    by_year: dict = {}
    for n in data.get("items", []):
        by_year.setdefault(str(n.get("date", ""))[:4] or "Earlier", []).append(n)
    for year in sorted(by_year, reverse=True):
        entries = "".join(
            f'<li><time>{e(n.get("date"))}</time><p>{rich(n.get("text"))}</p></li>'
            for n in by_year[year]
        )
        out.append(section(year, f'<ul class="news-list">{entries}</ul>'))
    return "".join(out)


def render_join(site) -> str:
    data = load("join")
    out = [page_header(data.get("title", "Join us"), data.get("intro"))]
    for block in data.get("openings", []):
        body = paragraphs(block.get("body"))
        bullets = "".join(f"<li>{rich(b)}</li>" for b in block.get("points", []))
        if bullets:
            body += f"<ul>{bullets}</ul>"
        out.append(section(block.get("title", ""), body))
    if data.get("how_to_apply"):
        out.append(section("How to apply", paragraphs(data.get("how_to_apply"))))
    return "".join(out)


def render_contact(site) -> str:
    data = load("contact")
    out = [page_header(data.get("title", "Contact"), data.get("intro"))]
    rows = "".join(
        f'<div class="contact-item"><span class="contact-label">{e(c.get("label"))}</span>'
        f'<span class="contact-value">{rich(c.get("value"))}</span></div>'
        for c in data.get("details", [])
    )
    map_embed = (
        f'<div class="map"><iframe title="Lab location" src="{e(data["map_embed"])}" '
        f'loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe></div>'
        if data.get("map_embed")
        else ""
    )
    out.append(f'<section class="section contact-grid"><div class="contact-list">{rows}</div>{map_embed}</section>')
    return "".join(out)


def page_header(title, intro=None) -> str:
    return (
        f'<header class="page-header"><h1>{e(title)}</h1>'
        + (f'<div class="lede">{paragraphs(intro)}</div>' if intro else "")
        + "</header>"
    )


PAGES = [
    ("index.html", "Home", render_home),
    ("members.html", "Members", render_members),
    ("research.html", "Research", render_research),
    ("equipment.html", "Facilities", render_equipment),
    ("publications.html", "Publications", render_publications),
    ("teaching.html", "Teaching", render_teaching),
    ("news.html", "News", render_news),
    ("join.html", "Join us", render_join),
    ("contact.html", "Contact", render_contact),
]


# --------------------------------------------------------------------------
# build
# --------------------------------------------------------------------------

ACTIVE = ' class="active" aria-current="page"'


def nav_html(site, current: str) -> str:
    return "".join(
        f'<a href="{e(f)}"{ACTIVE if f == current else ""}>{e(label)}</a>'
        for f, label, _ in PAGES
        if f not in site.get("hidden_pages", [])
    )


def build() -> None:
    site = load("site")
    base = (TEMPLATES / "base.html").read_text(encoding="utf-8")

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copytree(ASSETS, OUT / "assets")
    if (ROOT / "CNAME").exists():
        shutil.copy(ROOT / "CNAME", OUT / "CNAME")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")

    footer_links = "".join(
        f'<a href="{e(l.get("url"))}" rel="noopener">{e(l.get("label"))}</a>'
        for l in site.get("footer_links", [])
    )

    hidden = site.get("hidden_pages", [])
    for filename, label, renderer in PAGES:
        # A hidden page is left out of the navigation and not published at
        # all, so no stale URL stays reachable. Its content file is kept, so
        # removing the name from hidden_pages brings the page straight back.
        if filename in hidden:
            print(f"  skipped {filename} (listed in hidden_pages)")
            continue
        body = renderer(site)
        title = (
            site.get("lab_name", "Lab")
            if filename == "index.html"
            else f"{label} | {site.get('lab_name', 'Lab')}"
        )
        page = (
            base.replace("{{title}}", e(title))
            .replace("{{description}}", e(site.get("description", "")))
            # While "noindex" is set in site.json the pages ask search
            # engines to skip them, so a preview is not found before the
            # site is meant to be public. Remove the key to be listed.
            .replace(
                "{{noindex}}",
                '\n<meta name="robots" content="noindex, nofollow">'
                if site.get("noindex")
                else "",
            )
            .replace("{{site_name}}", e(site.get("lab_name", "")))
            .replace("{{short_name}}", e(site.get("short_name", site.get("lab_name", ""))))
            .replace("{{institution}}", e(site.get("institution", "")))
            .replace("{{accent}}", e(site.get("accent_color", "#9e1b32")))
            .replace("{{nav}}", nav_html(site, filename))
            .replace("{{body}}", body)
            .replace("{{footer_links}}", footer_links)
            .replace("{{year}}", str(site.get("copyright_year", 2026)))
            .replace("{{body_class}}", "home" if filename == "index.html" else "inner")
        )
        (OUT / filename).write_text(page, encoding="utf-8")
        print(f"  built {filename}")

    print(f"\nSite written to {OUT}")


def serve(port: int = 8000) -> None:
    import functools
    import http.server
    import socketserver

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
    with socketserver.TCPServer(("", port), handler) as httpd:
        print(f"Serving {OUT} at http://localhost:{port}  (Ctrl+C to stop)")
        httpd.serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build the lab website.")
    ap.add_argument("--serve", action="store_true", help="serve the site after building")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()

    build()
    if args.serve:
        try:
            serve(args.port)
        except KeyboardInterrupt:
            sys.exit(0)
