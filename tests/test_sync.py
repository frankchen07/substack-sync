from pathlib import Path

import pytest

from sync import sync

FIXTURES = Path(__file__).parent / "fixtures"


def fake_fetch(routes):
    def fetch(url):
        return (FIXTURES / routes[url]).read_bytes()
    return fetch


FEED = {"https://fronk.substack.com/feed": "feed.xml"}


def test_rss_post_becomes_markdown_file(tmp_path):
    stats = sync("fronk", tmp_path, fake_fetch(FEED))

    assert stats.written == 1
    assert (tmp_path / "2026-10-20-point-of-sale-but-not.md").read_text() == (
        "---\n"
        'title: "point of sale, but no sale & no fuss"\n'
        'subtitle: "counting cups isn’t the way to figure out how your event ran"\n'
        "date: 2026-10-20\n"
        "url: https://fronk.substack.com/p/point-of-sale-but-not\n"
        "pub: fronk\n"
        "---\n"
        "\n"
        "coffee catering events are fun because they’re prepaid\n"
        "\n"
        "there is no sale — it was *already* made\n"
        "\n"
        "![a cup](https://substackcdn.com/image/cup.jpeg)\n"
        "\n"
        "✌️\n"
    )


def test_second_run_writes_nothing(tmp_path):
    sync("fronk", tmp_path, fake_fetch(FEED))

    stats = sync("fronk", tmp_path, fake_fetch(FEED))

    assert (stats.written, stats.unchanged) == (0, 1)


def test_edited_post_is_rewritten(tmp_path):
    sync("fronk", tmp_path, fake_fetch(FEED))

    stats = sync("fronk", tmp_path, fake_fetch({"https://fronk.substack.com/feed": "feed-edited.xml"}))

    assert stats.written == 1
    assert "it was *ALREADY* made" in (tmp_path / "2026-10-20-point-of-sale-but-not.md").read_text()


def test_paid_post_preview_is_skipped(tmp_path):
    stats = sync("fronk", tmp_path, fake_fetch({"https://fronk.substack.com/feed": "feed-with-paid.xml"}))

    assert (stats.written, stats.skipped) == (1, 1)
    assert [p.name for p in tmp_path.iterdir()] == ["2026-10-20-point-of-sale-but-not.md"]


ARCHIVE = {
    "https://fronk.substack.com/api/v1/archive?sort=new&limit=20": "archive-1.json",
    "https://fronk.substack.com/api/v1/archive?sort=new&limit=20&cursor=c2": "archive-2.json",
    "https://fronk.substack.com/api/v1/posts/point-of-sale-but-not": "post-point-of-sale-but-not.json",
    "https://fronk.substack.com/api/v1/posts/la-eats": "post-la-eats.json",
}


def test_backfill_walks_archive_skipping_paid_and_restacks(tmp_path):
    stats = sync("fronk", tmp_path, fake_fetch(ARCHIVE), backfill=True)

    assert (stats.written, stats.skipped) == (2, 2)
    assert (tmp_path / "2023-01-02-la-eats.md").read_text() == (
        "---\n"
        'title: "la eats"\n'
        'subtitle: "christmas in los angeles"\n'
        "date: 2023-01-02\n"
        "url: https://fronk.substack.com/p/la-eats\n"
        "pub: fronk\n"
        "---\n"
        "\n"
        "## maru coffee\n"
        "\n"
        "- cream top\n"
        "- cheesy egg toast\n"
    )


def test_backfill_and_daily_agree_on_the_same_post(tmp_path):
    sync("fronk", tmp_path, fake_fetch(FEED))

    stats = sync("fronk", tmp_path, fake_fetch(ARCHIVE), backfill=True)

    assert (stats.written, stats.unchanged) == (1, 1)


def test_dry_run_counts_without_writing(tmp_path):
    stats = sync("fronk", tmp_path, fake_fetch(FEED), dry_run=True)

    assert stats.written == 1
    assert list(tmp_path.iterdir()) == []


def test_paid_post_with_tracking_params_on_read_more_is_skipped(tmp_path):
    stats = sync("fronk", tmp_path, fake_fetch({"https://fronk.substack.com/feed": "feed-with-paid-utm.xml"}))

    assert (stats.written, stats.skipped) == (1, 1)


def test_backfill_stops_when_archive_paging_repeats_a_cursor(tmp_path):
    fetch = fake_fetch({
        "https://fronk.substack.com/api/v1/archive?sort=new&limit=20": "archive-loop.json",
        "https://fronk.substack.com/api/v1/archive?sort=new&limit=20&cursor=c2": "archive-loop.json",
    })
    calls = []

    def capped_fetch(url):
        calls.append(url)
        if len(calls) > 10:
            raise AssertionError("backfill kept paging after the cursor repeated")
        return fetch(url)

    with pytest.raises(RuntimeError, match="c2"):
        sync("fronk", tmp_path, capped_fetch, backfill=True)
