#!/usr/bin/env python3
"""Install the server overlay's locked upstream mods."""
import hashlib
import json
from pathlib import Path
import shutil
import ssl
import tempfile
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

DOWNLOAD_HOSTS = {"cdn.modrinth.com", "edge.forgecdn.net", "media.forgecdn.net", "mediafilez.forgecdn.net"}


def verify(path, mod):
    if path.stat().st_size != mod["bytes"]:
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == mod["sha256"]


def install(server):
    downloads = json.loads((server / "server-mod-downloads.json").read_bytes())
    version = json.loads((server / "expedition-test.json").read_bytes())["version"]
    if downloads["version"] != version:
        raise ValueError("The server download manifest is for a different version")
    mods = server / "mods"
    mods.mkdir(exist_ok=True)
    tls = ssl.create_default_context()
    system_bundle = Path("/etc/ssl/cert.pem")
    if ssl.get_default_verify_paths().cafile is None and system_bundle.is_file():
        tls.load_verify_locations(cafile=system_bundle)
    with tempfile.TemporaryDirectory(dir=mods) as directory:
        staged = Path(directory)
        for mod in downloads["mods"]:
            name = mod["filename"]
            url = urlsplit(mod["downloadUrl"])
            if (not name or Path(name).name != name or not name.endswith(".jar")
                    or url.scheme != "https" or url.hostname not in DOWNLOAD_HOSTS or url.query):
                raise ValueError(f"Invalid locked mod download: {name}")
            target = mods / name
            if target.is_symlink() or target.exists():
                if not target.is_symlink() and target.is_file() and verify(target, mod):
                    continue
                raise ValueError(f"The installed file differs from the lock: {name}")
            candidate = staged / name
            request = Request(url.geturl(), headers={"User-Agent": "Mechanical-Expedition-server"})
            with urlopen(request, timeout=60, context=tls) as response, candidate.open("wb") as stream:
                shutil.copyfileobj(response, stream)
            if not verify(candidate, mod):
                raise ValueError(f"The downloaded file differs from the lock: {name}")
        for candidate in sorted(staged.iterdir()):
            destination = mods / candidate.name
            destination.hardlink_to(candidate)
            print(f"Installed {candidate.name}")
    print(f"Verified upstream server mods for {version}")


if __name__ == "__main__":
    install(Path(__file__).resolve().parent)
