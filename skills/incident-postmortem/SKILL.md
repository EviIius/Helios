---
name: incident-postmortem
description: Write a blameless postmortem after an incident — timeline reconstruction, root-cause chain, and prevention actions that actually get done. Use after any production incident or serious near-miss.
---

# incident-postmortem

## Structure

1. **Summary**: impact in user terms (who couldn't do what, for how long), detection method, total duration, severity.
2. **Timeline**: ordered timestamped events from first trigger to full recovery — deploys, alerts, human actions, mitigations. Include the gaps ("14:05–14:32: investigation focused on the wrong service") because gaps are where process improvements hide.
3. **Root cause chain**: not one cause — the chain. Technical trigger → why it wasn't caught earlier → why the blast radius was what it was → why recovery took as long as it did. Ask "why" until the answers stop being useful, not until a person appears.
4. **What went well / what went badly**: honest, specific, blameless. "The rollback took one command" and "the runbook was two years stale" are both findings.
5. **Prevention actions**: each one concrete, owned, and verifiable ("add burn-rate alert on checkout SLO" not "improve monitoring"). Distinguish prevent-recurrence from reduce-blast-radius from detect-faster actions.

## Rules

- Blameless means causes are systemic: "the deploy process allowed X" not "Alice deployed X". Names appear only in the timeline as actors, never as causes.
- Every claim in the timeline traces to evidence (log line, alert, commit, chat timestamp) — reconstructed memory drifts within hours.
- A postmortem without completed action items is a ghost story; keep the action list short enough to actually finish.
