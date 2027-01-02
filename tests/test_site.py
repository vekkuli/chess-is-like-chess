import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from build import render_page  # noqa: E402
from filters import clean_sentence  # noqa: E402
from search import SearchError, TemporaryError, parse_response  # noqa: E402
from update import add_new, clean_title, drop_old  # noqa: E402

NOW = datetime(2027, 1, 2, 5, 23, tzinfo=timezone.utc)


def article(**changes):
    return {
        "url": "https://example.com/golf",
        "title": "Golf explained",
        "seendate": "20270101T120000Z",
        "domain": "example.com",
        "sentence": "Golf is like a game of chess.",
        "context": "Golf is like a game of chess.",
    } | changes


class SearchTest(unittest.TestCase):
    def test_parses_articles(self):
        self.assertEqual(parse_response('{"articles": [{"title": "a\tb"}]}'), [{"title": "a\tb"}])

    def test_no_results(self):
        self.assertEqual(parse_response("{}"), [])

    def test_plain_text_is_an_error(self):
        with self.assertRaises(SearchError):
            parse_response("Invalid SEARCHLANG parameter\n")

    def test_rate_limit_is_temporary(self):
        with self.assertRaises(TemporaryError):
            parse_response("Please limit requests to one every 5 seconds.")


class UpdateTest(unittest.TestCase):
    def test_adds_an_entry(self):
        entries, added, _ = add_new([], [article()])
        self.assertEqual(entries, added)
        self.assertEqual(entries[0]["seen"], "2027-01-01T12:00:00Z")
        self.assertEqual(entries[0]["match"], "like a game of chess")

    def test_skips_duplicates(self):
        entries, _, _ = add_new([], [article()])
        same_url = article(title="Other", sentence="Life is like a chess match.")
        same_title = article(url="https://a.com/1", sentence="Life is like a chess match.")
        same_sentence = article(url="https://a.com/2", title="Other")
        again, added, _ = add_new(entries, [same_url, same_title, same_sentence])
        self.assertEqual(added, [])
        self.assertEqual(again, entries)

    def test_newest_first(self):
        older = article(
            url="https://a.com/1", title="Other", sentence="Life is like chess.", seendate="20261230T000000Z"
        )
        entries, _, _ = add_new([], [older, article()])
        self.assertEqual([entry["seen"][:10] for entry in entries], ["2027-01-01", "2026-12-30"])

    def test_drops_old_entries(self):
        kept = {"seen": "2026-12-19T05:23:00Z"}  # Exactly 14 days before NOW.
        dropped = {"seen": "2026-12-19T05:22:59Z"}
        self.assertEqual(drop_old([kept, dropped], NOW), [kept])

    def test_skips_unsafe_links(self):
        self.assertEqual(add_new([], [article(url="javascript:alert(1)")])[0], [])

    def test_cleans_titles(self):
        for title, domain, expected in (
            (
                "Biggest problem of celebrities is managing success - The Observer Media Ltd",
                "observer.ug",
                "Biggest problem of celebrities is managing success",
            ),
            ("SKNVibes | STANDOUTS OF 2026 / Jomel Warrican", "sknvibes.com", "STANDOUTS OF 2026 / Jomel Warrican"),
            ("Jets-Vikings Preview | Fight Fire with Fire", "bignewsnetwork.com", "Jets-Vikings Preview | Fight Fire with Fire"),
        ):
            with self.subTest(title):
                self.assertEqual(clean_title(title, domain), expected)

    def test_cleans_sentences(self):
        for sentence, expected in (
            ('It\'s almost like a chess game."', "It's almost like a chess game."),
            ("“A good chess match,”", "A good chess match"),
            ('"It\'s like chess," he said.', '"It\'s like chess," he said.'),
            ("Read more It is like chess.", "It is like chess."),
        ):
            with self.subTest(sentence):
                self.assertEqual(clean_sentence(sentence), expected)


class BuildTest(unittest.TestCase):
    def test_renders_entries(self):
        page = render_page(add_new([], [article()])[0], NOW)
        self.assertIn("Golf is <mark>like a game of chess</mark>.", page)
        self.assertIn('<a href="https://example.com/golf"', page)
        self.assertIn("Friday, 1 January 2027", page)
        self.assertIn("compared to chess</dt><dd>1</dd>", page)

    def test_escapes_everything_from_the_news(self):
        nasty = '<script>alert("x")</script>'
        entries, _, _ = add_new(
            [],
            [article(title=nasty, domain=nasty, url=f"https://a.com/{nasty}", sentence=f"{nasty} is like chess & {nasty}")],
        )
        self.assertEqual(len(entries), 1)
        page = render_page(entries, NOW)
        self.assertNotIn("<script", page)
        self.assertIn("&lt;script&gt;", page)

    def test_hidden_entries_are_left_out(self):
        entries, _, _ = add_new([], [article()])
        entries[0]["hidden"] = True
        self.assertNotIn("Golf explained", render_page(entries, NOW))

    def test_empty_site(self):
        self.assertIn("Nothing is like chess", render_page([], NOW))


if __name__ == "__main__":
    unittest.main()
