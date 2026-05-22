"""
AI Code Review Bot — 自动代码审查机器人
GitHub Webhook → DeepSeek 分析 → 自动在 PR 下评论

Supports two modes:
1. Webhook mode: GitHub sends PR events → bot auto-reviews
2. Manual mode: POST /review with PR URL → bot reviews on demand
"""
import os
import json
import hmac
import hashlib
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv

from reviewer import review_diff, format_review_comment
from github_client import GitHubClient

load_dotenv()

DEEPSEEK_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

BASE_DIR = Path(__file__).resolve().parent
app = FastAPI(title="AI Code Review Bot", version="1.0.0")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def get_github_client() -> Optional[GitHubClient]:
    if not GITHUB_TOKEN:
        return None
    return GitHubClient(GITHUB_TOKEN)


# ── Web UI ──

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {
        "request": request,
        "deepseek_ready": bool(DEEPSEEK_KEY),
        "github_ready": bool(GITHUB_TOKEN),
    })


# ── Manual Review (POST form) ──

@app.post("/review", response_class=HTMLResponse)
async def manual_review(request: Request, pr_url: str = Form(...)):
    """Manually trigger a review by PR URL."""
    if not DEEPSEEK_KEY:
        return templates.TemplateResponse("index.html", {
            "request": request,
            "deepseek_ready": False,
            "github_ready": bool(GITHUB_TOKEN),
            "error": "DEEPSEEK_API_KEY 未配置",
        })

    # Parse PR URL: https://github.com/{owner}/{repo}/pull/{number}
    try:
        parts = pr_url.replace("https://github.com/", "").split("/")
        owner, repo, _, pr_number_str = parts[:4]
        pr_number = int(pr_number_str)
    except Exception:
        return templates.TemplateResponse("index.html", {
            "request": request,
            "deepseek_ready": True,
            "github_ready": bool(GITHUB_TOKEN),
            "error": "无效的 PR URL 格式。应为 https://github.com/owner/repo/pull/123",
        })

    gh = get_github_client()

    try:
        pr_info = await gh.get_pr_info(owner, repo, pr_number) if gh else None
        diff = await gh.get_pr_diff(owner, repo, pr_number) if gh else None
    except Exception as e:
        if gh:
            return templates.TemplateResponse("index.html", {
                "request": request,
                "deepseek_ready": True,
                "github_ready": True,
                "error": f"获取 PR 信息失败: {e}",
            })

    # Review
    review_text = review_diff(diff or "", DEEPSEEK_KEY, DEEPSEEK_MODEL)
    comment_body = format_review_comment(review_text, owner, repo, pr_number)

    # Post to GitHub
    posted = False
    if gh:
        try:
            await gh.post_issue_comment(owner, repo, pr_number, comment_body)
            posted = True
        except Exception as e:
            comment_body = f"⚠️ 评论发布失败: {e}" + "\n\n" + comment_body

    return templates.TemplateResponse("index.html", {
        "request": request,
        "deepseek_ready": True,
        "github_ready": bool(GITHUB_TOKEN),
        "result": {
            "pr_url": pr_url,
            "pr_title": pr_info.get("title", "Unknown") if pr_info else "Unknown",
            "review": review_text,
            "posted": posted,
            "diff_length": len(diff or ""),
        },
    })


# ── GitHub Webhook ──

def verify_webhook_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify GitHub webhook HMAC signature."""
    if not secret:
        return True  # Skip verification if no secret configured
    mac = hmac.new(secret.encode(), payload, hashlib.sha256)
    expected = f"sha256={mac.hexdigest()}"
    return hmac.compare_digest(expected, signature)


@app.post("/webhook")
async def github_webhook(request: Request):
    """Receive GitHub webhook events for PRs."""
    if not DEEPSEEK_KEY or not GITHUB_TOKEN:
        raise HTTPException(500, "Bot not configured")

    # Verify signature
    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")
    webhook_secret = os.getenv("WEBHOOK_SECRET", "")
    if not verify_webhook_signature(body, signature, webhook_secret):
        raise HTTPException(401, "Invalid signature")

    event_type = request.headers.get("X-GitHub-Event", "")

    # Only handle PR events
    if event_type not in ("pull_request",):
        return {"status": "ignored", "event": event_type}

    payload = json.loads(body)
    action = payload.get("action", "")

    # Only review on open/reopen/synchronize
    if action not in ("opened", "reopened", "synchronize"):
        return {"status": "skipped", "action": action}

    pr = payload["pull_request"]
    repo = payload["repository"]
    owner = repo["owner"]["login"]
    repo_name = repo["name"]
    pr_number = pr["number"]

    # Get diff and review
    gh = GitHubClient(GITHUB_TOKEN)
    try:
        diff = await gh.get_pr_diff(owner, repo_name, pr_number)
        review_text = review_diff(diff, DEEPSEEK_KEY, DEEPSEEK_MODEL)
        comment_body = format_review_comment(review_text, owner, repo_name, pr_number)
        await gh.post_issue_comment(owner, repo_name, pr_number, comment_body)
        return {"status": "reviewed", "pr": pr_number, "review": review_text[:200]}
    except Exception as e:
        return {"status": "error", "message": str(e)}


# ── Health check ──

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "deepseek": bool(DEEPSEEK_KEY),
        "github": bool(GITHUB_TOKEN),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=os.getenv("HOST", "127.0.0.1"),
                port=int(os.getenv("PORT", "8000")), reload=False)
