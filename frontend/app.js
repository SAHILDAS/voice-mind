const paths = {
  wave: '<path d="M2 12h3l2-6 4 12 3-14 3 12 2-4h3"/>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
  mic: '<rect x="9" y="2" width="6" height="13" rx="3"/><path d="M5 10v2a7 7 0 0 0 14 0v-2M12 19v3m-4 0h8"/>',
  speaker: '<path d="M3 9h4l5-4v14l-5-4H3zM16 9a4 4 0 0 1 0 6m3-9a8 8 0 0 1 0 12"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  book: '<path d="M3 4h5c2 0 4 1 4 3 0-2 2-3 4-3h5v15h-5c-2 0-4 1-4 2 0-1-2-2-4-2H3zM12 7v14"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 4 2c-1.1.8-1.5 1.4-1.5 2.5m0 3h.01"/>',
  arrow: '<path d="M4 12h15m-6-6 6 6-6 6"/>',
  upload: '<path d="M12 16V3m-5 5 5-5 5 5M4 16v5h16v-5"/>'
};
const root = document.querySelector('#view');
const $ = (selector) => document.querySelector(selector);
const routeNames = {dashboard: 'Dashboard', audio: 'Audio & Transcription', speech: 'Text-to-Speech', history: 'Processing History', guide: 'Guide'};
let revision = 0;
let recording;
let pendingCapture;
let previewUrl;

function icons() {
  document.querySelectorAll('[data-icon]:empty').forEach((node) => {
    node.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + paths[node.dataset.icon] + '</svg>';
  });
}
function element(tag, content, css) {
  const result = document.createElement(tag);
  if (content !== undefined) result.textContent = content;
  if (css) result.className = css;
  return result;
}
function link(title, url, classes) {
  const node = element('a', title, classes);
  node.href = url;
  return node;
}
async function api(path, options = {}) {
  const response = await fetch('/api/v1' + path, options);
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(typeof payload.detail === 'string' ? payload.detail : 'Request failed. Check the input and try again.');
  }
  return response.status === 204 ? null : response.json();
}
function json(method, body) {
  return {method, headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)};
}
function status(target, message, error = false) {
  if (!target) return;
  target.textContent = message;
  target.classList.toggle('error', error);
}
async function perform(button, target, fn) {
  button.disabled = true;
  try { await fn(); } catch (error) { status(target, error.message, true); }
  finally { button.disabled = false; }
}
async function waitForJob(initial, target) {
  let item = initial;
  while (['queued', 'running'].includes(item.status)) {
    if (!target.isConnected) return null;
    status(target, item.status === 'queued' ? 'Waiting in the processing queue…' : 'Processing audio…');
    await new Promise((resolve) => setTimeout(resolve, 600));
    item = await api('/jobs/' + item.id);
  }
  if (item.status !== 'succeeded') throw new Error(item.error || 'Processing failed.');
  status(target, 'Finished.');
  return item;
}
function paintWave(canvas, values, hero = false) {
  const rect = canvas.getBoundingClientRect();
  const scale = window.devicePixelRatio || 1;
  canvas.width = rect.width * scale;
  canvas.height = rect.height * scale;
  const ctx = canvas.getContext('2d');
  ctx.scale(scale, scale);
  const w = rect.width, h = rect.height;
  if (hero) {
    const wash = ctx.createLinearGradient(w * .38, 0, w, 0);
    wash.addColorStop(0, 'rgba(128,235,199,0)');
    wash.addColorStop(1, 'rgba(128,235,199,.23)');
    ctx.strokeStyle = wash;
    for (let y = 15; y < h; y += 26) {
      ctx.beginPath(); ctx.moveTo(w * .38, y); ctx.lineTo(w, y); ctx.stroke();
    }
    for (let x = w * .4; x <= w; x += 26) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
    }
  }
  const start = hero ? w * .49 : 0;
  const width = w - start;
  const step = width / values.length;
  for (const region of canvas.regions || []) {
    ctx.fillStyle = 'rgba(100,225,176,.18)';
    ctx.fillRect(region.start / canvas.duration * width, 0, (region.end - region.start) / canvas.duration * width, h);
  }
  ctx.lineWidth = Math.max(1, step * (hero ? .46 : .66));
  ctx.lineCap = 'round';
  values.forEach((value, i) => {
    const height = Math.max(1, value * h * .43);
    ctx.strokeStyle = hero ? 'rgba(117,232,191,' + (.12 + .62 * i / values.length) + ')' : getComputedStyle(document.documentElement).getPropertyValue('--accent');
    const x = start + i * step + step / 2;
    ctx.beginPath(); ctx.moveTo(x, h / 2 - height); ctx.lineTo(x, h / 2 + height); ctx.stroke();
  });
}
const heroValues = Array.from({length: 100}, (_, i) => {
  const pulse = Math.sin(i * .23) ** 2 * .52 + Math.sin(i * .093) ** 4 * .45;
  return (.08 + pulse) * (.32 + Math.abs(Math.sin(i * 1.76)) * .68);
});
function redraw() {
  const hero = $('#hero-wave');
  if (hero) paintWave(hero, heroValues, true);
  const waveform = $('#waveform');
  if (waveform?.values) paintWave(waveform, waveform.values);
}
window.addEventListener('resize', redraw);
$('#theme').addEventListener('click', () => {
  const documentTheme = document.documentElement.dataset;
  documentTheme.theme = documentTheme.theme === 'dark' ? 'light' : 'dark';
  localStorage.setItem('voicemind-theme', documentTheme.theme);
  redraw();
});
document.documentElement.dataset.theme = localStorage.getItem('voicemind-theme') === 'light' ? 'light' : 'dark';

const operations = {transcribe: 'Transcription', tts: 'Speech synthesis', vad: 'Speech detection', resample: 'Resample', mono: 'Mono conversion', normalize: 'Peak normalization', trim: 'Silence trimming', highpass: 'High-pass filter', denoise: 'Denoising'};
function jobRows(target, items, limit) {
  target.replaceChildren();
  if (!items.length) target.append(element('p', 'No processing jobs yet.', 'empty'));
  items.slice(0, limit).forEach((item) => {
    const details = element('div', operations[item.operation] || item.operation);
    details.append(element('small', item.title || new Date(item.created).toLocaleString()));
    const row = element('div', undefined, 'row');
    row.append(details, element('span', item.status, 'status'));
    if (item.status === 'succeeded' && ['transcribe', 'tts'].includes(item.operation)) {
      row.append(link('Open', '#' + (item.operation === 'tts' ? 'speech' : 'audio') + '/' + item.id));
    }
    target.append(row);
  });
}
async function dashboard() {
  redraw();
  const recent = $('#recent'), modelTarget = $('#models');
  await Promise.all([
    api('/jobs').then((items) => jobRows(recent, items, 3)).catch((error) => status(recent, error.message, true)),
    api('/models').then((items) => {
      modelTarget.replaceChildren();
      for (const item of items) {
        const row = element('div', undefined, 'row');
        const name = element('span', item.name);
        name.append(element('small', item.task === 'ASR' ? 'Speech recognition · English, Hindi' : 'Speech synthesis · English'));
        row.append(name, element('span', item.loaded ? 'Loaded' : item.available ? 'Ready' : 'Not installed', 'status'));
        modelTarget.append(row);
      }
    }).catch((error) => status(modelTarget, error.message, true))
  ]);
}
function time(seconds) {
  return Math.floor(seconds / 60) + ':' + Math.floor(seconds % 60).toString().padStart(2, '0');
}
function player(url) {
  const node = element('audio', undefined, 'audio-player');
  node.controls = true;
  node.preload = 'metadata';
  node.src = url;
  return node;
}
function showTranscript(item, audioPlayer, target, notice) {
  const card = element('div', undefined, 'card panel stack');
  const {segments, language, inference_ms, rtf} = item.result;
  card.append(element('h2', 'Transcript'));
  card.append(element('p', 'Language ' + language + ' · ' + inference_ms + ' ms inference · RTF ' + rtf, 'muted'));
  const list = element('div', undefined, 'stack');
  const inputs = segments.map((segment, index) => {
    const row = element('div', undefined, 'segment');
    const seek = element('button', time(segment.start), 'button ghost');
    seek.addEventListener('click', () => { if (audioPlayer) audioPlayer.currentTime = segment.start; });
    const input = element('textarea', segment.text);
    input.rows = 1;
    input.setAttribute('aria-label', 'Transcript segment ' + (index + 1));
    row.append(seek, input);
    list.append(row);
    return input;
  });
  if (audioPlayer) audioPlayer.ontimeupdate = () => {
    [...list.children].forEach((row, i) => row.classList.toggle('active', audioPlayer.currentTime >= segments[i].start && audioPlayer.currentTime < segments[i].end));
  };
  if (!segments.length) list.append(element('p', 'No speech segments returned.', 'muted'));
  const actions = element('div', undefined, 'actions');
  const save = element('button', 'Save edits', 'button primary');
  save.addEventListener('click', () => perform(save, notice, async () => {
    await api('/transcripts/' + item.id, json('PATCH', {segments: inputs.map((input) => input.value)}));
    status(notice, 'Transcript edits saved.');
  }));
  actions.append(save);
  for (const type of ['txt', 'json', 'srt', 'vtt']) {
    actions.append(link(type.toUpperCase(), '/api/v1/transcripts/' + item.id + '/export?format=' + type, 'button ghost'));
  }
  card.append(list, actions);
  target.replaceChildren(card);
}
function attachRecorder(send, notice) {
  const button = $('#record'), timer = $('#record-status'), preview = $('#record-preview');
  button.addEventListener('click', () => perform(button, notice, async () => {
    if (recording?.state === 'recording') { recording.stop(); return; }
    if (!navigator.mediaDevices || !window.MediaRecorder) throw new Error('Use a supported browser on localhost or HTTPS for microphone access.');
    pendingCapture = await navigator.mediaDevices.getUserMedia({audio: true});
    if (!button.isConnected) {
      pendingCapture.getTracks().forEach((track) => track.stop());
      return;
    }
    const stream = pendingCapture;
    const captures = [];
    const mimeType = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4'].find((type) => MediaRecorder.isTypeSupported(type));
    recording = new MediaRecorder(stream, mimeType ? {mimeType} : {});
    const recorder = recording;
    const started = Date.now();
    recorder.ondataavailable = ({data}) => { if (data.size) captures.push(data); };
    const interval = setInterval(() => {
      const elapsed = (Date.now() - started) / 1000;
      status(timer, 'Recording · ' + time(elapsed));
      if (elapsed >= 900 && recorder.state === 'recording') recorder.stop();
    }, 300);
    recorder.onstop = () => {
      clearInterval(interval);
      stream.getTracks().forEach((track) => track.stop());
      if (!button.isConnected) return;
      const blob = new Blob(captures, {type: recorder.mimeType});
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      previewUrl = URL.createObjectURL(blob);
      const accept = element('button', 'Upload recording', 'button primary');
      const extension = recorder.mimeType.includes('mp4') ? 'm4a' : recorder.mimeType.includes('ogg') ? 'ogg' : 'webm';
      accept.onclick = () => perform(accept, notice, () => send(blob, 'Microphone recording.' + extension));
      preview.replaceChildren(player(previewUrl), accept);
      button.textContent = 'Start recording';
      status(timer, 'Recording ready for preview.');
    };
    recorder.start(250);
    button.textContent = 'Stop recording';
    status(timer, 'Recording · 0:00');
  }));
}
async function audioWorkspace(jobId) {
  const notice = $('#notice'), library = $('#library'), display = $('#recording'), transcript = $('#transcript');
  let audioItem, audioPlayer, selected = 0;
  async function refreshLibrary() {
    const items = await api('/audio');
    library.replaceChildren(new Option('Select a recording', ''));
    items.forEach((item) => library.add(new Option(item.title, item.id)));
    return items;
  }
  async function select(id) {
    const token = ++selected;
    audioItem = null;
    audioPlayer = null;
    display.replaceChildren();
    transcript.replaceChildren();
    if (!id) return;
    const item = await api('/audio/' + id);
    if (token !== selected || !display.isConnected) return;
    audioItem = item;
    library.value = id;
    const {metadata, title} = item;
    const summary = element('div', undefined, 'recording-info');
    for (const value of [time(metadata.duration), metadata.codec, metadata.sample_rate + ' Hz', metadata.channels + ' ch']) {
      summary.append(element('span', value));
    }
    const canvas = element('canvas', undefined, 'waveform');
    canvas.id = 'waveform';
    canvas.values = metadata.waveform;
    canvas.duration = metadata.duration;
    canvas.setAttribute('aria-label', 'Audio waveform');
    audioPlayer = player('/api/v1/audio/' + id + '/play');
    canvas.onclick = (event) => { audioPlayer.currentTime = event.offsetX / canvas.clientWidth * metadata.duration; };
    const remove = element('button', 'Delete recording', 'button ghost');
    remove.onclick = () => {
      if (confirm('Delete this audio and its related local results?')) {
        perform(remove, notice, async () => {
          await api('/audio/' + id, {method: 'DELETE'});
          await refreshLibrary();
          await select('');
        });
      }
    };
    display.append(element('h2', title), summary, canvas, audioPlayer, remove);
    redraw();
  }
  async function send(blob, name) {
    const body = new FormData();
    body.append('file', blob, name);
    status(notice, 'Uploading and validating audio…');
    const item = await api('/audio', {method: 'POST', body});
    await refreshLibrary();
    await select(item.id);
    status(notice, 'Audio ready.');
  }
  $('#upload').onsubmit = (event) => {
    event.preventDefault();
    const file = new FormData(event.currentTarget).get('file');
    perform(event.submitter, notice, () => send(file, file.name));
  };
  library.onchange = () => select(library.value).catch((error) => status(notice, error.message, true));
  attachRecorder(send, notice);
  async function process(operation, button) {
    await perform(button, notice, async () => {
      if (!audioItem) throw new Error('Upload or select a recording first.');
      const item = audioItem;
      const result = await waitForJob(await api('/process', json('POST', {
        audio_id: item.id, operation, language: $('#language').value, beam: Number($('#beam').value), vad: $('#vad').checked, vad_method: $('#vad-method').value
      })), notice);
      if (!result || audioItem?.id !== item.id) return;
      if (operation === 'transcribe') {
        showTranscript(result, audioPlayer, transcript, notice);
      } else if (operation === 'vad') {
        const region = element('div', undefined, 'card panel stack');
        region.append(element('h2', 'Speech regions'));
        $('#waveform').regions = result.result.segments;
        redraw();
        for (const span of result.result.segments) {
          region.append(element('p', span.start.toFixed(2) + ' s – ' + span.end.toFixed(2) + ' s'));
        }
        if (!result.result.segments.length) region.append(element('p', 'No regions detected.', 'muted'));
        transcript.replaceChildren(region);
      } else {
        await refreshLibrary();
        await select(result.result.id);
      }
    });
  }
  root.querySelectorAll('[data-process]').forEach((button) => button.onclick = () => process(button.dataset.process, button));
  $('#preprocess').onclick = (event) => process($('#operation').value, event.currentTarget);
  await refreshLibrary();
  if (jobId) {
    const result = await api('/jobs/' + encodeURIComponent(jobId));
    if (result.operation === 'transcribe' && result.status === 'succeeded') {
      await select(result.audio_id);
      if (transcript.isConnected) showTranscript(result, audioPlayer, transcript, notice);
    }
  }
}
async function speechWorkspace(jobId) {
  const form = $('#tts'), notice = $('#notice'), target = $('#speech-result');
  function show(item) {
    const url = '/api/v1/jobs/' + item.id + '/speech';
    const details = item.result;
    target.replaceChildren(player(url), element('p', details.duration.toFixed(2) + ' seconds · ' + details.sample_rate + ' Hz · RTF ' + details.rtf, 'muted'),
      link('Download WAV', url + '?download=true', 'button ghost'));
  }
  form.elements.text.oninput = () => { $('#count').textContent = form.elements.text.value.length + ' / 3000'; };
  form.elements.speed.oninput = () => { $('#speed').textContent = Number(form.elements.speed.value).toFixed(1) + '×'; };
  form.onsubmit = (event) => {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(form));
    perform(event.submitter, notice, async () => {
      const job = await waitForJob(await api('/tts', json('POST', {...values, speed: Number(values.speed)})), notice);
      if (job) show(job);
    });
  };
  if (jobId) {
    const item = await api('/jobs/' + encodeURIComponent(jobId));
    if (item.operation === 'tts' && item.status === 'succeeded') show(item);
  }
}
async function render() {
  const token = ++revision;
  if (recording?.state === 'recording') recording.stop();
  pendingCapture?.getTracks().forEach((track) => track.stop());
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = undefined;
  const [requested, jobId] = location.hash.slice(1).split('/');
  const page = Object.hasOwn(routeNames, requested) ? requested : 'dashboard';
  root.replaceChildren(document.getElementById(page).content.cloneNode(true));
  $('#breadcrumb').textContent = routeNames[page];
  document.querySelectorAll('nav a').forEach((item) => {
    if (item.hash === '#' + page) item.setAttribute('aria-current', 'page');
    else item.removeAttribute('aria-current');
  });
  icons();
  try {
    if (page === 'dashboard') await dashboard();
    if (page === 'audio') await audioWorkspace(jobId);
    if (page === 'speech') await speechWorkspace(jobId);
    if (page === 'history') {
      const target = $('#history-list');
      jobRows(target, await api('/jobs'), 50);
    }
  } catch (error) {
    if (token === revision) status($('#notice') || $('#history-list'), error.message, true);
  }
}
window.addEventListener('hashchange', render);
render();
