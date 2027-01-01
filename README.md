# News.Lunduke.com

Tech News.  No Weird Politics.  Powered by The Lunduke Journal.

This repository builds the static site for [news.lunduke.com](https://news.lunduke.com). Stories are JSON files. `python3 build.py` writes HTML, topic pages, and RSS into `output/`. Built HTML is not committed.

Page hits are counted with a cookieless GoatCounter pixel.

## Layout

```
build.py                 Site generator (Python 3 standard library)
topics.json              Topic slugs and labels
content/stories/         One JSON file per story
content/pages/about.md   About page source
content/images/          Story screenshots (WebP)
content/LICENSE          CC BY-SA 4.0 for the articles
static/style.css         Site stylesheet, matching the approved B2 design
static/search.js         Search page script
tools/new_story.py       Create a story JSON and WebP screenshot
tools/to_webp.py         Convert a screenshot to WebP
tools/make_dummy_stories.py  Temporary dummy stories for pagination tests
.github/workflows/pages.yml
LICENSE                  MIT for the code
```

## Build

```
python3 build.py
```

The generator reads `topics.json` and every file in `content/stories/`. It fails the build if a story has no topic, an unknown topic, no primary source, or a screenshot path that does not exist.

Output goes to `output/`:

- `/` homepage, the 50 newest stories, reverse chronological, grouped by date
- `/page/2/`, `/page/3/`, … older homepage pages of 50 stories each
- `/YYYY/MM/DD/` daily archive for each day that has stories
- `/YYYY/MM/DD/slug/` one page per story
- `/about/` About page
- `/search/` story search; `/search/index.json` and `/search/index-YYYY.json` are the search index
- `/topics/<slug>/` latest 50 stories in that topic
- `/topics/<slug>/page/2/` older topic pages
- `/rss.xml` and `/rss-<slug>.xml` RSS 2.0 feeds, latest 50 items
- `/404.html` not-found page
- `/robots.txt` and `/sitemap.xml`
- `/favicon.svg`, `/favicon.ico`, and `/apple-touch-icon.png`

Listings link the date header to the daily archive. Homepage and topic pages use numbered pagination. When a topic selection or block is saved, the list is filled from /stories-index.json, 50 matching stories per page, with ?p=2 and so on for later pages of matches. The index contains only the newest 1,000 stories (STORIES_INDEX_LIMIT in build.py); the last page of filtered results then links to the archives for older stories. Static unfiltered pages paginate through every story. Story lists show all topics by default. Select one or more topics to show stories in any of those topics. **Block topics** hides every story with a blocked topic. These preferences are saved in the browser's local storage, with a cookie fallback. Search matches whole words in titles, summaries, and topic labels, and a multi-word query must match every word.

For pagination testing only, generate dummy stories outside `content/`:

```
python3 tools/make_dummy_stories.py --out /tmp/nl-dummy --count 130
python3 build.py --content /tmp/nl-dummy --out /tmp/nl-dummy-out
```

Preview locally:

```
python3 build.py
python3 -m http.server --directory output 8000
```

## Topics

`topics.json` lists every topic, in filter-bar order. The approved mockup labeled one topic “Big Tech” while using the slug `platforms`. This site uses the slug `big-tech` and the label `Big Tech`.

Current topics: Linux & BSD, Open Source, Foundations, Security, AI, Politics, Legal, Big Tech, Hardware, Retro, Op-Ed. Age Verification stories use `legal`. Op-Ed (`op-ed`) is for opinion and editorial pieces, including Lunduke Journal episodes and, later, the editor's own articles and other shows. It is last in the topic order, after Retro.

## Add a story

News-pass bots should use `tools/new_story.py`. It writes `content/stories/<id>.json` and converts a screenshot into `content/images/<id>.webp`. Topic slugs must come from `topics.json`.

From arguments:

```
python3 tools/new_story.py \
  --id example-story \
  --title "Example headline" \
  --published "2026-12-30T10:31:00-06:00" \
  --topics "linux-bsd,open-source" \

  --summary "One or two sentences for the homepage and RSS." \
  --body-file story.txt \
  --source "https://example.com/primary|Primary source label" \
  --source "https://example.com/other|Secondary source label" \
  --screenshot shot.png \
  --screenshot-alt "What the screenshot shows" \
  --screenshot-credit "Credit line for the original source."
```

From stdin, pass one JSON object. Screenshot entries may use `src` (a local file to convert) or `path` (an existing file under `content/`):

```
python3 tools/new_story.py --stdin <<'EOF'
{
  "id": "example-story",
  "title": "Example headline",
  "published": "2026-12-30T10:31:00-06:00",
  "topics": ["linux-bsd", "open-source"],
  "summary": "One or two sentences for the homepage and RSS.",
  "body": "First paragraph.\n\n• A bullet\n• Another bullet\n\nClosing paragraph.",
  "sources": [
    {"url": "https://example.com/primary", "label": "Primary source label"}
  ],
  "screenshots": [
    {
      "src": "shot.png",
      "alt": "What the screenshot shows",
      "credit": "Credit line for the original source."
    }
  ]
}
EOF
```

Then rebuild with `python3 build.py`. Commit the JSON and WebP files.

Story body is plain text: paragraphs separated by blank lines, and bullet lists whose lines start with `•`, `-`, or `*`. Do not put HTML in story fields. The generator escapes everything.

`published` is the time the news pass picked the story up, as an ISO timestamp with a timezone. `tools/new_story.py` requires it and does not default it to the current time. Pages display that time in US Central with a CT label. Story URLs and day archives use this pass pickup date.

WebP conversion uses Pillow if installed, otherwise `ffmpeg` or `cwebp`. Target size is roughly 40–120 KB.

## Licenses

- Code: MIT (`LICENSE`)
- Articles: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) (`content/LICENSE`)

Third-party screenshots belong to their original sources and are not covered by CC BY-SA.

## Video stories

Opinion and editorial video stories use optional `video` and `watch` fields. They must include the `op-ed` topic, plus any subject topics that fit. Op-Ed is last in `topics.json`, after Retro. Do not create a separate show topic.

The story page shows the title, a click-to-play thumbnail stored locally, then the watch list, then the plain-text body. The page does not request YouTube until the reader clicks play, and then it loads the youtube-nocookie embed. Without JavaScript, the page links to YouTube.

`tools/new_story.py --stdin` keeps `video` and `watch`. A video thumbnail may be passed as `src`, a local image to convert, or as an existing `thumbnail` path under `content/`.
