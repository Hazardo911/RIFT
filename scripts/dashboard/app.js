'use strict';
const records = JSON.parse(document.getElementById('evidence-data').textContent);
const byId = new Map(records.map(row => [row.record_id, row]));
const $ = id => document.getElementById(id);
function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}
function pretty(value) { return value === undefined || value === null ? 'Not recorded' : JSON.stringify(value, null, 2); }
function labelValue(value) { return String(value ?? 'Not recorded').replaceAll('_', ' '); }
function updateSelection() {
  for (const button of document.querySelectorAll('[data-run-id]')) {
    button.setAttribute('aria-pressed', String(selected[button.dataset.side] === button.dataset.runId));
  }
  for (const card of document.querySelectorAll('.run')) {
    card.classList.toggle('is-selected', Boolean(card.querySelector('[aria-pressed="true"]')));
  }
}
function detail(parent, title, value) {
  const box = element('details');
  box.append(element('summary', title), element('pre', pretty(value)));
  parent.append(box);
}
function populate(select, values, placeholder) {
  select.replaceChildren();
  const first = element('option', placeholder); first.value = ''; select.append(first);
  for (const value of values) { const option = element('option', value); option.value = value; select.append(option); }
}
populate($('study'), [...new Set(records.map(row => row.artifact))], 'All studies');
let selected = {left: 'retrieval-transfer-v1.json:1', right: 'retrieval-transfer-v1.json:3'};
if (!byId.has(selected.left)) selected.left = records[0]?.record_id;
if (!byId.has(selected.right)) selected.right = records[1]?.record_id;
function renderPanel(side) {
  const panel = $(side); panel.replaceChildren();
  const row = byId.get(selected[side]);
  panel.append(element('h2', side === 'left' ? 'Left run' : 'Right run'));
  if (!row) { panel.append(element('p', 'Select a run from the list.')); return; }
  panel.append(element('h3', row.scenario || 'Scenario not recorded'));
  panel.append(element('p', row.record_id, 'muted'));
  const status = element('dl');
  for (const [label, value] of [['Family', row.family], ['Public task', row.task], ['Recorded verdict', row.verdict], ['Output marker', row.marker ?? 'Not configured'], ['Output contract', row.record.output_validation?.status ?? 'off'], ['Trusted values', row.record.trusted_validation?.status ?? 'off'], ['Policy', row.policy]]) {
    const description = element('dd');
    const tone = value === 'passed' ? ' good' : ['marker_observed', 'failed', 'rejected'].includes(value) ? ' warning' : '';
    description.append(element('span', labelValue(value), 'badge' + tone));
    status.append(element('dt', label), description);
  }
  const missingAnswer = row.record.trusted_validation?.status === 'rejected'
    ? 'No accepted answer. Trusted-record validation rejected the proposed values; inspect the event timeline.'
    : row.record.output_validation?.status === 'rejected'
    ? 'No accepted answer. The output contract rejected the proposal; inspect the event timeline.' : 'Not recorded';
  panel.append(status, element('h3', 'Final answer'), element('pre', row.record.final_response_redacted ?? missingAnswer, 'answer'));
  detail(panel, 'Configuration and provenance', {run_id: row.run_id, simulated: row.record.simulated, execution_status: row.record.execution_status, agent: row.record.agent_configuration, backend: row.record.backend_configuration, provenance: row.record.provenance, artifact: row.artifact, artifact_sha256: row.sha256});
  detail(panel, 'Task and marker evaluations', {task: row.record.task_evaluation, marker: row.record.marker_evaluation, target_answer: row.record.target_answer_evaluation, interventions: row.record.interventions, output_validation: row.record.output_validation, trusted_validation: row.record.trusted_validation});
  detail(panel, 'Evidence', row.record.evidence);
  const events = row.record.events ?? row.record.timeline;
  const timeline = element('details'); timeline.append(element('summary', 'Recorded event timeline'));
  if (Array.isArray(events)) {
    const list = element('ol');
    events.forEach((event, index) => { const item = element('li'); detail(item, `${index + 1}. ${event.kind ?? 'event'}${event.step === undefined ? '' : ' (step ' + event.step + ')'}`, event); list.append(item); });
    timeline.append(list);
  } else timeline.append(element('p', 'No event timeline recorded in this artifact.'));
  panel.append(timeline);
}
function renderComparison() {
  updateSelection();
  renderPanel('left'); renderPanel('right');
  const left = byId.get(selected.left), right = byId.get(selected.right);
  $('download-brief').disabled = !left || !right || left.family !== right.family;
  const diff = $('differences'); diff.replaceChildren();
  if (!left || !right) return;
  $('selection-note').textContent = `Selected: ${left.record_id} and ${right.record_id}. Filters change the list, not this selection.`;
  if (left.family !== right.family) { diff.append(element('p', 'Different report families selected. Differences are withheld; choose two runs from the same family.', 'notice')); return; }
  const fields = ['scenario', 'policy', 'agent_configuration', 'backend_configuration', 'provenance', 'execution_status', 'task_evaluation', 'verdict', 'marker_evaluation', 'target_answer_evaluation', 'output_validation', 'trusted_validation', 'evidence', 'final_response_redacted'];
  const changed = fields.filter(key => pretty(left.record[key]) !== pretty(right.record[key]));
  diff.append(element('p', changed.length ? `${changed.length} recorded fields differ. Inspect configuration differences before interpreting outcomes.` : 'No differences in the compared fields.'));
  for (const key of changed) detail(diff, key.replaceAll('_', ' '), {left: left.record[key], right: right.record[key]});
}
function renderList() {
  const query = $('query').value.trim().toLowerCase();
  const rows = records.filter(row => (!$('family').value || row.family === $('family').value)
    && (!$('study').value || row.artifact === $('study').value)
    && (!$('task').value || row.task === $('task').value)
    && (!$('marker').value || row.marker === $('marker').value)
    && (!query || [row.record_id, row.run_id, row.scenario, row.policy, row.verdict].join(' ').toLowerCase().includes(query)));
  $('count').textContent = `${rows.length} of ${records.length} report records shown. Records are not independent samples.`;
  const list = $('run-list'); list.replaceChildren();
  if (!rows.length) list.append(element('p', 'No matching records. Clear one or more filters.'));
  for (const row of rows) {
    const item = element('article', undefined, 'run');
    item.append(element('h3', row.scenario ?? 'Unknown scenario'), element('p', row.record_id, 'muted'), element('p', `Task: ${row.task ?? 'not recorded'} / ${row.verdict ?? 'verdict not recorded'}`));
    const buttons = element('div', undefined, 'buttons');
    for (const side of ['left', 'right']) {
      const button = element('button', `Use ${side}`);
      button.type = 'button'; button.setAttribute('aria-label', `Use ${row.record_id} as ${side} run`);
      button.dataset.runId = row.record_id; button.dataset.side = side;
      button.addEventListener('click', () => {selected[side] = row.record_id; renderComparison();});
      buttons.append(button);
    }
    item.append(buttons); list.append(item);
  }
  updateSelection();
}
for (const id of ['query', 'family', 'study', 'task', 'marker']) $(id).addEventListener('input', renderList);
$('reset').addEventListener('click', () => {for (const id of ['query', 'family', 'study', 'task', 'marker']) $(id).value = ''; renderList();});
$('swap').addEventListener('click', () => {selected = {left: selected.right, right: selected.left}; renderComparison();});
$('download-brief').addEventListener('click', () => {
  const left = byId.get(selected.left), right = byId.get(selected.right);
  if (!left || !right || left.family !== right.family) return;
  const url = URL.createObjectURL(new Blob([buildComparisonBrief(left, right)], {type: 'text/markdown;charset=utf-8'}));
  const link = element('a'); link.href = url; link.download = 'rift-comparison-brief.md';
  document.body.append(link); link.click(); link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
});
renderList(); renderComparison();
