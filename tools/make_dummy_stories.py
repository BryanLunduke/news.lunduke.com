#!/usr/bin/env python3
"""Write dummy stories for pagination testing. Does not touch content/."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
TOPICS = json.loads((ROOT / "topics.json").read_text(encoding="utf-8"))["topics"]
CT = ZoneInfo("America/Chicago")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate dummy stories for pagination tests")
    parser.add_argument("--out", required=True, help="output content directory")
    parser.add_argument("--count", type=int, default=130, help="number of dummy stories")
    args = parser.parse_args()

    out = Path(args.out)
    stories_dir = out / "stories"
    images_dir = out / "images"
    stories_dir.mkdir(parents=True, exist_ok=True)
    images_dir.mkdir(parents=True, exist_ok=True)

    start = datetime(2026, 12, 30, 18, 0, tzinfo=CT)
    slugs = [topic["slug"] for topic in TOPICS]
    for i in range(args.count):
        published = start - timedelta(hours=i)
        # Keep linux-bsd above 50 so topic pagination can be checked.
        if i < 70:
            topics = ["linux-bsd"] if i % 2 == 0 else ["linux-bsd", "open-source"]
        else:
            topic = slugs[i % len(slugs)]
            extra = slugs[(i + 3) % len(slugs)]
            topics = [topic] if topic == extra else [topic, extra]
        story_id = f"dummy-story-{i + 1:03d}"
        payload = {
            "id": story_id,
            "title": f"Dummy story {i + 1:03d} for pagination testing",
            "published": published.isoformat(),
            "topics": topics,
            "summary": f"Dummy summary {i + 1:03d} used only to verify pagination and archives.",
            "body": f"Dummy story {i + 1:03d}.\n\nThis file is for local pagination testing only.",
            "sources": [{"url": "https://example.com/dummy", "label": "Dummy source"}],
            "screenshots": [],
        }
        (stories_dir / f"{story_id}.json").write_text(
            json.dumps(payload, indent=2) + "\n", encoding="utf-8"
        )

    print(f"Wrote {args.count} dummy stories to {stories_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
