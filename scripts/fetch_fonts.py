"""Download the bundled OFL fonts used by the invoice templates.

Fonts are fetched as static TTF instances from Google Fonts, together with each family's
OFL licence from the google/fonts repository, into ``src/invoice_generator/rendering/fonts``.
The downloaded files are committed to the repository, so this script only needs to run when
the font set changes.
"""

from __future__ import annotations

import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

FONTS_DIR = Path(__file__).resolve().parent.parent / "src" / "invoice_generator" / "rendering" / "fonts"

# family name -> (google/fonts licence directory, css2 axis spec)
FAMILIES: dict[str, tuple[str, str]] = {
    "Inter": ("ofl/inter", "ital,wght@0,400;0,500;0,600;0,700;1,400"),
    "Manrope": ("ofl/manrope", "wght@400;500;600;700"),
    "IBM Plex Sans": ("ofl/ibmplexsans", "ital,wght@0,400;0,500;0,600;0,700;1,400"),
    "IBM Plex Mono": ("ofl/ibmplexmono", "wght@400;500;600"),
    "Source Serif 4": ("ofl/sourceserif4", "ital,wght@0,400;0,600;0,700;1,400"),
    "EB Garamond": ("ofl/ebgaramond", "ital,wght@0,400;0,500;0,600;0,700;1,400"),
    "Fraunces": ("ofl/fraunces", "ital,wght@0,400;0,500;0,600;1,400"),
    "Space Grotesk": ("ofl/spacegrotesk", "wght@400;500;700"),
    "JetBrains Mono": ("ofl/jetbrainsmono", "wght@400;500;700"),
    "Noto Sans": ("ofl/notosans", "ital,wght@0,400;0,700;1,400"),
}

# An old user agent makes the CSS API return full, unsubsetted TrueType files.
USER_AGENT = "Wget/1.12"
FACE_RE = re.compile(r"font-style: (\w+);\s*font-weight: (\d+);[^}]*?src: url\((\S+?\.ttf)\)")


def fetch(url: str) -> bytes:
    """Return the body of ``url``, sending the user agent that yields TTF files."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def download_family(family: str, licence_dir: str, axes: str) -> int:
    """Download every requested style of one family plus its licence; return the file count."""
    target = FONTS_DIR / family.replace(" ", "")
    target.mkdir(parents=True, exist_ok=True)
    query = urllib.parse.urlencode({"family": f"{family}:{axes}"})
    css = fetch(f"https://fonts.googleapis.com/css2?{query}").decode()
    faces = FACE_RE.findall(css)
    if not faces:
        raise RuntimeError(f"no TTF faces found for {family}")
    for style, weight, url in faces:
        suffix = "Italic" if style == "italic" else ""
        (target / f"{family.replace(' ', '')}-{weight}{suffix}.ttf").write_bytes(fetch(url))
    licence = fetch(f"https://raw.githubusercontent.com/google/fonts/main/{licence_dir}/OFL.txt")
    (target / "OFL.txt").write_bytes(licence)
    return len(faces)


def main() -> None:
    """Download all families and report what was fetched."""
    for family, (licence_dir, axes) in FAMILIES.items():
        count = download_family(family, licence_dir, axes)
        print(f"{family}: {count} faces")
    sys.exit(0)


if __name__ == "__main__":
    main()
