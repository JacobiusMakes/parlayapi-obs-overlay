"""Build a single offline rehearsal file from the shared overlay UI."""
import argparse
from pathlib import Path

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--portrait", action="store_true", help="Build for a 9:16 scene")
    args = parser.parse_args()
    source = Path(__file__).with_name("overlay.html")
    html = source.read_text(encoding="utf-8")
    marker = '<html lang="en" data-feed="preview">'
    if html.count(marker) != 1:
        raise SystemExit("Expected one preview-mode marker in overlay.html")
    target = args.output
    stylesheet = source.with_name("portrait-rehearsal.css")
    if target.resolve() in {source.resolve(), stylesheet.resolve()}:
        raise SystemExit("Choose a separate output file.")
    html = html.replace(marker, marker.replace("preview", "rehearsal"))
    if args.portrait:
        viewport = '<meta name="viewport" content="width=device-width, initial-scale=1">'
        html = html.replace("</head>", viewport + "\n<style>\n" + stylesheet.read_text(encoding="utf-8") + "</style>\n</head>")
    target.write_text(html, encoding="utf-8")
