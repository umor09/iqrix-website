#!/usr/bin/env python3
"""
Build the production zip for upload to a web host.

    python tools/package.py

1. Runs tools/build.py (syncs header/footer, refreshes sitemap.xml).
2. Copies only public files into dist/iqrix-website-<date>.zip:
   pages, assets, robots.txt, sitemap.xml, site.webmanifest and an Apache
   .htaccess. Partials, tools, README, preview.bat and git data stay out.

Unzip the contents into the web root (public_html, /var/www/..., etc.).
"""
from __future__ import annotations

import datetime as _dt
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"

PUBLIC_FILES = ["index.html", "404.html", "robots.txt", "sitemap.xml", "site.webmanifest"]
PUBLIC_DIRS = ["about", "contact", "solutions", "assets"]

HTACCESS = """\
# iQrix Solutions - Apache configuration (shared hosting / cPanel)
Options -Indexes
DirectoryIndex index.html
ErrorDocument 404 /404.html

<IfModule mod_rewrite.c>
  RewriteEngine On
  # Force HTTPS
  RewriteCond %{HTTPS} !=on
  RewriteCond %{HTTP:X-Forwarded-Proto} !https
  RewriteRule ^ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]
  # Canonical host: www.iqrix.com -> iqrix.com
  RewriteCond %{HTTP_HOST} ^www\\.iqrix\\.com$ [NC]
  RewriteRule ^ https://iqrix.com%{REQUEST_URI} [L,R=301]
  # /about -> /about/ (folder pages)
  RewriteCond %{REQUEST_FILENAME} -d
  RewriteCond %{REQUEST_URI} !/$
  RewriteRule ^(.*)$ /$1/ [L,R=301]
</IfModule>

<IfModule mod_deflate.c>
  AddOutputFilterByType DEFLATE text/html text/css application/javascript application/json image/svg+xml application/xml text/plain application/manifest+json
</IfModule>

<IfModule mod_expires.c>
  ExpiresActive On
  ExpiresDefault "access plus 1 hour"
  ExpiresByType text/html "access plus 0 seconds"
  ExpiresByType text/css "access plus 30 days"
  ExpiresByType application/javascript "access plus 30 days"
  ExpiresByType image/jpeg "access plus 30 days"
  ExpiresByType image/png "access plus 30 days"
  ExpiresByType image/svg+xml "access plus 30 days"
</IfModule>

<IfModule mod_headers.c>
  Header always set X-Content-Type-Options "nosniff"
  Header always set X-Frame-Options "SAMEORIGIN"
  Header always set Referrer-Policy "strict-origin-when-cross-origin"
</IfModule>

AddType application/manifest+json .webmanifest
"""


def main() -> None:
    subprocess.run([sys.executable, str(ROOT / "tools" / "build.py")], check=True)

    files: list[Path] = [ROOT / f for f in PUBLIC_FILES]
    for d in PUBLIC_DIRS:
        files += [p for p in sorted((ROOT / d).rglob("*")) if p.is_file()]
    missing = [str(f) for f in files if not f.exists()]
    if missing:
        sys.exit(f"Missing files: {missing}")

    DIST.mkdir(exist_ok=True)
    out = DIST / f"iqrix-website-{_dt.date.today().isoformat()}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in files:
            z.write(f, f.relative_to(ROOT).as_posix())
        z.writestr(".htaccess", HTACCESS)

    with zipfile.ZipFile(out) as z:
        names = z.namelist()
    size = out.stat().st_size / 1024
    print(f"\n{out}  ({len(names)} files, {size:.0f} KB)")
    for n in names:
        print("  ", n)


if __name__ == "__main__":
    main()
