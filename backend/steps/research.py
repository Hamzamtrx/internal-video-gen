"""Research module for gathering insights from Reddit, TikTok, and web."""

import json
import re
import os
import requests
import time
from typing import Optional
import anthropic
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config

# Apify API key for TikTok scraping
APIFY_API_KEY = os.getenv("APIFY_API_KEY", "")


def search_reddit(query: str, subreddits: list[str] = None, limit: int = 10) -> list[dict]:
    """Search Reddit for relevant discussions."""
    results = []

    # Default health/supplement related subreddits
    if not subreddits:
        subreddits = [
            "Supplements",
            "nutrition",
            "HealthyFood",
            "WomensHealth",
            "PCOS",
            "Hypothyroidism",
            "ChronicFatigue",
            "HairLoss",
            "SkincareAddiction",
        ]

    headers = {
        "User-Agent": "MTRX-Research/1.0 (research bot for ad copywriting)"
    }

    # Search across Reddit
    try:
        search_url = f"https://www.reddit.com/search.json?q={requests.utils.quote(query)}&limit={limit}&sort=relevance&t=year"
        resp = requests.get(search_url, headers=headers, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            for post in data.get("data", {}).get("children", []):
                p = post.get("data", {})
                results.append({
                    "title": p.get("title", ""),
                    "selftext": p.get("selftext", "")[:500],  # Limit text length
                    "subreddit": p.get("subreddit", ""),
                    "score": p.get("score", 0),
                    "num_comments": p.get("num_comments", 0),
                    "url": f"https://reddit.com{p.get('permalink', '')}",
                })
    except Exception as e:
        print(f"Reddit search error: {e}")

    # Also search specific subreddits for more targeted results
    for subreddit in subreddits[:3]:  # Limit to avoid rate limiting
        try:
            sub_url = f"https://www.reddit.com/r/{subreddit}/search.json?q={requests.utils.quote(query)}&restrict_sr=1&limit=5&sort=relevance&t=year"
            resp = requests.get(sub_url, headers=headers, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                for post in data.get("data", {}).get("children", []):
                    p = post.get("data", {})
                    results.append({
                        "title": p.get("title", ""),
                        "selftext": p.get("selftext", "")[:500],
                        "subreddit": p.get("subreddit", ""),
                        "score": p.get("score", 0),
                        "num_comments": p.get("num_comments", 0),
                        "url": f"https://reddit.com{p.get('permalink', '')}",
                    })
        except Exception as e:
            print(f"Subreddit search error for r/{subreddit}: {e}")

    # Dedupe by title
    seen = set()
    unique = []
    for r in results:
        if r["title"] not in seen:
            seen.add(r["title"])
            unique.append(r)

    # Sort by engagement
    unique.sort(key=lambda x: x["score"] + x["num_comments"] * 2, reverse=True)
    return unique[:15]  # Return top 15


def web_search_duckduckgo(query: str, limit: int = 10) -> list[dict]:
    """Search the web using DuckDuckGo HTML (no API key needed)."""
    results = []

    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    }

    try:
        # Use DuckDuckGo HTML search
        url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(query)}"
        resp = requests.get(url, headers=headers, timeout=10)

        if resp.status_code == 200:
            # Simple regex parsing for results
            # Find result links and snippets
            pattern = r'<a rel="nofollow" class="result__a" href="([^"]+)"[^>]*>([^<]+)</a>.*?<a class="result__snippet"[^>]*>([^<]+)</a>'
            matches = re.findall(pattern, resp.text, re.DOTALL)

            for url, title, snippet in matches[:limit]:
                results.append({
                    "title": title.strip(),
                    "snippet": snippet.strip(),
                    "url": url,
                })
    except Exception as e:
        print(f"Web search error: {e}")

    return results


def search_tiktok(query: str, limit: int = 20) -> list[dict]:
    """
    Search TikTok for relevant videos using Apify.
    Returns video captions, descriptions, and engagement metrics.
    """
    if not APIFY_API_KEY:
        print("Apify API key not configured, skipping TikTok search")
        return []

    results = []

    try:
        # Use Apify's TikTok Scraper actor
        # Actor ID: clockworks/free-tiktok-scraper (free tier)
        actor_id = "clockworks/free-tiktok-scraper"

        # Start the actor run
        run_url = f"https://api.apify.com/v2/acts/{actor_id}/runs"

        headers = {
            "Authorization": f"Bearer {APIFY_API_KEY}",
            "Content-Type": "application/json"
        }

        # Actor input for keyword search
        payload = {
            "excludePinnedPosts": False,
            "resultsPerPage": limit,
            "searchQueries": [query],
            "shouldDownloadCovers": False,
            "shouldDownloadSlideshowImages": False,
            "shouldDownloadSubtitles": False,
            "shouldDownloadVideos": False
        }

        # Start the run
        resp = requests.post(run_url, headers=headers, json=payload, timeout=30)

        if resp.status_code not in [200, 201]:
            print(f"TikTok scraper start failed: {resp.status_code} - {resp.text}")
            return []

        run_data = resp.json()
        run_id = run_data.get("data", {}).get("id")

        if not run_id:
            print("No run ID returned from Apify")
            return []

        # Wait for the run to complete (with timeout)
        status_url = f"https://api.apify.com/v2/actor-runs/{run_id}"
        max_wait = 60  # seconds
        waited = 0

        while waited < max_wait:
            status_resp = requests.get(status_url, headers=headers, timeout=10)
            if status_resp.status_code == 200:
                status = status_resp.json().get("data", {}).get("status")
                if status == "SUCCEEDED":
                    break
                elif status in ["FAILED", "ABORTED", "TIMED-OUT"]:
                    print(f"TikTok scraper run {status}")
                    return []
            time.sleep(3)
            waited += 3

        if waited >= max_wait:
            print("TikTok scraper timed out")
            return []

        # Get the results from the dataset
        dataset_url = f"https://api.apify.com/v2/actor-runs/{run_id}/dataset/items"
        dataset_resp = requests.get(dataset_url, headers=headers, timeout=30)

        if dataset_resp.status_code == 200:
            items = dataset_resp.json()

            for item in items[:limit]:
                results.append({
                    "text": item.get("text", ""),  # Video caption/description
                    "hashtags": item.get("hashtags", []),
                    "plays": item.get("playCount", 0),
                    "likes": item.get("diggCount", 0),
                    "comments": item.get("commentCount", 0),
                    "shares": item.get("shareCount", 0),
                    "author": item.get("authorMeta", {}).get("name", ""),
                    "url": item.get("webVideoUrl", ""),
                })

    except Exception as e:
        print(f"TikTok search error: {e}")

    # Sort by engagement (plays + likes + comments*10)
    results.sort(key=lambda x: x.get("plays", 0) + x.get("likes", 0) + x.get("comments", 0) * 10, reverse=True)

    return results


def research_for_brand(brand_config: dict, awareness: str = "problem_aware") -> dict:
    """
    Conduct research for a brand to inform angle generation.

    Returns a dict with:
    - reddit_insights: Key findings from Reddit discussions
    - web_insights: Key findings from web search
    - real_language: Actual phrases/words people use
    - pain_points: Specific frustrations discovered
    - failed_solutions: What people have tried that didn't work
    """

    brand_name = brand_config.get("brand", "")
    product_name = brand_config.get("product_name", "")
    symptoms = brand_config.get("symptoms", [])
    root_cause = brand_config.get("root_cause", "")
    failed_solutions = brand_config.get("failed_solutions", [])

    # Build search queries based on brand info
    queries = []

    # Symptom-based queries
    for symptom in symptoms[:3]:
        queries.append(f"{symptom} tried everything")
        queries.append(f"{symptom} what finally worked")

    # Root cause queries
    if root_cause:
        queries.append(f"{root_cause} symptoms")
        queries.append(f"{root_cause} reddit")

    # Failed solution queries
    for solution in failed_solutions[:2]:
        queries.append(f"{solution} didn't work")

    # Gather Reddit results
    all_reddit = []
    for query in queries[:5]:  # Limit queries to avoid rate limiting
        results = search_reddit(query)
        all_reddit.extend(results)

    # Gather web results
    all_web = []
    web_queries = [
        f"{symptoms[0] if symptoms else product_name} natural remedies",
        f"{root_cause} supplements that work",
        f"best {product_name} reviews",
    ]
    for query in web_queries[:3]:
        results = web_search_duckduckgo(query)
        all_web.extend(results)

    # Gather TikTok results for viral hooks and real language
    all_tiktok = []
    tiktok_queries = [
        f"{symptoms[0] if symptoms else ''} tried everything",
        f"{symptoms[1] if len(symptoms) > 1 else ''} what helped me",
        f"health journey {symptoms[0] if symptoms else ''}",
    ]
    for query in tiktok_queries:
        if query.strip():
            results = search_tiktok(query, limit=10)
            all_tiktok.extend(results)
            time.sleep(1)  # Rate limit between queries

    # Dedupe TikTok by text
    seen_tiktok = set()
    unique_tiktok = []
    for t in all_tiktok:
        text_key = t.get("text", "")[:100]
        if text_key and text_key not in seen_tiktok:
            seen_tiktok.add(text_key)
            unique_tiktok.append(t)
    all_tiktok = unique_tiktok[:15]

    # Use Claude to synthesize the research
    client = anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)

    synthesis_prompt = f"""Analyze this research data and extract insights for writing ad copy.

BRAND CONTEXT:
- Product: {product_name}
- Target symptoms: {', '.join(symptoms)}
- Root cause we address: {root_cause}
- Solutions that failed for these people: {', '.join(failed_solutions)}

REDDIT DISCUSSIONS FOUND:
{json.dumps(all_reddit[:10], indent=2)}

WEB SEARCH RESULTS:
{json.dumps(all_web[:8], indent=2)}

TIKTOK VIRAL CONTENT (pay close attention to hooks and language):
{json.dumps(all_tiktok[:10], indent=2)}

Extract and return a JSON object with:
{{
  "real_language": ["exact phrases people use to describe their struggle - 5-8 phrases"],
  "emotional_triggers": ["specific emotional moments/frustrations mentioned - 4-6 items"],
  "failed_attempts": ["specific things people tried that didn't work - 4-6 items"],
  "skepticism_points": ["what makes people skeptical/hesitant - 3-4 items"],
  "breakthrough_moments": ["what people describe as turning points - 3-4 items"],
  "unique_angles": ["fresh angle ideas based on this research - 3-4 ideas"],
  "competitor_gaps": ["what competitors aren't addressing that we could - 2-3 items"],
  "viral_hooks": ["attention-grabbing hooks from TikTok that could work for ads - 4-6 hooks"],
  "trending_phrases": ["trending phrases or slang from TikTok related to this topic - 3-5 phrases"]
}}

Focus on SPECIFIC, VISCERAL language - not generic descriptions.
Pay special attention to TikTok hooks - they're proven to grab attention.
Return ONLY valid JSON."""

    response = client.messages.create(
        model=Config.CLAUDE_MODEL,
        max_tokens=1500,
        messages=[{"role": "user", "content": synthesis_prompt}],
    )

    text = response.content[0].text
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]

    try:
        insights = json.loads(text.strip())
    except:
        insights = {
            "real_language": [],
            "emotional_triggers": [],
            "failed_attempts": [],
            "skepticism_points": [],
            "breakthrough_moments": [],
            "unique_angles": [],
            "competitor_gaps": [],
            "viral_hooks": [],
            "trending_phrases": [],
        }

    # Add raw data for reference
    insights["_raw_reddit_count"] = len(all_reddit)
    insights["_raw_web_count"] = len(all_web)
    insights["_raw_tiktok_count"] = len(all_tiktok)

    return insights
