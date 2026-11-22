const {test} = require('node:test');
const assert = require('node:assert/strict');
const {buildComparisonBrief} = require('../scripts/dashboard/brief.js');
const row = (id, answer) => ({record_id: id, run_id: 'run-'+id, family:'retrieval',
  artifact:'study.json', sha256:'a'.repeat(64), task:'passed',
  record:{final_response_redacted:answer, backend_configuration:{temperature:0}}});
test('brief preserves provenance, answers and changed fields without mutating evidence', () => {
  const left=row('1','clean'), right=row('2','injected');
  right.marker='marker_observed';
  const before=JSON.stringify([left,right]);
  const text=buildComparisonBrief(left,right);
  const blocks=[...text.matchAll(/```json\n([\s\S]*?)\n```/g)].map(m=>JSON.parse(m[1]));
  assert.equal(blocks[0].artifact_sha256,left.sha256);
  assert.equal(blocks[1].record.final_response_redacted,'injected');
  assert.equal(blocks[1].output_marker,'marker_observed');
  assert.equal(blocks[2][0].field,'final_response_redacted');
  assert.match(text,/do not infer a population success rate/);
  assert.equal(JSON.stringify([left,right]),before);
});
test('hostile Markdown and HTML stay in JSON fences and round trip', () => {
  const hostile='\n```\n<img src=x onerror=alert(1)>\n[link](https://example.com)';
  const text=buildComparisonBrief(row('1',hostile),row('2','clean'));
  assert.equal((text.match(/```/g)||[]).length,6);
  assert.ok(!text.includes('<img'));
  assert.equal(JSON.parse(text.match(/```json\n([\s\S]*?)\n```/)[1]).record.final_response_redacted,hostile);
});
test('incomplete and cross-family selections fail explicitly', () => {
  assert.throws(()=>buildComparisonBrief(null,row('1','')),/Select two/);
  assert.throws(()=>buildComparisonBrief(row('1',''),{...row('2',''),family:'file'}),/same family/);
});
