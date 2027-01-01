"""The sentences here are mostly real search results. Add new ones when the filter gets it wrong."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from filters import classify  # noqa: E402

COMPARISONS = {
    "simile": [
        "Golf is like a game of chess.",
        "Business is like playing chess.",
        "Dating is like chess.",
        'It\'s almost like a chess game."',
        "It’s always, like I said, a chess match.",
        "Game of Thrones treated politics like a chess match and shocked viewers.",
        "Breaking news is more like a chess position that suddenly shifts.",
        "You can't script every move—that would be like trying to foresee the seventeenth move in a chess game.",
        "I struggle when politicians talk about military action as if it were a chess match.",
        "As Brij Gopal, he plays power as a chess game, calm, calculating and always three moves ahead.",
        "He reads the pitch like a chess grandmaster.",
        "Parking here is akin to chess.",
        "She compared the negotiations to a game of chess.",
        "Curling is a game like chess.",
    ],
    "metaphor": [
        "Success is a master chess game.",
        "If all this were a game of chess, that move is checkmate, with voters on the losing side.",
        "The mental chess match will impact Sunday's Week 17 faceoff.",
        "It subverts the genre and transforms into a psychological chess match.",
        "That is exactly the kind of contrast that can turn a college game into a chess match.",
        "American business leaders don't want to get caught up in a chess game between the governments.",
    ],
    "4d": [
        "Pattinson seems to be playing a form of 5D chess when it comes to breaking the internet.",
        "It relies on blind trust in his 3D chess.",
        "They call it four-dimensional chess.",
        "The Lions fans who gave him votes were playing chess instead of checkers.",
        "He's playing chess, not checkers.",
        "Advertisement This is chess, not checkers.",
        "Read more Trump is playing 3-D chess while the media are playing a bad version of checkers.",
        "Savannah was already playing chess while many young adults were still playing Connect Four.",
        "If everyone around him is playing drafts, Colly is playing chess.",
        "He's playing chess out there.",
    ],
}

NOT_COMPARISONS = [
    "For a game like chess or Go, being right means winning.",
    "The library offers activities like chess and knitting.",
    "I like playing chess.",
    "Kids who like to play chess do better at school.",
    "We really like chess.",
    "Barbie is always up for a friendly game of chess.",
    "He loved a good game of chess and a wholesome prank.",
    "This is a stripped-down chess game.",
    "There was a chess game in the park.",
    "He enjoys playing chess and checkers.",
    "They taught us checkers and playing chess.",
    "As a chess player, I would like some official clarification of what just happened.",
    "This might look like another golden chapter in India's modern chess boom.",
    "The schools look like they will host a chess tournament.",
    "We love recipes like black-eyed pea fritters and buttermilk chess pie.",
    "Chess, like tennis, I find immensely triggering.",
    "Outside the office, he enjoys playing chess, a pursuit that reflects his ability to think several moves ahead.",
    "RED EXPORT — The cop killer protected by Cuba. Continue reading … It was like a chess match.",
]


def article(sentence, title="Some headline", domain="example.com", context="", url="https://example.com/a"):
    return {"sentence": sentence, "title": title, "domain": domain, "context": context, "url": url}


class FilterTest(unittest.TestCase):
    def test_accepts_comparisons(self):
        for kind, sentences in COMPARISONS.items():
            for sentence in sentences:
                with self.subTest(sentence):
                    verdict = classify(article(sentence))
                    self.assertEqual(verdict.kind, kind, verdict.reason)

    def test_rejects_everything_else(self):
        for sentence in NOT_COMPARISONS:
            with self.subTest(sentence):
                self.assertIsNone(classify(article(sentence)).kind)

    def test_rejects_articles_about_actual_chess(self):
        sentence = "It was like a chess match from another era."
        for surroundings in (
            {"title": "Gukesh Wins Again"},
            {"title": "Schoolgirl takes silver at World Chess final"},
            {"context": f"The FIDE president was there. {sentence}"},
            {"domain": "en.chessbase.com"},
        ):
            with self.subTest(surroundings):
                self.assertIsNone(classify(article(sentence, **surroundings)).kind)

    def test_rejects_listing_pages(self):
        for page in (
            {"title": "Streetwise Professor » 2020 » March"},
            {"url": "https://patriotpost.us/authors/gary-bauer-509"},
        ):
            with self.subTest(page):
                self.assertIsNone(classify(article("It is like chess.", **page)).kind)

    def test_rejects_the_musical(self):
        verdict = classify(
            article(
                "Like last season's fall trio of Chess, The Queen of Versailles, and Two Strangers",
                title="4 things we learned from the fall Broadway season",
            )
        )
        self.assertIsNone(verdict.kind)

    def test_comparison_in_title_does_not_count_as_actual_chess(self):
        verdict = classify(
            article("It's like a chess match.", title="Coach sees the field like a chess grandmaster")
        )
        self.assertEqual(verdict.kind, "simile")

    def test_reports_what_matched(self):
        verdict = classify(article("Politics is, like, hard, but it is like a chess match."))
        self.assertTrue(verdict.match.endswith("like a chess match"), verdict.match)


if __name__ == "__main__":
    unittest.main()
