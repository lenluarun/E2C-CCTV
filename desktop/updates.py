"""GitHub release updates for the installed Windows application."""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

VERSION = "1.3.1"
API = "https://api.github.com/repos/lenluarun/E2C-CCTV"
INSTALLER = "E2C-CCTV-Windows-x64.exe"


def github(endpoint, accept):
    request = Request(API + endpoint, headers={"Accept": accept, "User-Agent": "E2C-CCTV/" + VERSION})
    token = os.environ.get("E2C_GITHUB_TOKEN")
    if token:
        # Never forward the token on a redirect to GitHub's asset CDN.
        request.add_unredirected_header("Authorization", "Bearer " + token)
    return urlopen(request, timeout=25)


def select_release(data):
    tag = re.fullmatch(r"(?:windows-)?v(\d+\.\d+\.\d+)", data.get("tag_name", ""))
    if not tag or data.get("prerelease") or data.get("draft"):
        return None
    nums = lambda value: tuple(map(int, value.split(".")))
    if nums(tag[1]) <= nums(VERSION):
        return None
    for asset in data.get("assets", []):
        digest = asset.get("digest") or ""
        if (asset["name"] == INSTALLER and re.fullmatch(r"sha256:[0-9a-f]{64}", digest)
                and type(asset["id"]) is int and asset["size"] > 0):
            return tag[1], asset
    return None


def latest():
    try:
        with github("/releases?per_page=100", "application/vnd.github+json") as response:
            releases = json.load(response)
    except HTTPError as err:
        if err.code in (401, 403, 404):
            raise ValueError("Check repository access. For private releases set E2C_GITHUB_TOKEN "
                             "to a read-only token with repository Contents access and restart E2C.") from err
        raise
    matches = filter(None, map(select_release, releases))
    return max(matches, key=lambda item: tuple(map(int, item[0].split("."))), default=None)


def download(asset):
    digest = hashlib.sha256()
    directory = Path(tempfile.mkdtemp(prefix="E2C-update-"))
    target = directory / INSTALLER
    try:
        with github(f"/releases/assets/{asset['id']}", "application/octet-stream") as source:
            with target.open("xb") as output:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    output.write(chunk)
                    digest.update(chunk)
                    if output.tell() > asset["size"]:
                        raise ValueError("Download exceeds the published installer size.")
        if target.stat().st_size != asset["size"] or "sha256:" + digest.hexdigest() != asset["digest"]:
            raise ValueError("Installer integrity check failed.")
        return target
    except Exception:
        target.unlink(missing_ok=True)
        directory.rmdir()
        raise
