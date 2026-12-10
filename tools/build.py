#!/usr/bin/env python3
"""
Sync the shared header/footer into every page and regenerate sitemap.xml.

The site is plain static HTML so every page ships its full header and footer
(best for SEO: no client-side includes). The single source for those blocks
is partials/header.html and partials/footer.html. Edit a partial, then run:

    python tools/build.py

Each page marks where the partials go:

    <!-- @include header --> ... <!-- @end header -->
    <!-- @include footer --> ... <!-- @end footer -->

When the site moves to a server-side framework, the partials become its
layout templates (e.g. Thymeleaf fragments, Blade/Twig/Jinja includes).
"""
from __future__ import annotations

import datetime as _dt
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = "https://iqrix.com"  # change here, then re-run, if the domain differs
PARTIALS = ("header", "footer")
SKIP_DIRS = {"partials", "tools", ".git", "node_modules"}

# Sitemap priority per URL; anything not listed gets 0.6.
PRIORITY = {"/": "1.0", "/solutions/": "0.9", "/contact/": "0.8", "/about/": "0.7"}


def pages() -> list[Path]:
    out = []
    for p in sorted(ROOT.rglob("*.html")):
        rel = p.relative_to(ROOT)
        if rel.parts[0] in SKIP_DIRS:
            continue
        out.append(p)
    return out


def url_for(page: Path) -> str:
    rel = page.relative_to(ROOT).as_posix()
    if rel == "index.html":
        return "/"
    if rel.endswith("/index.html"):
        return "/" + rel[: -len("index.html")]
    return "/" + rel


def mark_active(header: str, url: str) -> str:
    # Exact match on top-level nav links and dropdown items (not the logo link).
    header = header.replace(
        f'<a class="nav__link" href="{url}">', f'<a class="nav__link" href="{url}" aria-current="page">', 1
    )
    header = header.replace(f'<a href="{url}">', f'<a href="{url}" aria-current="page">', 1)
    if url.startswith("/solutions/"):
        header = header.replace('<button class="nav__link"', '<button class="nav__link is-active"', 1)
    return header


def sync(page: Path, partials: dict[str, str]) -> bool:
    html = page.read_text(encoding="utf-8")
    original = html
    url = url_for(page)
    for name, body in partials.items():
        if name == "header":
            body = mark_active(body, url)
        pattern = re.compile(
            rf"(<!-- @include {name} -->)(.*?)(<!-- @end {name} -->)", re.DOTALL
        )
        if not pattern.search(html):
            print(f"  ! {page.relative_to(ROOT)}: no '{name}' marker, skipped")
            continue
        html = pattern.sub(lambda m: f"{m.group(1)}\n{body.rstrip()}\n{m.group(3)}", html)
    if html != original:
        page.write_text(html, encoding="utf-8", newline="\n")
        return True
    return False


def write_sitemap(all_pages: list[Path]) -> None:
    today = _dt.date.today().isoformat()
    rows = []
    for p in all_pages:
        url = url_for(p)
        if url == "/404.html":
            continue
        prio = PRIORITY.get(url, "0.8" if url.startswith("/solutions/") else "0.6")
        rows.append(
            f"  <url>\n    <loc>{SITE_URL}{url}</loc>\n    <lastmod>{today}</lastmod>\n"
            f"    <priority>{prio}</priority>\n  </url>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(rows)
        + "\n</urlset>\n"
    )
    (ROOT / "sitemap.xml").write_text(xml, encoding="utf-8", newline="\n")


def main() -> None:
    partials = {n: (ROOT / "partials" / f"{n}.html").read_text(encoding="utf-8") for n in PARTIALS}
    all_pages = pages()
    changed = [p for p in all_pages if sync(p, partials)]
    write_sitemap(all_pages)
    print(f"{len(all_pages)} pages checked, {len(changed)} updated, sitemap.xml written.")


if __name__ == "__main__":
    main()
