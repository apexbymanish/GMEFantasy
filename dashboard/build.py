#!/usr/bin/env python3
"""Build the dashboard into a self-contained page.

Two destinations with different data:

  dashboard/index.html  full data, including managers' real names. This is
                        what `fpl serve` runs locally, for your eyes.
  docs/index.html       the same page with real names removed, because
                        GitHub Pages is public and those names belong to
                        other people. Only a code name is kept ("Doe·Ja"),
                        shown when a team is clicked: the league can tell
                        who is who; a stranger cannot.

The page must be self-contained either way: the FPL API blocks cross-origin
requests, and a published page cannot fetch a sibling file.
"""
import json
import os
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent


def codename(name):
    """A name the league can read and a stranger cannot place.

    First three letters of the surname, then the first two of the first
    name: "Jane Doe" -> "Doe·Ja". One-word names keep their first three.
    """
    words = (name or "").split()
    if not words:
        return ""
    if len(words) == 1:
        return words[0][:3].title()
    return f"{words[-1][:3].title()}·{words[0][:2].title()}"


def with_codenames(raw):
    """Add each manager's code name, shown when a team is clicked."""
    data = json.loads(raw)
    for manager in data.get("managers", []):
        manager["alias"] = codename(manager["manager"])
    return json.dumps(data, separators=(",", ":"))


def redact(raw):
    """Remove managers' real names, keeping everything else (code names too)."""
    data = json.loads(raw)
    for manager in data.get("managers", []):
        manager["manager"] = ""
    for row in data.get("standings", []):
        row["manager"] = ""
    for gw in data.get("gameweeks", {}).values():
        for row in gw.get("rows", []):
            row["manager"] = ""
    return json.dumps(data, separators=(",", ":"))


def main():
    page = HERE.joinpath("page.html").read_text()
    app = HERE.joinpath("app.js").read_text()
    raw = with_codenames(HERE.joinpath("data.json").read_text())

    # When built in CI with a PAY_TOKEN secret, inject it so the dashboard
    # can trigger the mark-paid workflow via the GitHub API.
    pay_token = os.environ.get("PAY_TOKEN", "")
    token_script = (
        f'<script>window.__PAY_TOKEN="{pay_token}";</script>'
        if pay_token else ""
    )

    def render(data):
        return (page.replace("__DATA__", data)
                    .replace('<script src="app.js"></script>',
                             f"{token_script}<script>\n{app}\n</script>"))

    for path, data, label in (
        (HERE / "index.html", raw, "with names"),
        (ROOT / "docs" / "index.html", redact(raw), "names removed, code names kept"),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render(data))
        print(f"  {path.relative_to(ROOT)}  {path.stat().st_size / 1024:>5.0f} KB  ({label})")


if __name__ == "__main__":
    main()
