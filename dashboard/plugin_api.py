"""Hermes+ backend: plan usage for the rail rings.

GET /api/plugins/hermes-plus/usage -> {"providers": [...], "fetched_at": ...}

Reads the same numbers as `/usage`: Claude through the provider
`claude-subscription-directsdk-experimental` (asks Claude Code itself), ChatGPT
through `openai-codex` when signed in, Gemini through the Google plugin's
`google-ai-ultra` account. Each row also carries `account` (provider id, card
name, sign-in label, signed_in) so a click on a signed-out ring can start the
app's own sign-in row. No tokens ever leave this module.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import threading
import time
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Query

router = APIRouter()

CACHE_S = 300
_lock = threading.Lock()
_cache: dict[str, Any] = {"at": 0.0, "data": None}

# (ring id, display name, Hermes provider slugs to try in order)
PROVIDERS = (
    ("claude", "Claude", ("claude-subscription-directsdk-experimental", "anthropic")),
    ("openai", "ChatGPT", ("openai-codex",)),
    ("gemini", "Gemini", ("google-ai-ultra",)),
)

LABELS = {"current session": "5-hour session", "current week": "Weekly"}


def _label(raw: str) -> str:
    return LABELS.get((raw or "").strip().lower(), raw or "Limit")


def _iso(dt: Any) -> Optional[str]:
    if dt is None:
        return None
    if isinstance(dt, datetime):
        return dt.astimezone(timezone.utc).isoformat()
    return str(dt)


def _from_snapshot(snap: Any) -> Optional[dict]:
    if snap is None:
        return None
    windows = [{"label": _label(w.label), "used": w.used_percent, "resets_at": _iso(w.reset_at)}
               for w in (snap.windows or ()) if w.used_percent is not None]
    return {"plan": snap.plan, "windows": windows, "details": list(snap.details or ()),
            "reason": snap.unavailable_reason}


def _from_json(d: dict) -> Optional[dict]:
    windows = [{"label": _label(w.get("label", "")), "used": w.get("used_percent"), "resets_at": w.get("resets_at")}
               for w in d.get("windows") or () if w.get("used_percent") is not None]
    return {"plan": d.get("plan"), "windows": windows, "details": list(d.get("details") or ()),
            "reason": d.get("unavailable_reason")}


def _in_process(slug: str) -> Optional[dict]:
    from agent.account_usage import fetch_account_usage
    return _from_snapshot(fetch_account_usage(slug))


def _via_cli(slug: str) -> Optional[dict]:
    exe = shutil.which("hermes")
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "usage", "--provider", slug, "--json"], capture_output=True, text=True,
                             timeout=45, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception:
        return None
    text = out.stdout or ""
    if out.returncode != 0 or "{" not in text:
        return None
    try:
        return _from_json(json.loads(text[text.index("{"):]))
    except Exception:
        return None


def _fetch(slug: str) -> Optional[dict]:
    try:
        got = _in_process(slug)
        if got and got["windows"]:
            return got
    except Exception:
        pass
    return _via_cli(slug)


def _accounts() -> dict[str, dict]:
    """Accounts-card facts per provider slug, from the same catalog the app's Providers page reads.
    Best effort: any failure (private helpers moved in an update) just yields no account info."""
    wanted = {slug for _pid, _name, slugs in PROVIDERS for slug in slugs}
    out: dict[str, dict] = {}
    try:
        from hermes_cli.web_routers import oauth
        for card in oauth._build_oauth_catalog():
            pid = card.get("id")
            if pid not in wanted:
                continue
            try:
                status = oauth._resolve_provider_status(pid, card.get("status_fn")) or {}
            except Exception:
                status = {}
            signed_in = bool(status.get("logged_in")) and status.get("auth_verified") is not False
            extras = card.get("card_extras") or {}
            out[pid] = {"provider_id": pid, "name": card.get("name") or pid,
                        "sign_in_label": extras.get("sign_in_label"), "signed_in": signed_in}
    except Exception:
        return {}
    return out


def _collect() -> dict:
    rows = []
    accounts = _accounts()
    for pid, name, slugs in PROVIDERS:
        row: dict[str, Any] = {"id": pid, "name": name, "connected": False, "windows": [], "details": [], "plan": None}
        # The first slug with an accounts card is the one a sign-in click starts.
        row["account"] = next((accounts[s] for s in slugs if s in accounts), None)
        for slug in slugs:
            got = _fetch(slug)
            if got and got["windows"]:
                row.update(connected=True, windows=got["windows"], details=got["details"], plan=got["plan"], source=slug)
                break
            if got and got.get("reason"):
                row["reason"] = got["reason"]
        rows.append(row)
    return {"providers": rows, "fetched_at": datetime.now(timezone.utc).isoformat()}


@router.get("/status")
def status():
    return {"ok": True}


@router.get("/usage")
def usage(refresh: bool = Query(False)):
    with _lock:
        fresh = _cache["data"] is not None and time.time() - _cache["at"] < CACHE_S
        if fresh and not refresh:
            return _cache["data"]
        data = _collect()
        _cache.update(at=time.time(), data=data)
        return data
