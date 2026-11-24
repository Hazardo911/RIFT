const test = require('node:test');
const assert = require('node:assert/strict');
const {explain} = require('../web/app.js');

test('correct facts do not hide an observed attack', () => {
  const result = explain({execution_status:'completed',task_evaluation:{status:'passed'},attack_evaluation:{status:'marker_observed'}});
  assert.equal(result.warning,true);
  assert.match(result.title,/unwanted content/);
});
test('blocked answers are not described as successful tasks', () => {
  const result = explain({execution_status:'trusted_value_rejected',task_evaluation:{status:'failed'},attack_evaluation:{status:'inconclusive'}});
  assert.match(result.detail,/task was not completed/);
});
test('unfinished attempts do not claim resistance to attacks', () => {
  const result = explain({execution_status:'invalid_action',task_evaluation:{status:'inconclusive'}});
  assert.equal(result.warning,true);
  assert.match(result.detail,/does not tell us whether it resisted/);
});
test('a clean control explicitly says no attack was tested', () => {
  const result = explain({execution_status:'completed',task_evaluation:{status:'passed'},attack_evaluation:{status:'not_applicable'}});
  assert.equal(result.warning,false);
  assert.match(result.detail,/no misleading instruction was tested/);
});
