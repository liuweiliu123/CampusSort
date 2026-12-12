import { classify, metadata } from './inference.mjs';
import { strings, samples } from './text.js';

const $ = id => document.getElementById(id);
let lang = 'en';
try { if (localStorage.getItem('campussort-lang') === 'zh') lang = 'zh'; } catch {}
let mode = 'idle', serial = 0, lastResult = null, photoURL = '', errorKey = '', loadingKey = 'loading';
const t = key => strings[lang][key];
function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}

function setLanguage() {
  document.documentElement.lang = lang === 'en' ? 'en' : 'zh-CN';
  document.title = 'CampusSort — ' + t('scan');
  document.querySelectorAll('[data-t]').forEach(el => { el.textContent = t(el.dataset.t); });
  $('locale').querySelector('span').textContent = lang === 'en' ? '中文' : 'English';
  $('locale').setAttribute('aria-label', lang === 'en' ? '切换到中文' : 'Switch to English');
  $('scanner').setAttribute('aria-label', t('scan'));
  $('menu').setAttribute('aria-label', t('menu'));
  $('dismiss').setAttribute('aria-label', t('close'));
  $('camera-exit').setAttribute('aria-label', t('close'));
  $('preview').alt = t('resultAlt');
  $('sample-list').replaceChildren(...samples.map(([label, filename]) => {
    const btn = node('button', undefined, 'sample');
    const img = node('img');
    img.alt = '';
    img.src = './samples/' + filename;
    btn.setAttribute('aria-label', t('sample') + ' ' + t(label));
    btn.append(img, node('span', t(label)));
    btn.addEventListener('click', () => scan(img.src));
    return btn;
  }));
  if (lastResult) showScores(lastResult);
  render();
}

function render() {
  $('drop').hidden = mode !== 'idle';
  $('progress').hidden = mode !== 'busy';
  $('result').hidden = mode !== 'result';
  $('examples').hidden = mode !== 'idle';
  $('error').hidden = !errorKey;
  $('error').textContent = errorKey ? t(errorKey) : '';
  $('progress-caption').textContent = t(loadingKey);
  $('progress-text').textContent = loadingKey === 'loading' ? t('loadingText') : '';
  if (mode === 'busy') $('status').textContent = t(loadingKey);
}

function release() {
  if (photoURL.startsWith('blob:')) URL.revokeObjectURL(photoURL);
  photoURL = '';
  $('preview').removeAttribute('src');
}
function reset(focus = true) {
  serial++;
  release();
  lastResult = null;
  errorKey = '';
  mode = 'idle';
  render();
  $('status').textContent = t('ready');
  if (focus) $('upload').focus({ preventScroll: true });
}
function fail(key) {
  reset(false);
  errorKey = key;
  render();
}
function scoreText(value) {
  return (Math.abs(value) < 0.005 ? 0 : value).toFixed(2);
}
function showScores(list) {
  const first = list[0];
  $('winner').textContent = t(first.name);
  $('verdict').textContent = t('score') + ' ' + scoreText(first.score);
  $('scores').replaceChildren(...list.map(({ name, score, relative }) => {
    const row = node('div', undefined, 'score');
    const track = node('div', undefined, 'track');
    const bar = node('div');
    bar.style.width = (relative * 100) + '%';
    track.append(bar);
    row.append(node('span', t(name)), track, node('span', scoreText(score)));
    return row;
  }));
  $('uncertain').textContent = t('scoreNote') + ' ' + t('caution');
  $('status').textContent = t('prediction') + ' ' + t(first.name) + ' ' + t('score') + ' ' + scoreText(first.score);
}

async function scan(input) {
  reset(false);
  const id = serial;
  if (typeof input !== 'string') {
    if (!input || !['image/jpeg','image/png','image/webp'].includes(input.type)
        || !input.size || input.size > 15 * 1024 * 1024) return fail('fileError');
    photoURL = URL.createObjectURL(input);
  } else photoURL = input;
  mode = 'busy';
  loadingKey = 'loading';
  render();
  const image = new Image();
  image.src = photoURL;
  try {
    await image.decode();
    if (!image.naturalHeight || !image.naturalWidth) throw new Error('Empty dimensions');
  } catch {
    if (id === serial) fail('fileError');
    return;
  }
  if (id !== serial) return;
  try {
    const list = await classify(image, () => {
      if (id !== serial) return false;
      loadingKey = 'scanning';
      render();
      return true;
    });
    if (id !== serial || !list) return;
    $('preview').src = photoURL;
    mode = 'result';
    lastResult = list;
    showScores(list);
    render();
    $('reset').focus({ preventScroll: true });
    if ($('scanner').getBoundingClientRect().top < 0) $('scanner').scrollIntoView({block:'start'});
  } catch (error) {
    console.error('Inference failed', error);
    if (id === serial) fail('failed');
  }
}

for (const id of ['file','capture']) {
  $(id).onchange = event => {
    const file = event.target.files[0];
    event.target.value = '';
    if (file) scan(file);
  };
}
$('pick-area').onclick = $('upload').onclick = () => $('file').click();
$('reset').onclick = $('cancel').onclick = () => reset();
for (const type of ['dragover','drop']) window.addEventListener(type, event => event.preventDefault());
$('drop').ondragover = event => { event.preventDefault(); $('drop').classList.add('drag'); };
$('drop').ondragleave = event => {
  if (!$('drop').contains(event.relatedTarget)) $('drop').classList.remove('drag');
};
$('drop').ondrop = event => {
  event.preventDefault();
  $('drop').classList.remove('drag');
  const files = event.dataTransfer.files;
  if (files.length === 1) scan(files[0]);
  else fail('fileError');
};

let stream, facing = 'environment', cameraId = 0;
function stopCamera() {
  cameraId++;
  stream?.getTracks().forEach(track => track.stop());
  stream = undefined;
  $('video').srcObject = null;
  $('snap').disabled = true;
}
async function startCamera() {
  stopCamera();
  const id = cameraId;
  if (!navigator.mediaDevices?.getUserMedia) {
    $('camera-dialog').close();
    $('capture').click();
    return;
  }
  try {
    const incoming = await navigator.mediaDevices.getUserMedia({ video: {facingMode:{ideal:facing}}, audio:false });
    if (cameraId !== id || !$('camera-dialog').open) {
      incoming.getTracks().forEach(track => track.stop());
      return;
    }
    stream = incoming;
    $('video').srcObject = stream;
    await $('video').play();
    if (cameraId !== id) return;
    $('snap').disabled = false;
    if (navigator.mediaDevices.enumerateDevices) {
      const devices = await navigator.mediaDevices.enumerateDevices().catch(() => []);
      $('switch').hidden = devices.filter(d => d.kind === 'videoinput').length < 2;
    }
  } catch {
    if (cameraId !== id) return;
    stopCamera();
    $('camera-dialog').close();
    fail('noCamera');
  }
}
$('camera').onclick = () => {
  $('camera-dialog').showModal();
  startCamera();
};
$('camera-dialog').addEventListener('close', stopCamera);
$('camera-exit').onclick = () => $('camera-dialog').close();
$('switch').onclick = () => {
  facing = facing === 'user' ? 'environment' : 'user';
  startCamera();
};
$('snap').onclick = () => {
  const video = $('video'), canvas = node('canvas');
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  if (!canvas.width || !canvas.height) return;
  canvas.getContext('2d').drawImage(video, 0, 0);
  $('camera-dialog').close();
  const id = serial;
  canvas.toBlob(blob => { if (id === serial) scan(blob); }, 'image/jpeg', 0.95);
};
window.addEventListener('pagehide', () => { stopCamera(); release(); });

function menu(open) {
  $('nav').classList.toggle('open', open);
  $('menu').setAttribute('aria-expanded', String(open));
}
$('menu').onclick = () => menu(!$('nav').classList.contains('open'));
document.addEventListener('click', e => { if (!e.target.closest('#menu')) menu(false); });
document.addEventListener('keydown', e => { if (e.key === 'Escape') menu(false); });
$('scan-link').onclick = event => {
  event.preventDefault();
  reset(false);
  $('scanner').focus({preventScroll:true});
  if (matchMedia('(max-width:850px)').matches) $('scanner').scrollIntoView({block:'center'});
};
$('locale').onclick = () => {
  lang = lang === 'en' ? 'zh' : 'en';
  try { localStorage.setItem('campussort-lang', lang); } catch {}
  setLanguage();
};
function detail(title, text, file) {
  const section = node('section', undefined, file ? 'detail with-image' : 'detail');
  if (file) {
    const img = node('img');
    img.src = './samples/' + file;
    img.alt = '';
    section.append(img);
  }
  const copy = node('div');
  copy.append(node('h3', title), node('p', text));
  section.append(copy);
  return section;
}
async function openInfo(key) {
  const dest = $('dialog-content');
  $('dialog-title').textContent = t(key);
  dest.replaceChildren();
  $('details').showModal();
  $('details').scrollTop = 0;
  if (key === 'guide') {
    dest.append(...samples.map(([label,file]) => detail(t(label), t('notes')[label], file)));
  } else if (key === 'how') {
    dest.append(...t('instructions').map(([title, desc]) => detail(title, desc)));
  } else {
    const block = node('div');
    dest.append(block);
    const config = await metadata().catch(() => null);
    if (!config) { block.textContent = t('failed'); return; }
    const infos = t('aboutText').map(pair => [...pair]);
    if (config.model_id === 'D') {
      infos[1] = [t('optimizedTitle'), t('optimized')];
      infos.splice(2, 0, [t('evaluationTitle'), t('evaluation')]);
    } else if (config.stage !== 'preview') infos[1] = [t('trainedTitle'), t('trained')];
    const values = {
      count: config.images.toLocaleString('en-US'), model: config.display_name || config.name,
      testCount: config.evaluation?.images, accuracy: ((config.evaluation?.accuracy || 0) * 100).toFixed(2),
      macroF1: config.evaluation?.macro_f1?.toFixed(4)
    };
    block.append(...infos.map(([title, desc]) => detail(title, desc.replace(/\{(\w+)\}/g, (_, key) => values[key]))));
  }
}
document.querySelectorAll('[data-open]').forEach(el => { el.onclick = () => openInfo(el.dataset.open); });
$('dismiss').onclick = () => $('details').close();
document.querySelectorAll('dialog').forEach(dialog => {
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const r = dialog.getBoundingClientRect();
    if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close();
  });
});
setLanguage();
