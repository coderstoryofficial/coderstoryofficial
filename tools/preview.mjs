// Builds a local preview of README.md that looks like the README box on a GitHub profile.
// The Markdown is rendered by GitHub itself (through `gh api markdown`), so what you see is
// what GitHub will keep or strip. Needs the GitHub CLI (`gh`), signed in.
//
// Run: node tools/preview.mjs [output folder]     (default: preview/)
// Then serve the output folder with any static server and open index.html.
import { execFileSync } from 'node:child_process';
import { cpSync, mkdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const out = path.resolve(process.argv[2] ?? path.join(root, 'preview'));

const body = execFileSync('gh', ['api', 'markdown', '-f', 'mode=gfm', '-F', 'text=@README.md'], {
  cwd: root, encoding: 'utf8', maxBuffer: 16 * 1024 * 1024,
});

const page = `<!doctype html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Profile preview: coderstoryofficial</title>
<style>
  :root { --bg:#0d1117; --fg:#f0f6fc; --muted:#9198a1; --line:#3d444d; --link:#4493f8; }
  [data-theme="light"] { --bg:#ffffff; --fg:#1f2328; --muted:#59636e; --line:#d1d9e0; --link:#0969da; }
  * { box-sizing: border-box; }
  body { margin:0; background:var(--bg); color:var(--fg);
    font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif; }
  .bar { position:sticky; top:0; z-index:2; display:flex; gap:8px; align-items:center; padding:10px 16px;
    background:var(--bg); border-bottom:1px solid var(--line); font-size:13px; color:var(--muted); }
  .bar button { font:inherit; color:var(--fg); background:transparent; border:1px solid var(--line);
    border-radius:6px; padding:3px 12px; cursor:pointer; }
  .bar button[aria-pressed="true"] { border-color:var(--link); color:var(--link); }
  .bar span { margin-right:auto; }
  main { max-width:896px; margin:24px auto 80px; padding:0 16px; }
  .box { border:1px solid var(--line); border-radius:6px; padding:24px; }
  .box > .name { font:12px ui-monospace,SFMono-Regular,Menlo,monospace; color:var(--muted); margin:0 0 16px; }
  .md > :first-child { margin-top:0; } .md > :last-child { margin-bottom:0; }
  .md p { margin:0 0 16px; } .md h3 { font-size:1.25em; font-weight:600; line-height:1.25; margin:24px 0 16px; }
  .md a { color:var(--link); text-decoration:none; } .md a:hover { text-decoration:underline; }
  .md img { max-width:100%; box-sizing:content-box; border-style:none; }
  .md sub { font-size:75%; line-height:0; position:relative; vertical-align:baseline; bottom:-.25em; }
  @media (max-width:600px) { main { margin-top:12px; } .box { padding:16px; } }
</style>
</head>
<body>
<div class="bar"><span>Preview of the README box on github.com/coderstoryofficial</span>
  <button data-set="dark" aria-pressed="true">Dark</button><button data-set="light" aria-pressed="false">Light</button>
  <button id="replay">Replay motion</button></div>
<main><div class="box"><p class="name">coderstoryofficial / README.md</p><div class="md">
${body}
</div></div></main>
<script>
  // GitHub picks the <picture> source from the visitor's GitHub theme. Here two buttons do it.
  var pictures = [].map.call(document.querySelectorAll('picture'), function (p) {
    var map = {};
    [].forEach.call(p.querySelectorAll('source'), function (s) {
      map[/dark/.test(s.media) ? 'dark' : 'light'] = s.getAttribute('srcset');
      s.remove();
    });
    return { img: p.querySelector('img'), map: map };
  });
  function apply(theme) {
    document.documentElement.dataset.theme = theme;
    pictures.forEach(function (p) { if (p.map[theme]) p.img.src = p.map[theme] + '?t=' + Date.now(); });
    [].forEach.call(document.querySelectorAll('[data-set]'), function (b) {
      b.setAttribute('aria-pressed', String(b.dataset.set === theme));
    });
  }
  [].forEach.call(document.querySelectorAll('[data-set]'), function (b) {
    b.addEventListener('click', function () { apply(b.dataset.set); });
  });
  document.getElementById('replay').addEventListener('click', function () {
    apply(document.documentElement.dataset.theme);
    scrollTo(0, 0);
  });
  apply(new URLSearchParams(location.search).get('theme') === 'light' ? 'light' : 'dark');
</script>
</body>
</html>
`;

mkdirSync(out, { recursive: true });
writeFileSync(path.join(out, 'index.html'), page);
cpSync(path.join(root, 'assets'), path.join(out, 'assets'), { recursive: true });
console.log(`Preview written to ${path.join(out, 'index.html')}`);
