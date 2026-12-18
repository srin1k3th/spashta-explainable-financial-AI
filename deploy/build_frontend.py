"""Build the frontend-only demo in frontend/ from the real screens in api/lan_ui.

    python -m deploy.record_frontend   # once: record real responses from the seeded app
    python -m deploy.build_frontend    # copy the screens and add the in-browser stand-in (mock.js)

The screens are copied unchanged except for two small edits: each page loads mock.js first, and the role is
read from the first part of the path, so /applicant/ works as well as /applicant on a static host.
"""
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "api" / "lan_ui"
OUT = ROOT / "frontend"
ASSETS = OUT / "lan-assets"

BANNER_CSS = """
/* Frontend-only demo label */
.frontend-demo-bar { position: fixed; left: 50%; bottom: 12px; transform: translateX(-50%); z-index: 50;
  display: flex; gap: 12px; align-items: center; max-width: calc(100vw - 24px); padding: 8px 12px;
  background: var(--panel, #fff); border: 1px solid var(--line, #ddd); border-radius: 10px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, .08); font-size: 13px; }
.frontend-demo-bar button { padding: 4px 10px; font-size: 13px; }
@media print { .frontend-demo-bar { display: none; } }
"""


def page(name):
    html = (UI / name).read_text(encoding="utf-8")
    return html.replace('<link rel="stylesheet" href="/lan-assets/style.css">',
                        '<link rel="stylesheet" href="/lan-assets/style.css">\n  <script src="/mock.js"></script>', 1)


def main():
    if not (OUT / "recorded.json").exists():
        raise SystemExit("Run `python -m deploy.record_frontend` first.")
    shutil.rmtree(ASSETS, ignore_errors=True)
    ASSETS.mkdir(parents=True)
    for path in UI.iterdir():
        if path.suffix in {".js", ".css"}:
            shutil.copy2(path, ASSETS / path.name)
    workspace = ASSETS / "workspace.js"
    source = workspace.read_text(encoding="utf-8")
    source, n = re.subn(r'const role = location\.pathname\.slice\(1\);',
                        'const role = location.pathname.split("/").filter(Boolean)[0];', source)
    assert n == 1, "workspace.js role line changed; update build_frontend.py"
    workspace.write_text(source, encoding="utf-8")
    with open(ASSETS / "style.css", "a", encoding="utf-8") as css:
        css.write(BANNER_CSS)

    (OUT / "index.html").write_text(page("home.html"), encoding="utf-8")
    app = page("index.html")
    for role in ("applicant", "banker", "monitor"):
        (OUT / role).mkdir(exist_ok=True)
        (OUT / role / "index.html").write_text(app, encoding="utf-8")
    print("Built", OUT)


if __name__ == "__main__":
    main()
