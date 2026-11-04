"""Envoy ext_authz adapter. Only Envoy's internal network may reach this service."""

import os
from http.cookies import SimpleCookie
import httpx
from fastapi import FastAPI, Request, Response

app = FastAPI(title="internal-authz-adapter", docs_url=None, redoc_url=None)
API_BASE = os.getenv("API_BASE_URL", "http://api:8000")
TOKEN = os.getenv("INTERNAL_AUTHZ_TOKEN", "")


@app.api_route("/check/{original_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def check(original_path: str, request: Request):
    # Do not accept x-forwarded-user/role. Only the opaque server-issued session id is forwarded.
    # Caddy strips any browser-provided session header. Envoy forwards Cookie only to
    # this private adapter; recover just the opaque app cookie, never a role/user claim.
    sid = request.headers.get("cookie")
    if sid:
        parsed = SimpleCookie()
        parsed.load(sid)
        sid = parsed.get("zt_session").value if parsed.get("zt_session") else None
    original = request.headers.get("x-envoy-original-path", f"/{original_path}")
    if not sid or not original.startswith("/protected/"):
        return Response(
            status_code=403, headers={"x-authz-reason": "missing_session_or_resource"}
        )
    try:
        async with httpx.AsyncClient(timeout=2) as client:
            result = await client.post(
                f"{API_BASE}/internal/v1/authz/check",
                headers={"x-internal-authz": TOKEN},
                json={
                    "session_id": sid,
                    "resource": original.split("?")[0],
                    "method": request.headers.get("x-envoy-original-method", "GET"),
                },
            )
        payload = result.json()
        if result.status_code == 200 and payload.get("allow"):
            return Response(status_code=200)
        return Response(
            status_code=403,
            headers={
                "x-authz-action": payload.get("action", "restrict"),
                "x-authz-reason": payload.get("reason", "denied"),
            },
        )
    except (httpx.HTTPError, ValueError):
        return Response(
            status_code=503,
            headers={"x-authz-reason": "authorization_unavailable_fail_closed"},
        )
