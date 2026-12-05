"""Refresh the profile's public-repository statistics from GitHub REST API."""
import json
import os
import subprocess
from pathlib import Path

START = "<!-- PROFILE_STATS:START -->"
END = "<!-- PROFILE_STATS:END -->"


def render(owner, repositories):
    """Render a deterministic, auditable summary of public repositories."""
    repos = [
        repo for repo in repositories
        if not repo["private"] and repo["owner"]["login"].lower() == owner.lower()
    ]
    if len({repo["id"] for repo in repos}) != len(repos):
        raise ValueError("Duplicate repositories in API response")
    if any(type(repo["stargazers_count"]) is not int or repo["stargazers_count"] < 0
           for repo in repos):
        raise ValueError("Invalid stargazer count")
    repos.sort(key=lambda repo: (-repo["stargazers_count"], repo["name"].lower()))
    stars = sum(repo["stargazers_count"] for repo in repos)
    profile = f"https://github.com/{owner}"
    top = (f"**[{repos[0]['stargazers_count']} stars]({repos[0]['html_url']})**"
           if repos else "—")
    return "\n".join([
        START,
        "## Open-source impact",
        "",
        "| ⭐ Total stars received | Public repositories | Most-starred repository |",
        "| :---: | :---: | :---: |",
        f"| **[{stars}]({profile}?tab=repositories&sort=stargazers)** | "
        f"**[{len(repos)}]({profile}?tab=repositories)** | {top} |",
        "",
        f'<sub>Source: <a href="https://api.github.com/users/{owner}/repos?type=owner&amp;per_page=100">GitHub REST API</a> · '
        f'<a href="{profile}/{owner}/actions/workflows/profile-stats.yml">Automated updates via GitHub Actions</a> · '
        "Stars summed across public repositories owned by this account.</sub>",
        END,
    ])


def replace_stats(readme, block):
    """Replace only the managed region, leaving all other content intact."""
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError("Expected exactly one profile statistics region")
    first = readme.index(START)
    last = readme.index(END)
    if last < first:
        raise ValueError("Statistics markers are out of order")
    return readme[:first] + block + readme[last + len(END):]


def main():
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER", "shahab199271")
    response = subprocess.run(
        ["gh", "api", "--paginate", "--slurp",
         f"/users/{owner}/repos?type=owner&per_page=100"],
        check=True, capture_output=True, text=True,
    )
    pages = json.loads(response.stdout)
    if not isinstance(pages, list) or not pages or not all(isinstance(p, list) for p in pages):
        raise ValueError("Unexpected GitHub API response")
    repos = [repo for page in pages for repo in page]
    path = Path(__file__).resolve().parents[1] / "README.md"
    original = path.read_text(encoding="utf-8")
    updated = replace_stats(original, render(owner, repos))
    if updated != original:
        path.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
