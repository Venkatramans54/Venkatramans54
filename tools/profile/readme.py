"""Builds the profile README.md from content.json and the SVGs in assets/.

Each image's alt text is the <desc> the renderer wrote into its SVG, so screen readers get
the same text (today's numbers included). Run after render.py.
Adapted from georgekobaidze/georgekobaidze (MIT, Copyright (c) 2026 Giorgi Kobaidze).
"""
import html
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
README = ROOT / "README.md"


def desc_of(name):
    path = ROOT / "assets" / name
    m = re.search(r'<desc id="d">(.*?)</desc>', path.read_text(), re.S)
    if not m:
        sys.exit(f"error: no <desc> in {path}")
    return html.escape(html.unescape(m.group(1)), quote=True)


def img(name, width):
    return f'<img src="./assets/{name}" width="{width}" align="top" alt="{desc_of(name)}">'


def main():
    c = json.loads((HERE / "content.json").read_text())
    lines = [
        img("header.svg", "100%"),
        img("links.svg", "100%"),
        "".join(f'<a href="{html.escape(l["url"], quote=True)}">{img(f"links/{l["key"]}.svg", "25%")}</a>' for l in c["links"]),
        img("now.svg", "100%"),
        img("contribution-city.svg", "100%"),
        img("stack.svg", "100%"),
        img("build.svg", "100%"),
        img("projects.svg", "100%"),
    ]
    cards = [f'<a href="{c["portfolio"]}#projects">{img(f"card-{p["slug"]}.svg", "50%")}</a>' for p in c["projects"]]
    lines += ["".join(cards[i:i + 2]) for i in range(0, len(cards), 2)]
    lines += [img("career.svg", "100%"), img("footer.svg", "100%")]
    README.write_text('<p align="center">\n' + "\n".join(lines) + "\n</p>\n")
    print(f"README written ({len(lines)} rows)")


if __name__ == "__main__":
    main()
