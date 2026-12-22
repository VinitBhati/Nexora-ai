"""Hybrid social publishing adapter (Mock/Demo default + Live OAuth hook)."""
import uuid
from datetime import datetime, timezone


class MockSocialAdapter:
    """Simulates Meta Graph API and LinkedIn publishing cleanly for dev and demos."""

    def publish_post(self, platform: str, account_handle: str, body: str, media_urls: list[str]) -> dict:
        external_id = f"mock_{platform}_{uuid.uuid4().hex[:10]}"
        return {
            "platform_post_id": external_id,
            "status": "published",
            "published_at": datetime.now(timezone.utc),
            "metrics_snapshot": {
                "impressions": 120,
                "likes": 8,
                "comments": 2,
                "shares": 1,
            },
            "note": f"Published via MockSocialAdapter to {account_handle}",
        }


def get_social_adapter(is_mock: bool = True):
    """Return the appropriate adapter based on account mode."""
    # Live Meta/LinkedIn OAuth adapters plug in here when is_mock=False and credentials are configured.
    return MockSocialAdapter()
