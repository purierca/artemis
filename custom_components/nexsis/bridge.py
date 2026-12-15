"""Read-only, user-authorized snapshot transport; no official mobile API calls."""
import json
import aiohttp

from .model import Snapshot, SnapshotError, parse_snapshot, validate_url


class BridgeError(Exception):
    """Sanitized transport/format failure."""


class BridgeAuthError(BridgeError):
    """The separately authorized provider refused access."""


async def fetch_snapshot(session: aiohttp.ClientSession, url: str, token: str) -> Snapshot:
    validate_url(url)
    if not token or len(token) > 8192 or "\r" in token or "\n" in token:
        raise BridgeAuthError("invalid_token")
    try:
        async with session.get(
            url,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
            timeout=aiohttp.ClientTimeout(total=15),
            allow_redirects=False,
            ssl=True,
        ) as response:
            if response.status in (401, 403):
                raise BridgeAuthError("authentication_failed")
            if response.status != 200:
                raise BridgeError("unexpected_http_status")
            chunks = bytearray()
            async for chunk in response.content.iter_chunked(8192):
                chunks.extend(chunk)
                if len(chunks) > 65536:
                    raise BridgeError("response_too_large")
            return parse_snapshot(json.loads(chunks))
    except (aiohttp.ClientError, TimeoutError, ValueError, UnicodeError) as err:
        raise BridgeError("snapshot_unavailable") from None
