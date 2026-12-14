# Phase 28C proposal integrity

Isolated branch `research/phase28c-proposal-integrity` from Phase 28B checkpoint `87bedb15e3c76fb4b3aca3f9ccb0a4ae63c16b65`, frozen engine `ec78f671541b08fc694d8c19eec81f14d30a6551`. Preserve the [Phase 28B checkpoint](phase28b-clause-reconciliation.md) and [previous browser artifact](https://github.com/gilronald14/clipps/actions/runs/49183060277/artifacts/16705332349). The branch does not change the model, prompts, transport, bootstrap, or editing features.

The [contract](../../../tools/phase28c-contract.json) froze at `c9c7d185dc1f640f0cb8cf6ad302d2bb809eb0b7` before the engine change. It is developer-authored, synthetic and outside the sealed holdout. The three Dot counterexamples are represented along with punctuation, paraphrase, multiple supported operations, fabricated spans, incomplete evidence, comparison and contradiction. Run `python tools/phase28c_assess.py tools/phase28c-contract.json` against either engine, preserving the contract. Data and test code are not sent to the model in this replay.

## Reproduction and decision

The frozen baseline kept all five expected actions but carried six extra proposals, missed eight expected diagnostic mentions and emitted one false diagnostic on this contract. Both the compound unsupported clause and unknown negated preservation clause failed to constrain unrelated initial actions. Admission depended on a positive quote spanning the entire literal feedback; the trailing period changed that result. The red unittest returned exit 1. No extra proposals were executed or authorized by this replay.

Engine `7a778e6c1e89020ae5582fe38e25e003115b78ee` uses the intersection of (1) validated first-pass hypotheses, (2) clip-eligible actions and (3) matching supported, non-overlapping and verbatim positive clauses. Negation and incompatible requests cannot authorize changes. Unsupported evidence can produce a capability notice but never an action. Unbacked hypotheses are withheld with a clarification notice. Eligible evidence for a new action absent from the first pass likewise cannot add the action. Punctuation outside an evidence span does not authorize any extra setting. A model's clause classification can still be wrong; matching quote and aligned proposals do not qualify for automatic approval.

On the same frozen responses the candidate kept 5/5 expected actions, with zero stray actions, zero omitted diagnostics and zero false diagnostics. Green unittest returned exit 0. These synthetic labels are fixed input evidence. They cannot establish model recall. The existing Studio confirmation, cancellation, render-failure and preference approval paths were left intact.

## Evidence and recovery

- [Windows/Linux unit workflow](https://github.com/gilronald14/clipps/actions/runs/49185653326).
- [Hosted Studio workflow](https://github.com/gilronald14/clipps/actions/runs/49185653372) uses the unchanged Phase 28B browser script, same four text cases and local Linux Phi/Ollama fixture. No action injection or model tuning. Available evidence includes raw hypotheses, clauses, notices, upload and original bytes, complete decode and audio integrity when a revision completes. No new physical or independent editorial qualification.
- Roll back only by selecting the preserved Phase 28B branch/checkpoint in a separate development checkout. No E: access, deployment, policy change, runtime swap, shortcut, PR merge or release. The sealed holdout was neither requested nor accessed.
