"""Direct social media posting - no Upload-Post middleman.

Supports:
- Instagram (via Facebook Graph API)
- YouTube (via YouTube Data API v3)

Unlimited uploads using user's own API credentials.
"""
import os
import json
import asyncio
import httpx
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any
from dataclasses import dataclass
from fastapi import HTTPException, Request
from urllib.parse import urlencode

# Database imports
from cloud import database
from cloud.models import User

# Token storage table will be added to models
# For now, we'll use a simple JSON file approach, but in production
# this should be encrypted in the database

@dataclass
class SocialAccount:
    """Represents a connected social media account."""
    platform: str  # 'instagram' | 'youtube'
    user_id: int   # OpenShorts user ID
    account_id: str  # Platform's user ID
    account_name: str  # Display name
    access_token: str
    refresh_token: Optional[str] = None
    token_expires_at: Optional[datetime] = None
    scope: Optional[str] = None


class InstagramPoster:
    """Post to Instagram via Facebook Graph API."""

    GRAPH_API_BASE = "https://graph.facebook.com/v20.0"

    def __init__(self, access_token: str):
        self.access_token = access_token
        self.client = httpx.AsyncClient(timeout=120.0)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.client.aclose()

    async def get_instagram_accounts(self) -> List[Dict]:
        """Get Instagram Business accounts linked to the Facebook user."""
        url = f"{self.GRAPH_API_BASE}/me/accounts"
        params = {
            "fields": "instagram_business_account{id,username,name,profile_picture_url}",
            "access_token": self.access_token
        }
        resp = await self.client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

        accounts = []
        for page in data.get("data", []):
            ig = page.get("instagram_business_account")
            if ig:
                accounts.append({
                    "page_id": page["id"],
                    "page_name": page.get("name"),
                    "ig_id": ig["id"],
                    "ig_username": ig.get("username"),
                    "ig_name": ig.get("name"),
                    "profile_picture": ig.get("profile_picture_url"),
                })
        return accounts

    async def publish_reel(self, ig_account_id: str, video_url: str, caption: str = "") -> Dict:
        """Publish a Reel to Instagram.

        Note: The video must be publicly accessible via URL.
        For local files, we need to upload to a temporary hosting first.
        """
        # Step 1: Create media container
        create_url = f"{self.GRAPH_API_BASE}/{ig_account_id}/media"
        create_data = {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "access_token": self.access_token,
        }

        resp = await self.client.post(create_url, data=create_data)
        resp.raise_for_status()
        container = resp.json()
        creation_id = container.get("id")

        if not creation_id:
            raise Exception(f"Failed to create media container: {container}")

        # Step 2: Poll for processing status
        status_url = f"{self.GRAPH_API_BASE}/{creation_id}"
        status_params = {"fields": "status_code", "access_token": self.access_token}

        for _ in range(30):  # Max 5 minutes
            await asyncio.sleep(10)
            resp = await self.client.get(status_url, params=status_params)
            resp.raise_for_status()
            status = resp.json().get("status_code")

            if status == "FINISHED":
                break
            elif status in ("ERROR", "EXPIRED"):
                raise Exception(f"Media processing failed: {status}")

        # Step 3: Publish
        publish_url = f"{self.GRAPH_API_BASE}/{ig_account_id}/media_publish"
        publish_data = {
            "creation_id": creation_id,
            "access_token": self.access_token,
        }
        resp = await self.client.post(publish_url, data=publish_data)
        resp.raise_for_status()
        return resp.json()


class YouTubePoster:
    """Post to YouTube via YouTube Data API v3."""

    YOUTUBE_API_BASE = "https://www.googleapis.com/upload/youtube/v3"
    YOUTUBE_API_BASE_JSON = "https://www.googleapis.com/youtube/v3"

    def __init__(self, access_token: str):
        self.access_token = access_token
        self.client = httpx.AsyncClient(timeout=300.0)  # 5 min for uploads

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.client.aclose()

    async def get_channel_info(self) -> Dict:
        """Get the authenticated user's channel info."""
        url = f"{self.YOUTUBE_API_BASE_JSON}/channels"
        params = {
            "part": "snippet,contentDetails,statistics",
            "mine": "true",
            "access_token": self.access_token,
        }
        resp = await self.client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()
        if data.get("items"):
            return data["items"][0]
        return {}

    async def upload_video(
        self,
        file_path: str,
        title: str,
        description: str = "",
        tags: Optional[List[str]] = None,
        privacy_status: str = "private",  # private, unlisted, public
        is_short: bool = True,
        category_id: str = "22",  # People & Blogs
    ) -> Dict:
        """Upload a video to YouTube using resumable upload."""

        # Prepare metadata
        metadata = {
            "snippet": {
                "title": title[:100],  # Max 100 chars
                "description": description[:5000],
                "tags": tags or [],
                "categoryId": category_id,
            },
            "status": {
                "privacyStatus": privacy_status,
                "selfDeclaredMadeForKids": False,
            },
        }

        if is_short:
            metadata["snippet"]["tags"] = (metadata["snippet"]["tags"] or []) + ["#Shorts"]

        # Start resumable upload session
        start_url = f"{self.YOUTUBE_API_BASE}/videos"
        params = {
            "part": "snippet,status",
            "uploadType": "resumable",
            "access_token": self.access_token,
        }
        headers = {
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "video/*",
            "X-Upload-Content-Length": str(os.path.getsize(file_path)),
        }

        resp = await self.client.post(start_url, params=params, json=metadata, headers=headers)
        resp.raise_for_status()

        # Get upload URL from Location header
        upload_url = resp.headers.get("Location")
        if not upload_url:
            raise Exception("No upload URL in response")

        # Upload video file
        file_size = os.path.getsize(file_path)
        chunk_size = 10 * 1024 * 1024  # 10MB chunks

        with open(file_path, "rb") as f:
            bytes_sent = 0
            while bytes_sent < file_size:
                chunk = f.read(chunk_size)
                chunk_len = len(chunk)

                headers = {
                    "Content-Range": f"bytes {bytes_sent}-{bytes_sent + chunk_len - 1}/{file_size}",
                    "Content-Length": str(chunk_len),
                }

                resp = await self.client.put(upload_url, content=chunk, headers=headers)

                if resp.status_code in (200, 201):
                    return resp.json()
                elif resp.status_code == 308:
                    # Resumable upload - continue
                    bytes_sent += chunk_len
                    continue
                else:
                    resp.raise_for_status()

        raise Exception("Upload completed without final response")

    async def set_thumbnail(self, video_id: str, thumbnail_path: str) -> Dict:
        """Set custom thumbnail for a video."""
        url = f"{self.YOUTUBE_API_BASE}/thumbnails/set"
        params = {"videoId": video_id, "access_token": self.access_token}

        with open(thumbnail_path, "rb") as f:
            files = {"media": (os.path.basename(thumbnail_path), f, "image/jpeg")}
            resp = await self.client.post(url, params=params, files=files)
            resp.raise_for_status()
            return resp.json()


# Token storage (in production, use encrypted database fields)
TOKEN_FILE = "social_tokens.json"


def load_tokens() -> Dict:
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, "r") as f:
            return json.load(f)
    return {}


def save_tokens(tokens: Dict):
    with open(TOKEN_FILE, "w") as f:
        json.dump(tokens, f, default=str)


async def get_user_accounts(user_id: int) -> List[SocialAccount]:
    """Get all connected social accounts for a user."""
    tokens = load_tokens()
    user_tokens = tokens.get(str(user_id), {})
    accounts = []

    for platform, account_data in user_tokens.items():
        accounts.append(SocialAccount(
            platform=platform,
            user_id=user_id,
            account_id=account_data["account_id"],
            account_name=account_data["account_name"],
            access_token=account_data["access_token"],
            refresh_token=account_data.get("refresh_token"),
            token_expires_at=datetime.fromisoformat(account_data["token_expires_at"]) if account_data.get("token_expires_at") else None,
            scope=account_data.get("scope"),
        ))
    return accounts


async def save_user_account(account: SocialAccount):
    """Save a connected social account for a user."""
    tokens = load_tokens()
    user_tokens = tokens.setdefault(str(account.user_id), {})
    user_tokens[account.platform] = {
        "account_id": account.account_id,
        "account_name": account.account_name,
        "access_token": account.access_token,
        "refresh_token": account.refresh_token,
        "token_expires_at": account.token_expires_at.isoformat() if account.token_expires_at else None,
        "scope": account.scope,
    }
    save_tokens(tokens)


async def delete_user_account(user_id: int, platform: str):
    """Delete a connected social account."""
    tokens = load_tokens()
    if str(user_id) in tokens and platform in tokens[str(user_id)]:
        del tokens[str(user_id)][platform]
        save_tokens(tokens)


# OAuth Configuration
OAUTH_CONFIG = {
    "instagram": {
        "auth_url": "https://www.facebook.com/v20.0/dialog/oauth",
        "token_url": "https://graph.facebook.com/v20.0/oauth/access_token",
        "client_id": os.environ.get("FACEBOOK_APP_ID", ""),
        "client_secret": os.environ.get("FACEBOOK_APP_SECRET", ""),
        "redirect_uri": os.environ.get("SOCIAL_REDIRECT_URI", "http://localhost:8000/api/social/callback"),
        "scope": "instagram_basic,instagram_content_publish,pages_show_list,pages_read_engagement",
    },
    "youtube": {
        "auth_url": "https://accounts.google.com/o/oauth2/v2/auth",
        "token_url": "https://oauth2.googleapis.com/token",
        "client_id": os.environ.get("GOOGLE_CLIENT_ID", ""),
        "client_secret": os.environ.get("GOOGLE_CLIENT_SECRET", ""),
        "redirect_uri": os.environ.get("SOCIAL_REDIRECT_URI", "http://localhost:8000/api/social/callback"),
        "scope": "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly",
    },
}


async def get_oauth_url(platform: str, state: str) -> str:
    """Generate OAuth authorization URL for a platform."""
    config = OAUTH_CONFIG.get(platform)
    if not config:
        raise HTTPException(status_code=400, detail=f"Unsupported platform: {platform}")

    params = {
        "client_id": config["client_id"],
        "redirect_uri": config["redirect_uri"],
        "scope": config["scope"],
        "response_type": "code",
        "state": state,
        "access_type": "offline",
        "prompt": "consent",
    }

    if platform == "youtube":
        params["include_granted_scopes"] = "true"

    return f"{config['auth_url']}?{urlencode(params)}"


async def exchange_code_for_token(platform: str, code: str) -> Dict:
    """Exchange OAuth code for access token."""
    config = OAUTH_CONFIG.get(platform)
    if not config:
        raise HTTPException(status_code=400, detail=f"Unsupported platform: {platform}")

    async with httpx.AsyncClient(timeout=30.0) as client:
        data = {
            "client_id": config["client_id"],
            "client_secret": config["client_secret"],
            "code": code,
            "redirect_uri": config["redirect_uri"],
            "grant_type": "authorization_code",
        }

        resp = await client.post(config["token_url"], data=data)
        resp.raise_for_status()
        return resp.json()


async def refresh_access_token(platform: str, refresh_token: str) -> Dict:
    """Refresh an expired access token."""
    config = OAUTH_CONFIG.get(platform)
    if not config:
        raise HTTPException(status_code=400, detail=f"Unsupported platform: {platform}")

    async with httpx.AsyncClient(timeout=30.0) as client:
        data = {
            "client_id": config["client_id"],
            "client_secret": config["client_secret"],
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }

        resp = await client.post(config["token_url"], data=data)
        resp.raise_for_status()
        return resp.json()


# FastAPI Router
from fastapi import APIRouter

router = APIRouter(prefix="/api/social/direct", tags=["direct-social"])


@router.get("/connect/{platform}")
async def connect_platform(platform: str, request: Request):
    """Get OAuth URL to connect a social platform."""
    from cloud.auth import get_current_user_required
    user = await get_current_user_required(request)

    # Generate state with platform and user ID for security
    import secrets
    state = f"{platform}:{user.id}:{secrets.token_urlsafe(16)}"

    # Store state temporarily (in production, use Redis with TTL)
    from cloud.config import settings
    if not hasattr(settings, "_oauth_states"):
        settings._oauth_states = {}
    settings._oauth_states[state] = user.id

    url = await get_oauth_url(platform, state)
    return {"auth_url": url, "state": state}


@router.get("/callback")
async def oauth_callback(request: Request, code: str, state: str):
    """Handle OAuth callback from social platforms."""
    from cloud.config import settings

    # Verify state
    user_id = settings._oauth_states.pop(state, None)
    if not user_id:
        raise HTTPException(status_code=400, detail="Invalid or expired state")

    # Extract platform from state (format: platform:user_id:random)
    platform = state.split(":")[0] if ":" in state else "unknown"
    if platform not in ["instagram", "youtube"]:
        raise HTTPException(status_code=400, detail=f"Unknown platform in state: {platform}")

    # Exchange code for tokens
    token_data = await exchange_code_for_token(platform, code)
    if not token_data:
        raise HTTPException(status_code=400, detail="Failed to exchange code")

    access_token = token_data["access_token"]
    refresh_token = token_data.get("refresh_token")
    expires_in = token_data.get("expires_in", 3600)
    token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in)

    # Get account info
    if platform == "instagram":
        async with InstagramPoster(access_token) as poster:
            accounts = await poster.get_instagram_accounts()
            if not accounts:
                raise HTTPException(status_code=400, detail="No Instagram Business accounts found")
            # Use the first account for now
            account = accounts[0]
            account_id = account["ig_id"]
            account_name = f"@{account['ig_username']}"

    elif platform == "youtube":
        async with YouTubePoster(access_token) as poster:
            channel = await poster.get_channel_info()
            if not channel:
                raise HTTPException(status_code=400, detail="No YouTube channel found")
            account_id = channel["id"]
            account_name = channel["snippet"]["title"]

    # Save account
    account = SocialAccount(
        platform=platform,
        user_id=user_id,
        account_id=account_id,
        account_name=account_name,
        access_token=access_token,
        refresh_token=refresh_token,
        token_expires_at=token_expires_at,
    )
    await save_user_account(account)

    # Redirect back to dashboard
    from cloud.config import settings
    return {
        "success": True,
        "platform": platform,
        "account_name": account_name,
        "redirect": f"{settings.frontend_url}/#app?connected={platform}"
    }


@router.get("/accounts")
async def list_accounts(request: Request):
    """List connected social accounts for the current user."""
    from cloud.auth import get_current_user_required
    user = await get_current_user_required(request)
    accounts = await get_user_accounts(user.id)

    return {
        "accounts": [
            {
                "platform": a.platform,
                "account_id": a.account_id,
                "account_name": a.account_name,
                "connected_at": a.token_expires_at.isoformat() if a.token_expires_at else None,
            }
            for a in accounts
        ]
    }


@router.delete("/accounts/{platform}")
async def disconnect_account(platform: str, request: Request):
    """Disconnect a social account."""
    from cloud.auth import get_current_user_required
    user = await get_current_user_required(request)
    await delete_user_account(user.id, platform)
    return {"success": True}


@router.post("/post")
async def post_to_platforms(request: Request):
    """Post a clip to multiple platforms simultaneously."""
    from cloud.auth import get_current_user_required
    import uuid

    user = await get_current_user_required(request)
    body = await request.json()

    job_id = body.get("job_id")
    clip_index = body.get("clip_index")
    platforms = body.get("platforms", [])  # e.g., ["instagram", "youtube"]
    title = body.get("title", "")
    description = body.get("description", "")
    tags = body.get("tags", [])

    if not job_id or clip_index is None:
        raise HTTPException(status_code=400, detail="job_id and clip_index required")
    if not platforms:
        raise HTTPException(status_code=400, detail="At least one platform required")

    # Get job and clip
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    job = jobs[job_id]
    await _assert_job_owner(request, job)

    clip = job['result']['clips'][clip_index]
    filename = clip['video_url'].split('/')[-1]
    file_path = os.path.join(OUTPUT_DIR, job_id, filename)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Video file not found")

    # Get user accounts
    accounts = await get_user_accounts(user.id)
    account_map = {a.platform: a for a in accounts}

    # Verify all requested platforms are connected
    for platform in platforms:
        if platform not in account_map:
            raise HTTPException(status_code=400, detail=f"{platform} not connected")

    # Post to each platform in parallel
    results = {}
    errors = {}

    async def post_to_instagram(account: SocialAccount):
        async with InstagramPoster(account.access_token) as poster:
            # For Instagram, we need a public video URL
            # In production, upload to a temp CDN or use the local server if public
            video_url = f"{request.base_url}videos/{job_id}/{filename}"
            caption = f"{title}\n\n{description}"
            if tags:
                caption += "\n\n" + " ".join(f"#{tag.replace(' ', '')}" for tag in tags)

            result = await poster.publish_reel(account.account_id, video_url, caption)
            return result

    async def post_to_youtube(account: SocialAccount):
        async with YouTubePoster(account.access_token) as poster:
            result = await poster.upload_video(
                file_path=file_path,
                title=title[:100],
                description=description,
                tags=tags,
                privacy_status="private",  # Start private, user can change
                is_short=True,
            )
            return result

    # Run posts in parallel
    tasks = {}
    for platform in platforms:
        account = account_map[platform]
        if platform == "instagram":
            tasks[platform] = post_to_instagram(account)
        elif platform == "youtube":
            tasks[platform] = post_to_youtube(account)

    if tasks:
        done = await asyncio.gather(*tasks.values(), return_exceptions=True)
        for platform, result in zip(tasks.keys(), done):
            if isinstance(result, Exception):
                errors[platform] = str(result)
            else:
                results[platform] = result

    return {
        "success": len(errors) == 0,
        "results": results,
        "errors": errors,
        "posted_to": list(results.keys()),
    }


# Need to import these from app.py
from app import jobs, OUTPUT_DIR, _assert_job_owner