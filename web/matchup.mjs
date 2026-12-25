import {openingState, pairAt, pairLink, scale} from './matchup-model.mjs';

const $ = id => document.getElementById(id);
const element = (tag, text = '') => {
  const el = document.createElement(tag);
  el.textContent = text;
  return el;
};
const label = id => id.split('-').reverse().join(' ');
const n = x => x.toLocaleString('en-CA');
const group = sign => sign > 0 ? 'A' : 'B';
const suffix = {count:'failures', time:'drive-days', rate:'failures per 100,000 drive-days'};

function explanation(pair, view) {
  const {counts, rates, count, time, flipped, factor} = pair;
  const more = Math.sign(time[0] - time[1]);
  const gap = Math.abs(count[0] - count[1]);
  if (view === 'count') return [
    counts === 0 ? 'Both groups recorded the same number of failures.' :
      'Group ' + group(counts) + ' had ' + n(gap) + ' more ' + (gap === 1 ? 'failure.' : 'failures.'),
    'Choose “Time observed” to see how many drive-days each group logged.'
  ];
  if (view === 'time') return [
    more ? 'Group ' + group(more) + ' logged ' +
      (Math.max(...time)/Math.min(...time) < 1.05 ? n(Math.abs(time[0]-time[1])) + ' more drive-days.' :
        (Math.max(...time)/Math.min(...time)).toFixed(1) + ' times as many drive-days.') :
      'Backblaze observed the same number of drive-days in both groups.',
    'Ten drives running for ten days each add up to 100 drive-days. Choose “Equal time” to compare the rates.'
  ];
  const result = rates === 0 ? 'Both groups had the same rate.' :
    'Group ' + group(rates) + ' had ' + (factor && factor >= 1.05 ?
      factor.toFixed(1) + ' times the failure rate of ' + group(-rates) : 'the higher failure rate') + '.';
  const reason = flipped ? 'The group with fewer failures also logged less time.' :
    factor === null ? 'Zero observed failures does not mean zero risk.' :
    'The bars put both groups on the same footing by dividing failures by drive-days.';
  return [result, reason + ' Differences in age and use could matter too.'];
}

function slot(r, i, view, value, width, period, inspect) {
  const name = i ? 'B' : 'A';
  const panel = element('div');
  panel.className = 'drive-slot';
  const head = element('div');
  head.className = 'slot-title';
  const maker = element('strong', name + ' · ' + r.maker + ' ' + r.tb + ' TB');
  const model = element('a', r.model);
  model.href = '?' + new URLSearchParams({model:r.model, quarter:period}) + '#fleet';
  model.title = 'See this model in the fleet explorer';
  model.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
    event.preventDefault();
    inspect(r.model,period);
    $('modelname').tabIndex = -1;
    $('modelname').focus();
    $('modelname').scrollIntoView({block:'start'});
  });
  const info = element('div');
  info.append(maker,model);
  const platter = element('img');
  platter.src = './platter.svg';
  platter.alt = '';
  platter.width = 76;
  platter.height = 55;
  head.append(info,platter);
  const measurement = element('div');
  measurement.className = 'slot-value';
  measurement.append(element('b',view === 'rate' ? value.toFixed(2) : n(value)),
    element('span',view === 'count' && value === 1 ? 'failure' : suffix[view]));
  const track = element('div');
  track.className = 'slot-track';
  track.setAttribute('aria-hidden', 'true');
  const fill = element('div');
  fill.style.width = width + '%';
  track.append(fill);
  const stats = element('div');
  stats.className = 'slot-stats';
  stats.append(element('span',n(r.failures)+' '+(r.failures === 1 ? 'failure' : 'failures')+' · '+n(r.days)+' drive-days'),
    element('span','Average age '+(r.ageMonths == null ? 'unavailable' : n(r.ageMonths)+' months')));
  panel.append(head,measurement,track,stats);
  return panel;
}

export function mountMatchup(quarters, params, inspect) {
  let {selected,view,fallback} = openingState(quarters,params);
  if (!selected) return;
  const views = $('matchup').querySelectorAll('[data-view]');
  const picks = [$('pair-left'),$('pair-right')];
  const buttons = quarters.map(q => {
    const button = element('button',label(q.id));
    button.type = 'button';
    button.onclick = () => change(pairAt(q, selected.rows.map(r=>r.model)));
    $('pair-quarters').append(button);
    return button;
  });
  function change(pair) {
    if (!pair) return;
    selected = pair;
    fallback = false;
    draw();
  }
  function draw() {
    const {quarter,rows} = selected;
    const names = rows.map(r=>r.model);
    const values = selected[view];
    const widths = scale(values);
    $('pair-warning').hidden = !fallback;
    $('pair-warning').textContent = fallback ? 'This selection is unavailable. Showing the original pair.' : '';
    $('pair-date').textContent = 'Backblaze · '+label(quarter.id);
    $('pair-intro').textContent = ({
      count: 'Does a lower count mean fewer failures per day of use? Try all three views.',
      time: 'One drive watched for one day counts as one drive-day.',
      rate: 'Compare both groups on the same scale, as if you watched 1,000 drives for 100 days each.'
    })[view];
    views.forEach(button => button.setAttribute('aria-pressed',String(button.dataset.view === view)));
    $('pair-slots').replaceChildren(...rows.map((r,i) =>
      slot(r,i,view,values[i],widths[i],quarter.id,inspect)));
    const [answer,reason] = explanation(selected,view);
    $('matchup-answer').textContent = answer;
    $('pair-reason').textContent = reason;
    const history = quarters.map(q=>pairAt(q,names));
    buttons.forEach((button,i) => {
      button.disabled = !history[i];
      button.setAttribute('aria-pressed',String(quarter.id === quarters[i].id));
    });
    const available = history.filter(Boolean);
    const flips = available.filter(p=>p.flipped).length;
    const duration = available.length+' shared '+(available.length === 1 ? 'quarter.' : 'quarters.');
    $('pair-streak').textContent = view === 'rate' ?
      'Fewer failures went with a higher rate in '+flips+' of '+duration :
      available.length > 1 ? 'Try another quarter. Do the same two groups tell a different story?' :
      'Only one quarter has published rows for both models.';
    $('pair-share').href = pairLink(selected,view);
    $('pair-table').href = quarter.source;
    $('pair-article').href = quarter.article;
    $('pair-calculation').replaceChildren(...rows.map((r,i)=>element('li',
      (i ? 'B' : 'A')+' · '+n(r.failures)+' ÷ '+n(r.days)+' × 100,000 = '+selected.rate[i].toFixed(2)+
      ' failures per 100,000 drive-days. Published AFR '+r.afr.toFixed(2)+'%.')));
    picks.forEach((picker,i) => {
      picker.replaceChildren(...quarter.rows.filter(r=>r.model !== names[1-i]).map(r =>
        new Option(r.model+' · '+r.tb+' TB',r.model)));
      picker.value = names[i];
    });
  }
  views.forEach(button => {
    button.onclick = () => {view = button.dataset.view; draw();};
  });
  picks.forEach(pick => {pick.onchange = () => change(pairAt(selected.quarter,picks.map(e=>e.value)));});
  $('pair-reset').onclick = () => change(openingState(quarters,new URLSearchParams()).selected);
  draw();
  $('matchup').hidden = false;
}
