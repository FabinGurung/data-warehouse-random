#!/usr/bin/env python3
"""Generate the Sandbox Memory Wall from the owner-reviewed native Google Doc.
Input is the UTF-8 plain-text export of the private document in the synchronized
Sandbox Drive folder (never commit the document ID or export). Run from a trusted
authorized session, review public-safe content, then publish the generated page.
No public document sharing, browser tokens, or direct client-side Drive requests.
"""
import argparse, hashlib, html, re
from pathlib import Path
from urllib.parse import urlsplit

CSS = """*{box-sizing:border-box}body{margin:0;background:#fbfaf7;color:#202a35;font:16px/1.6 system-ui,sans-serif}main{max-width:850px;margin:auto;padding:32px 20px}a{color:#244d82;overflow-wrap:anywhere}h1{font-size:clamp(30px,5vw,48px);line-height:1.1}h2{font-size:25px;margin-top:28px}article{border-top:1px solid #d7dde3;padding:16px 0}article h3{font-size:19px;margin:0 0 5px}p{margin:0 0 8px}.selected{border-left:4px solid #176c4e;padding-left:14px}small{color:#536272}"""
ALLOWED_HOSTS = {"github.com", "fabingurung.github.io"}

def linkify(line):
    out, i = [], 0
    for m in re.finditer(r"https://[^\s<>]+", line):
        url = m.group().rstrip(".")
        if urlsplit(url).hostname not in ALLOWED_HOSTS or urlsplit(url).username:
            raise ValueError("Unapproved link host or credential in export")
        out.extend((html.escape(line[i:m.start()]), '<a href="'+html.escape(url,quote=True)+'">'+html.escape(url)+'</a>', html.escape(m.group()[len(url):])))
        i = m.end()
    out.append(html.escape(line[i:]))
    return "".join(out)

def render(source):
    source = source.replace("\r\n","\n").strip()
    if not source.startswith("# Sandbox Memory Palace\n"):
        raise ValueError("Incorrect document or schema")
    if re.search(r"(?:docs\.google\.com|drive\.google\.com|BEGIN PRIVATE|access_token|private_key)", source, re.I):
        raise ValueError("Restricted source markers found; review before publishing")
    digest = hashlib.sha256(source.encode()).hexdigest()
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sandbox Memory Palace</title><style>'+CSS+'</style><main>','<!-- Generated from reviewed native Google Doc export; SHA-256 '+digest+'; do not edit content here. -->','<nav><a href="../">Sandbox home</a> · <a href="../web-design-skills/">Web Design Skills</a></nav>']
    open_article = False
    for line in source.splitlines():
        if not line.strip(): continue
        if line.startswith("# "):
            if open_article: parts.append("</article>"); open_article=False
            tag = "h1" if line == "# Sandbox Memory Palace" else "h2"
            parts.append(f"<{tag}>{linkify(line[2:])}</{tag}>")
        elif line.startswith("## "):
            if open_article: parts.append("</article>")
            klass = ' class="selected"' if line.startswith("## 9. Cylinder carousel") else ""
            parts.append(f"<article{klass}><h3>{linkify(line[3:])}</h3>")
            open_article=True
        else:
            parts.append("<p>"+linkify(line)+"</p>")
    if open_article: parts.append("</article>")
    parts.append("<small>Reviewed Google Docs projection · edit the owning Drive document, then regenerate this page.</small></main></html>")
    return "\n".join(parts)+"\n"

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("--output",type=Path,default=Path("memory-wall/index.html"))
    a=p.parse_args(); rendered=render(a.source.read_text(encoding="utf-8")); a.output.write_text(rendered,encoding="utf-8")
