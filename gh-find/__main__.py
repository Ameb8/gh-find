import os
import json
import requests
from datetime import datetime, timezone
from dateutil.parser import parse as parse_date
from dotenv import load_dotenv

load_dotenv()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

HEADERS = {
    "Accept": "application/vnd.github+json",
}

if GITHUB_TOKEN:
    HEADERS["Authorization"] = f"Bearer {GITHUB_TOKEN}"

SEARCHES = [
    # fresh AI infra
    "language:Python topic:agent created:>2026-03-01 stars:5..200 archived:false",

    # small TS tools
    "language:TypeScript created:>2026-04-01 stars:10..150 archived:false",

    # rust infra
    "language:Rust created:>2026-03-15 stars:5..100 archived:false",

    # contributor-friendly
    "good-first-issues:>2 stars:5..300 archived:false",

    # maintainers asking for help
    "\"help wanted\" in:readme stars:5..200",

    # small but active
    "stars:10..250 pushed:>2026-05-01 size:<50000",

    # AI tooling
    "topic:llm language:Python stars:5..150 created:>2026-03-01",

    # agent frameworks
    "topic:ai-agent stars:5..200 pushed:>2026-05-01",
]

GITHUB_SEARCH_URL = "https://api.github.com/search/repositories"


def github_search(query, per_page=20):
    params = {
        "q": query,
        "sort": "updated",
        "order": "desc",
        "per_page": per_page,
    }

    r = requests.get(
        GITHUB_SEARCH_URL,
        headers=HEADERS,
        params=params,
        timeout=30,
    )

    r.raise_for_status()
    return r.json()["items"]


def calculate_score(repo):
    stars = repo["stargazers_count"]
    forks = repo["forks_count"]
    open_issues = repo["open_issues_count"]

    pushed_at = parse_date(repo["pushed_at"])
    days_since_push = max(
        1,
        (datetime.now(timezone.utc) - pushed_at).days,
    )

    # crude momentum score
    score = (
        stars * 1.5
        + forks * 1.2
        + open_issues * 0.5
        + (100 / days_since_push)
    )

    return round(score, 2)


def normalize_repo(repo):
    return {
        "name": repo["full_name"],
        "url": repo["html_url"],
        "description": repo["description"],
        "language": repo["language"],
        "stars": repo["stargazers_count"],
        "forks": repo["forks_count"],
        "issues": repo["open_issues_count"],
        "updated": repo["pushed_at"],
        "score": calculate_score(repo),
    }


def main():
    all_repos = {}

    for query in SEARCHES:
        print(f"Searching: {query}")

        try:
            repos = github_search(query)

            for repo in repos:
                all_repos[repo["full_name"]] = normalize_repo(repo)

        except Exception as e:
            print(f"Failed query: {query}")
            print(e)

    ranked = sorted(
        all_repos.values(),
        key=lambda r: r["score"],
        reverse=True,
    )

    # JSON output
    with open("repos.json", "w") as f:
        json.dump(ranked, f, indent=2)

    # Markdown output
    with open("repos.md", "w") as f:
        f.write("# AI Scout Results\n\n")

        for repo in ranked:
            f.write(f"## {repo['name']}\n")
            f.write(f"- URL: {repo['url']}\n")
            f.write(f"- Language: {repo['language']}\n")
            f.write(f"- Stars: {repo['stars']}\n")
            f.write(f"- Forks: {repo['forks']}\n")
            f.write(f"- Open Issues: {repo['issues']}\n")
            f.write(f"- Score: {repo['score']}\n")
            f.write(f"- Updated: {repo['updated']}\n")

            if repo["description"]:
                f.write(f"- Description: {repo['description']}\n")

            f.write("\n")

    print(f"\nSaved {len(ranked)} repos.")
    print("Generated:")
    print("- repos.json")
    print("- repos.md")


if __name__ == "__main__":
    main()