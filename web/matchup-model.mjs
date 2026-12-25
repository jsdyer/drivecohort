// The same two exact labels share seven production tables at launch.
// Never infer a missing cohort from the separate daily inventory.
export const opening = ['ST12000NM0007', 'ST12000NM001G'];
export const exposure = 100000;
export const modes = ['count','time','rate'];

export function pairAt(quarter, names) {
  if (names.length !== 2 || names[0] === names[1]) return null;
  const rows = names.map(model => quarter.rows.find(r => r.model === model));
  if (rows.some(r => !r || !Number.isSafeInteger(r.days) || r.days <= 0 ||
                    !Number.isSafeInteger(r.failures) || r.failures < 0 || r.failures > r.days)) return null;
  const [a,b] = rows;
  // Compare the unrounded ratios, not the two displayed AFRs.
  const counts = Math.sign(a.failures - b.failures);
  const rates = Math.sign(a.failures * b.days - b.failures * a.days);
  const per = rows.map(r => r.failures * exposure / r.days);
  return {
    quarter, rows, counts, rates, flipped:counts * rates < 0,
    factor: Math.min(...per) > 0 ? Math.max(...per) / Math.min(...per) : null,
    count: rows.map(r => r.failures), time:rows.map(r => r.days), rate:per
  };
}

export function openingState(quarters, params) {
  const requested = params.get('pair');
  const period = requested ?? '2025-Q1';
  const quarter = quarters.find(q => q.id === period);
  const view = modes.includes(params.get('view')) ? params.get('view') : 'count';
  const custom = params.has('left') || params.has('right');
  const names = custom ? [params.get('left'), params.get('right')] : opening;
  const selected = quarter && pairAt(quarter, names);
  // A stale or partial link must not silently mislabel the selected rows.
  return {view,selected:selected || quarters.map(q=>pairAt(q,opening)).find(Boolean),
          fallback:!selected && (custom || requested !== null)};
}

export function pairLink(pair, view) {
  const query = new URLSearchParams({pair:pair.quarter.id, view});
  if (pair.rows.some((r,i)=>r.model !== opening[i])) {
    query.set('left', pair.rows[0].model);
    query.set('right', pair.rows[1].model);
  }
  return '?' + query + '#matchup';
}

export function scale(values) {
  const high = Math.max(...values);
  return values.map(value => high > 0 ? 100 * value / high : 0);
}
