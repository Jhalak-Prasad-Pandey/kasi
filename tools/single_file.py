"""Pack the web page into one HTML file that works anywhere, even from an e-mail.

python tools/single_file.py kasi.html
"""

from __future__ import annotations

import base64
import re
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"
TYPES = {".svg": "image/svg+xml", ".woff2": "font/woff2"}


def data_url(name: str) -> str:
    path = WEB / name
    content = base64.b64encode(path.read_bytes()).decode()
    return f"data:{TYPES[path.suffix]};base64,{content}"


def pack() -> str:
    page = (WEB / "index.html").read_text(encoding="utf-8")
    style = (WEB / "style.css").read_text(encoding="utf-8")
    style = re.sub(r'url\("([^"]+)"\)', lambda m: f'url("{data_url(m[1])}")', style)
    page = page.replace('<link rel="stylesheet" href="style.css" />', f"<style>\n{style}</style>")
    page = page.replace('"icon.svg"', f'"{data_url("icon.svg")}"')

    def inline(match: re.Match[str]) -> str:
        return f"<script>\n{(WEB / match[1]).read_text(encoding='utf-8')}</script>"

    return re.sub(r'<script src="([^"]+)"></script>', inline, page)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    Path(sys.argv[1]).write_text(pack(), encoding="utf-8", newline="\n")
