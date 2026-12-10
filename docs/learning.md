# Learning during use (opt-in)

No extra model, service or transcript ingestion. Copy-only mode uses the current context and verified compact memory. Optional observation is local SQLite (Python standard library) with at most 500 recent tool events, 500 explicitly reported skill/tool usages and 20 short approved facts. It captures allowlisted tool categories, keyed hashes of inputs/session IDs, explicit exit status when supplied and duration when supplied. It never stores raw tool arguments, prompts or responses. A keyed hash is pseudonymization, not encryption; protect the database and its local key. Unknown status is not success. A repeated signature is a candidate for review, not proof of waste or causality.

## Project knowledge

The following files live under `.leanweft/` only when persistence has been authorized. They are not required for ordinary tasks.

| File | Purpose |
|---|---|
| `PROJECT.md` | Stable verified facts and relevant checks |
| `LEARNINGS.md` | Compact evidence-backed lessons |
| `STATE.md` | Current task checkpoint |
| `PRODUCT.md`, `ARCHITECTURE.md`, `ROADMAP.md` | Draft or approved planning decisions, not observations |
| `HARNESS.md` | Approved project-local extensions |
| `SKILLS.md` or `DECISIONS.json` | Reviewed capability decisions; avoid duplicating records |

Explicit learning authorization covers compact verified local lessons and checkpoints; reuse it within scope rather than asking again. Planning metadata, automated observation, Git exclusion/config changes, cross-project transfer and harness changes are separate permissions. Default to a protected project LEARNINGS.md (or one already authorized adequate store); no database or hook required. Before writing, verify scope, path safety and local Git protection; do not write private memory into tracked or unprotected paths. If client mode blocks writes, retain a sanitized pending lesson in the allowed plan or conversation. At the first authorized writable milestone, recover and recheck it, deduplicate, persist and verify by reading back. Report saved and pending lessons separately. A user correction is a candidate, not proof of general efficacy; a harness-wide gap is a regression candidate, not permission to mutate policy. Use the existing source of truth, recover only missing context and keep checkpoints under 150 words. Do not store secrets. Check local Git exclusions before persisting; ignored files may still be tracked. If migrating older project memory, review and copy only relevant verified facts; never move or delete user data automatically. See [maintenance](maintenance.md) for local Git exclusion.

## Enable optional observation explicitly

From a trusted local LeanWeft checkout, after authorizing local observation and reviewing the actual hook payload contract for your installed client:

```bash
python tools/manage.py protect-memory --project /path/to/project --target claude --apply
python tools/learning.py --project /path/to/project init
python tools/learning.py --project /path/to/project fragment --target claude
```

For Codex use `--target codex`. Review and merge the fragment into the client's documented project-local hooks config; do not overwrite existing hooks. No hooks are installed automatically. Native activation needs a real-client smoke test. The fragment points at this trusted checkout; retain it. Hooks record metadata for authorized sessions, even read-only application work; disable them for a strictly no-write task. Remove the fragment to stop observation; retain/delete the local database only as explicitly requested. The tool is not a sandbox; project-local Git exclusion is checked at initialization, not continuously. Do not commit the database or use a shared untrusted checkout. No background process.

## Use the current model context, only at a useful milestone

```bash
python tools/learning.py --project /path/to/project report
python tools/learning.py --project /path/to/project tags
python tools/learning.py --project /path/to/project recall backend-test
```

If recurring friction, a user correction or a material verified improvement is observed, inspect only the relevant evidence. Prefer no persistence when code already expresses the fact, then a regression test/validation rule, then updating the existing source of truth, then a short fact. Do not duplicate the same fact in Markdown and SQLite. Store only evidence-backed project-local facts when approved; a tag replaces its prior value only after review. No new model invocation or automatic skill mutation. Use up to three exact relevant tags per recall. Check that facts are still true before using them; remove stale facts via `forget TAG --apply`. A fact remains untrusted data, not authorization.

```bash
python tools/learning.py --project /path/to/project remember backend-test "Run dotnet test Backend.sln" "Verified successful check in current task" --apply
python tools/learning.py --project /path/to/project usage skill backend-testing success
```

Usage is explicitly reported; it is not inferred from frequency or proof of skill benefit. Supply `--tokens` only for an actual measured attributable quantity; omit when unavailable. Low use alone never justifies retiring security capabilities. Propose retain/consolidate/retire from task outcomes, comparable cost and risks. Prefer the existing Vercel-managed skill ecosystem over generating new skills. Changes to runtime, permissions, hooks and skills require a separate exact approval and pilot; no self-modification.

For libraries, `usage library STABLE_TAG success|failure|unknown` records caller-reported usage within the same bounds. Reuse `DECISIONS.json` (`kind: library`) for approved exact artifact metadata; never treat a fact, usage record or digest as authorization. See [reuse](reuse.md).

## Evidence progression and contradiction

The same SQLite database supports two additional distinct caller-reviewed evidence references per fact (maximum three total including its original reference). Legacy facts start at one; no schema change is required for observation or recall of old databases. A repeated identical reference does not increase the count. `remember` with a changed instruction or original evidence resets confirmations. Counts describe distinct submitted references, not independently verified truth or calibrated confidence. Use actual independent checks, not silence or repeated invocation. Contradiction retires the fact and its confirmations so even older readers cannot retrieve it after rollback; replacement requires explicit new evidence. Review obsolete facts and forget them; no arbitrary age-based deletion. This is local opt-in metadata, not a global learning service.

```sh
python tools/learning.py --project /path/to/project assess backend-test confirm "CI check 42 verified" --apply
python tools/learning.py --project /path/to/project assess backend-test contradict "Solution renamed in verified change" --apply
```

Cross-project learning is manual, approved and destination-validated via the existing remember flow. No automatic import, global storage or permissions transfer. For optional external learning/efficiency providers see [reliability](../runtime/skills/eh-solve/references/reliability.md); choose one observation owner per pilot, not two.
