# iQrix Solutions: company website

The public website of **iQrix Solutions**, presenting our products:
RestoZen, ZentoPOS, PHA, Al-Shifa and HMS.

It is a **static, SEO-friendly HTML site** with no build step and no framework. It is
structured so it can later move to a dynamic (server-rendered) site.

## Structure

```
index.html                 Home
preview.bat                Double-click to preview locally (Windows)
solutions/index.html       All solutions          -> /solutions/
solutions/<product>/       One page per product   -> /solutions/restozen/, /zentopos/, /pha/, /al-shifa/, /hms/
about/index.html           About                  -> /about/
contact/index.html         Contact + demo form    -> /contact/
404.html                   Not-found page
partials/header.html       Shared header (single source)
partials/footer.html       Shared footer (single source)
assets/css/style.css       All styles (design tokens in :root)
assets/js/main.js          Menu, dropdown, reveal animation, contact form
assets/img/                Logo and images
tools/build.py             Syncs partials into pages and regenerates sitemap.xml
tools/responsive_check.py  Playwright responsive / functional test
tools/package.py           Builds the production zip in dist/
robots.txt, sitemap.xml, site.webmanifest
```

Folder-style URLs (`/solutions/hms/`) are clean and map directly to routes in a
future dynamic version.

## Editing the header or footer

Every page contains the full header and footer, so crawlers see them without
JavaScript. Edit only the files in `partials/`, then run:

```bash
python tools/build.py
```

The script copies the partials into every page between the
`<!-- @include header -->` / `<!-- @end header -->` markers. It also marks the
active menu item and rewrites `sitemap.xml`.

## Adding a page

1. Copy an existing page (e.g. `about/index.html`) to `new-page/index.html`.
2. Update `<title>`, `meta description`, `canonical`, Open Graph tags, JSON-LD and the content.
3. Run `python tools/build.py`. The new page is added to `sitemap.xml`.

## Run locally

**Windows: double-click `preview.bat`.** It starts a local server and opens http://localhost:8000.

Opening `index.html` directly (`file:///...`) will **not** work. Pages use root-relative paths
(`/assets/...`, `/solutions/...`), which is correct for the live server but not for files on disk. Or run:

```bash
python -m http.server 8000
# open http://localhost:8000
```

## Responsive test (Playwright)

`tools/responsive_check.py` opens every page at 8 screen widths (320 to 1920 px) in Chrome
and checks for sideways scrolling, off-screen elements, broken links and assets, console
errors, the mobile menu, the desktop dropdown, the contact form and SEO tags.

```bash
pip install playwright
python -m http.server 8765                       # terminal 1, in this folder
python tools/responsive_check.py http://127.0.0.1:8765 screenshots   # terminal 2
```

## SEO checklist (already in place)

- Unique `<title>`, meta description and canonical URL per page
- Open Graph / Twitter tags
- JSON-LD: Organization, WebSite, FAQPage, SoftwareApplication, BreadcrumbList, ContactPage
- Semantic HTML, one `<h1>` per page, breadcrumbs, alt text, skip link
- `sitemap.xml` and `robots.txt`
- No JavaScript needed to read any content

## Before going live

- [x] Domain: `https://iqrix.com` (to change it, edit `SITE_URL` in `tools/build.py`, then replace it across all pages and `robots.txt`)
- [x] Phone: +880 1540355519
- [ ] Confirm email `info@iqrix.com` and the office address
- [ ] Social profile links in `partials/footer.html` (currently `#`)
- [ ] Add product screenshots to `assets/img/`
- [ ] Configure the web server to serve `404.html` for missing pages (see below)

## Production zip

```bash
python tools/package.py
```

This creates `dist/iqrix-website-<date>.zip` with only the public files (pages, assets,
robots.txt, sitemap.xml, site.webmanifest) plus an Apache `.htaccess`. The `.htaccess` sets up
HTTPS redirect, `www` to bare domain, the 404 page, gzip, caching and security headers.
Upload and extract its contents into the web root (e.g. `public_html/`).

## Deployment (nginx example)

```nginx
server {
    server_name iqrix.com www.iqrix.com;
    root /var/www/iqrix-website;
    index index.html;
    error_page 404 /404.html;
    location / { try_files $uri $uri/ =404; }
    location ~ ^/(partials|tools)/ { deny all; }
    location ~* \.(css|js|jpg|jpeg|png|svg|webp|woff2)$ { expires 30d; add_header Cache-Control "public"; }
}
```

## Moving to a dynamic site later

- `partials/header.html` and `partials/footer.html` become layout templates
  (Thymeleaf fragments for Spring Boot, or Blade/Twig/Jinja includes).
- The contact form posts to `mailto:` today. Point its `action` at an API
  endpoint (e.g. `POST /api/contact`) and remove `data-mailto` (see `assets/js/main.js`).
- Product data can move into a database or CMS; each product page already follows one template.
