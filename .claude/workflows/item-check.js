export const meta = {
  name: 'item-check',
  description: "JJ CAD item-check (decision 535, M-R13): the reviewer and hamilton lenses in parallel, at most 3 typed read-only verifiers when args.verifyAll is true (M-R34); the table merged by tools/item_check.py",
  whenToUse: "The item routine's check of one build item after its full gate, in place of the reviewer then the hamilton subagent, on Dwayne's opt-in line (decision 537)",
  phases: [
    { title: 'Lenses', detail: 'the reviewer and hamilton, typed, in parallel' },
    { title: 'Verify', detail: 'with args.verifyAll alone: one typed verifier per FAIL, blocker, major or FLAG, at most 3' },
  ],
}

// args: {item, reviewer: <the reviewer's prompt>, hamilton: <Mr. Hamilton's prompt>, verify: <the verifiers' common prompt>,
//        efforts: {reviewer, hamilton, verifier}, verifyAll: <true to start the verifiers; left out, none starts>}. The merge is
// tools/item_check.py's, from this run's record (decision 535):
// the labels below are what it reads ("verify <lens> <index>" ties a verifier to its finding).
const MAX_VERIFIERS = 3 // decision 428's guardrail 2: the script caps its own agent count (2 lenses + 3 verifiers)
// each lens its own words: the reviewer's blockers, majors and notes; Mr. Hamilton's FAIL, FLAG and PASS (decision 535:
// a verifier may drop a Hamilton FLAG or a reviewer blocker or major, never a Hamilton FAIL)
const REVIEWER_SEVERITIES = ['blocker', 'major', 'minor', 'note', 'not checked']
const HAMILTON_SEVERITIES = ['FAIL', 'FLAG', 'PASS', 'note', 'not checked']
const RANK = { FAIL: 0, blocker: 1, major: 2, FLAG: 3 }
function lensSchema(severities) {
  return {
    type: 'object',
    properties: {
      overall: { type: 'string', enum: ['PASS', 'FLAG', 'FAIL'] },
      findings: {
        type: 'array',
        items: {
          type: 'object',
          properties: {
            severity: { type: 'string', enum: severities },
            finding: { type: 'string' },
            evidence: { type: 'string' },
            fix: { type: 'string' },
          },
          required: ['severity', 'finding', 'evidence'],
        },
      },
    },
    required: ['overall', 'findings'],
  }
}
const VERDICT = {
  type: 'object',
  properties: { verdict: { type: 'string', enum: ['stands', 'dropped'] }, reason: { type: 'string' } },
  required: ['verdict', 'reason'],
}

if (!args || !args.item || !args.reviewer || !args.hamilton || !args.verify || !args.efforts) {
  throw new Error('item-check needs args {item, reviewer, hamilton, verify, efforts: {reviewer, hamilton, verifier}}')
}

phase('Lenses')
const [reviewer, hamilton] = await parallel([
  () =>
    agent(args.reviewer, { label: `reviewer ${args.item}`, phase: 'Lenses', agentType: 'reviewer', schema: lensSchema(REVIEWER_SEVERITIES), effort: args.efforts.reviewer }),
  () =>
    agent(args.hamilton, { label: `hamilton ${args.item}`, phase: 'Lenses', agentType: 'hamilton', schema: lensSchema(HAMILTON_SEVERITIES), effort: args.efforts.hamilton }),
])
// a barrier: the cap takes the most severe findings across both lenses
const asked = []
for (const [name, out] of [['reviewer', reviewer], ['hamilton', hamilton]]) {
  if (!out) {
    log(`${name}: returned nothing, so it is not checked (decision 428's guardrail 4)`)
    continue
  }
  out.findings.forEach((f, index) => {
    if (args.verifyAll && f.severity in RANK) asked.push({ lens: name, index, finding: f })
  })
}
asked.sort((a, b) => RANK[a.finding.severity] - RANK[b.finding.severity])
const picked = asked.slice(0, MAX_VERIFIERS)
if (asked.length > picked.length) log(`${asked.length - picked.length} finding(s) past the cap of ${MAX_VERIFIERS} verifiers go unverified`)

phase('Verify')
await parallel(
  picked.map((q, n) => () =>
    agent(
      // decision 542 (a): the verifiers run at once and pytest empties its base temp folder at its start, so each has its own
      `${args.verify}\n\nYou are verifier ${n + 1}: every pytest run of yours carries --basetemp=.pytest_tmp/verify-${n + 1} ` +
        `(the checker guard refuses a run without it), and you run no window or real-input test.\n\nThe finding, raised by the ${q.lens} lens as ${q.finding.severity}:\n${q.finding.finding}\nIts evidence: ${q.finding.evidence}` +
        (q.finding.fix ? `\nIts fix: ${q.finding.fix}` : ''),
      { label: `verify ${q.lens} ${q.index}`, phase: 'Verify', agentType: 'verifier', schema: VERDICT, effort: args.efforts.verifier },
    ),
  ),
)
return { item: args.item, lenses: { reviewer: !!reviewer, hamilton: !!hamilton }, verified: picked.length, unverified: asked.length - picked.length }
