// All weights, the WebAssembly runtime and photos stay on the same device.
let sessionPromise;
let metadataPromise;
export function metadata() {
  if (!metadataPromise) {
    metadataPromise = fetch('./model.json', { cache: 'no-cache' }).then(async response => {
      if (!response.ok) throw new Error('Missing model metadata');
      return response.json();
    }).catch(error => { metadataPromise = null; throw error; });
  }
  return metadataPromise;
}

async function createSession(config) {
  const ort = globalThis.ort;
  if (!ort) throw new Error('ONNX Runtime did not load.');
  ort.env.wasm.numThreads = 1;
  ort.env.wasm.wasmPaths = new URL('./vendor/', import.meta.url).href;
  const response = await fetch('./model.onnx?v=' + config.sha256.slice(0, 12));
  if (!response.ok) throw new Error('No model file');
  const bytes = await response.arrayBuffer();
  if (bytes.byteLength !== config.bytes) throw new Error('Incomplete model');
  if (globalThis.crypto?.subtle) {
    const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
    if (Array.from(hash, b => b.toString(16).padStart(2, '0')).join('') !== config.sha256) {
      throw new Error('The model and label file are from different exports.');
    }
  }
  return ort.InferenceSession.create(new Uint8Array(bytes), { executionProviders: ['wasm'] });
}

// Torchvision rounds the resize down and uses ties-to-even for center crop coordinates.
function halfEven(n) {
  const i = Math.floor(n);
  return n - i === 0.5 ? i + (i % 2) : Math.round(n);
}

export function cropBox(w, h, { resize, crop }) {
  const rw = w <= h ? resize : Math.floor(w * resize / h);
  const rh = h <= w ? resize : Math.floor(h * resize / w);
  return [halfEven((rw - crop) / 2) * w / rw, halfEven((rh - crop) / 2) * h / rh,
          crop * w / rw, crop * h / rh];
}

export function tensorData(image, cfg) {
  const c = document.createElement('canvas');
  const { crop, mean, std } = cfg;
  c.width = c.height = crop;
  const ctx = c.getContext('2d', { willReadFrequently: true });
  ctx.fillStyle = 'white';
  ctx.fillRect(0, 0, crop, crop);
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(image, ...cropBox(image.naturalWidth, image.naturalHeight, cfg), 0, 0, crop, crop);
  const rgba = ctx.getImageData(0, 0, crop, crop).data;
  const size = crop * crop;
  const data = new Float32Array(size * 3);
  for (let channel = 0; channel < 3; channel++) {
    for (let i = 0; i < size; i++) {
      data[channel * size + i] = (rgba[4 * i + channel] / 255 - mean[channel]) / std[channel];
    }
  }
  return data;
}

export function rankScores(raw, labels) {
  if (raw.length !== labels.length || !raw.every(Number.isFinite)) throw new Error('Invalid logits');
  const max = Math.max(...raw);
  const exps = Array.from(raw, x => Math.exp(x - max));
  const sum = exps.reduce((a,b) => a + b, 0);
  // Preserve the uncalibrated classifier score. Softmax is only a bar-length scale.
  return labels.map((name, i) => ({ name, score: Number(raw[i]), relative: exps[i] / sum }))
    .sort((a,b) => b.score - a.score);
}

export async function classify(image, onReady) {
  const cfg = await metadata();
  if (!sessionPromise) {
    sessionPromise = createSession(cfg).catch(error => { sessionPromise = null; throw error; });
  }
  const session = await sessionPromise;
  if (!onReady()) return null;
  const size = cfg.image.crop;
  const input = new globalThis.ort.Tensor('float32', tensorData(image, cfg.image), [1, 3, size, size]);
  const outputs = await session.run({ photo: input });
  return rankScores(outputs.logits.data, cfg.labels);
}
