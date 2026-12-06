import re
import feedparser
import duckdb
import pandas as pd
from datetime import datetime

NEWS_FEEDS = [
    ("Bleeding Cool Comics", "https://bleedingcool.com"),
    ("The Beat (Comics Business)", "https://comicsbeat.com"),
    ("CBR Comics News", "https://www.cbr.com/feed/"),
    ("ComicBook.com Comics", "https://comicbook.com")
]

# Watchlist keywords tied to your collection & collectible market catalysts
COLLECTION_KEYWORDS = [
    "black panther", "wakanda", "storm", "x-men", "blade", "miles morales",
    "spider-man", "batman", "superman", "tmnt", "ninja turtles", "ironheart",
    "moon girl", "cgc", "cbcs", "variant", "key issue", "first appearance", "auction"
]

def clean_html(raw_html: str) -> str:
    text = re.sub(r"<[^>]+>", "", raw_html or "")
    return re.sub(r"\s+", " ", text).strip()[:280]

def tag_relevance(title: str, summary: str) -> str:
    combined = f"{title} {summary}".lower()
    hits = [kw.title() for kw in COLLECTION_KEYWORDS if kw in combined]
    return ", ".join(dict.fromkeys(hits)) if hits else "General Industry"

def fetch_live_comic_news():
    articles = []
    fetched_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    for source_name, feed_url in NEWS_FEEDS:
        try:
            parsed = feedparser.parse(feed_url)
            for entry in parsed.entries[:15]:
                title = entry.get("title", "").strip()
                link = entry.get("link", "").strip()
                published = entry.get("published", entry.get("updated", "Recent"))
                summary = clean_html(entry.get("summary", entry.get("description", "")))
                if not title or not link:
                    continue

                tags = tag_relevance(title, summary)
                articles.append({
                    "source": source_name,
                    "title": title,
                    "published": published,
                    "collection_tags": tags,
                    "is_portfolio_match": tags != "General Industry",
                    "summary": summary,
                    "url": link,
                    "fetched_at": fetched_ts
                })
        except Exception as e:
            print(f"Skipped {source_name}: {e}")

    if articles:
        df = pd.DataFrame(articles).drop_duplicates(subset=["title"])
        con = duckdb.connect("comic_models/dev.duckdb")
        con.execute("CREATE OR REPLACE TABLE bronze.comic_industry_news AS SELECT * FROM df;")
        con.close()

        matches = df[df["is_portfolio_match"]]
        print(f"Ingested {len(df)} live comics news articles ({len(matches)} match your collection)!")
        print("\n=== TOP PORTFOLIO-RELEVANT HEADLINES ===")
        preview = matches if not matches.empty else df
        print(preview[["source", "collection_tags", "title"]].head(8).to_string(index=False))
    else:
        print("No articles retrieved—check network connectivity.")

if __name__ == "__main__":
    fetch_live_comic_news()
