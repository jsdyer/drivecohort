import { directory, filterDirectory, comparison, exactMatch, format, history, pooledRate, readSmart } from './model.mjs?v=inventory';

const byId = id => document.getElementById(id);
const text = (id, value) => { byId(id).textContent = value; };
const create = (tag, value = '') => { const el = document.createElement(tag); el.textContent = value; return el; };
const link = (label, url) => { const el = create('a', label); el.href = url; return el; };
const periodLabel = id => id.split('-').reverse().join(' ');
const show = (id, visible) => { byId(id).hidden = !visible; };
const reports = [null, null];
const errors = ['', ''];
const versions = [0, 0];
let dataset, inventory, models, timeline = [], activeModel;
const initial = 'ST12000NM0007';

function drawRates() {
  text('chartModel', activeModel.model + ' · Backblaze production fleet');
  const total = pooledRate(timeline);
  text('pooled', total.afr === null ? 'No drive-days available.' :
    'Across ' + total.quarters + ' of ' + timeline.length + ' indexed quarters, ' +
    format.format(total.failures) + ' failures over ' + format.format(total.days) +
    ' drive-days give a combined AFR of ' + total.afr.toFixed(2) + '%. Missing quarters are excluded.');
  const peak = Math.max(...timeline.map(({row}) => row?.afr ?? 0));
  const bars = timeline.map(({quarter, row}) => {
    const button = create('button');
    button.type = 'button';
    button.value = quarter.id;
    button.setAttribute('aria-controls', 'metrics');
    const track = create('span');
    track.className = row ? 'track' : 'gap';
    const fill = create('span');
    fill.style.width = (row && peak ? 100 * row.afr / peak : 0) + '%';
    track.append(fill);
    button.append(create('span', periodLabel(quarter.id)), track, create('span', row ? row.afr.toFixed(2) + '%' : 'No data'));
    button.addEventListener('click', () => {
      byId('quarter').value = quarter.id;
      drawQuarter();
      byId('quarter').focus();
      byId('modelname').scrollIntoView({block:'start'});
    });
    return button;
  });
  byId('rates').replaceChildren(...bars);
}

function drawQuarter() {
  if (!activeModel) return;
  const selected = timeline.find(({quarter}) => quarter.id === byId('quarter').value);
  const { row, quarter } = selected;
  show('metrics', Boolean(row));
  show('empty', !row);
  if (row) {
    text('afr', row.afr.toFixed(2) + '%');
    for (const id of ['drives', 'days', 'failures']) text(id, format.format(row[id]));
  } else text('empty', 'This model has no published cohort for the selected quarter.');
  const params = new URLSearchParams({model: activeModel.model, quarter: quarter.id});
  byId('rowSource').replaceChildren(create('span', quarter.start + ' — ' + quarter.end),
    link('Open Backblaze table ↗', quarter.source), link('Link to this model and quarter', '?' + params + '#fleet'));
  for (const button of byId('rates').children) button.setAttribute('aria-pressed', String(button.value === quarter.id));
  const tbody = byId('trends');
  tbody.replaceChildren();
  for (const period of [...timeline].reverse()) {
    const tr = create('tr');
    if (period.quarter.id === quarter.id) {
      tr.className = 'selected';
      tr.setAttribute('aria-current', 'true');
    }
    const heading = create('th', periodLabel(period.quarter.id));
    heading.scope = 'row';
    tr.append(heading);
    if (period.row) {
      const r = period.row;
      for (const val of [r.afr.toFixed(2) + '%', format.format(r.failures), format.format(r.days), format.format(r.drives), r.ageMonths ?? '—']) tr.append(create('td', val));
      tr.children[1].className = 'rate';
    } else {
      const missing = create('td', 'No published cohort');
      missing.colSpan = 5;
      tr.append(missing);
    }
    const cite = create('td');
    const a = link('Table ↗', period.quarter.source);
    a.setAttribute('aria-label', 'Backblaze source table for ' + periodLabel(period.quarter.id));
    cite.append(a);
    tr.append(cite);
    tbody.append(tr);
  }
}

function selectModel(input, requestedQuarter) {
  activeModel = exactMatch(input, models);
  byId('search').value = activeModel?.model ?? input;
  text('modelname', activeModel?.model ?? input);
  text('maker', activeModel ? [activeModel.maker,size(activeModel.tb),activeModel.published?'Production tables':'Daily inventory only'].filter(Boolean).join(' / ') : 'Exact-model search');
  drawInventory();
  for (const id of ['quarterLabel', 'history', 'rowSource']) show(id, Boolean(activeModel?.published));
  if (!activeModel) {
    timeline = [];
    show('metrics', false);
    show('empty', true);
    text('empty', 'No matching cohort in the indexed quarters. Check the complete model number or browse indexed models.');
    return;
  }
  if (!activeModel.published) {
    timeline=[];
    show('metrics',false); show('empty',true);
    text('empty','Backblaze recorded this label in the daily files. The indexed production tables have no quarterly rate for it. See the counts below.');
    return;
  }
  timeline = history(dataset.quarters, activeModel.model);
  byId('quarter').replaceChildren();
  for (const { quarter } of [...timeline].reverse()) byId('quarter').append(new Option(periodLabel(quarter.id), quarter.id));
  byId('quarter').value = timeline.some(x => x.quarter.id === requestedQuarter) ? requestedQuarter : timeline.filter(x => x.row).at(-1).quarter.id;
  drawRates();
  drawQuarter();
}

function showReports() {
  const [a,b] = reports;
  const tableWrap = byId('reportTable');
  tableWrap.replaceChildren();
  show('clear', Boolean(a || b || errors.some(Boolean)));
  const messages = errors.map((issue, i) => issue ? (i ? 'Later report' : 'Earlier report') + ' — ' + issue : '').filter(Boolean);
  const check = comparison(a, b, models);
  for (const [i, report] of reports.entries()) {
    if (!report) continue;
    const label = i ? 'Later' : 'Earlier';
    const parts = [label + ' — ' + report.model];
    if (report.time) parts.push(report.time.replace('T', ' ').replace('.000Z', ' UTC'));
    if (report.passed !== null) parts.push('SMART status ' + (report.passed ? 'passed' : 'failed'));
    messages.push(parts.join(' · '));
  }
  if (check.note) messages.push(check.note);
  text('reportMsg', messages.join('\n'));
  const confirm = check.ready && (!a.serial || !b.serial);
  show('confirmLabel', confirm);
  if ((!a && !b) || (a && b && !check.ready) || (confirm && !byId('sameDisk').checked)) return;
  const keys = new Set([...(a?.readings.keys() ?? []), ...(b?.readings.keys() ?? [])]);
  if (!keys.size) {
    tableWrap.append(create('p', 'No supported numeric SMART readings were available.'));
    return;
  }
  const table = create('table');
  const head = table.createTHead().insertRow();
  for (const title of ['Reading', 'Earlier', 'Later', 'Change']) head.append(create('th', title));
  const tbody = table.createTBody();
  const display = (val, unit) => typeof val === 'number' ? format.format(val) + (unit ? ' ' + unit : '') : '—';
  for (const key of keys) {
    const left = a?.readings.get(key);
    const right = b?.readings.get(key);
    const {label, unit} = left ?? right;
    const row = tbody.insertRow();
    row.append(create('th', label));
    let change = '—';
    if (left && right) {
      const delta = right.value - left.value;
      change = (delta > 0 ? '+' : '') + display(delta, unit === '%' ? (Math.abs(delta) === 1 ? 'percentage point' : 'percentage points') : unit);
    }
    [display(left?.value, unit), display(right?.value, unit), change].forEach(s => row.append(create('td', s)));
  }
  tableWrap.append(table);
}

async function importFile(i) {
  const ticket = ++versions[i];
  const file = byId('file' + i).files[0];
  byId('sameDisk').checked = false;
  reports[i] = null;
  errors[i] = '';
  showReports();
  if (!file) return;
  try {
    if (file.size > 8 * 1024 * 1024) throw Error('Choose a report smaller than 8 MiB.');
    let json;
    try { json = JSON.parse(await file.text()); } catch { throw Error('The file contains invalid JSON.'); }
    const report = readSmart(json);
    if (ticket !== versions[i]) return;
    reports[i] = report;
    if (models) selectModel(report.model);
  } catch (err) {
    if (ticket !== versions[i]) return;
    errors[i] = err.message;
  }
  showReports();
}

for (const i of [0,1]) byId('file' + i).addEventListener('change', () => importFile(i));
byId('sameDisk').addEventListener('change', showReports);
byId('clear').addEventListener('click', () => {
  byId('sameDisk').checked = false;
  for (const i of [0,1]) {
    ++versions[i];
    reports[i] = null;
    errors[i] = '';
    byId('file' + i).value = '';
  }
  if (models) selectModel(initial);
  showReports();
});
byId('quarter').addEventListener('change', drawQuarter);
byId('lookup').addEventListener('submit', e => {
  e.preventDefault();
  const query = byId('search').value.trim();
  if (query) {
    selectModel(query);
    if(!activeModel) {
      byId('fragment').value=query;
      byId('capacity').value=byId('population').value='';
      byId('browse').open=true;
      drawDirectory();
    }
  }
  else byId('search').focus();
});

try {
  const response = await fetch('./data/cohorts.json');
  if (!response.ok) throw Error('Unavailable snapshot');
  dataset = await response.json();
  try {
    const response=await fetch('./data/inventory.json');
    if(!response.ok) throw Error('Inventory unavailable');
    inventory=await response.json();
  } catch {
    text('inventoryEdition','The additional daily inventory could not load. Only production models are searchable.');
  }
  models=directory(dataset.quarters,inventory?.rows ?? []);
  setupDirectory();
  const {status, quarters} = dataset;
  text('coverage', periodLabel(quarters[0].id) + ' – ' + periodLabel(quarters.at(-1).id));
  text('scope', status.models + ' production models · ' + status.quarters + ' quarters' + (inventory?' · '+models.length+' searchable entries overall':''));
  text('edition', 'Published scope: ' + status.start + ' through ' + status.end + '. Retrieved ' + status.retrieved + ' · ' + status.rows + ' quarterly model rows.');
  const params = new URLSearchParams(location.search);
  const report = reports[1] ?? reports[0];
  const period = params.get('quarter');
  selectModel(report?.model ?? (params.get('model') || initial), report ? null : period);
  if (!report && period && activeModel?.published && byId('quarter').value !== period) {
    const warning = create('p', 'That linked quarter is unavailable. Showing the latest published quarter for this model.');
    warning.setAttribute('role', 'status');
    byId('lookup').after(warning);
    byId('fleet').addEventListener('change', () => warning.remove(), {once:true});
    byId('fleet').addEventListener('click', () => warning.remove(), {once:true});
  }
  showReports();
  show('fleet', true);
  show('loading', false);
  try {
    const {mountMatchup} = await import('./matchup.mjs');
    mountMatchup(quarters, params, selectModel);
  } catch {
    // The model directory and local SMART reports remain available.
    byId('loading').hidden = false;
    text('loading', 'The two-group comparison is unavailable. Try the model search below.');
  }
  if (['#fleet', '#history', '#inventory', '#matchup', '#local', '#method'].includes(location.hash)) {
    const section = byId(location.hash.slice(1));
    if (!section.hidden) section.scrollIntoView();
  }
} catch {
  text('loading', 'The public cohort snapshot could not be opened. Reload the page to try again. Local report readings are still available.');
  text('coverage', 'Snapshot unavailable');
}

function size(tb) {
  return !tb ? 'Size unavailable' : tb<1 ? Math.round(tb*1000)+' GB' : tb+' TB';
}

function setupDirectory() {
  const extra=models.filter(m=>!m.published).length;
  text('browseLabel','Browse all '+models.length+' entries by model or capacity'+(extra?' · '+extra+' from the daily inventory only':''));
  if(inventory) {
    text('inventoryEdition',periodLabel(inventory.period)+' daily archive, retrieved '+inventory.retrieved+'. This separate snapshot contains '+inventory.rows.length+' raw labels and is updated independently of the production tables.');
  }
  for(const item of models) byId('models').append(new Option([item.maker,size(item.tb),item.published?'Quarterly rates':'Inventory only'].filter(Boolean).join(' · '),item.model));
  for(const tb of [...new Set(models.map(m=>m.tb).filter(Boolean))].sort((a,b)=>a-b)) byId('capacity').add(new Option(size(tb),String(tb)));
  byId('fragment').oninput=drawDirectory;
  byId('capacity').onchange=byId('population').onchange=drawDirectory;
  drawDirectory();
}

function drawDirectory() {
  const found=filterDirectory(models,byId('fragment').value,byId('capacity').value,byId('population').value);
  text('found',found.length+' of '+models.length+' entries. Select a model to inspect its coverage.');
  byId('catalogue').replaceChildren(...found.map(item=>{
    const button=create('button');
    button.append(create('strong',item.model),create('span',[item.maker,size(item.tb),item.published?'Quarterly rates':'Inventory only'].filter(Boolean).join(' · ')));
    button.onclick=()=>{
      selectModel(item.model);
      byId('browse').open=false;
      byId('modelname').tabIndex=-1;
      byId('modelname').focus();
    };
    return button;
  }));
}

function drawInventory() {
  const panel=byId('inventory');
  panel.replaceChildren();
  panel.hidden=!activeModel || !inventory;
  if(panel.hidden) return;
  panel.append(create('h2',periodLabel(inventory.period)+' · Daily archive counts'));
  if(!activeModel.raw.length) {
    panel.append(create('p','No exact label match in this separate archive.'));
    return;
  }
  panel.append(create('p','These counts cover the wider fleet, including low-exposure devices. They stay separate from published production rates. Each label is shown as recorded.'));
  for(const row of activeModel.raw) {
    panel.append(create('h3',row.model));
    const list=create('dl');
    for(const [label,value] of [['Drive-days',row.days],['Failure flags',row.failures],['Drives on the final day',row.drives]]) {
      const group=create('div');
      group.append(create('dt',label),create('dd',format.format(value)));
      list.append(group);
    }
    panel.append(list);
  }
  if(!activeModel.published) panel.append(link('Link to this model','?'+new URLSearchParams({model:activeModel.model})+'#fleet'),document.createTextNode(' · '));
  panel.append(link('Backblaze archive and methodology ↗','https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data'));
}
