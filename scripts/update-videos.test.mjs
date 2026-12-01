// Run: node --test scripts/update-videos.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {
  parseFeed, chooseThumbnail, renderVideos, replaceSection, updateReadme, START, END,
} from './update-videos.mjs';

const entry = ({ id, title, href, published }) => `
 <entry>
  <id>yt:video:${id}</id>
  <yt:videoId>${id}</yt:videoId>
  <title>${title}</title>
  <link rel="alternate" href="${href}"/>
  <published>${published}</published>
  <media:group><media:title>${title}</media:title></media:group>
 </entry>`;

const feed = (...entries) => `<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns="http://www.w3.org/2005/Atom">
 <title>Coder Story</title>
 <published>2022-10-30T15:48:30+00:00</published>${entries.map(entry).join('')}
</feed>`;

const short = (id, day, title = `Short ${id}`) => ({
  id, title, href: `https://www.youtube.com/shorts/${id}`, published: `2026-11-${day}T10:00:00+00:00`,
});
const longVideo = (id, day, title = `Video ${id}`) => ({
  id, title, href: `https://www.youtube.com/watch?v=${id}`, published: `2026-11-${day}T10:00:00+00:00`,
});

const README = `# Title\n\nabove\n\n${START}\nold strip\n${END}\n\nbelow $1 $& stays\n`;
const allThumbsExist = async () => true;

test('parseFeed reads id, title, link kind and date of each entry', () => {
  const videos = parseFeed(feed(short('aaaaaaaaaaa', '30'), longVideo('bbbbbbbbbbb', '04')));
  assert.deepEqual(videos, [
    { id: 'aaaaaaaaaaa', title: 'Short aaaaaaaaaaa', isShort: true, published: '2026-11-30T10:00:00+00:00', url: 'https://www.youtube.com/shorts/aaaaaaaaaaa' },
    { id: 'bbbbbbbbbbb', title: 'Video bbbbbbbbbbb', isShort: false, published: '2026-11-04T10:00:00+00:00', url: 'https://www.youtube.com/watch?v=bbbbbbbbbbb' },
  ]);
});

test('parseFeed turns XML entities in a title back into the characters typed', () => {
  const [video] = parseFeed(feed(short('aaaaaaaaaaa', '30', 'Tom &amp; Jerry &lt;3 &quot;hi&quot; | it&#39;s $0.50')));
  assert.equal(video.title, `Tom & Jerry <3 "hi" | it's $0.50`);
});

test('parseFeed skips an entry whose video id is not 11 safe characters', () => {
  const videos = parseFeed(feed(short('bad"id<x>', '30'), short('ccccccccccc', '29')));
  assert.deepEqual(videos.map((v) => v.id), ['ccccccccccc']);
});

test('parseFeed returns no videos for an empty feed or for something that is not a feed', () => {
  assert.deepEqual(parseFeed(feed()), []);
  assert.deepEqual(parseFeed('<html><body>Service unavailable</body></html>'), []);
  assert.deepEqual(parseFeed(''), []);
});

test('chooseThumbnail uses the vertical image for a Short when it exists', async () => {
  const url = await chooseThumbnail({ id: 'aaaaaaaaaaa', isShort: true }, allThumbsExist);
  assert.equal(url, 'https://i.ytimg.com/vi/aaaaaaaaaaa/oar2.jpg');
});

test('chooseThumbnail falls back to the standard image when the vertical one is missing', async () => {
  const url = await chooseThumbnail({ id: 'aaaaaaaaaaa', isShort: true }, async () => false);
  assert.equal(url, 'https://i.ytimg.com/vi/aaaaaaaaaaa/mqdefault.jpg');
});

test('chooseThumbnail gives a normal video the standard image without asking', async () => {
  let asked = 0;
  const url = await chooseThumbnail({ id: 'bbbbbbbbbbb', isShort: false }, async () => { asked += 1; return true; });
  assert.equal(url, 'https://i.ytimg.com/vi/bbbbbbbbbbb/mqdefault.jpg');
  assert.equal(asked, 0);
});

test('renderVideos escapes a title so the README stays valid HTML', () => {
  const html = renderVideos(
    [{ id: 'aaaaaaaaaaa', title: `Tom & Jerry <3 "hi" | x`, url: 'https://www.youtube.com/shorts/aaaaaaaaaaa' }],
    { aaaaaaaaaaa: 'https://i.ytimg.com/vi/aaaaaaaaaaa/oar2.jpg' },
  );
  assert.ok(html.includes('alt="Tom &amp; Jerry &lt;3 &quot;hi&quot; | x"'), html);
  assert.ok(!html.includes('<3'));
  assert.ok(html.includes('<a href="https://www.youtube.com/shorts/aaaaaaaaaaa"'));
  assert.ok(html.includes('<img src="https://i.ytimg.com/vi/aaaaaaaaaaa/oar2.jpg"'));
});

test('replaceSection changes only what is between the markers', () => {
  const out = replaceSection(README, 'NEW');
  assert.equal(out, `# Title\n\nabove\n\n${START}\nNEW\n${END}\n\nbelow $1 $& stays\n`);
});

test('replaceSection keeps dollar signs in the new content as typed', () => {
  const out = replaceSection(README, 'made -$0.50 $& $1 $$');
  assert.ok(out.includes(`${START}\nmade -$0.50 $& $1 $$\n${END}`), out);
});

test('replaceSection refuses when a marker is missing', () => {
  assert.throws(() => replaceSection('no markers here', 'NEW'), /VIDEOS:START/);
  assert.throws(() => replaceSection(`${START}\nonly start`, 'NEW'), /VIDEOS:END/);
});

test('replaceSection refuses when the markers appear twice', () => {
  assert.throws(() => replaceSection(README + README, 'NEW'), /exactly one/);
});

test('updateReadme shows the 4 newest videos, newest first', async () => {
  const xml = feed(short('aaaaaaaaaaa', '01'), short('eeeeeeeeeee', '05'), short('ccccccccccc', '03'),
    short('bbbbbbbbbbb', '02'), short('ddddddddddd', '04'));
  const out = await updateReadme(README, xml, allThumbsExist);
  // Each video is linked twice (thumbnail, then title), so read the order from the thumbnails.
  const ids = [...out.matchAll(/<a href="[^"]*shorts\/([\w-]{11})" title=/g)].map((m) => m[1]);
  assert.deepEqual(ids, ['eeeeeeeeeee', 'ddddddddddd', 'ccccccccccc', 'bbbbbbbbbbb']);
  const titled = [...out.matchAll(/<sub>\d\d &nbsp;<a href="[^"]*shorts\/([\w-]{11})"/g)].map((m) => m[1]);
  assert.deepEqual(titled, ids);
});

test('updateReadme leaves the README exactly as it was when the feed has no videos', async () => {
  assert.equal(await updateReadme(README, feed(), allThumbsExist), README);
  assert.equal(await updateReadme(README, '<html>Service unavailable</html>', allThumbsExist), README);
});

test('updateReadme gives the same result when run twice', async () => {
  const xml = feed(short('aaaaaaaaaaa', '01'), longVideo('bbbbbbbbbbb', '02'));
  const once = await updateReadme(README, xml, allThumbsExist);
  assert.equal(await updateReadme(once, xml, allThumbsExist), once);
});

test('renderVideos lists every title as visible text under the strip, numbered and linked', () => {
  const html = renderVideos(
    [
      { id: 'aaaaaaaaaaa', title: 'Tom & Jerry <3', url: 'https://www.youtube.com/shorts/aaaaaaaaaaa' },
      { id: 'bbbbbbbbbbb', title: 'Second', url: 'https://www.youtube.com/watch?v=bbbbbbbbbbb' },
    ],
    {
      aaaaaaaaaaa: 'https://i.ytimg.com/vi/aaaaaaaaaaa/oar2.jpg',
      bbbbbbbbbbb: 'https://i.ytimg.com/vi/bbbbbbbbbbb/mqdefault.jpg',
    },
  );
  assert.ok(html.includes('01 &nbsp;<a href="https://www.youtube.com/shorts/aaaaaaaaaaa">Tom &amp; Jerry &lt;3</a>'), html);
  assert.ok(html.includes('02 &nbsp;<a href="https://www.youtube.com/watch?v=bbbbbbbbbbb">Second</a>'), html);
});

test('parseFeed still reads entries when the feed adds attributes to its tags', () => {
  const xml = feed(short('aaaaaaaaaaa', '30'))
    .replace('<entry>', '<entry xml:lang="en">')
    .replace('<title>Short', '<title type="text">Short');
  assert.deepEqual(parseFeed(xml).map((v) => [v.id, v.title]), [['aaaaaaaaaaa', 'Short aaaaaaaaaaa']]);
});
