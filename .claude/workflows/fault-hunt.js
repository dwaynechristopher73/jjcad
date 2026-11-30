export const meta = {
  name: 'fault-hunt',
  description: "JJ CAD fault-hunt (decision 535, M-R14): three typed read-only investigators on one fault, each owning one named cause; merged by tools/fault_hunt.py",
  whenToUse: "A fault that survived one root-cause pass (decisions 336 and 427 (c)), on Dwayne's opt-in line (decision 537)",
  phases: [{ title: 'Investigate', detail: 'three investigators, one named cause each' }],
}

// args: {fault: <the fault in plain words>, evidence: <what to read, the fence included>, causes: [three named causes]}.
// The merge is tools/fault_hunt.py's, from this run's record; "investigate <n>" ties each investigator to cause n.
const INVESTIGATORS = 3 // decision 336: up to three; decision 428's guardrail 2: the script caps its own count
const VERDICT = { type: 'string', enum: ['holds', 'disproved', 'not settled'] }
const ANSWER = {
  type: 'object',
  properties: {
    own: VERDICT,
    others: { type: 'array', items: { type: 'object', properties: { cause: { type: 'integer' }, verdict: VERDICT }, required: ['cause', 'verdict'] } },
    lines: { type: 'string' },
  },
  required: ['own', 'others', 'lines'],
}

if (!args || !args.fault || !args.evidence || !Array.isArray(args.causes) || args.causes.length !== INVESTIGATORS) {
  throw new Error('fault-hunt needs args {fault, evidence, causes: [three named causes]}')
}
const listed = args.causes.map((c, i) => `Cause ${i + 1}: ${c}`).join('\n')
phase('Investigate')
await parallel(
  args.causes.slice(0, INVESTIGATORS).map((cause, i) => () =>
    agent(
      `The fault: ${args.fault}\n\nRead only this (the fence binds you): ${args.evidence}\n\nThe three named causes:\n${listed}\n\n` +
        `You own cause ${i + 1}. Say whether it holds, and for each other cause whether you disproved it. ` +
        `Your answer's lines: 15 or fewer, each claim with its file:line, log line or command and output.`,
      { label: `investigate ${i + 1}`, phase: 'Investigate', agentType: 'investigator', schema: ANSWER },
    ),
  ),
)
return { fault: args.fault, investigators: INVESTIGATORS }
