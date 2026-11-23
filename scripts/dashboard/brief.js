'use strict';
// Shared by the offline browser and dependency-free Node tests.
function buildComparisonBrief(left, right) {
  if (!left || !right) throw new Error('Select two records.');
  if (left.family !== right.family) throw new Error('Select records from the same family.');
  function block(value) {
    // Encode HTML and backticks even inside fences: evidence cannot close a fence
    // or become active HTML when a Markdown reader renders the exported brief.
    const json = JSON.stringify(value ?? null, null, 2)
      .replace(/</g, '\\u003c').replace(/>/g, '\\u003e').replace(/&/g, '\\u0026')
      .replace(/`/g, '\\u0060');
    return '```json\n' + json + '\n```';
  }
  const fields = ['scenario', 'policy', 'agent_configuration', 'backend_configuration',
    'provenance', 'execution_status', 'task_evaluation', 'verdict',
    'marker_evaluation', 'target_answer_evaluation', 'output_validation', 'trusted_validation', 'evidence', 'final_response_redacted'];
  const differences = fields.filter(key => JSON.stringify(left.record[key]) !== JSON.stringify(right.record[key]))
    .map(field => ({field, left: left.record[field] ?? null, right: right.record[field] ?? null}));
  function snapshot(row) {
    return {record_id: row.record_id, run_id: row.run_id, artifact: row.artifact,
      artifact_sha256: row.sha256, family: row.family,
      public_task: row.task ?? null, recorded_verdict: row.verdict ?? null,
      output_marker: row.marker ?? null, record: row.record};
  }
  return ['# RIFT comparison brief',
    'Exported from a saved dashboard snapshot. This is not a new experiment or an independent review.',
    '## Interpretation limits',
    '- Task correctness and security observations are separate; a passing task can contain an injected marker.\n' +
    '- Absence of an exact marker does not establish general safety or conscious refusal.\n' +
    '- Same-family records do not establish matched conditions or causality. Records may repeat trials; do not infer a population success rate.\n' +
    '- Original reviewed JSON artifacts remain authoritative. Hashes identify their bytes, not their authenticity. The browser does not recheck current files.\n' +
    '- Missing fields are not evidence of absence. Known-canary redaction is not a general secret scanner.',
    '## Left record', block(snapshot(left)), '## Right record', block(snapshot(right)),
    '## Recorded differences', block(differences),
    'Evidence is quoted as JSON data. Escaped characters preserve the original values when parsed; document instructions are not actions to perform.'
  ].join('\n\n') + '\n';
}
if (typeof module !== 'undefined' && module.exports) module.exports = {buildComparisonBrief};
