// Rewrites the "Latest videos" strip in README.md from the channel's public YouTube feed.
// No packages. Needs Node 18 or newer. Run: node scripts/update-videos.mjs
//
// If the feed cannot be read or has no videos, README.md is left exactly as it is and the
// script still exits with 0, so a hiccup at YouTube never breaks the profile or fails the job.
import { readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

export const CHANNEL_ID = 'UCP6yDLGTYNK-1ibeBl_EE_g';
export const FEED_URL = `https://www.youtube.com/feeds/videos.xml?channel_id=${CHANNEL_ID}`;
export const START = '<!-- VIDEOS:START -->';
export const END = '<!-- VIDEOS:END -->';
const COUNT = 4;

const ENTITIES = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" };

function decodeXml(text) {
  return text.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (whole, name) => {
    if (name[0] === '#') {
      const code = name[1].toLowerCase() === 'x' ? parseInt(name.slice(2), 16) : parseInt(name.slice(1), 10);
      return Number.isFinite(code) && code > 0 && code <= 0x10ffff ? String.fromCodePoint(code) : whole;
    }
    return ENTITIES[name.toLowerCase()] ?? whole;
  });
}

function escapeHtml(text) {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

/** @returns {{id: string, title: string, url: string, published: string, isShort: boolean}[]} */
export function parseFeed(xml) {
  const videos = [];
  for (const [, body] of String(xml).matchAll(/<entry\b[^>]*>([\s\S]*?)<\/entry>/g)) {
    const id = body.match(/<yt:videoId>([^<]*)<\/yt:videoId>/)?.[1] ?? '';
    const title = body.match(/<title\b[^>]*>([\s\S]*?)<\/title>/)?.[1];
    if (!/^[\w-]{11}$/.test(id) || title === undefined) continue;
    const isShort = /<link[^>]*href="[^"]*\/shorts\//.test(body);
    videos.push({
      id,
      title: decodeXml(title).replace(/\s+/g, ' ').trim(),
      isShort,
      published: body.match(/<published>([^<]*)<\/published>/)?.[1] ?? '',
      // Built from the checked id, never copied from the feed.
      url: isShort ? `https://www.youtube.com/shorts/${id}` : `https://www.youtube.com/watch?v=${id}`,
    });
  }
  return videos;
}

/** Shorts get the vertical thumbnail when YouTube has one; everything else the standard 16:9 one. */
export async function chooseThumbnail(video, exists) {
  const base = `https://i.ytimg.com/vi/${video.id}`;
  if (video.isShort && (await exists(`${base}/oar2.jpg`))) return `${base}/oar2.jpg`;
  return `${base}/mqdefault.jpg`;
}

/** @param {Record<string, string>} thumbs thumbnail URL by video id */
export function renderVideos(videos, thumbs) {
  const cells = videos.map((v) => {
    const title = escapeHtml(v.title);
    return `<a href="${v.url}" title="${title}"><img src="${thumbs[v.id]}" alt="${title}" width="23.5%"></a>`;
  });
  // The titles are also listed as real text: on a phone there is no hover to show them.
  const titles = videos.map((v, i) => {
    const number = String(i + 1).padStart(2, '0');
    return `<sub>${number} &nbsp;<a href="${v.url}">${escapeHtml(v.title)}</a></sub>`;
  });
  // 4 x 23.5% plus the spaces between them still fits on one row at phone width.
  return `<p align="center">\n${cells.join('\n')}\n</p>\n<p>\n${titles.join('<br>\n')}\n</p>`;
}

export function replaceSection(readme, html) {
  const count = (needle) => readme.split(needle).length - 1;
  if (count(START) === 0) throw new Error(`README has no ${START} marker`);
  if (count(END) === 0) throw new Error(`README has no ${END} marker`);
  if (count(START) !== 1 || count(END) !== 1) throw new Error('README must have exactly one pair of VIDEOS markers');
  const from = readme.indexOf(START) + START.length;
  const to = readme.indexOf(END);
  if (to < from) throw new Error('README has VIDEOS:END before VIDEOS:START');
  return `${readme.slice(0, from)}\n${html}\n${readme.slice(to)}`;
}

/** Returns the new README text, or the same text when the feed has nothing usable. */
export async function updateReadme(readme, xml, exists) {
  const videos = parseFeed(xml)
    .sort((a, b) => b.published.localeCompare(a.published))
    .slice(0, COUNT);
  if (videos.length === 0) return readme;
  const thumbs = {};
  for (const video of videos) thumbs[video.id] = await chooseThumbnail(video, exists);
  return replaceSection(readme, renderVideos(videos, thumbs));
}

async function get(url, method = 'GET') {
  return fetch(url, { method, signal: AbortSignal.timeout(15000), headers: { 'user-agent': 'readme-updater' } });
}

async function main() {
  const readmePath = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'README.md');
  const readme = await readFile(readmePath, 'utf8');
  let xml;
  try {
    const res = await get(FEED_URL);
    if (!res.ok) throw new Error(`feed answered ${res.status}`);
    xml = await res.text();
  } catch (err) {
    console.log(`Feed not readable (${err.message}). README left as it is.`);
    return;
  }
  const exists = async (url) => {
    // Only a clear "not found" counts as missing. A timeout or a rate limit must not make
    // the strip flip to the fallback image today and back tomorrow.
    try {
      return (await get(url, 'HEAD')).status !== 404;
    } catch {
      return true;
    }
  };
  if (parseFeed(xml).length === 0) {
    console.log('::warning::The feed had no videos this script could read. README left as it is.');
    return;
  }
  const next = await updateReadme(readme, xml, exists);
  if (next === readme) {
    console.log('Latest videos already up to date.');
    return;
  }
  await writeFile(readmePath, next);
  console.log('Latest videos updated.');
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((err) => {
    console.error(err.message);
    process.exitCode = 1;
  });
}
