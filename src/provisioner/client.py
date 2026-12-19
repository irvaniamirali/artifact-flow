from __future__ import annotations

import base64
import json
import ssl
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import HTTPSHandler, Request, build_opener


class NexusError(RuntimeError):
    pass


class NexusClient:
    def __init__(self, url: str, username: str, password: str, verify_ssl: bool, timeout: int) -> None:
        self.base_url = url.rstrip("/")
        self.username = username
        self.password = password
        self.timeout = timeout
        context = ssl.create_default_context() if verify_ssl else ssl._create_unverified_context()
        self.opener = build_opener(HTTPSHandler(context=context))

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
        data = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        token = base64.b64encode(f"{self.username}:{self.password}".encode("utf-8")).decode("ascii")
        headers["Authorization"] = f"Basic {token}"
        request = Request(self.base_url + path, data=data, headers=headers, method=method)
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                body = response.read()
                return json.loads(body) if body else None
        except HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")
            if exc.code == 404 and method == "GET":
                return None
            if exc.code == 401:
                raise NexusError("Nexus authentication failed (401). Check NEXUS_USERNAME and NEXUS_PASSWORD.") from exc
            if exc.code == 403:
                raise NexusError("Nexus returned 403 Forbidden. Check permissions and EULA/onboarding state.") from exc
            raise NexusError(f"Nexus API {method} {path} failed: HTTP {exc.code}: {body[:500]}") from exc
        except URLError as exc:
            raise NexusError(f"Could not connect to Nexus at {self.base_url}: {exc.reason}") from exc
        except TimeoutError as exc:
            raise NexusError(f"Nexus request timed out after {self.timeout} seconds") from exc
