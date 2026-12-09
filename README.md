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
.venv/bin/python sync.py              # daily mode: rss feed, ~20 most recent posts
.venv/bin/python sync.py --backfill   # every post, via substack's unofficial archive api
.venv/bin/python sync.py --dry-run    # show counts, write nothing
.venv/bin/python -m pytest            # tests
```

- files are `YYYY-MM-DD-<slug>.md` with title, subtitle, date, url, pub frontmatter
- re-runs are safe: a file is only rewritten if the post changed on substack
- paid posts and restacks are skipped (and counted)
- `--backfill` stops with an error if substack's paging ever loops back on itself; ctrl-c also stops it anytime
- if a substack fails, every new terminal prints a "substack-sync failed" line until the next clean run (flag file: `~/Library/Logs/substack-sync.failed`, check lives in `~/.zshrc`)
- images stay as links to substack's cdn; native videos aren't carried over

## schedule

runs daily at 7am through launchd (a run missed while the mac sleeps happens on wake)

```bash
cp com.frank.substack-sync.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.frank.substack-sync.plist
launchctl kickstart gui/$(id -u)/com.frank.substack-sync   # run now
tail ~/Library/Logs/substack-sync.log
```

remove: `launchctl bootout gui/$(id -u)/com.frank.substack-sync`

## bundle (for the writer advisor)

packs every saved post into 4 files a claude.ai project can hold: `posts-catalog.md` (one row per post) + `posts-<pub>.md` (full text per substack, oldest first)

```bash
.venv/bin/python bundle.py ~/Documents/memory/writer/advisor-context
```

- manual, not scheduled: run it after new posts, then re-upload those 4 files
- only overwrites those 4 files; re-runs with no new posts are byte-identical
