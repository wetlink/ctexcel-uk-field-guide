"""Check the exact public tree. No network, device access or third-party packages."""

import argparse
import re
import subprocess
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    ".gitignore", "README.md", "CHANGELOG.md", "docs/DEVLOG.md",
    "docs/windows-hotspot.md", "docs/phone-checks.md", "docs/field-notes.md",
    "examples/hotspot.reference.yaml", "tools/check_public.py",
}
VERSION = "v1.0.0"
PATTERNS = {
    "email": r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+",
    "phone/long number": r"(?<!\d)(?:\+?\d[ -]?){10,22}(?!\d)",
    "identifier-128": r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b",
    "IPv4": r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])",
    "MAC/IPv6": r"\b(?:[0-9a-f]{1,4}:){5,7}[0-9a-f]{1,4}\b|(?:[0-9a-f]{1,4}:){1,}:|\b(?:[0-9a-f]{2}-){5}[0-9a-f]{2}\b",
    "home directory": r"(?:[/]Users/|[/]home/|[a-z]:\\Users\\)[^ /\\\n]+",
    "node URL": r"(?:vless|vmess|ss|trojan|socks5|wireguard)://",
    "key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:gh[pousr]_|github_pat_|sk-)[\w-]{12,}",
    "auth": r"\b(?:auth_code|token|access_token|passphrase|password|secret|uuid)[`'\"]?\s*[:=]\s*\S+",
    "log": r"\b(?:Authorization:\s+Bearer|IMSI\s*[=:]|ICCID\s*[=:]|IMEI\s*[=:])\s*\S+",
    "data URL": r"data:[\w+/.-]+;base64,",
    "credential URL": r"https?://[^\s/]+@",
}


def scan(text):
    return {k for k, p in PATTERNS.items() if re.search(p, text, re.I | re.ASCII)}


def self_test():
    probes = {
        "email": "person" + "@example.invalid",
        "phone/long number": "07" + "1" * 9,
        "identifier-128": "-".join("a" * n for n in (8, 4, 4, 4, 12)),
        "IPv4": ".".join(["192", "0", "2", "7"]),
        "MAC/IPv6": ":".join(["ab"] * 6),
        "home directory": "/Users" + "/not-a-person/example",
        "node URL": "vless" + "://example.invalid",
        "key": "-----BEGIN " + "PRIVATE KEY-----",
        "auth": "auth_code" + "=example",
        "log": "ICCID" + "=example",
        "data URL": "data:" + "image/png;base64,AAAA",
        "credential URL": "https://" + "guest" + "@example.invalid/test",
    }
    if set(probes) != set(PATTERNS):
        raise SystemExit("untested rule")
    for name, fake in probes.items():
        if name not in scan(fake):
            raise SystemExit("missed synthetic sample: " + name)
    for fake in ("fe80" + "::7", "-".join(["ab"] * 6), "`token`" + "=example"):
        if not scan(fake):
            raise SystemExit("missed formatted synthetic sample")
    if scan("Wi-Fi Calling · HTTP/2 · 120 GB · 888 · " + VERSION):
        raise SystemExit("false positive in clean sample")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test", action="store_true", help="only test the detector")
    args = p.parse_args()
    self_test()
    print("PASS: synthetic probes and clean control")
    if args.self_test:
        return
    entries = git("ls-files", "--stage", "-z").decode().split("\0")
    paths = set()
    for entry in filter(None, entries):
        info, name = entry.split("\t", 1)
        mode, _, stage = info.split()
        if mode != "100644" or stage != "0" or name not in FILES:
            raise SystemExit("unapproved index entry or file mode")
        paths.add(name)
    if paths != FILES:
        raise SystemExit("missing: " + ", ".join(sorted(FILES - paths)))
    for name in sorted(paths):
        data = git("show", ":" + name)
        if len(data) > 65536 or b"\0" in data:
            raise SystemExit(name + ": not a small text file")
        path = ROOT / name
        if path.resolve() != path or path.read_bytes().replace(b"\r\n", b"\n") != data:
            raise SystemExit(name + ": link or unstaged changes")
        text = data.decode("utf-8")
        issues = scan(text)
        if issues:
            raise SystemExit(name + ": " + ", ".join(sorted(issues)))
        if name in {"README.md", "CHANGELOG.md", "docs/DEVLOG.md"} and VERSION not in text:
            raise SystemExit(name + ": version missing")
        if name == "README.md" and text.count("KVDDYJ") != 1:
            raise SystemExit("check the optional referral disclosure")
        if name.endswith(".md"):
            for href in re.findall(r"\]\(([^)\s]+)\)", text):
                link = urlsplit(href)
                if link.scheme == "https" and link.hostname and not link.username:
                    continue
                target = PurePosixPath(name).parent / link.path
                if link.scheme or link.netloc or (ROOT / target).resolve() not in {ROOT / f for f in paths}:
                    raise SystemExit(name + ": invalid document link")
    print(f"PASS: {len(paths)} tracked files, {VERSION}, links and privacy patterns")


if __name__ == "__main__":
    main()
