"""Search for new chess comparisons and add them to data/entries.json."""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

from filters import classify, clean_sentence, normalize
from search import search_all

ENTRIES_FILE = Path(__file__).parent.parent / "data" / "entries.json"


def load_entries(path=ENTRIES_FILE):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def save_entries(entries, path=ENTRIES_FILE):
    path.parent.mkdir(exist_ok=True)
    text = json.dumps(entries, ensure_ascii=False, indent=2) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def _letters(text):
    return re.sub(r"[\W_]+", "", text.lower())


def clean_title(title, domain):
    """Drop the site name that many pages put at the start or end of their title."""
    title = normalize(title)
    site_names = [label for label in domain.lower().split(".") if len(label) > 3]

    def is_site_name(part, rest):
        part_letters = _letters(part)
        return (
            len(part.split()) <= 5
            and len(part) < len(rest)
            and any(part_letters in name or name in part_letters for name in site_names)
        )

    for separator in (" | ", " - ", " – ", " — "):
        head, found, tail = title.rpartition(separator)
        if found and is_site_name(tail, head):
            title = head
        head, found, tail = title.partition(separator)
        if found and is_site_name(head, tail):
            title = tail
    return title.strip(" |")


def add_new(entries, articles):
    """Return (entries including the new ones, new entries, rejected articles with reasons).

    The same story is often syndicated to many sites, so an article is a duplicate if
    its URL, its title or its sentence is already there.
    """

    def keys(url, title, sentence):
        return {url, _letters(title), _letters(sentence)}

    known = set()
    for entry in entries:
        known |= keys(entry["url"], entry["title"], entry["sentence"])

    added, rejected = [], []
    for article in sorted(articles, key=lambda article: article["seendate"]):
        url = article["url"]
        title = clean_title(article["title"], article["domain"])
        sentence = clean_sentence(article["sentence"])
        if not url.startswith(("https://", "http://")) or known & keys(url, title, sentence):
            continue
        verdict = classify(article)
        if not verdict.kind:
            rejected.append((verdict.reason, sentence))
            continue
        known |= keys(url, title, sentence)
        seen = datetime.strptime(article["seendate"], "%Y%m%dT%H%M%SZ")
        added.append(
            {
                "seen": seen.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "kind": verdict.kind,
                "title": title,
                "sentence": sentence,
                "match": verdict.match,
                "url": url,
                "domain": article["domain"],
            }
        )
    everything = sorted(entries + added, key=lambda entry: entry["seen"], reverse=True)
    return everything, added, rejected


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    articles, errors = search_all()
    for error in errors:
        print(f"::warning::Search failed for {error}")
    if errors and not articles:
        sys.exit("Every search failed or came back empty, leaving the entries as they are.")

    entries, added, rejected = add_new(load_entries(), articles)
    save_entries(entries)

    # The log is the easiest way to see how the filter is doing.
    print(f"\nAdded {len(added)}:")
    for entry in added:
        print(f"  {entry['kind']:8} {entry['match']} <- {entry['title']}")
    print(f"\nRejected {len(set(rejected))}:")
    for reason, sentence in sorted(set(rejected)):
        print(f"  {reason}: {sentence[:160]}")
    print(f"\n{len(entries)} entries in total.")


if __name__ == "__main__":
    main()
