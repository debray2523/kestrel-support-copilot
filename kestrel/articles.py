"""Load help articles (Markdown with a small front-matter block)."""
import os
from dataclasses import dataclass, field

from .sanitize import clean_article


@dataclass
class Article:
    id: str
    title: str
    category: str
    updated: str
    body: str                     # cleaned text the model sees
    path: str
    mtime: float
    removed: list[str] = field(default_factory=list)  # snippets stripped by the sanitizer


def parse(path: str) -> Article:
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    meta, body = {}, raw
    if raw.startswith("---"):
        _, head, body = raw.split("---", 2)
        for line in head.strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    clean, removed = clean_article(body.strip())
    aid = meta.get("id") or os.path.splitext(os.path.basename(path))[0]
    return Article(
        id=aid,
        title=meta.get("title", aid),
        category=meta.get("category", "general"),
        updated=meta.get("updated", ""),
        body=clean,
        path=path,
        mtime=os.path.getmtime(path),
        removed=removed,
    )


def load_dir(directory: str) -> dict[str, Article]:
    out = {}
    for name in sorted(os.listdir(directory)):
        if name.endswith(".md"):
            a = parse(os.path.join(directory, name))
            out[a.id] = a
    return out
