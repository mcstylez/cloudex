#!/usr/bin/env python3
"""Bundle the game into one self-contained HTML page (dist/lifetime.html).

The output has no <!doctype>/<html>/<head>/<body> tags because the artifact host
wraps the page in its own skeleton. Run: python3 tools/build_artifact.py
"""
import pathlib, re

root = pathlib.Path(__file__).resolve().parent.parent
index = (root / 'index.html').read_text(encoding='utf-8')
css = (root / 'style.css').read_text(encoding='utf-8')
scripts = re.findall(r'<script src="([^"]+)"></script>', index)
body = re.search(r'<body>(.*?)<script', index, re.S).group(1).strip()
js = '\n'.join((root / s).read_text(encoding='utf-8') for s in scripts)
fonts = re.search(r'<link rel="stylesheet" href="(https://fonts[^"]+)">', index).group(1)

page = f"""<title>Lifetime</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="{fonts}">
<style>
{css}
</style>
{body}
<script>
{js}
</script>
"""
out = root / 'dist' / 'lifetime.html'
out.parent.mkdir(exist_ok=True)
out.write_text(page, encoding='utf-8')
print(f'wrote {out.relative_to(root)} ({len(page) // 1024} KB)')
