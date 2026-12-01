"""Checks the rules this profile must keep. Run: tools/.venv/bin/python tools/check.py

Exit code 0 means every rule holds. Each failure is printed on its own line.
"""
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

IMAGES = (["hero", "build", "story", "stack", "footer"]
          + [f"h-0{n}" for n in range(1, 6)]
          + [f"link-{n}" for n in ("youtube", "instagram", "tiktok", "linkedin", "x")])
BRAND = {"#fa003f", "#151515", "#ffffff"}
MAX_BYTES = 120 * 1024
SVG_NS = "http://www.w3.org/2000/svg"
REDUCED_MOTION = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"
FORBIDDEN_TAGS = {"text", "tspan", "script", "image", "foreignObject", "a"}

# Words that must never appear in a file that gets committed (private names and the like) are
# kept in tools/private-words.txt, one per line. That file is git-ignored on purpose: listing
# them here would publish them.
PRIVATE_WORDS_FILE = os.path.join(ROOT, "tools", "private-words.txt")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", re.I)
BINARY = (".png", ".jpg", ".jpeg", ".gif", ".woff2", ".otf", ".ttf", ".ico")

ALLOWED_LINKS = [
    r"https://www\.youtube\.com/@coderstoryofficial$",
    r"https://www\.youtube\.com/(shorts/|watch\?v=)[\w-]{11}$",
    r"https://i\.ytimg\.com/vi/[\w-]{11}/[\w]+\.jpg$",
    r"https://www\.instagram\.com/coderstory/$",
    r"https://www\.tiktok\.com/@coder\.story$",
    r"https://www\.linkedin\.com/in/mustafa-b-5a8a58157/$",
    r"https://x\.com/_coderstory$",
    r"https://github\.com/coderstoryofficial(/[\w.-]+)?$",
]


def check_svg(path, errors):
    name = os.path.basename(path)
    if not os.path.exists(path):
        errors.append(f"{name}: missing")
        return
    raw = open(path, encoding="utf-8").read()
    if len(raw.encode("utf-8")) > MAX_BYTES:
        errors.append(f"{name}: larger than {MAX_BYTES // 1024} KB")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        errors.append(f"{name}: not well-formed XML ({exc})")
        return
    if root.tag != f"{{{SVG_NS}}}svg" or not root.get("viewBox"):
        errors.append(f"{name}: root must be <svg> with a viewBox")
    if root.find(f"{{{SVG_NS}}}title") is None:
        errors.append(f"{name}: no <title>")
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag in FORBIDDEN_TAGS:
            errors.append(f"{name}: <{tag}> is not allowed")
        for key, value in el.attrib.items():
            if key.split("}")[-1] == "href" and not value.startswith("#"):
                errors.append(f"{name}: external reference {value!r}")
            if key.lower().startswith("on"):
                errors.append(f"{name}: event handler attribute {key}")
    body = raw.replace(SVG_NS, "")
    for needle in ("font-family", "@font-face", "http://", "https://", "url(http", "@import"):
        if needle in body:
            errors.append(f"{name}: contains {needle!r}")
    if REDUCED_MOTION not in raw:
        errors.append(f"{name}: reduced-motion rule missing")
    for colour in set(c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}\b", raw)):
        if colour not in BRAND:
            errors.append(f"{name}: colour {colour} is not a brand colour")


def check_readme(errors):
    path = os.path.join(ROOT, "README.md")
    if not os.path.exists(path):
        errors.append("README.md: missing")
        return
    text = open(path, encoding="utf-8").read()
    for ref in re.findall(r'(?:src|srcset)="([^"]+)"', text):
        if ref.startswith("http"):
            continue
        if not os.path.exists(os.path.join(ROOT, ref)):
            errors.append(f"README.md: image {ref} does not exist")
    urls = re.findall(r'https?://[^\s"\')>]+', text)
    for url in urls:
        if not any(re.match(p, url) for p in ALLOWED_LINKS):
            errors.append(f"README.md: link not on the allow-list: {url}")
    if text.count("<!-- VIDEOS:START -->") != 1 or text.count("<!-- VIDEOS:END -->") != 1:
        errors.append("README.md: needs exactly one VIDEOS:START and one VIDEOS:END marker")
    for img in re.findall(r"<img\b[^>]*>", text):
        if not re.search(r'alt="[^"]+"', img):
            errors.append(f"README.md: image without alt text: {img[:60]}")
    referenced = set(re.findall(r'assets/([\w-]+)-(?:dark|light)\.svg', text))
    for name in IMAGES:
        if name not in referenced:
            errors.append(f"README.md: image {name} is never used")


def committable_files():
    """Every file git would commit: tracked files plus new files that are not ignored."""
    out = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                         cwd=ROOT, capture_output=True, text=True)
    if out.returncode != 0:
        return None
    return [p for p in out.stdout.split("\0") if p and os.path.exists(os.path.join(ROOT, p))]


def check_privacy(errors):
    """No private word, email address or local path in anything that would become public."""
    files = committable_files()
    if files is None:
        errors.append("privacy: this folder is not a git repository yet, so the files cannot be listed")
        return
    words = []
    if os.path.exists(PRIVATE_WORDS_FILE):
        words = [w.strip().lower() for w in open(PRIVATE_WORDS_FILE, encoding="utf-8") if w.strip()]
    else:
        print("NOTE tools/private-words.txt not found: private words were not checked")
    for rel in files:
        if rel.lower().endswith(BINARY):
            continue
        try:
            low = open(os.path.join(ROOT, rel), encoding="utf-8").read().lower()
        except UnicodeDecodeError:
            errors.append(f"{rel}: not readable as text")
            continue
        for word in words:
            if word in low:
                errors.append(f"{rel}: contains a word from tools/private-words.txt (number {words.index(word) + 1})")
        # The needles are put together from pieces so this file does not trip its own check.
        if EMAIL.search(low) or ("mail" + "to:") in low:
            errors.append(f"{rel}: contains an email address")
        if ("/" + "users" + "/") in low or ("/" + "home" + "/") in low:
            errors.append(f"{rel}: contains a path from someone's computer")


def main():
    errors = []
    for name in IMAGES:
        for variant in ("dark", "light"):
            check_svg(os.path.join(ASSETS, f"{name}-{variant}.svg"), errors)
    if "--svg-only" not in sys.argv:
        check_readme(errors)
        check_privacy(errors)
    for line in errors:
        print("FAIL", line)
    print(f"{len(errors)} problem(s)" if errors else "OK: all rules hold")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
