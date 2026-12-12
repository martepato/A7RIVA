'use strict';
const $ = id => document.getElementById(id);
const token = location.hash.slice(1) || sessionStorage.getItem('a7-token');
if (token) sessionStorage.setItem('a7-token', token);
history.replaceState(null, '', '/');
let recipes = [], selected = new Set(), editing = -1, fields = [], pending = false;
const logs = [];
function log(message) {
  logs.push(`${new Date().toLocaleTimeString()}  ${message}`);
  $('log').textContent = logs.join('\n');
  $('log').scrollTop = $('log').scrollHeight;
}
async function api(route, body = {}) {
  const response = await fetch('/api/' + route, {method: 'POST', headers: {'Content-Type':'application/json', 'X-A7-Token': token || ''}, body:JSON.stringify(body)});
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Operation failed');
  return result;
}
async function action(task) {
  if (pending) return;
  pending = true; $('busy').hidden = false;
  // Freeze editable controls as well as navigation while a copy is in flight.
  const controls = [...document.querySelectorAll('button,input,select')].filter(x => !x.disabled);
  controls.forEach(x => x.disabled = true);
  try { await task(); } catch (error) { log('Failed: ' + error.message); alert(error.message); }
  finally { controls.forEach(x => x.disabled = false); pending = false; $('busy').hidden = true; }
}
function download(name, text, type='application/json') {
  const url = URL.createObjectURL(new Blob([text], {type}));
  const link = document.createElement('a'); link.href = url; link.download = name; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1500);
}
function node(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
}
function renderRecipes() {
  $('recipe-list').replaceChildren();
  recipes.forEach((row, index) => {
    const el = node('div', undefined, 'recipe' + (index === editing ? ' selected' : ''));
    const check = document.createElement('input'); check.type = 'checkbox'; check.checked = selected.has(index);
    check.setAttribute('aria-label', 'Copy ' + row.recipe.name);
    check.onchange = () => { check.checked ? selected.add(index) : selected.delete(index); renderCount(); };
    const button = node('button'); button.append(node('strong', row.recipe.name), node('span', row.recipe.base + ' · ' + row.filename));
    button.onclick = () => edit(index);
    el.append(check, button); $('recipe-list').append(el);
  });
  renderCount();
}
function renderCount() { $('selection').textContent = `${selected.size} / ${recipes.length} selected`; }
function draft() {
  const parameters = {};
  for (const field of fields) {
    const input = $('param-' + field.key);
    if (!input.value.trim() || !input.checkValidity()) throw new Error(field.label + ' is out of range or not an integer');
    parameters[field.key] = Number(input.value);
  }
  return {filename:$('look-file').value, recipe:{format:'A7FL-LOOK/1', id:$('look-id').value, name:$('look-name').value, base:$('look-base').value, parameters}};
}
function hasDraft() {
  if (editing < 0) return false;
  try { const d = draft(), r = recipes[editing]; return d.filename !== r.filename || ['id','name','base'].some(k => d.recipe[k] !== r.recipe[k]) || fields.some(f => d.recipe.parameters[f.key] !== r.recipe.parameters[f.key]); }
  catch { return true; }
}
function edit(index) {
  if (hasDraft() && !confirm('There are unapplied edits. Discard them and switch recipe?')) return;
  editing = index;
  const row = recipes[index];
  $('editor-form').hidden = false; $('editor-empty').hidden = true; $('editor-title').textContent = row.recipe.name;
  $('look-name').value = row.recipe.name; $('look-file').value = row.filename; $('look-id').value = row.recipe.id; $('look-base').value = row.recipe.base;
  fields.forEach(f => $('param-' + f.key).value = row.recipe.parameters[f.key]);
  renderRecipes();
}
document.querySelectorAll('.nav').forEach(button => button.onclick = () => {
  document.querySelectorAll('.page').forEach(p => p.hidden = p.id !== button.dataset.page);
  document.querySelectorAll('.nav').forEach(b => { b.classList.toggle('active', b === button); b === button ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'); });
});
$('all').onclick = () => { selected = new Set(recipes.map((_, i) => i)); renderRecipes(); };
$('none').onclick = () => { selected.clear(); renderRecipes(); };
$('add-files').onclick = () => $('recipe-files').click();
$('recipe-files').onchange = () => action(async () => {
  const loaded = [];
  for (const file of $('recipe-files').files) {
    if (file.size > 16384) throw new Error(file.name + ' exceeds 16 KiB');
    const row = await api('recipe', {filename:file.name, text:await file.text()});
    if ([...recipes, ...loaded].some(r => r.recipe.id === row.recipe.id || r.filename.toLowerCase() === row.filename.toLowerCase()))
      throw new Error('The list already has the same ID or file name: ' + row.filename);
    loaded.push(row);
  }
  recipes.push(...loaded); renderRecipes(); log(`Added and validated ${loaded.length} recipe(s).`); $('recipe-files').value = '';
});
$('editor-form').onsubmit = event => {
  event.preventDefault(); action(async () => {
    const d = draft(); const encoded = await api('encode', d);
    if (recipes.some((r,i) => i !== editing && (r.recipe.id === d.recipe.id || r.filename.toLowerCase() === d.filename.toLowerCase())))
      throw new Error('The ID or file name duplicates another recipe; change it and apply again.');
    recipes[editing] = await api('recipe', {filename:d.filename, text:encoded.text});
    $('editor-title').textContent = d.recipe.name; renderRecipes(); log('Applied to the session list: ' + d.recipe.name + '; not yet copied to the card.');
  });
};
$('download-recipe').onclick = () => action(async () => { const result = await api('encode', draft()); download(result.filename, result.text); log('Asked the browser to save the recipe: ' + result.filename); });
function setCards(cards) {
  $('card-options').replaceChildren(...cards.map(c => { const o = document.createElement('option'); o.value = c; return o; }));
  if (cards.length === 1 && !$('card-path').value) $('card-path').value = cards[0];
  log(cards.length ? `Found ${cards.length} candidate card director${cards.length === 1 ? 'y' : 'ies'}; check the target.` : 'No mounted memory card found. Check that it is mounted on the computer, or enter the root directory manually.');
}
$('scan').onclick = () => action(async () => { const status = await api('status'); setCards(status.cards); });
$('read-card').onclick = () => action(async () => {
  const result = await api('card', {path:$('card-path').value});
  $('card-list').replaceChildren(node('p', `${result.files.length} file(s) · ${result.card}`));
  result.files.forEach(row => $('card-list').append(node('div', row.filename + ' — ' + (row.error || row.recipe.name), row.error ? 'error' : '')));
  log('Read the recipe list on the card; no files modified.');
});
$('copy').onclick = () => action(async () => {
  if (hasDraft()) throw new Error('First click "Apply to copy list", or switch recipe to discard the edits, then copy.');
  const body = {path:$('card-path').value, records:[...selected].map(i => recipes[i])};
  const plan = await api('plan', body);
  const count = plan.files.filter(f => f.state === 'copy').length;
  if (!confirm(`Target: ${plan.card}\nNew: ${count}; already present: ${plan.files.length-count}.\n\n${plan.files.map(f => f.filename).join('\n')}\n\nConfirm copy? The camera firmware will not be flashed.`)) return;
  const result = await api('copy', body);
  result.files.forEach(f => log((f.state === 'copy' ? 'Copied and read back: ' : 'Identical recipe already present, skipped: ') + f.filename));
  log(result.message);
  if (!result.ok) throw new Error(result.error);
});
$('verify-package').onclick = () => action(async () => {
  const file = $('package-file').files[0];
  $('package-result').hidden = true;
  if (!file || file.size > 64*1024*1024) throw new Error('Select a full feature ZIP no larger than 64 MiB.');
  const bytes = new Uint8Array(await file.arrayBuffer());
  const chunks = []; for (let i=0; i<bytes.length; i+=32768) chunks.push(String.fromCharCode(...bytes.subarray(i,i+32768)));
  const result = await api('package', {base64:btoa(chunks.join('')), expected:$('expected-hash').value});
  const box = $('package-result'); box.hidden = false;
  box.replaceChildren(node('h2', 'File integrity verification passed', 'success'), node('p', result.message),
    node('p', result.external_hash_matched ? 'External SHA-256 from the release page: match' : 'No release page SHA-256 provided; external source not checked.', 'muted'),
    node('pre', JSON.stringify({release:result.manifest.release,edition:result.manifest.edition,source_commit:result.manifest.source_commit,files_verified:result.files_verified,sha256:result.sha256,module:result.manifest.module,required_baseline:result.manifest.required_baseline},null,2), 'package-details'),
    node('p', result.install_reason, 'notice'));
  log(`ZIP verification passed: ${result.files_verified} files; not installed to the camera.`);
});
$('export-log').onclick = () => download('A7M3-Tool-log.txt', logs.join('\n'), 'text/plain');
$('quit').onclick = () => action(async () => {
  if (!confirm('Quit the local tool? Unsaved edits will be lost.')) return;
  await api('quit'); $('connection').textContent = 'Service stopped';
  document.querySelectorAll('button,input,select').forEach(x => x.setAttribute('data-closed', 'true'));
  log('The local service has stopped; you can close the browser tab.');
  setTimeout(() => document.querySelectorAll('[data-closed]').forEach(x => x.disabled = true), 0);
});
window.addEventListener('beforeunload', event => { if (pending || hasDraft()) { event.preventDefault(); event.returnValue = ''; } });
action(async () => {
  const status = await api('status');
  $('connection').textContent = 'Running locally · ' + status.platform;
  $('install-reason').textContent = status.install_reason;
  $('usb-deps').textContent = 'USB dependencies: ' + Object.entries(status.usb_dependencies).map(([k,v]) => k + (v ? ' ✓' : ' not installed')).join(' / ');
  fields = status.fields;
  $('look-base').replaceChildren(...status.bases.map(base => { const o = node('option', base); o.value = base; return o; }));
  fields.forEach(f => { const label = node('label', f.label, 'param'); const input = document.createElement('input'); input.id = 'param-' + f.key; input.type='number'; input.min=f.low; input.max=f.high; input.step=1; input.required=true; label.append(input); $('parameters').append(label); });
  // Normalize key ordering once so dirty checks are stable across parser input order.
  recipes = status.recipes.map(r => ({...r, recipe:{format:r.recipe.format,id:r.recipe.id,name:r.recipe.name,base:r.recipe.base,parameters:Object.fromEntries(fields.map(f => [f.key,r.recipe.parameters[f.key]]))}}));
  renderRecipes(); setCards(status.cards); log(`Tool ready; loaded ${recipes.length} recipes. First install is a separate experimental entry; no camera connected.`);
});

let installJob = null, installTimer = null;
async function pollInstall() {
  try {
    const state = await api('first-install/status'); installJob = state.job;
    $('install-status').textContent = JSON.stringify(state, null, 2);
    $('install-confirm').disabled = state.phase !== 'ready';
    $('install-cancel').disabled = state.phase !== 'ready';
    $('install-prepare').disabled = ['checking','ready','writing'].includes(state.phase);
    if (['checking','ready','writing'].includes(state.phase)) installTimer = setTimeout(pollInstall, 1000);
    else if (state.phase === 'awaiting-cold-boot') log('All writes and readbacks complete; boot, menu, import and shooting still need to be verified after a power cycle.');
    else if (state.phase === 'error') log('Install stopped: ' + state.error + '. Backup and records are kept; no automatic retry.');
  } catch (error) { log('Failed to read install status: '+error.message+'; keep the connection and do not resubmit the write.'); }
}
$('install-prepare').onclick = () => action(async () => {
  const file = $('install-file').files[0];
  if (!file || file.size > 16*1024*1024) throw new Error('Select the dedicated first-install candidate ZIP, no larger than 16 MiB.');
  if (!$('install-ack').checked) throw new Error('First read and acknowledge the experimental candidate notice.');
  if (!confirm('This will connect to the camera, switch USB according to the checked option, and read the backup. This step does not write firmware. Continue?')) return;
  const bytes = new Uint8Array(await file.arrayBuffer()), chunks=[];
  for (let i=0;i<bytes.length;i+=32768) chunks.push(String.fromCharCode(...bytes.subarray(i,i+32768)));
  await api('first-install/prepare',{base64:btoa(chunks.join('')),expected:$('install-hash').value.trim(),experimental_ack:true,allow_switch:$('install-switch').checked});
  clearTimeout(installTimer);setTimeout(pollInstall,0);
});
$('install-confirm').onclick = () => action(async () => {
  if (!confirm('About to actually write the camera module, menu resources and loader, and handle the boot snapshot. Confirm the backup path is displayed and power is maintained?')) return;
  await api('first-install/confirm',{job:installJob,confirmation:$('install-confirm-text').value});
  clearTimeout(installTimer);setTimeout(pollInstall,0);
});
$('install-cancel').onclick = () => action(async () => {
  await api('first-install/cancel',{job:installJob});clearTimeout(installTimer);setTimeout(pollInstall,0);
});
