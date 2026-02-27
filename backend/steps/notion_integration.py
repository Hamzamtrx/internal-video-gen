"""Notion API integration for video queue management.

Fetches videos marked as "Ready for Editing" from Notion,
downloads their scripts from linked Google Docs, and
updates status through the pipeline.

Uses direct HTTP requests (not notion-client) for reliability.
"""

import re
import requests
from typing import Optional
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config

NOTION_API_VERSION = "2022-06-28"
NOTION_API_BASE = "https://api.notion.com/v1"


def _get_headers() -> dict:
    """Get Notion API headers."""
    return {
        "Authorization": f"Bearer {Config.NOTION_API_KEY}",
        "Content-Type": "application/json",
        "Notion-Version": NOTION_API_VERSION,
    }


def test_connection() -> dict:
    """Test Notion API connectivity.

    Returns:
        {"success": True, "message": "..."} or {"success": False, "error": "..."}
    """
    if not Config.NOTION_API_KEY:
        return {"success": False, "error": "NOTION_API_KEY not configured"}

    if not Config.NOTION_DATABASE_ID:
        return {"success": False, "error": "NOTION_DATABASE_ID not configured"}

    try:
        resp = requests.get(
            f"{NOTION_API_BASE}/databases/{Config.NOTION_DATABASE_ID}",
            headers=_get_headers(),
            timeout=10,
        )

        if resp.status_code == 200:
            db = resp.json()
            title = ""
            if db.get("title"):
                title = "".join([t.get("plain_text", "") for t in db["title"]])
            return {
                "success": True,
                "message": f"Connected to database: {title or Config.NOTION_DATABASE_ID}",
                "database_id": Config.NOTION_DATABASE_ID,
                "database_title": title,
            }
        else:
            return {"success": False, "error": f"API error {resp.status_code}: {resp.text[:200]}"}

    except Exception as e:
        return {"success": False, "error": f"Connection failed: {str(e)}"}


def get_ready_videos() -> list[dict]:
    """Fetch all videos with status 'Ready for Editing'.

    Returns list of:
    {
        "notion_page_id": "xxx",
        "title": "Video Title",
        "google_doc_url": "https://docs.google.com/...",
        "status": "Ready for Editing",
        "concept_type": "UGC",
        "creator_name": "...",
        "due_date": "2026-02-27",
        "created_time": "2026-02-27T...",
    }
    """
    if not Config.NOTION_API_KEY or not Config.NOTION_DATABASE_ID:
        print("Notion: API key or database ID not configured")
        return []

    try:
        # Query database for items with Status = "Ready for Editing"
        # Status is a select property, not a status property
        resp = requests.post(
            f"{NOTION_API_BASE}/databases/{Config.NOTION_DATABASE_ID}/query",
            headers=_get_headers(),
            json={
                "filter": {
                    "property": "Status",
                    "select": {
                        "equals": "Ready for Editing"
                    }
                },
                "sorts": [
                    {"property": "Due Date", "direction": "ascending"}
                ]
            },
            timeout=30,
        )

        if resp.status_code != 200:
            print(f"Notion API error: {resp.status_code} - {resp.text[:200]}")
            return []

        data = resp.json()
        items = []

        for page in data.get("results", []):
            item = parse_notion_page(page)
            if item:
                items.append(item)

        print(f"Notion: Found {len(items)} items ready for editing")
        return items

    except Exception as e:
        print(f"Notion error: {e}")
        return []


def parse_notion_page(page: dict) -> Optional[dict]:
    """Parse a Notion page into our standard format."""
    try:
        page_id = page.get("id", "")
        properties = page.get("properties", {})

        # Extract title from "Concept Name" or fallback to page title
        title = ""
        for title_key in ["Concept Name", "Name", "Title"]:
            title_prop = properties.get(title_key, {})
            if title_prop.get("title"):
                title = "".join([t.get("plain_text", "") for t in title_prop["title"]])
                break
            elif title_prop.get("rich_text"):
                title = "".join([t.get("plain_text", "") for t in title_prop["rich_text"]])
                break

        # Extract Status (select type)
        status = ""
        status_prop = properties.get("Status", {})
        if status_prop.get("select"):
            status = status_prop["select"].get("name", "")

        # Extract Script URL (Google Doc link)
        google_doc_url = ""
        script_prop = properties.get("Script", {})
        if script_prop.get("url"):
            google_doc_url = script_prop["url"]

        # Extract Concept Type
        concept_type = ""
        concept_prop = properties.get("Concept Type", {})
        if concept_prop.get("select"):
            concept_type = concept_prop["select"].get("name", "")

        # Extract Creator Name
        creator_name = ""
        creator_prop = properties.get("Creator Name", {})
        if creator_prop.get("rich_text"):
            creator_name = "".join([t.get("plain_text", "") for t in creator_prop["rich_text"]])

        # Extract Due Date
        due_date = ""
        due_prop = properties.get("Due Date", {})
        if due_prop.get("date"):
            due_date = due_prop["date"].get("start", "")

        # Extract Delivery Date
        delivery_date = ""
        delivery_prop = properties.get("Delivery date", {})
        if delivery_prop.get("date"):
            delivery_date = delivery_prop["date"].get("start", "")

        # Extract Brand
        brand = ""
        brand_prop = properties.get("Brand", {})
        if brand_prop.get("select"):
            brand = brand_prop["select"].get("name", "")
        elif brand_prop.get("relation"):
            # Brand might be a relation - get first one's name
            brand = f"(relation: {len(brand_prop['relation'])} items)"

        return {
            "notion_page_id": page_id,
            "title": title or f"Untitled ({page_id[:8]}...)",
            "google_doc_url": google_doc_url,
            "status": status,
            "concept_type": concept_type,
            "creator_name": creator_name,
            "due_date": due_date,
            "delivery_date": delivery_date,
            "brand": brand,
            "created_time": page.get("created_time", ""),
        }

    except Exception as e:
        print(f"Error parsing Notion page: {e}")
        return None


def extract_google_doc_id(url: str) -> Optional[str]:
    """Extract document ID from a Google Docs URL.

    Handles various URL formats:
    - https://docs.google.com/document/d/{ID}/edit
    - https://docs.google.com/document/d/{ID}/edit?usp=sharing
    - https://docs.google.com/document/d/{ID}
    """
    if not url:
        return None

    # Pattern: /d/{doc_id}/ or /d/{doc_id}? or /d/{doc_id}$
    match = re.search(r'/d/([a-zA-Z0-9_-]+)', url)
    if match:
        return match.group(1)

    return None


def fetch_google_doc_content(doc_url: str) -> Optional[str]:
    """Download Google Doc as plain text.

    Uses export URL: https://docs.google.com/document/d/{ID}/export?format=txt
    No OAuth needed if doc is shared with "anyone with link".

    Returns the document text content, or None if failed.
    """
    doc_id = extract_google_doc_id(doc_url)
    if not doc_id:
        print(f"Could not extract doc ID from URL: {doc_url}")
        return None

    export_url = f"https://docs.google.com/document/d/{doc_id}/export?format=txt"

    try:
        response = requests.get(export_url, timeout=30)

        if response.status_code == 200:
            content = response.text
            print(f"Fetched Google Doc: {len(content)} characters")
            return content
        elif response.status_code == 404:
            print(f"Google Doc not found or not shared: {doc_url}")
            return None
        else:
            print(f"Failed to fetch Google Doc: HTTP {response.status_code}")
            return None

    except requests.RequestException as e:
        print(f"Error fetching Google Doc: {e}")
        return None


def update_notion_status(page_id: str, status: str) -> bool:
    """Update a Notion page's status.

    Valid statuses: 'Processing', 'Review', 'Complete'

    Returns True if successful.
    """
    if not Config.NOTION_API_KEY:
        print("Notion: API key not configured")
        return False

    try:
        resp = requests.patch(
            f"{NOTION_API_BASE}/pages/{page_id}",
            headers=_get_headers(),
            json={
                "properties": {
                    "Status": {
                        "select": {
                            "name": status
                        }
                    }
                }
            },
            timeout=10,
        )

        if resp.status_code == 200:
            print(f"Notion: Updated page {page_id[:8]}... status to '{status}'")
            return True
        else:
            print(f"Notion API error updating status: {resp.status_code} - {resp.text[:200]}")
            return False

    except Exception as e:
        print(f"Error updating Notion status: {e}")
        return False


def fetch_and_parse_video(notion_item: dict, parse_script_fn=None) -> Optional[dict]:
    """Fetch Google Doc and parse into script format.

    1. Extract doc ID from URL
    2. Download as text
    3. Parse using provided parse function (or return raw text)
    4. Return script dict with notion_page_id attached

    Args:
        notion_item: Item from get_ready_videos()
        parse_script_fn: Function to parse script text into scenes (optional)

    Returns:
        Parsed script dict with notion_page_id, or None if failed
    """
    doc_url = notion_item.get("google_doc_url", "")
    if not doc_url:
        print(f"No Google Doc URL for: {notion_item.get('title', 'Unknown')}")
        return None

    # Fetch document content
    content = fetch_google_doc_content(doc_url)
    if not content:
        return None

    # Parse into script format if function provided
    if parse_script_fn:
        try:
            script = parse_script_fn(content)
            if script:
                script["notion_page_id"] = notion_item.get("notion_page_id")
                script["notion_title"] = notion_item.get("title")
                return script
        except Exception as e:
            print(f"Error parsing script: {e}")
            return None

    # Return raw content with metadata
    return {
        "notion_page_id": notion_item.get("notion_page_id"),
        "notion_title": notion_item.get("title"),
        "raw_content": content,
        "google_doc_url": doc_url,
    }


def get_all_ready_with_scripts(parse_script_fn=None) -> list[dict]:
    """Fetch all ready videos and their parsed scripts.

    Convenience function that:
    1. Gets all "Ready for Editing" items
    2. Fetches and parses each Google Doc
    3. Returns list of items with scripts attached

    Args:
        parse_script_fn: Function to parse script text into scenes

    Returns:
        List of items with "script" key containing parsed script
    """
    items = get_ready_videos()
    results = []

    for item in items:
        script_data = fetch_and_parse_video(item, parse_script_fn)
        if script_data:
            item["script"] = script_data
            results.append(item)
        else:
            # Include item even if script fetch failed
            item["script"] = None
            item["script_error"] = "Failed to fetch or parse Google Doc"
            results.append(item)

    return results
