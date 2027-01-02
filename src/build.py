"""Build the static site from data/entries.json into _site/."""

import shutil
from datetime import datetime, timezone
from html import escape
from itertools import groupby
from pathlib import Path
from string import Template

from update import KEEP_DAYS, load_entries

SITE_SOURCE = Path(__file__).parent / "site"
OUTPUT = Path(__file__).parent.parent / "_site"

KINDS = {
    "simile": ("♞", "Is like chess"),
    "metaphor": ("♜", "Is chess"),
    "4d": ("♛", "Playing chess, not checkers"),
}


def parse_date(seen):
    return datetime.strptime(seen, "%Y-%m-%dT%H:%M:%SZ").date()


def format_date(date):
    return f"{date:%A}, {date.day} {date:%B %Y}"


def render_sentence(sentence, match):
    """Escape the sentence and highlight the comparison in it."""
    before, found, after = sentence.partition(match) if match else (sentence, "", "")
    mark = f"<mark>{escape(found)}</mark>" if found else ""
    return f"{escape(before)}{mark}{escape(after)}"


def render_entry(entry, number):
    piece, label = KINDS[entry["kind"]]
    return f"""\
      <article>
        <p class="number" aria-hidden="true">{number}.</p>
        <blockquote cite="{escape(entry["url"])}">{render_sentence(entry["sentence"], entry["match"])}</blockquote>
        <h3><a href="{escape(entry["url"])}" rel="noopener">{escape(entry["title"])}</a></h3>
        <p class="meta">{escape(entry["domain"])} <span class="kind"><span aria-hidden="true">{piece}</span> {label}</span></p>
      </article>"""


def render_page(entries, now):
    entries = [entry for entry in entries if not entry.get("hidden")]
    numbered = zip(range(len(entries), 0, -1), entries)
    days = []
    for date, group in groupby(numbered, key=lambda pair: parse_date(pair[1]["seen"])):
        articles = "\n".join(render_entry(entry, number) for number, entry in group)
        days.append(
            f'    <section>\n      <h2><time datetime="{date}">{format_date(date)}</time></h2>\n'
            f"{articles}\n    </section>"
        )
    days_since = (now.date() - parse_date(entries[0]["seen"])).days if entries else "∞"
    return Template((SITE_SOURCE / "index.html").read_text(encoding="utf-8")).substitute(
        days_since=days_since,
        count=len(entries),
        keep_days=KEEP_DAYS,
        entries="\n".join(days) or '    <p class="empty">Nothing is like chess. Suspicious.</p>',
        updated=format_date(now.date()),
    )


def build(entries, output=OUTPUT):
    output.mkdir(exist_ok=True)
    page = render_page(entries, datetime.now(timezone.utc))
    (output / "index.html").write_text(page, encoding="utf-8", newline="\n")
    shutil.copy(SITE_SOURCE / "style.css", output)


if __name__ == "__main__":
    build(load_entries())
    print(f"Built {OUTPUT / 'index.html'}")
