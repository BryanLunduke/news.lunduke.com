#!/usr/bin/env python3
"""Create a story JSON file and a WebP screenshot for News.Lunduke.com."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from to_webp import convert  # noqa: E402

STORIES = ROOT / "content" / "stories"
IMAGES = ROOT / "content" / "images"
TOPICS = ROOT / "topics.json"
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def load_topics() -> list[dict]:
    data = json.loads(TOPICS.read_text(encoding="utf-8"))
    return data["topics"]


def load_topic_slugs() -> set[str]:
    return {t["slug"] for t in load_topics()}


def topic_help() -> str:
    return ", ".join(t["slug"] for t in load_topics())


def die(message: str) -> None:
    raise SystemExit(message)


def parse_source(value: str) -> dict:
    if "|" not in value:
        die("each --source must be URL|Label")
    url, label = value.split("|", 1)
    url, label = url.strip(), label.strip()
    if not url or not label:
        die("each --source must be URL|Label")
    return {"url": url, "label": label}


def story_from_args(args: argparse.Namespace) -> dict:
    body = args.body
    if args.body_file:
        body = Path(args.body_file).read_text(encoding="utf-8")
    if not body:
        die("provide --body or --body-file")
    sources = [parse_source(item) for item in args.source]
    screenshots = []
    if args.screenshot:
        if not args.screenshot_alt or not args.screenshot_credit:
            die("--screenshot requires --screenshot-alt and --screenshot-credit")
        screenshots.append(
            {
                "src": args.screenshot,
                "alt": args.screenshot_alt,
                "credit": args.screenshot_credit,
            }
        )
    return {
        "id": args.id,
        "title": args.title,
        "published": args.published,
        "topics": [t.strip() for t in args.topics.split(",") if t.strip()],
        "summary": args.summary,
        "body": body,
        "sources": sources,
        "screenshots": screenshots,
    }


def story_from_stdin() -> dict:
    raw = sys.stdin.read()
    if not raw.strip():
        die("stdin was empty")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        die(f"stdin JSON is invalid: {exc}")
    if not isinstance(data, dict):
        die("stdin JSON must be an object")
    return data


def validate(story: dict) -> dict:
    required = ["id", "title", "published", "topics", "summary", "body", "sources"]
    for key in required:
        if key not in story:
            die(f"missing {key}")
    story_id = str(story["id"]).strip()
    if not SLUG_RE.match(story_id):
        die("id must be a lowercase slug")
    topics = story["topics"]
    if isinstance(topics, str):
        topics = [t.strip() for t in topics.split(",") if t.strip()]
    if not isinstance(topics, list) or not topics:
        die("story must have at least one topic")
    known = load_topic_slugs()
    for topic in topics:
        if topic not in known:
            die(f"unknown topic '{topic}'")
    try:
        published = datetime.fromisoformat(str(story["published"]))
    except ValueError:
        die("published must be an ISO timestamp with timezone")
    if published.tzinfo is None:
        die("published must include a timezone")
    sources = story["sources"]
    if not isinstance(sources, list) or not sources:
        die("missing primary source")
    cleaned_sources = []
    for source in sources:
        if isinstance(source, str):
            cleaned_sources.append(parse_source(source))
        elif isinstance(source, dict) and source.get("url") and source.get("label"):
            cleaned_sources.append({"url": source["url"], "label": source["label"]})
        else:
            die("each source needs url and label")
    screenshots = story.get("screenshots") or []
    if not isinstance(screenshots, list):
        die("screenshots must be a list")
    return {
        "id": story_id,
        "title": str(story["title"]).strip(),
        "published": str(story["published"]).strip(),
        "topics": topics,
        "summary": str(story["summary"]).strip(),
        "body": str(story["body"]).strip(),
        "sources": cleaned_sources,
        "screenshots": screenshots,
        "video": story.get("video"),
        "watch": story.get("watch"),
    }


def write_story(story: dict, force: bool) -> Path:
    dest = STORIES / f"{story['id']}.json"
    if dest.exists() and not force:
        die(f"{dest} already exists (pass --force to overwrite)")

    out_shots = []
    for i, shot in enumerate(story["screenshots"]):
        if not isinstance(shot, dict):
            die("each screenshot must be an object")
        src = shot.get("src") or shot.get("path")
        alt = shot.get("alt")
        credit = shot.get("credit")
        if not src or not alt or not credit:
            die("each screenshot needs src/path, alt, and credit")
        src_path = Path(src)
        if not src_path.is_file():
            candidate = ROOT / src
            if candidate.is_file():
                src_path = candidate
            else:
                die(f"screenshot file not found: {src}")
        name = story["id"] if i == 0 else f"{story['id']}-{i + 1}"
        rel = f"images/{name}.webp"
        convert(src_path, IMAGES / f"{name}.webp")
        out_shots.append({"path": rel, "alt": alt, "credit": credit})

    payload = {
        "id": story["id"],
        "title": story["title"],
        "published": story["published"],
        "topics": story["topics"],
        "summary": story["summary"],
        "body": story["body"],
        "sources": story["sources"],
        "screenshots": out_shots,
    }
    video = story.get("video")
    if video:
        if not isinstance(video, dict):
            die("video must be an object")
        src = video.get("src") or video.get("thumbnail")
        alt = video.get("alt")
        youtube = video.get("youtube")
        if not src or not alt or not youtube:
            die("video needs youtube, src/thumbnail, and alt")
        src_path = Path(src)
        if not src_path.is_file():
            candidate = ROOT / src
            content_candidate = ROOT / "content" / str(src).lstrip("/")
            if candidate.is_file():
                src_path = candidate
            elif content_candidate.is_file():
                src_path = content_candidate
            else:
                die(f"video thumbnail not found: {src}")
        rel = f"images/{story['id']}.webp"
        dest_img = IMAGES / f"{story['id']}.webp"
        if src_path.resolve() != dest_img.resolve():
            convert(src_path, dest_img)
        payload["video"] = {"youtube": str(youtube).strip(), "thumbnail": rel, "alt": str(alt).strip()}
    if story.get("watch"):
        payload["watch"] = story["watch"]
    STORIES.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return dest


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create a News.Lunduke.com story JSON and WebP screenshot"
    )
    parser.add_argument("--stdin", action="store_true", help="read one story JSON object from stdin")
    parser.add_argument("--id")
    parser.add_argument("--title")
    parser.add_argument(
        "--published",
        help="pass pickup time as an ISO timestamp with timezone",
    )
    parser.add_argument(
        "--topics",
        help="comma-separated topic slugs from topics.json: " + topic_help(),
    )
    parser.add_argument("--summary")
    parser.add_argument("--body")
    parser.add_argument("--body-file")
    parser.add_argument("--source", action="append", default=[], help="URL|Label; first is primary")
    parser.add_argument("--screenshot", help="path to a PNG, JPEG, or WebP screenshot")
    parser.add_argument("--screenshot-alt")
    parser.add_argument("--screenshot-credit")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    if args.stdin:
        story = story_from_stdin()
    else:
        missing = [name for name in ("id", "title", "published", "topics", "summary") if not getattr(args, name)]
        if missing or not args.source:
            die("required: --id --title --published --topics --summary --source URL|Label, plus --body or --body-file")
        story = story_from_args(args)

    dest = write_story(validate(story), args.force)
    print(dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
