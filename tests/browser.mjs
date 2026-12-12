// Start the local app with npm start in a second terminal before running this file.
import { chromium } from 'playwright';
import { strict as assert } from 'node:assert';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';

const base = new URL(process.env.CAMPUSSORT_BASE_URL || 'http://127.0.0.1:4410/').href;
await mkdir('artifacts/browser-tensors', {recursive:true});
const browser = await chromium.launch({
  channel: process.env.BROWSER_CHANNEL || undefined, headless:true,
  args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']
});
try {
  const errors = [], unexpected = [];
  const page = await browser.newPage({viewport:{width:1440, height:900}});
  page.setDefaultTimeout(90000);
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
  assert.deepEqual(await (await page.request.get(base+'model.json')).json(), model);
  assert.equal(model.model_id, 'D');
  const reference = JSON.parse(await readFile('experiments/web_evaluation/optimization/artifacts/export_checks.json','utf8'));
  const captures = [];
  for(let i=0; i<5; i++){
    const sample = samples.nth(i);
    const file = (await sample.locator('img').getAttribute('src')).split('/').at(-1);
    await sample.click();
    await page.locator('#result:not([hidden]), #error:not([hidden])').first().waitFor();
    assert.equal(await page.locator('#error').isVisible(), false, await page.locator('#error').innerText());
    const winner = (await page.locator('#winner').innerText()).toLowerCase();
    console.log(file, winner, await page.locator('#verdict').innerText());
    assert.equal(winner, reference['public:'+file].label);
    assert(model.labels.includes(winner));
    assert.equal(await page.locator('.score').count(),5);
    assert.match(await page.locator('#verdict').innerText(), /^Model score: -?\d+\.\d{2}$/);
    assert.match(await page.locator('#uncertain').innerText(), /not probabilities/);
    const capture = await page.evaluate(async () => {
      const {metadata, tensorData, classify} = await import('./inference.mjs');
      const cfg = await metadata();
      const image = document.querySelector('#preview');
      await image.decode();
      const tensor = tensorData(image, cfg.image);
      const scores = await classify(image, () => true);
      const bytes = new Uint8Array(tensor.buffer);
      let binary = '';
      for (let i=0; i<bytes.length; i+=8192) binary += String.fromCharCode(...bytes.subarray(i,i+8192));
      return {tensor:btoa(binary), shape:[1,3,cfg.image.crop,cfg.image.crop], scores};
    });
    const tensor = Buffer.from(capture.tensor, 'base64');
    const tensorPath = `browser-tensors/${file}.f32`;
    await writeFile('artifacts/'+tensorPath, tensor);
    captures.push({file, tensor:tensorPath, tensor_sha256:createHash('sha256').update(tensor).digest('hex'),
      shape:capture.shape, scores:capture.scores});
    assert.equal(capture.scores[0].name, winner);
    const shown = await page.locator('.score > span:last-child').allTextContents();
    assert.deepEqual(shown, capture.scores.map(({score}) => (Math.abs(score)<0.005 ? 0 : score).toFixed(2)));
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
  const about = await page.locator('#dialog-content').innerText();
  for (const text of ['Model D', 'EfficientNetV2-S + RBF', '2,571', '257', '75.49%', '0.7459', 'not a new blind test']) assert(about.includes(text), text);
  assert(!about.includes('ResNet-18'));
  await page.screenshot({path:'artifacts/about-d.png',fullPage:true});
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
  await page.locator('.sample').nth(2).click();
  await page.locator('#result').waitFor({state:'visible'});
  assert.equal(await page.locator('#winner').innerText(), '塑料');
  assert.match(await page.locator('#verdict').innerText(), /^匹配分数： -?\d+\.\d{2}$/);
  assert.match(await page.locator('#uncertain').innerText(), /不表示正确概率/);
  await page.screenshot({path:'artifacts/result-zh.png',fullPage:true});
  await page.click('#reset');
  await page.click('#menu');
  await page.locator('[data-open=about]').click();
  await page.locator('#dialog-content .detail').first().waitFor();
  const aboutZh = await page.locator('#dialog-content').innerText();
  for (const text of ['当前使用：D 模型', '75.49%', '0.7459', '不是新的盲测']) assert(aboutZh.includes(text), text);
  await page.click('#dismiss');
  for (const width of [320,360,390,768,851,1024,1280]) {
    await page.setViewportSize({width,height:800});
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'Overflow at ' + width);
  }
  assert.deepEqual(errors, []);
  assert.deepEqual(unexpected, []);
  for(const path of ['data/manifest.csv','src/train.py','.git/config','artifacts/preview.pt']){
    assert.equal((await page.request.get(base+path)).status(),404);
  }
  await writeFile('artifacts/browser-inference.json', JSON.stringify({model_sha256:model.sha256, captures},null,2)+'\n');
  console.log('D inference for all five classes, raw scores, bilingual metadata, file upload, simulated camera, privacy and responsive layout passed.');
} finally { await browser.close(); }
