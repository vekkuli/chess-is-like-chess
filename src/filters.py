"""Decide whether a sentence compares something to chess, or is just about chess.

A sentence is accepted only if it matches one of the comparison patterns below and
nothing around it suggests that the article is about the actual game. When in doubt
it is dropped: a missed comparison is less annoying than a chess tournament report.

The patterns are based on real search results. See tests/test_filters.py for examples.
"""

import re
from typing import NamedTuple


class Verdict(NamedTuple):
    kind: str | None  # "simile", "metaphor" or "4d", or None if rejected
    match: str  # the words that gave it away
    reason: str  # why it was rejected


def _compile(pattern):
    return re.compile(pattern, re.IGNORECASE | re.VERBOSE)


WORD = r"[\w'-]+"
CHESS_GAME = r"(?:chess[ ]?(?:match(?:es)?|games?|boards?|battles?)|games?\ of\ chess)"

# --- Similes: "like a chess match", "akin to chess", "as if it were a chess game" ---

SIMILES = [
    _compile(rf"""
        \b(?: like | akin\ to | similar\ to | reminiscent\ of | resembl\w+ | as\ if | as\ though
            | (?:compar|liken)\w*\ (?:{WORD}\ ){{0,4}}to )
        (?: ,?\ {WORD} ){{0,5}}? ,?\ ["(]?
        (?: {CHESS_GAME} | chess(?:\ (?:{WORD}))? )
    """),
    # "like trying to foresee the seventeenth move in a chess game"
    _compile(rf"""
        (?: \b(?: is | was | be | been | feels? | felt | looks? | looked | seems? | sounds? ) | 's )
        (?: \ (?:almost|just|more|much|a\ lot|a\ bit|kind\ of|sort\ of|really) )*
        \ like (?: ,?\ {WORD} ){{0,10}}? \ {CHESS_GAME}
    """),
    # "he plays power as a chess game" (but not "as a chess player, I ...")
    _compile(rf"\b as\ (?:an?|one)\ (?:{WORD}\ ){{0,3}}? {CHESS_GAME}"),
]

# "I like playing chess", "kids who like to play chess"
LIKE_AS_VERB = _compile(r"""
    \b(?: I | you | we | they | who | would | 'd | do | does | did | don't | doesn't | didn't )
    (?:\ (?:really|also|always|still|actually|just|both|all))?\ $
""")
# "games like chess", "activities like chess and yoga"
LIKE_AS_EXAMPLE = _compile(r"""
    (?<!\bis\ a\ )(?<!'s\ a\ )\b
    (?: games? | sports? | activit(?:y|ies) | hobb(?:y|ies) | things | clubs? | events? | pursuits?
      | pastimes? | interests | classes | lessons | skills | puzzles | subjects | areas | fields
      | domains | tasks | options ),?\ $
""")
# "chess pie", "Chess Records", "a chess tournament"
NOT_THE_GAME = _compile(r"""
    \b chess\ (?: pies? | records | clubs? | teams? | tournaments? | sets? | lessons? | camps?
      | programs? | programmes? | federation | association | coach(?:es)? | olympiad | boom
      | world | community | apps? | websites? | musical ) $
""")

# --- Metaphors: "success is a chess game", "a psychological chess match" ---

METAPHORS = [
    _compile(rf"""
        \b(?: mental | psychological | verbal | political | geopolitical | tactical | strategic
            | diplomatic | legal | covert | corporate | emotional | intellectual | high-stakes
            | coaching | global | real-life | economic | financial | military | judicial
            | bureaucratic | proverbial | metaphorical )
        \ (?:{WORD}\ )? {CHESS_GAME}
    """),
    _compile(rf"""
        \b(?: turn | transform | evolv | develop | morph | devolv | becom | becam )\w*
        \ (?:{WORD}\ ){{0,6}}? (?:an?|one)\ (?:{WORD}\ ){{0,3}}? {CHESS_GAME}
    """),
    _compile(rf"""
        (?<!\bthere\ )(?<!\bthere)(?: \b(?:is|was|are|were|be|been) | 's )
        \ (?:(?:always|just|really|basically|all|like|almost|essentially|kind\ of|sort\ of)\ )*
        (?:an?|one)\ (?:{WORD}\ ){{0,3}}? {CHESS_GAME}
    """),
    _compile(rf"""
        \b(?: pawns? | caught(?:\ up)? | stuck | trapped | locked )\ in
        \ (?:an?|the|this|their)\ (?:{WORD}\ ){{0,3}}? {CHESS_GAME}
    """),
]

# "a friendly game of chess", "a stripped-down chess game", "a chess game for mobile"
LITERAL_GAME = _compile(r"""
    \b(?: friendly | quick | regular | actual | online | electronic | stripped-down | mobile | app
        | video\ games? | board\ games? | steam | playstation | nintendo | roguelike )\b
""")

# --- "Playing 4D chess", "playing chess, not checkers" ---

LESSER_GAME = r"(?:checkers|draughts|drafts|tiddlywinks|connect\ (?:four|4)|tic-tac-toe|hopscotch)"

FOUR_D = [
    _compile(r"\b(?: \d+-?\ ?d | (?:three|four|five|multi|\d+)-?\ ?dimensional )\ chess\b"),
    _compile(rf"""
        \bplay\w*\ chess ,?\ (?: and\ )?(?: not | instead\ of | while | when | whereas | rather\ than )\b
        [^.;]{{0,80}}? \b{LESSER_GAME}\b
    """),
    _compile(rf"\b{LESSER_GAME}\b (?!\ (?:and|or)\b) [^.;]{{0,80}}? \bplay\w*\ chess\b"),
    _compile(rf"\bchess,?\ (?:and\ )?not\ {LESSER_GAME}\b"),
    _compile(r"\bplaying\ chess\ out\ there\b"),
]

# --- Signs that the article is about actual chess ---

ABOUT_CHESS = _compile(r"""
    \b(?: FIDE | grandmasters? | Carlsen | Nakamura | Kasparov | Karpov | Bobby\ Fischer | Gukesh
        | Praggnanandhaa | Viswanathan\ Anand | Stockfish | AlphaZero | AlphaGo | Deep\ Blue | lichess
        | Queen's\ Gambit | Beth\ Harmon | Chess\ Records
        | chess\ (?: champion\w* | tournaments? | olympiad | clubs? | prodig\w+ | federation
            | players? | teams? | coach(?:es)? | engines? | legends? | legacy | academy | lessons?
            | camps? | boom | community | sets? | puzzles? | openings? )
        | (?: rapid | blitz | classical | speed | competitive | professional | world | online
            | school ) \ chess
    )\b
""")
CHESS_THE_MUSICAL = _compile(r"\b(?:Broadway|musicals?|West\ End|Playbill|Tonys?)\b")

# --- Not really a news sentence ---

PAGE_FURNITURE = _compile(r"""
    ^(?: (?: advertisement | read\ more | article\ continues\ below | continue\ reading ) [\s:.…]+ )+
""")
JUNK_SENTENCE = _compile(r"\b(?:continue\ reading|article\ continues)\b")
# Pages that list many articles. The sentence will not stay on them for long.
ARCHIVE_TITLE = re.compile(r"[»|-]\s*(?:19|20)\d\d\s*[»|-]\s*[A-Z][a-z]+\s*$")
ARCHIVE_URL = re.compile(r"/(?:authors?|tags?|category|categories|topics?)/[^/]+/?$")
MAX_SENTENCE_LENGTH = 500


def normalize(text):
    """Straighten quotes and collapse whitespace so that the patterns can stay simple."""
    text = text.translate(str.maketrans("‘’“”\u00a0", "''\"\" "))
    return " ".join(text.split())


def clean_sentence(sentence):
    """Drop page furniture, and stray quote marks left from cutting up a longer quote."""
    sentence = PAGE_FURNITURE.sub("", normalize(sentence))
    stripped = sentence.strip('" ,')
    return stripped if stripped.count('"') % 2 == 0 else sentence


def _find_simile(sentence):
    for pattern in SIMILES:
        for match in pattern.finditer(sentence):
            text, before = match.group(), sentence[: match.start()]
            if text.lower().startswith("like"):
                if LIKE_AS_VERB.search(before) or text.lower().startswith("like to "):
                    continue
                if LIKE_AS_EXAMPLE.search(before) and not re.match(r"like an? ", text, re.I):
                    continue
            if NOT_THE_GAME.search(text):
                continue
            return match
    return None


def _find_metaphor(sentence):
    if LITERAL_GAME.search(sentence):
        return None
    return next(filter(None, (pattern.search(sentence) for pattern in METAPHORS)), None)


def _find_4d(sentence):
    return next(filter(None, (pattern.search(sentence) for pattern in FOUR_D)), None)


def find_comparison(sentence):
    """Return (kind, match) for the first chess comparison in the sentence, if any."""
    for kind, find in (("4d", _find_4d), ("simile", _find_simile), ("metaphor", _find_metaphor)):
        if match := find(sentence):
            return kind, match
    return None, None


def _without_comparison(text):
    """Remove the comparison, so that "like a chess grandmaster" is not held against it."""
    _, match = find_comparison(text)
    return text[: match.start()] + text[match.end() :] if match else text


def classify(article):
    """Classify one article from the API. Uses its sentence, context, title, domain and URL."""
    sentence = clean_sentence(article["sentence"])
    title = normalize(article["title"])
    context = normalize(article.get("context", ""))

    def reject(reason):
        return Verdict(None, "", reason)

    if "chess" in article["domain"].lower():
        return reject("chess site")
    if ARCHIVE_TITLE.search(title) or ARCHIVE_URL.search(article["url"]):
        return reject("archive page")
    if JUNK_SENTENCE.search(sentence) or len(sentence) > MAX_SENTENCE_LENGTH:
        return reject("not a proper sentence")

    kind, match = find_comparison(sentence)
    if not match:
        return reject("no comparison")

    surroundings = " | ".join(
        _without_comparison(text) for text in (title, sentence, context.replace(sentence, " "))
    )
    if sign := ABOUT_CHESS.search(surroundings):
        return reject(f"about chess: {sign.group()}")
    if "Chess" in title + sentence and CHESS_THE_MUSICAL.search(surroundings):
        return reject("about Chess the musical")

    return Verdict(kind, match.group().strip(' ,"('), "")
