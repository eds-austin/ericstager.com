#!/usr/bin/env python3
"""Upload the website, app downloads and read-only Git copies to Fastmail.

    python3 tools/publish.py login                     save the Fastmail app password (once)
    python3 tools/publish.py site --to test            the website, from the last commit
    python3 tools/publish.py downloads --to test trailhead 0.1.6 FILE...
    python3 tools/publish.py git --to test trailhead   a copy people can `git clone`

Add --dry-run to see what would change. Only new and changed files are uploaded. Files are deleted
only if this script put them there, and published downloads are never deleted.
"""

import argparse
import base64
import getpass
import hashlib
import http.client
import io
import json
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

DAV_URL = "https://myfiles.fastmail.com"
# Each place to publish: the folder in Fastmail's Files, and the address it appears at.
TARGETS = {
    "test": ("site-test/site-test", "https://test.ericstager.com"),
    "live": ("website", "https://ericstager.com"),
}
WORK = "publish-work"  # beside the published folders, so it is never public
SITE = Path(__file__).resolve().parent.parent
APPS = {name: SITE.parent / name for name in ("trailhead", "discproof", "pipit")}
NOT_PUBLIC = {"CLAUDE.md", "README.md", "CNAME", "docs", "tools"}  # top-level names; dotfiles too
MAX_FILE = 250_000_000  # Fastmail's limit for one file
FULL_CHECK = 20_000_000  # above this, the public check compares sizes instead of contents
KEYRING = ["service", "ericstager-publish"]


class PublishError(Exception):
    """A problem to show without a traceback."""


def run(*cmd, **kwargs):
    done = subprocess.run([str(c) for c in cmd], capture_output=True, **kwargs)
    if done.returncode:
        raise PublishError(f"{cmd[0]} failed: {done.stderr.decode().strip()}")
    return done.stdout


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


# --- Fastmail -----------------------------------------------------------------------------------


def login():
    user = input("Fastmail username (your full email address): ").strip()
    password = getpass.getpass("App password (it stays hidden as you type or paste): ").strip()
    if not user or not password:
        raise PublishError("Nothing saved: both are needed.")
    Dav(user, password).names("")  # fails if Fastmail refuses them
    secret = json.dumps({"user": user, "password": password})
    run("secret-tool", "store", "--label=ericstager.com uploads", *KEYRING, input=secret.encode())
    print("Fastmail accepted it. Saved in your desktop keyring.")


def connect():
    found = subprocess.run(["secret-tool", "lookup", *KEYRING], capture_output=True, check=False)
    if found.returncode or not found.stdout:
        raise PublishError("No saved password. Run: python3 tools/publish.py login")
    return Dav(**json.loads(found.stdout))


class Dav:
    """The few WebDAV requests this needs."""

    def __init__(self, user, password):
        token = base64.b64encode(f"{user}:{password}".encode()).decode()
        self.headers = {"Authorization": f"Basic {token}", "User-Agent": "publish.py"}
        self.url = urlsplit(DAV_URL)
        self.conn = None
        self.folders = set()

    def request(self, method, path, ok, body=None, headers=None):
        """Send one request, trying again after a dropped connection or a server error."""
        kinds = {"https": http.client.HTTPSConnection, "http": http.client.HTTPConnection}
        for attempt in range(4):
            if attempt:
                time.sleep(2**attempt)
            try:
                if self.conn is None:
                    self.conn = kinds[self.url.scheme](self.url.netloc, timeout=300)
                if isinstance(body, io.IOBase):
                    body.seek(0)
                extra = self.headers | (headers or {})
                self.conn.request(method, quote("/" + path), body, extra)
                reply = self.conn.getresponse()
                data = reply.read()
            except (OSError, http.client.HTTPException) as error:
                self.conn, problem = None, str(error) or type(error).__name__
                continue
            if reply.status in ok:
                return reply.status, data
            if reply.status == 401:
                raise PublishError("Fastmail refused the username or app password.")
            problem = f"{reply.status} {reply.reason}"
            if reply.status < 500 and reply.status != 429:
                break
        raise PublishError(f"{method} /{path} failed: {problem}")

    def names(self, folder):
        """What is directly inside a folder, or None if it doesn't exist."""
        status, data = self.request("PROPFIND", folder, {207, 404}, headers={"Depth": "1"})
        if status == 404:
            return None
        hrefs = [e.text or "" for e in ET.fromstring(data).iter("{DAV:}href")]
        paths = {unquote(urlsplit(h).path).strip("/") for h in hrefs} - {folder.strip("/")}
        return sorted(p.rsplit("/", 1)[-1] for p in paths if p)

    def make_folder(self, path):
        if path in self.folders or path in ("", "."):
            return
        self.make_folder(str(Path(path).parent))
        self.request("MKCOL", path + "/", {201, 405})  # 405: already there
        self.folders.add(path)

    def read(self, path):
        status, data = self.request("GET", path, {200, 404})
        return data if status == 200 else None

    def write(self, path, body, size):
        """Upload beside the site, then move into place, so visitors never get half a file."""
        part = f"{WORK}/upload.part"
        self.make_folder(WORK)
        self.make_folder(str(Path(path).parent))
        self.request("PUT", part, {200, 201, 204}, body, {"Content-Length": str(size)})
        place = f"{self.url.scheme}://{self.url.netloc}{quote('/' + path)}"
        self.request("MOVE", part, {201, 204}, headers={"Destination": place, "Overwrite": "T"})

    def delete(self, path):
        self.request("DELETE", path, {200, 204, 404})


# --- What to publish ----------------------------------------------------------------------------


def site_files(out, target):
    if target == "live":
        run("git", "-C", SITE, "fetch", "-q", "origin", "main")
        head, main = run("git", "-C", SITE, "rev-parse", "HEAD", "origin/main").split()
        if head != main:
            raise PublishError("The live site is published from main: switch to it and pull first.")
    if run("git", "-C", SITE, "status", "--porcelain"):
        print("Note: changes that aren't committed are left out.")
    with tarfile.open(fileobj=io.BytesIO(run("git", "-C", SITE, "archive", "HEAD"))) as tar:
        tar.extractall(out, filter="data")
    files = {p.relative_to(out).as_posix(): p for p in sorted(out.rglob("*")) if p.is_file()}
    top = {name: name.split("/")[0] for name in files}
    return {n: p for n, p in files.items() if top[n] not in NOT_PUBLIC and top[n][0] != "."}


def download_files(out, app, version, paths):
    """The given packages plus the exact source they were built from."""
    files = {}
    for path in paths:
        if not path.is_file():
            raise PublishError(f"Not a file: {path}")
        if "datapack" in path.name or (app == "pipit" and path.name.endswith(".src.rpm")):
            raise PublishError(f"{path.name} holds eBird/Clements data and must not be published.")
        if version not in path.name:
            raise PublishError(f"{path.name} doesn't have {version} in its name.")
        files[path.name] = path
    name = f"{app}-{version}-source.tar.gz"
    prefix = f"--prefix={app}-{version}/"
    run("git", "-C", APPS[app], "archive", prefix, "-o", out / name, f"refs/tags/v{version}")
    return files | {name: out / name}


def git_files(out, app):
    """`main` and the version tags, as pushed to origin, packed for cloning from a plain web server."""
    origin = run("git", "-C", APPS[app], "remote", "get-url", "origin").decode().strip()
    repo = out / "repo.git"
    run("git", "init", "-q", "--bare", "-b", "main", repo)
    wanted = ["refs/heads/main:refs/heads/main", "refs/tags/v*:refs/tags/v*"]
    run("git", "-C", repo, "fetch", "-q", "--no-tags", origin, *wanted)
    # One thread, so an unchanged repo gives the same pack and nothing is uploaded again.
    run("git", "-C", repo, "-c", "pack.threads=1", "repack", "-adfq")
    run("git", "-C", repo, "update-server-info")
    packs = [p for p in (repo / "objects/pack").iterdir() if p.suffix in (".pack", ".idx")]
    files = [*packs, *(repo / n for n in ("HEAD", "info/refs", "objects/info/packs"))]
    return {p.relative_to(repo).as_posix(): p for p in files}


# --- Publishing ---------------------------------------------------------------------------------


def upload_order(name):
    """Pages and indexes go last, so they never point at something that isn't there yet."""
    return name.endswith((".html", "/HEAD", "/info/refs", "/info/packs", "SHA256SUMS")), name


def publish(dav, target, area, files, out, dry_run):
    """Make one area (the site, one app version, one Git copy) match `files`."""
    folder, address = TARGETS[target]
    if dav.names(folder) is None:
        there = ", ".join(dav.names("") or []) or "nothing"
        raise PublishError(f"Fastmail has no folder {folder}. At the top level it has: {there}")
    record = f"{WORK}/{target}.json"  # what this script has published: {area: {path: [sha, size]}}
    published = json.loads(dav.read(record) or b"{}")
    before = published.setdefault(area, {})

    prefix = "" if area == "site" else area + "/"
    local = {prefix + name: path for name, path in files.items()}
    wanted = {name: [sha256(path), path.stat().st_size] for name, path in local.items()}
    if area.startswith("downloads/"):
        # Packages can arrive later, such as a Mac build, so keep and list the earlier ones.
        sums_name = prefix + "SHA256SUMS"
        everything = {n: v for n, v in (before | wanted).items() if n != sums_name}
        sums = out / "SHA256SUMS"
        lines = (f"{v[0]}  {n.removeprefix(prefix)}\n" for n, v in sorted(everything.items()))
        sums.write_text("".join(lines))
        local[sums_name] = sums
        wanted[sums_name] = [sha256(sums), sums.stat().st_size]
        old = []
    else:
        old = sorted(set(before) - set(wanted))

    too_big = [n for n, (_, size) in wanted.items() if size > MAX_FILE]
    if too_big:
        raise PublishError(f"Over Fastmail's 250 MB limit: {', '.join(too_big)}")
    changed = sorted((n for n in wanted if before.get(n) != wanted[n]), key=upload_order)
    size = sum(wanted[n][1] for n in changed) / 1e6
    print(f"{len(changed)} to upload ({size:.1f} MB), {len(old)} to delete, "
          f"{len(wanted) - len(changed)} unchanged.")
    if dry_run:
        for name in changed:
            print(f"  would {'replace' if name in before else 'add'} {name}")
        for name in old:
            print(f"  would delete {name}")
        return
    if not changed and not old:
        return

    try:
        for name in changed:
            print(f"  {name}", flush=True)
            before.pop(name, None)  # if this stops halfway, the next run sends the file again
            with open(local[name], "rb") as body:
                dav.write(f"{folder}/{name}", body, wanted[name][1])
            before[name] = wanted[name]
        for name in old:
            print(f"  deleting {name}")
            dav.delete(f"{folder}/{name}")
            del before[name]
    finally:
        data = json.dumps(published, indent=1).encode()
        dav.write(record, io.BytesIO(data), len(data))
    if changed:
        check(address, {n: wanted[n] for n in changed})


def check(address, files):
    """Fetch what was uploaded the way a visitor would."""
    wrong = {}
    for attempt in range(4):
        if attempt:
            time.sleep(5)
        wrong = {n: p for n in (wrong or files) if (p := problem_with(address, n, files[n]))}
        if not wrong:
            print(f"Checked {len(files)} files at {address}: all correct.")
            return
    lines = "".join(f"\n  {name}: {problem}" for name, problem in wrong.items())
    raise PublishError(f"Uploaded, but these aren't right at {address} yet:{lines}")


def problem_with(address, name, expected):
    digest, size = expected
    large = size > FULL_CHECK
    request = urllib.request.Request(f"{address}/{quote(name)}", method="HEAD" if large else "GET")
    try:
        with urllib.request.urlopen(request, timeout=60) as reply:
            if large:
                same = reply.headers.get("Content-Length") == str(size)
            else:
                same = hashlib.sha256(reply.read()).hexdigest() == digest
    except (OSError, http.client.HTTPException) as error:
        return str(error)
    return None if same else "different from the uploaded file"


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("login", help="save the Fastmail app password")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--to", choices=TARGETS, required=True)
    common.add_argument("--dry-run", action="store_true", help="show what would change")
    commands.add_parser("site", parents=[common], help="publish the website")
    downloads = commands.add_parser("downloads", parents=[common], help="publish app packages")
    downloads.add_argument("app", choices=APPS)
    downloads.add_argument("version")
    downloads.add_argument("files", nargs="+", type=Path)
    git = commands.add_parser("git", parents=[common], help="publish a copy of an app's Git repo")
    git.add_argument("app", choices=APPS)
    args = parser.parse_args()

    if args.command == "login":
        return login()
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        if args.command == "site":
            area, files = "site", site_files(out, args.to)
        elif args.command == "downloads":
            area = f"downloads/{args.app}/{args.version}"
            files = download_files(out, args.app, args.version, args.files)
        else:
            area, files = f"git/{args.app}.git", git_files(out, args.app)
        publish(connect(), args.to, area, files, out, args.dry_run)


if __name__ == "__main__":
    try:
        main()
    except PublishError as error:
        sys.exit(str(error))
    except KeyboardInterrupt:
        sys.exit("Stopped.")
