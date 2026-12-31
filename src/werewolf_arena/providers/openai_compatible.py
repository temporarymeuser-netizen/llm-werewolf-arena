"""One stateless request per decision. Retries never receive another seat's data."""

import json
import os
import time
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from ..engine.game import Incomplete


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def unique_keys(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return data


MAX_ATTEMPTS = 3


class Client:
    def __init__(self, model, base_url, key_env, timeout=90, json_mode=True):
        url = urlsplit(base_url)
        local = url.hostname in ("127.0.0.1", "localhost", "::1")
        if (
            not url.hostname
            or url.username
            or url.query
            or url.fragment
            or not (url.scheme == "https" or (local and url.scheme == "http"))
        ):
            raise ValueError("Use HTTPS or loopback HTTP for model endpoints")
        self.key = os.getenv(key_env) if key_env else None
        if key_env and not self.key:
            raise ValueError(f"Set {key_env} before using {model}")
        if self.key and (not self.key.isascii() or not self.key.isprintable()):
            raise ValueError("Invalid credential format")
        if type(timeout) not in (int, float) or not 0 < timeout <= 3600 or type(json_mode) != bool:
            raise ValueError("Invalid provider timeout or json_mode")
        self.model = model
        self.endpoint = base_url.rstrip("/") + "/chat/completions"
        self.timeout = timeout
        self.json_mode = json_mode
        self.calls = []

    def request(self, system, data, validate):
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
            ],
        }
        if self.json_mode:
            body["response_format"] = {"type": "json_object"}
        headers = {"Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = "Bearer " + self.key
        req = Request(self.endpoint, json.dumps(body).encode(), headers)
        for attempt in range(MAX_ATTEMPTS):
            start = time.monotonic()
            stats = {"status": "invalid", "tokens": None}
            try:
                with build_opener(NoRedirect()).open(req, timeout=self.timeout) as r:
                    response = json.loads(r.read(4_000_000))
                usage = response.get("usage") or {}
                for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
                    value = usage.get(key)
                    if type(value) is int and value >= 0:
                        stats["tokens" if key == "total_tokens" else key] = value
                obj = json.loads(
                    response["choices"][0]["message"]["content"], object_pairs_hook=unique_keys
                )
                result = validate(obj)
                stats["status"] = "ok"
                return result
            except HTTPError as e:
                stats["status"] = f"HTTP {e.code}"
                if e.code not in (408, 429) and e.code < 500:
                    break
            except (OSError, HTTPException) as e:
                stats["status"] = type(e).__name__
            except (ValueError, KeyError, IndexError, TypeError, AttributeError, RecursionError):
                body["messages"][0]["content"] = (
                    system + "\nPrevious response failed validation. Check every JSON key, "
                    "legal action, length and evidence ID. Return JSON only."
                )
                req.data = json.dumps(body).encode()
            finally:
                stats["ms"] = round((time.monotonic() - start) * 1000, 1)
                self.calls.append(stats)
            if attempt + 1 < MAX_ATTEMPTS:
                time.sleep(0.5 * 2**attempt)
        raise Incomplete(
            f"{self.model}: {stats['status']}. Check access, endpoint and JSON support."
        )
