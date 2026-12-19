const byId = id => document.getElementById(id);
const file = byId('file'), drop = byId('drop'), preview = byId('preview');
const run = byId('run'), copy = byId('copy'), result = byId('result');
let selected, json;

function statusLine(text, style = '') {
  byId('status').textContent = text;
  byId('status').className = style;
}

function clearOutput() {
  copy.disabled = true;
  copy.textContent = 'Copy JSON';
  json = '';
  result.textContent = 'Your results will appear here.';
  for (const id of ['model', 'latency', 'cost']) byId(id).textContent = '—';
}

function select(image) {
  if (!image || drop.disabled) return;
  clearOutput();
  selected = null;
  run.disabled = true;
  URL.revokeObjectURL(preview.src);
  preview.hidden = byId('change').hidden = byId('preview-error').hidden = true;
  byId('hint').hidden = false;
  byId('filename').textContent = image.name;
  if (!['image/png', 'image/jpeg'].includes(image.type) || image.size > 10 * 1024 * 1024) {
    statusLine('Choose a JPEG or PNG up to 10 MiB.', 'error');
    return;
  }
  selected = image;
  preview.src = URL.createObjectURL(image);
  preview.hidden = byId('change').hidden = run.disabled = false;
  byId('hint').hidden = true;
  statusLine('Ready to analyze');
}

preview.onerror = () => {
  if (!selected) return;
  preview.hidden = true;
  byId('preview-error').hidden = false;
};
drop.onclick = byId('change').onclick = () => file.click();
file.onchange = () => { select(file.files[0]); file.value = ''; };
drop.ondragover = event => { event.preventDefault(); drop.classList.add('drag'); };
drop.ondragleave = () => drop.classList.remove('drag');
drop.ondrop = event => {
  event.preventDefault();
  drop.classList.remove('drag');
  select(event.dataTransfer.files[0]);
};

function highlight(text) {
  result.replaceChildren();
  let start = 0;
  for (const match of text.matchAll(/"(?:[^"\\]|\\.)*"/g)) {
    result.append(text.slice(start, match.index));
    const span = document.createElement('span');
    span.textContent = match[0];
    start = match.index + match[0].length;
    span.className = text[start] === ':' ? 'key' : 'string';
    result.append(span);
  }
  result.append(text.slice(start));
  result.scrollTop = 0;
}

run.onclick = async () => {
  clearOutput();
  run.disabled = drop.disabled = byId('change').disabled = true;
  statusLine('Analyzing image…');
  result.textContent = 'Waiting for the vision model…';
  const form = new FormData();
  form.append('file', selected);
  try {
    const response = await fetch('/analyze', {method: 'POST', body: form});
    const data = await response.json();
    const cost = response.headers.get('x-cost-usd');
    byId('model').textContent = response.headers.get('x-model') || '—';
    byId('latency').textContent = (Number(response.headers.get('x-latency-ms')) / 1000).toFixed(2) + ' s';
    byId('cost').textContent = !cost || cost === 'N/A' ? 'N/A' : '$' + cost;
    if (!response.ok) {
      result.textContent = data.message || 'Check your image and try again.';
      statusLine('Request failed · HTTP ' + response.status, 'error');
      return;
    }
    // Keep one category per line so longer photo inventories are easy to scan.
    const rows = data.objects.map(({name}) => `    { "name": ${JSON.stringify(name)} }`);
    json = rows.length ? `{\n  "objects": [\n${rows.join(',\n')}\n  ]\n}` : JSON.stringify(data, null, 2);
    highlight(json);
    statusLine('✓  200 OK   ·   Categories found: ' + data.objects.length, 'success');
    copy.disabled = false;
  } catch {
    result.textContent = 'Check the local server and try again.';
    statusLine('Request failed', 'error');
  } finally {
    run.disabled = drop.disabled = byId('change').disabled = false;
  }
};

copy.onclick = async () => {
  try {
    await navigator.clipboard.writeText(json);
    copy.textContent = 'Copied!';
  } catch {
    statusLine('Clipboard unavailable. Select the JSON to copy it manually.', 'error');
  }
};
