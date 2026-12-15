# substack sync

saves every free post from my substacks as a markdown file, next to that substack's media

| substack | saved to |
|---|---|
| fronk | `~/Documents/writing-franksnewsletter/posts/` |
| longformjiujitsu | `~/Documents/writing-longformjiujitsu/posts/` |
| misemoney | `~/Documents/writing-misemoney/posts/` |

the mapping lives in `pubs.toml`

## setup

```bash
python3 -m venv .venv
.venv/bin/pip install beautifulsoup4 markdownify pytest
```

## usage

```bash
.venv/bin/python sync.py              # default: rss feed, ~20 most recent posts
.venv/bin/python sync.py --backfill   # every post, via substack's unofficial archive api
.venv/bin/python sync.py --dry-run    # show counts, write nothing
.venv/bin/python -m pytest            # tests
```

- files are `YYYY-MM-DD-<slug>.md` with title, subtitle, date, url, pub frontmatter
- re-runs are safe: a file is only rewritten if the post changed on substack
- paid posts and restacks are skipped (and counted)
- `--backfill` stops with an error if substack's paging ever loops back on itself; ctrl-c also stops it anytime
- if a substack fails, the others still sync; the error prints and the exit code is 1
- images stay as links to substack's cdn; native videos aren't carried over

## when to run

by hand, after posting. `~/.zshrc` has a `substack-sync` command that takes the same flags, and a new terminal prints a reminder if the last clean run was 30+ days ago (stamp file: `~/Library/Logs/substack-sync.last`)

## bundle (for the writer advisor)

packs every saved post into 4 files a claude.ai project can hold: `posts-catalog.md` (one row per post) + `posts-<pub>.md` (full text per substack, oldest first)

```bash
.venv/bin/python bundle.py ~/Documents/memory/writer/advisor-context
```

- manual, not scheduled: run it after new posts, then re-upload those 4 files
- only overwrites those 4 files; re-runs with no new posts are byte-identical
