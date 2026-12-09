from bundle import build


def post(folder, name, title, subtitle, date, body):
    (folder / name).write_text(
        "---\n"
        f'title: "{title}"\n'
        f'subtitle: "{subtitle}"\n'
        f"date: {date}\n"
        f"url: https://misemoney.substack.com/p/{name[11:-3]}\n"
        "pub: misemoney\n"
        "---\n"
        "\n"
        f"{body}\n"
    )


def test_build_bundles_posts_in_date_order_with_a_catalog(tmp_path):
    folder = tmp_path / "posts"
    folder.mkdir()
    post(folder, "2025-02-10-time-is-the-winner.md", "Time is the winner", "Compounding, plated", "2025-02-10", "Let's use a culinary analogy.")
    post(folder, "2024-12-02-welcome.md", "Welcome", "", "2024-12-02", "Thanks for subscribing to the list.")
    (folder / "2025-MM-DD-mise-en-money-emails.txt").write_text("Email 1: your first step\n")

    files = build({"misemoney": folder})

    bundle = files["posts-misemoney.md"]
    assert bundle.index("## 2024-12-02 · Welcome") < bundle.index("## 2025-02-10 · Time is the winner")
    assert "Compounding, plated\nhttps://misemoney.substack.com/p/time-is-the-winner\n\nLet's use a culinary analogy." in bundle
    assert "## 2025-MM-DD-mise-en-money-emails.txt\n\nEmail 1: your first step" in bundle
    catalog = files["posts-catalog.md"]
    assert "| 2025-02-10 | Time is the winner | Compounding, plated | 5 | https://misemoney.substack.com/p/time-is-the-winner |" in catalog
    assert "misemoney: 2 posts, 11 words" in catalog
