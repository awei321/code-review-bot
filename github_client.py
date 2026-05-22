"""
GitHub API client — get PR diff, post review comments.
"""
import httpx
import base64
import json


class GitHubClient:
    """Minimal GitHub REST API client for PR operations."""

    def __init__(self, token: str):
        self.token = token
        self.base = "https://api.github.com"
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "CodeReviewBot/1.0",
        }

    async def get_pr_diff(self, owner: str, repo: str, pr_number: int) -> str:
        """Fetch the raw diff of a pull request."""
        url = f"{self.base}/repos/{owner}/{repo}/pulls/{pr_number}"
        headers = {**self.headers, "Accept": "application/vnd.github.v3.diff"}
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=headers, timeout=30)
            resp.raise_for_status()
            return resp.text

    async def get_pr_files(self, owner: str, repo: str, pr_number: int) -> list:
        """Get list of changed files in PR."""
        url = f"{self.base}/repos/{owner}/{repo}/pulls/{pr_number}/files"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=self.headers, timeout=30)
            resp.raise_for_status()
            return resp.json()

    async def post_review_comment(
        self, owner: str, repo: str, pr_number: int,
        commit_id: str, body: str, path: str = "", line: int = 0
    ):
        """Post a review comment on a PR."""
        url = f"{self.base}/repos/{owner}/{repo}/pulls/{pr_number}/reviews"
        comments = []
        if path and line:
            comments.append({
                "path": path,
                "line": line,
                "body": body,
            })
        payload = {
            "body": body if not comments else "AI Code Review 结果：",
            "event": "COMMENT",
            "comments": comments if comments else [],
        }
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, headers=self.headers, json=payload, timeout=30)
            resp.raise_for_status()
            return resp.json()

    async def post_issue_comment(
        self, owner: str, repo: str, issue_number: int, body: str
    ):
        """Post a general comment on a PR (simpler than review)."""
        url = f"{self.base}/repos/{owner}/{repo}/issues/{issue_number}/comments"
        payload = {"body": body}
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, headers=self.headers, json=payload, timeout=30)
            resp.raise_for_status()
            return resp.json()

    async def get_pr_info(self, owner: str, repo: str, pr_number: int) -> dict:
        """Get PR metadata (title, head SHA, etc)."""
        url = f"{self.base}/repos/{owner}/{repo}/pulls/{pr_number}"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=self.headers, timeout=30)
            resp.raise_for_status()
            return resp.json()
