"""Download raw MediaWiki source for every PRTS page under a title prefix."""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests


API = "https://prts.wiki/api.php"
INVALID_WINDOWS_CHARS = re.compile(r'[<>:"\\|?*]')
PROJECT_DIR = Path(__file__).resolve().parent.parent


def api_get(session: requests.Session, **params: str) -> dict:
    response = session.get(
        API,
        params={"format": "json", "formatversion": "2", **params},
        timeout=45,
    )
    response.raise_for_status()
    return response.json()


def list_titles(session: requests.Session, prefix: str) -> list[str]:
    titles: list[str] = []
    continuation: dict[str, str] = {}
    while True:
        payload = api_get(
            session,
            action="query",
            list="allpages",
            apprefix=prefix,
            apnamespace="0",
            aplimit="max",
            **continuation,
        )
        titles.extend(page["title"] for page in payload["query"]["allpages"])
        if "continue" not in payload:
            return titles
        continuation = payload["continue"]


def fetch_sources(session: requests.Session, titles: list[str]) -> dict[str, str]:
    sources: dict[str, str] = {}
    for start in range(0, len(titles), 50):
        batch = titles[start : start + 50]
        payload = api_get(
            session,
            action="query",
            prop="revisions",
            titles="|".join(batch),
            rvprop="content",
            rvslots="main",
        )
        for page in payload["query"]["pages"]:
            if page.get("missing"):
                continue
            revision = page.get("revisions", [{}])[0]
            sources[page["title"]] = revision.get("slots", {}).get("main", {}).get(
                "content", ""
            )
    return sources


def safe_segment(segment: str) -> str:
    cleaned = INVALID_WINDOWS_CHARS.sub("_", segment).rstrip(". ")
    return cleaned or "_"


def title_path(output: Path, title: str) -> Path:
    parts = [safe_segment(part) for part in title.split("/")]
    return output.joinpath(*parts[:-1], parts[-1] + ".txt")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("prefix")
    parser.add_argument(
        "--output", default=PROJECT_DIR / "prts-wiki", type=Path
    )
    args = parser.parse_args()

    session = requests.Session()
    session.headers["User-Agent"] = (
        "ak-wei PRTS source archiver/1.0 (plain-text research archive)"
    )
    titles = list_titles(session, args.prefix)
    sources = fetch_sources(session, titles)

    manifest = []
    for title in titles:
        if title not in sources:
            continue
        path = title_path(args.output, title)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(sources[title], encoding="utf-8", newline="\n")
        manifest.append(
            {
                "title": title,
                "file": path.relative_to(args.output).as_posix(),
                "characters": len(sources[title]),
            }
        )

    manifest_path = args.output / "prts-prefix-manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "prefix": args.prefix,
                "crawledAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "count": len(manifest),
                "pages": manifest,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"Saved {len(manifest)} pages under {args.output}")


if __name__ == "__main__":
    main()
