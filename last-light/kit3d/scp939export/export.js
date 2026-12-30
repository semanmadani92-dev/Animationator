// node scp939export/export.js OUT.glb : writes the 939 hound rig as a binary glTF (named joints: body, neck, head, jaw, tip, hipK, kneeK, footK, tailK)
const { chromium } = require('playwright'); const http = require('http'), fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..');
const srv = http.createServer((q, r) => fs.readFile(path.join(root, decodeURIComponent(q.url.split('?')[0])), (e, d) => { r.writeHead(e ? 404 : 200, { 'Content-Type': /\.js$/.test(q.url) ? 'text/javascript' : 'text/html' }); r.end(d); }));
(async () => { await new Promise(r => srv.listen(0, r)); const b = await chromium.launch(); const p = await b.newPage();
  p.on('pageerror', e => console.log('ERR', e.message));
  await p.goto(`http://localhost:${srv.address().port}/scp939export/index.html`); await p.waitForFunction(() => window.ready || window.ERR, null, { timeout: 60000 });
  const err = await p.evaluate(() => window.ERR); if (err) throw new Error(err);
  fs.writeFileSync(process.argv[2], Buffer.from(await p.evaluate(() => window.GLB))); console.log('wrote', process.argv[2]);
  await b.close(); srv.close(); })();
