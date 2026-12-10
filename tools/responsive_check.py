"""Responsive + functional check of the iQrix site with Playwright (uses installed Chrome).

Usage:
    pip install playwright
    python -m http.server 8765          # in the site folder, separate terminal
    python tools/responsive_check.py http://127.0.0.1:8765 screenshots

Checks 10 pages at 8 widths (320-1920px): horizontal scroll, off-screen elements,
h1 count, images, tiny text, tap targets, failed requests, console errors,
mobile menu, desktop dropdown, internal links, contact form and SEO head tags.
"""
import sys, json, re
from pathlib import Path
from urllib.parse import urljoin, urlparse
from playwright.sync_api import sync_playwright

BASE = sys.argv[1]           # e.g. http://127.0.0.1:8765
OUT = Path(sys.argv[2])      # screenshot dir
OUT.mkdir(exist_ok=True)

PAGES = ["/", "/solutions/", "/solutions/restozen/", "/solutions/zentopos/", "/solutions/pha/",
         "/solutions/al-shifa/", "/solutions/hms/", "/about/", "/contact/", "/404.html"]
VIEWPORTS = [(320, 640), (375, 812), (414, 896), (768, 1024), (1024, 768), (1280, 800), (1440, 900), (1920, 1080)]
SHOTS = {"/", "/solutions/hms/", "/contact/", "/about/"}

# JS: find elements that stick out past the viewport's right edge (ignoring the
# intentionally off-canvas closed mobile nav and anything clipped by an ancestor).
OVERFLOW_JS = """
() => {
  const vw = document.documentElement.clientWidth;
  const doc = { scrollW: document.documentElement.scrollWidth, bodyScrollW: document.body.scrollWidth, vw };
  const bad = [];
  for (const el of document.querySelectorAll('body *')) {
    if (el.classList.contains('skip-link')) continue;
    if (el.closest('.nav:not(.is-open)') && getComputedStyle(el.closest('.nav')).visibility === 'hidden') continue;
    if (el.closest('.dropdown') && getComputedStyle(el.closest('.dropdown')).visibility === 'hidden') continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    if (r.right > vw + 1 || r.left < -1) {
      // skip if an ancestor clips it
      let p = el.parentElement, clipped = false;
      while (p && p !== document.body) {
        const ov = getComputedStyle(p).overflowX;
        if (ov === 'hidden' || ov === 'clip' || ov === 'auto' || ov === 'scroll') {
          const pr = p.getBoundingClientRect();
          if (pr.right <= vw + 1 && pr.left >= -1) { clipped = true; break; }
        }
        p = p.parentElement;
      }
      if (!clipped) bad.push((el.className && typeof el.className === 'string' ? el.tagName.toLowerCase() + '.' + el.className.split(' ').join('.') : el.tagName.toLowerCase()) + ` [${Math.round(r.left)}..${Math.round(r.right)}]`);
    }
  }
  // tiny text check
  let tiny = 0;
  for (const el of document.querySelectorAll('p, li, a, span, label, small, button')) {
    if (!el.childNodes.length || !el.innerText || !el.innerText.trim()) continue;
    if (el.closest('.mock')) continue; // decorative illustration
    const fs = parseFloat(getComputedStyle(el).fontSize);
    if (fs < 11.5) tiny++;
  }
  // tap targets on small screens
  const smallTaps = [];
  if (vw < 768) {
    for (const a of document.querySelectorAll('a, button, input, select, textarea')) {
      const s = getComputedStyle(a);
      if (s.visibility === 'hidden' || s.display === 'none') continue;
      if (a.closest('.nav:not(.is-open)') || a.closest('.breadcrumb') || a.closest('p') || a.closest('.site-footer li') || a.classList.contains('skip-link')) continue;
      const r = a.getBoundingClientRect();
      if (r.width && r.height && (r.height < 32 || r.width < 32)) smallTaps.push(a.tagName.toLowerCase() + '.' + a.className + ` ${Math.round(r.width)}x${Math.round(r.height)}`);
    }
  }
  return { doc, bad: [...new Set(bad)].slice(0, 15), tiny, smallTaps: smallTaps.slice(0, 10),
           h1: document.querySelectorAll('h1').length,
           imgsNoAlt: [...document.querySelectorAll('img')].filter(i => !i.hasAttribute('alt')).length,
           brokenImgs: [...document.querySelectorAll('img')].filter(i => i.complete && i.naturalWidth === 0).length };
}
"""

issues, summary = [], []

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)

    # ---------- 1. layout at every viewport ----------
    for w, h in VIEWPORTS:
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=w < 768, has_touch=w < 768)
        page = ctx.new_page()
        console_errors, failed = [], []
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: console_errors.append(str(e)))
        page.on("response", lambda r: failed.append(f"{r.status} {r.url}") if r.status >= 400 and not r.url.endswith("/404-test") else None)
        page.on("requestfailed", lambda r: failed.append(f"FAILED {r.url}"))
        for path in PAGES:
            console_errors.clear(); failed.clear()
            page.goto(BASE + path, wait_until="networkidle")
            # scroll to trigger reveal animations
            sh = page.evaluate("document.body.scrollHeight")
            for _ in range(0, sh, 350):
                page.mouse.wheel(0, 350); page.wait_for_timeout(40)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(700)
            r = page.evaluate(OVERFLOW_JS)
            tag = f"{w}px {path}"
            hscroll = r["doc"]["scrollW"] > r["doc"]["vw"] + 1
            if hscroll: issues.append(f"{tag}: HORIZONTAL SCROLL scrollWidth={r['doc']['scrollW']} vw={r['doc']['vw']}")
            if r["bad"]: issues.append(f"{tag}: elements outside viewport: {r['bad']}")
            if r["h1"] != 1: issues.append(f"{tag}: h1 count = {r['h1']}")
            if r["imgsNoAlt"] or r["brokenImgs"]: issues.append(f"{tag}: imgs no-alt={r['imgsNoAlt']} broken={r['brokenImgs']}")
            if r["tiny"]: issues.append(f"{tag}: {r['tiny']} text elements under 11.5px")
            if r["smallTaps"]: issues.append(f"{tag}: small tap targets {r['smallTaps']}")
            fl = [f for f in failed if "fonts.g" not in f and not (path == "/404.html" and f.endswith("404.html"))]
            if fl: issues.append(f"{tag}: failed requests {fl}")
            if console_errors: issues.append(f"{tag}: console errors {console_errors}")
            # invisible reveal content left behind?
            hidden = page.evaluate("() => [...document.querySelectorAll('.reveal')].filter(e => !e.classList.contains('is-visible')).length")
            if hidden: issues.append(f"{tag}: {hidden} .reveal elements never became visible")
            if path in SHOTS and w in (375, 768, 1440):
                page.screenshot(path=str(OUT / f"{w}_{path.strip('/').replace('/', '_') or 'home'}.png"), full_page=True)
        summary.append(f"{w}x{h}: {len(PAGES)} pages checked")
        ctx.close()

    # ---------- 2. mobile menu ----------
    ctx = browser.new_context(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.goto(BASE + "/", wait_until="networkidle")
    toggle = page.locator(".nav-toggle")
    assert toggle.is_visible(), "hamburger not visible at 375px"
    assert not page.locator("#site-nav .nav__list").is_visible() or page.evaluate("getComputedStyle(document.getElementById('site-nav')).visibility") == "hidden"
    toggle.click(); page.wait_for_timeout(400)
    assert page.locator("#site-nav").evaluate("e => e.classList.contains('is-open')"), "menu did not open"
    assert page.get_by_role("link", name="About").first.is_visible(), "About link not visible in open menu"
    box = page.locator("#site-nav").bounding_box()
    assert box["height"] > 500 and box["width"] >= 370, f"open menu panel too small: {box}"
    bg = page.evaluate("getComputedStyle(document.getElementById('site-nav')).backgroundColor")
    assert bg in ("rgb(255, 255, 255)",), f"menu background {bg}"
    about = page.locator("#site-nav a.nav__link[href='/about/']").bounding_box()
    assert about and about["y"] + about["height"] <= 812, f"About link off-screen {about}"
    page.locator(".nav__item--dropdown > button").click(); page.wait_for_timeout(300)
    assert page.locator("#solutions-menu a[href='/solutions/hms/']").is_visible(), "solutions submenu not visible on mobile"
    page.screenshot(path=str(OUT / "375_menu_open.png"))
    page.locator("#solutions-menu a[href='/solutions/hms/']").click(); page.wait_for_load_state("networkidle")
    assert page.url.endswith("/solutions/hms/"), page.url
    summary.append("mobile menu: opens, submenu expands, navigation works")
    ctx.close()

    # ---------- 3. desktop dropdown + header ----------
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.goto(BASE + "/", wait_until="networkidle")
    assert not page.locator(".nav-toggle").is_visible(), "hamburger visible on desktop"
    page.locator(".nav__item--dropdown > button").hover(); page.wait_for_timeout(400)
    assert page.locator("#solutions-menu a[href='/solutions/pha/']").is_visible(), "dropdown not shown on hover"
    page.screenshot(path=str(OUT / "1280_dropdown.png"))
    page.mouse.move(5, 600); page.wait_for_timeout(300)
    page.locator(".nav__item--dropdown > button").focus(); page.keyboard.press("Enter"); page.wait_for_timeout(300)
    assert page.locator(".nav__item--dropdown").evaluate("e => e.classList.contains('is-open')"), "keyboard open failed"
    page.keyboard.press("Escape")
    assert not page.locator(".nav__item--dropdown").evaluate("e => e.classList.contains('is-open')"), "Escape did not close"
    summary.append("desktop dropdown: hover + keyboard (Enter/Escape) work")

    # ---------- 4. every internal link resolves ----------
    links = set()
    for path in PAGES:
        page.goto(BASE + path, wait_until="domcontentloaded")
        for href in page.eval_on_selector_all("a[href]", "els => els.map(e => e.getAttribute('href'))"):
            if href.startswith(("mailto:", "tel:", "http")) or href == "#" : continue
            links.add(urljoin(BASE + path, href).split("#")[0])
    bad_links = []
    for u in sorted(links):
        resp = page.request.get(u)
        if resp.status != 200: bad_links.append(f"{resp.status} {u}")
    if bad_links: issues.append(f"broken internal links: {bad_links}")
    summary.append(f"internal links: {len(links)} unique, {len(bad_links)} broken")

    # ---------- 5. contact form ----------
    page.goto(BASE + "/contact/?product=PHA", wait_until="networkidle")
    assert page.locator("#f-product").input_value() == "PHA", "product preselect failed"
    page.locator("button[type=submit]").click()
    assert page.evaluate("document.querySelector('#f-name').validity.valueMissing"), "required validation missing"
    summary.append("contact form: ?product= preselects, required fields validated")

    # ---------- 6. SEO head per page ----------
    seo_issues = []
    titles = {}
    for path in PAGES:
        page.goto(BASE + path, wait_until="domcontentloaded")
        t = page.title(); d = page.locator("meta[name=description]").get_attribute("content") or ""
        canon = page.locator("link[rel=canonical]").count()
        ld = page.eval_on_selector_all("script[type='application/ld+json']", "els => els.map(e => e.textContent)")
        for blob in ld:
            try: json.loads(blob)
            except Exception as e: seo_issues.append(f"{path}: invalid JSON-LD {e}")
        if not (10 < len(t) <= 75): seo_issues.append(f"{path}: title length {len(t)}")
        if not (70 <= len(d) <= 170): seo_issues.append(f"{path}: description length {len(d)}")
        if path != "/404.html" and canon != 1: seo_issues.append(f"{path}: canonical count {canon}")
        titles.setdefault(t, []).append(path)
    seo_issues += [f"duplicate title {t!r}: {p}" for t, p in titles.items() if len(p) > 1]
    issues += seo_issues
    summary.append(f"SEO head: {len(PAGES)} pages, {len(seo_issues)} issues")
    ctx.close()
    browser.close()

print("\n".join(summary))
print(f"\nISSUES ({len(issues)}):")
print("\n".join(issues) if issues else "none")
