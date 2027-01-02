*Golf is like a game of chess, business is like playing chess, dating is like chess, everything is like chess.*

This project is a satirical news aggregator that collects recent stories claiming that something "is like chess". I love chess. I am just amused by how often everything else turns out to be like it.

## AI disclaimer

The idea and the decisions about what to build are mine. The rest was made with AI:

- **Written by AI:** the code, the filter patterns, the tests, the GitHub Actions workflow, the site's design and text, and most of this README were written by Claude (Opus 5.6) in Claude Code, following my instructions. Claude also read the first batch of search results to tune the filter.
- **No AI when it runs:** the daily job does not use an LLM. Articles are found with the GDELT search and picked by fixed regular expressions. Headlines and quotes come from the search results, and nothing is generated, summarized or rewritten beyond trimming things like site names and stray quote marks.
- **Not checked:** the articles belong to other publishers. I don't know whether AI was used to write them.

## How it works

1. A scheduled GitHub Actions job searches recent news for chess comparisons.
2. A filter drops articles that are about actual chess.
3. The results are published as a static site on GitHub Pages.

Each entry shows the headline, the offending sentence and a link to the original article.

### Search

[`src/search.py`](src/search.py) uses the [GDELT Context 2.0 API](https://blog.gdeltproject.org/announcing-the-gdelt-context-2-0-api/). It matches single sentences instead of whole articles and returns the sentence, which is just what we need. It is free and needs no API key, so the project has no secrets.

The API only covers the last 72 hours. New entries are therefore added to [`data/entries.json`](data/entries.json), which the job commits back to the repo. The job runs once a day, so a failed run or two loses nothing.

Entries are dropped after 14 days, which keeps the page a reasonable size. To change that, edit `KEEP_DAYS` in [`src/update.py`](src/update.py). Dropped entries can still be found in the git history.

### Filter

[`src/filters.py`](src/filters.py) is plain regular expressions, no LLM. A sentence has to match one of three kinds of comparison:

| Kind | Example |
| --- | --- |
| Simile | "It's almost like a chess game." |
| Metaphor | "Success is a master chess game." |
| 4D chess | "He's playing chess, not checkers." |

It is then dropped if the sentence, its context or the headline suggests actual chess (FIDE, grandmasters, tournaments, chess sites and so on), *Chess* the musical, or chess pie. Syndicated copies of the same story are only listed once.

The filter prefers missing a comparison to publishing a chess tournament report. Each run logs what it rejected and why. When it gets something wrong, add the sentence to [`tests/test_filters.py`](tests/test_filters.py) and adjust the patterns.

To remove an entry from the site, add `"hidden": true` to it in `data/entries.json`. If you delete it instead, the next run may find it again.

### Known limits

- The date is when GDELT saw the article. Now and then it picks up an old one.
- GDELT drops apostrophes from some headlines ("Didnt").
- English only.

## Running it locally

You need Python 3.11 or newer and nothing else.

```sh
python src/update.py                     # search and add new entries, takes about 40 seconds
python src/build.py                      # build the site into _site/
python -m unittest discover -s tests     # run the tests
```

Then open `_site/index.html` in a browser.

## Publishing

1. Check that there is nothing secret in the files, then make the repo public.
2. In the repo settings, under **Pages**, set the source to **GitHub Actions**.
3. Push to `main`. This runs the tests and publishes the site with the entries already in the repo.

After that the [workflow](.github/workflows/publish.yml) runs every day. To search right away, start it by hand from the **Actions** tab.

## Maybe later

- LLM filtering, if the results turn out to need more smarts. The AI disclaimer has to be updated if this happens.

## Credits

News search by the [GDELT Project](https://www.gdeltproject.org/). Headlines and quotes belong to their publishers.

## License

[MIT](LICENSE). It covers the code, not the headlines and quotes in `data/entries.json`.
