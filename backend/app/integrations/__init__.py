"""
AgriMind AI — Live external data (weather, mandi prices). No DB access; never raises.

Shared HTTP helper: a GET with a timeout and a response-size cap, so a misbehaving upstream cannot
exhaust memory. httpx's own INFO logging (which prints full request URLs, including the
data.gov.in `api-key` query parameter) is silenced here, wherever these clients are imported.
"""

import logging
from typing import Any, Dict, Optional

import httpx

logging.getLogger("httpx").setLevel(logging.WARNING)

MAX_RESPONSE_BYTES = 2 * 1024 * 1024
# An explicit, honest client name (no personal data). data.gov.in's firewall holds requests that carry
# httpx's default "python-httpx/x.y" user agent until they time out (measured 2026-12-09: >20 s with that
# agent, <1 s with any other), so the default must not be used.
USER_AGENT = "AgriMind/1.0 (farm advisory app)"


class ResponseTooLarge(httpx.HTTPError):
    """The upstream body exceeded MAX_RESPONSE_BYTES (handled like any other HTTP failure)."""


def bounded_get(url: str, params: Dict[str, Any], timeout: float, max_bytes: int = MAX_RESPONSE_BYTES,
                transport: Optional[httpx.BaseTransport] = None) -> httpx.Response:
    """GET that reads at most `max_bytes` of body; raises ResponseTooLarge beyond that."""
    with httpx.Client(timeout=timeout, transport=transport, headers={"User-Agent": USER_AGENT}) as client:
        with client.stream("GET", url, params=params) as resp:
            declared = resp.headers.get("content-length")
            if declared and declared.isdigit() and int(declared) > max_bytes:
                raise ResponseTooLarge("response too large")
            body = bytearray()
            for chunk in resp.iter_bytes():
                body.extend(chunk)
                if len(body) > max_bytes:
                    raise ResponseTooLarge("response too large")
            # iter_bytes() has already decompressed the body, so the rebuilt response must not keep the
            # Content-Encoding / Content-Length of the compressed original (httpx would decode it twice:
            # DecodingError on gzip-compressed Open-Meteo replies, found in the first live test).
            headers = [(k, v) for k, v in resp.headers.items() if k.lower() not in ("content-encoding", "content-length")]
            return httpx.Response(resp.status_code, headers=headers, content=bytes(body), request=resp.request)
