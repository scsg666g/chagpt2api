from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from fastapi import Request
from fastapi.responses import FileResponse, Response

from api.support import WEB_DIST_DIR


@dataclass(frozen=True)
class WebAsset:
    path: Path
    body: bytes
    headers: dict[str, str]

    def response(self, request: Request) -> Response:
        if "range" in request.headers:
            return FileResponse(self.path)
        body = b"" if request.method == "HEAD" else self.body
        return Response(body, headers=self.headers)


def load_web_assets(directory: Path = WEB_DIST_DIR) -> dict[str, WebAsset]:
    root = directory.resolve()
    assets: dict[str, WebAsset] = {}
    for path in root.rglob("*"):
        if not path.resolve().is_relative_to(root) or not path.is_file():
            continue
        headers = dict(FileResponse(path, stat_result=path.stat()).headers)
        assets[path.relative_to(root).as_posix()] = WebAsset(path, path.read_bytes(), headers)
    return assets


def find_web_asset(assets: dict[str, WebAsset], requested_path: str) -> WebAsset | None:
    path = requested_path.strip("/")
    if not path:
        return assets.get("index.html")
    return assets.get(path) or assets.get(f"{path}/index.html") or assets.get(f"{path}.html")
