"""Update the merged open-source PRs table in README.md."""

from __future__ import annotations

import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

USERNAME = "Vansh-Pathak-24"
EXCLUDED_REPOS = {
    "xDarkPhoneix/Git-GitHub-Assignment",
}
START_MARKER = "<!-- MERGED-PRS:START -->"
END_MARKER = "<!-- MERGED-PRS:END -->"
README_PATH = Path(__file__).resolve().parents[2] / "README.md"


def fetch_merged_prs() -> list[dict]:
    query = f"is:pr author:{USERNAME} is:merged -user:{USERNAME}"
    params = urllib.parse.urlencode(
        {"q": query, "sort": "updated", "order": "desc", "per_page": "100"}
    )
    url = f"https://api.github.com/search/issues?{params}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-readme",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    items = []
    for item in payload.get("items", []):
        repo_url = item.get("repository_url", "")
        repo = repo_url.split("/repos/", 1)[-1]
        if not repo or repo in EXCLUDED_REPOS:
            continue
        items.append(
            {
                "repo": repo,
                "number": item["number"],
                "title": item["title"],
                "url": item["html_url"],
                "merged_date": (item.get("closed_at") or "")[:10],
            }
        )

    items.sort(key=lambda x: (x["merged_date"], x["number"]), reverse=True)
    return items


def render_table(prs: list[dict]) -> str:
    lines = [
        "| Repository | Pull Request | Merged |",
        "| :--- | :--- | :--- |",
    ]
    for pr in prs:
        repo = pr["repo"]
        title = pr["title"].replace("|", "\\|").strip()
        lines.append(
            f"| [{repo}](https://github.com/{repo}) "
            f"| [#{pr['number']} — {title}]({pr['url']}) "
            f"| {pr['merged_date']} |"
        )
    return "\n".join(lines)


def main() -> None:
    prs = fetch_merged_prs()
    if not prs:
        return

    table = render_table(prs)
    content = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
        re.DOTALL,
    )
    replacement = f"{START_MARKER}\n{table}\n{END_MARKER}"
    updated, count = pattern.subn(replacement, content, count=1)
    if count != 1:
        raise RuntimeError("Merged PR markers not found in README.md")

    if updated != content:
        README_PATH.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
