"""Merge each substack's saved posts into one bundle file plus a post catalog, for uploading to an AI advisor.

    .venv/bin/python bundle.py ~/Documents/memory/writer/advisor-context
"""
import json
import sys
import tomllib
from pathlib import Path


def parse(path):
    """A saved post's frontmatter fields and body; other files are all body."""
    text = path.read_text(encoding="utf-8")
    if path.suffix != ".md" or not text.startswith("---\n"):
        return {}, text.strip()
    head, body = text[4:].split("\n---\n", 1)
    fields = {}
    for line in head.splitlines():
        key, value = line.split(": ", 1)
        fields[key] = json.loads(value) if value.startswith('"') else value
    return fields, body.strip()


def build(pubs):
    files, catalog = {}, ["# Post catalog", ""]
    for pub, folder in pubs.items():
        sections, rows, words = [f"# {pub}: all posts", ""], [], 0
        for path in sorted(Path(folder).expanduser().iterdir()):
            if path.name.startswith("."):
                continue
            fields, body = parse(path)
            if not fields:
                sections += [f"## {path.name}", "", body, ""]
                continue
            count = len(body.split())
            words += count
            sections += [f"## {fields['date']} · {fields['title']}",
                         *([fields["subtitle"]] if fields["subtitle"] else []), fields["url"], "", body, ""]
            cells = [fields["date"], fields["title"], fields["subtitle"], str(count), fields["url"]]
            rows.append("| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |")
        files[f"posts-{pub}.md"] = "\n".join(sections)
        catalog += [f"## {pub}", "", f"{pub}: {len(rows)} posts, {words} words", "",
                    "| date | title | subtitle | words | url |", "|---|---|---|---|---|", *rows, ""]
    files["posts-catalog.md"] = "\n".join(catalog)
    return files


def main():
    out_dir = Path(sys.argv[1]).expanduser()
    pubs = tomllib.loads((Path(__file__).parent / "pubs.toml").read_text())
    for name, text in build(pubs).items():
        (out_dir / name).write_text(text, encoding="utf-8")
        print(f"wrote {out_dir / name}")


if __name__ == "__main__":
    main()
