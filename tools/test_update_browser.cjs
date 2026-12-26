/* Headless test of the actual firmware upload page; all device requests are mocked. */
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');

(async () => {
  const root = path.resolve(__dirname, '..');
  const source = fs.readFileSync(path.join(root, 'includes/airdot/setup/firmware_update_page.h'), 'utf8');
  const version = fs.readFileSync(path.join(root, 'substitutions.yaml'), 'utf8').match(/device_firmware_version: "([^"]+)"/)[1];
  const html = source.match(/R"HTML\(([\s\S]*?)\)HTML"/)[1].replace('__AIRDOT_VERSION__', JSON.stringify(version));
  const browser = await chromium.launch({ headless: true,
    ...(process.env.AIRDOT_TEST_BROWSER ? { executablePath: process.env.AIRDOT_TEST_BROWSER } : {}) });
  try {
    for (const failure of [false, true]) {
      const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
      const commands = [];
      await page.route('http://dot.test/**', async route => {
        const request = route.request();
        const url = new URL(request.url());
        if (request.method() === 'GET') return route.fulfill({ contentType: 'text/html', body: html });
        commands.push(url.pathname);
        if (url.pathname !== '/update') assert.equal(request.headers()['x-airdot-upload'], '1');
        await route.fulfill({ status: failure && url.pathname === '/update' ? 400 : 200,
          contentType: 'text/plain', body: url.pathname === '/update' ? (failure ? 'Invalid image' : 'Update successful!') : 'OK' });
      });
      await page.goto('http://dot.test/firmware');
      assert.equal(await page.locator('#version').textContent(), version);
      assert.deepEqual(commands, []); // Opening the page must not prepare, check or install anything.
      assert.equal(await page.locator('#upload').isDisabled(), true);
      await page.locator('#file').setInputFiles({ name: 'wrong.bin', mimeType: 'application/octet-stream', buffer: Buffer.alloc(32) });
      await page.locator('#upload').click();
      assert.match(await page.locator('#result').textContent(), /firmware.ota.bin/);
      assert.deepEqual(commands, []);
      await page.locator('#file').setInputFiles({ name: `AirDot-${version}.firmware.ota.bin`, mimeType: 'application/octet-stream', buffer: Buffer.alloc(1024) });
      await page.locator('#upload').click();
      await page.waitForFunction(text => document.querySelector('#result').textContent.includes(text), failure ? 'fehlgeschlagen' : 'erfolgreich');
      assert.deepEqual(commands.slice(0, 2), ['/firmware-update-start', '/update']);
      if (failure) {
        await page.waitForFunction(() => !document.querySelector('#upload').disabled);
        assert.equal(await page.locator('#file').isDisabled(), false);
        await page.waitForTimeout(100);
        assert.equal(commands.at(-1), '/firmware-update-cancel');
      }
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      await page.close();
    }
    console.log('OK: mobile upload page; no commands on opening; explicit upload order; success and failure/retry. All device requests mocked.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
