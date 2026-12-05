// Start the local app with npm start in a second terminal before running this file.
import { chromium } from 'playwright';
import { strict as assert } from 'node:assert';
import { mkdir, readFile } from 'node:fs/promises';

const base = 'http://127.0.0.1:4410/';
await mkdir('artifacts', {recursive:true});
const browser = await chromium.launch({
  channel: process.env.BROWSER_CHANNEL || undefined, headless:true,
  args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']
});
try {
  const errors = [], unexpected = [];
  const page = await browser.newPage({viewport:{width:1440, height:900}});
  page.on('pageerror', e => { errors.push(e.message); console.error(e.message); });
  page.on('console', m => { if (m.type()==='error') console.error(m.text()); });
  page.on('request', req => {
    if (req.method() !== 'GET' || ![base,'blob:','data:'].some(prefix => req.url().startsWith(prefix))) unexpected.push(req.url());
  });
  await page.goto(base, {waitUntil:'networkidle'});
  await page.screenshot({path:'artifacts/desktop.png', fullPage:true});
  const samples = page.locator('.sample');
  assert.equal(await samples.count(), 5);
  const model = JSON.parse(await readFile('docs/model.json','utf-8'));
  const reference = await readFile('artifacts/export_checks.json','utf8').then(JSON.parse).catch(()=>null);
  for(let i=0; i<5; i++){
    const sample = samples.nth(i);
    const file = (await sample.locator('img').getAttribute('src')).split('/').at(-1);
    await sample.click();
    await page.locator('#result:not([hidden]), #error:not([hidden])').first().waitFor({timeout:45000});
    assert.equal(await page.locator('#error').isVisible(), false, await page.locator('#error').innerText());
    const winner = (await page.locator('#winner').innerText()).toLowerCase();
    console.log(file, winner, await page.locator('#verdict').innerText());
    if (reference) assert.equal(winner, reference[file].label);
    assert(model.labels.includes(winner));
    assert.equal(await page.locator('.score').count(),5);
    if (i===0) await page.screenshot({path:'artifacts/result.png', fullPage:true});
    await page.locator('#reset').click();
  }
  await page.locator('#file').setInputFiles({name:'broken.jpg', mimeType:'image/jpeg', buffer:Buffer.from('not a jpeg')});
  await page.locator('#error').waitFor({state:'visible'});
  await page.locator('#file').setInputFiles('docs/samples/plastic14.jpg');
  await page.locator('#result').waitFor({state:'visible'});
  await page.locator('#reset').click();
  await page.click('#camera');
  await page.waitForSelector('#snap:enabled', {timeout:12000});
  await page.click('#snap');
  await page.locator('#result').waitFor({state:'visible'});
  await page.click('#reset');
  await page.locator('[data-open=about]').click();
  await page.locator('#dialog-content .detail').first().waitFor();
  await page.keyboard.press('Escape');
  await page.setViewportSize({width:390,height:844});
  await page.screenshot({path:'artifacts/mobile.png',fullPage:true});
  await page.click('#menu');
  await page.locator('[data-open=guide]').click();
  assert.equal(await page.locator('.with-image').count(),5);
  await page.click('#dismiss');
  await page.click('#locale');
  await page.screenshot({path:'artifacts/mobile-zh.png',fullPage:true});
  assert.equal(await page.locator('#upload').innerText(), '上传照片');
  for (const width of [320,360,390,768,851,1024,1280]) {
    await page.setViewportSize({width,height:800});
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'Overflow at ' + width);
  }
  assert.deepEqual(errors, []);
  assert.deepEqual(unexpected, []);
  for(const path of ['data/manifest.csv','src/train.py','.git/config','artifacts/preview.pt']){
    assert.equal((await page.request.get(base+path)).status(),404);
  }
  console.log('Browser inference, file upload, camera simulation, privacy and responsive layout passed.');
} finally { await browser.close(); }
