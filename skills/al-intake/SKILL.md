---
name: al-intake
description: 'Use when asked to intake supplied Autoload (AL) CSV files into a step or its revisions, validate AL changes or the last N commits, regenerate a mini_crif, or copy/sync validated ALs to another environment.'
argument-hint: "<al_file>... | --git-changed <repo_root> [--since <git-rev>]"
---

# AL Intake (validate + optionally propagate Autoloads)

An "intake" is the two-stage process used whenever Autoload (AL) `*.csv` / `*.nvm.csv` files
change in an `nvm-generator-config-*` repo:

1. **Validate** every changed AL against its CRIF with `validate_auto_load.py`, after erasing the
   AL's cached `mini_crif` so it is regenerated fresh (a stale mini_crif can mask real problems).
2. **Optionally propagate** the validated ALs (and their regenerated mini_crifs) from an
   emulation-style environment tree into its simulation counterpart — **only after explicitly
   asking the user, in that conversation, which destination path and which method (copy vs
   symlink) to use.** Never assume this from a prior intake, a README convention, or what the
   destination currently looks like — those can *inform* the question, but the user must confirm
   it every time before anything is written.

## When to Use

- "do an AL intake for `<repo>`"
- "intake these ALs into `<step>`" (including `R28_R29_hybrid` and its revisions)
- "validate the AL changes I just made / the last N commits"
- "run AL validation on these files: ..." (mirrors a VS Code `"AL validation"` debugpy launch
  config that calls `validate_auto_load.py -c <crif> -al <al_file>`)
- "erase the mini_crif and re-validate `<al_file>`"
- "copy the new ALs to simulation/simics" / "sync these autoloads to the SIMICS environment"

## Step 0 — Place supplied ALs into a step

Use this step when the user supplies AL files and asks to intake them into a particular step.
It is not needed when they only ask to validate files already in place. Resolve the repository
and step from the request and nearby paths; ask if the repository or step is ambiguous.

1. If the requested step is `R28_R29_hybrid`, attempt all six sibling revisions:
   `R28_R29_hybrid`, `R28_R29_hybrid_1.1`, `R28v3_R29`, `R28v5_R29v2`, `R28v6`, and `R28v7`.
   Every time, explicitly ask whether to update `R28`, `R29`, both, or neither as well; only
   include the additional steps the user confirms. Report missing revisions rather than creating
   them or silently skipping them.
2. For each supplied AL and each selected revision, search that revision's `ALs` trees for the
   exact basename, including symlinks. Use an existing unique match as the destination, preserving
   its relative IP/subdirectory path. Do not select a destination based only on a partial name.
   If there is no match, multiple matches, or a symlinked parent directory would redirect the
   write into another step, ask the user to identify the exact destination; do not guess. Continue
   with other unambiguous destinations and report anything unresolved.
3. Before replacing anything, retain each destination's old AL header for rename comparison, and
   check for unrelated local changes; do not overwrite existing user changes without permission.
   Copy the supplied content to the destination as a regular file. If the destination is a
   symlink, remove the link itself first, never write through it or modify its target. Handle
   dangling links too. A destination symlink that resolves to the source must still be replaced;
   if the source path itself is that link, preserve its contents before removing it. Leave an
   already-regular destination alone only when it is the source itself. Verify the resulting
   destination is a regular file and has the supplied content.
4. Validate every placed AL against its own revision's CRIF in Step 1, then run Step 1b on the
   placed paths. Use a separate `--log-dir` for each revision or AL to prevent identical basenames
   from overwriting one another's logs. Do not propagate failed or unvalidated ALs.
5. Step 1b's Git comparison cannot read an old AL header when the tracked destination was a
   symlink: `git show` returns the link text, not the target CSV. For each such destination,
   compare the saved old header to the new header and check affected `source_csv_col` references
   manually as well; if the old header is unavailable, report the comparison as unverified. Never
   report no renames solely because the script skipped that baseline.
   Apply the same user-confirmation rules for any meta_data changes.

Placement into the requested step is distinct from optional propagation in Step 2. The latter
still requires the user to confirm the exact destination and copy or symlink method each time.

## Step 1 — Validate

Resolution rules baked into [al_intake_common.py](./scripts/al_intake_common.py) (see it for the
exact logic):

- **Environment root**: an AL at `.../<env_root>/ALs/<IP>/<file>.csv` has its CRIFs at
  `<env_root>/crifs/*.bz2` and its mini_crif cache at `<env_root>/crifs/mini_crif/`.
- **mini_crif filename**: the AL's basename with only its final `.csv` replaced by
  `_mini_crif.bz2` — e.g. `ecq_init.nvm.csv` → `ecq_init.nvm_mini_crif.bz2`,
  `lantx_default.csv` → `lantx_default_mini_crif.bz2`. Always erase this before validating; the
  validator regenerates it.
- **CRIF resolution**: read the AL's first data row's `BlockName` (e.g. `ecq_top_map/...`), take
  the root before the first `/`, and match it to a `crifs/*.bz2` file — first via a known-alias
  table, then via a decompressed content scan as a fallback (never guess from the AL filename
  alone; `secure_autoloads/*_secure_init.nvm.csv` files don't encode the IP in their own name).
- **validate_auto_load.py location**: default search order is
  `/home/sleonarx/nvm-gen/NVMGenerator/validate_auto_load.py`, then the `ggl`/`row` project
  clones' `.../nvm-generator/NVMGenerator/validate_auto_load.py`. Override with `--validator` or
  `$NVM_VALIDATOR` if none of those exist in this environment.
- **PYTHONPATH**: defaults to `/home/sleonarx/.local/lib/python3.12/site-packages` (matches every
  observed `"AL validation"` launch config); override with `--pythonpath` if needed.
- **Pass/fail is judged from the validator's own output**, never just its exit code: look for
  `Validation of '<al>' succeeded!!!`. High-volume warnings like
  `has invalid AUTO_LOAD_EXT value` and the "only relevant in the case where there is only ONE
  autoload... missing: Register '<lockout-bit reg>'" note (when a separate `secure_autoloads` AL
  owns that register) are **expected noise**, not failures — the script filters them from the
  printed tail but keeps them in the full per-AL log for inspection.
- **Some CRIFs are large** (e.g. `lanpe.csv.bz2` ~8 MB compressed) and a single validation run can
  legitimately take up to ~10 minutes on first touch. The script streams output live and uses a
  generous default `--timeout` (1800s) — don't assume a long-running validation has hung; check
  the per-AL log / stdout for growing output before killing it.

```bash
# Explicit AL file(s)
python3 <skill-dir>/scripts/validate_als.py <al_file> [<al_file> ...]

# Every AL changed in the working tree of a repo
python3 <skill-dir>/scripts/validate_als.py --git-changed <repo_root>

# Every AL changed across the last N commits (or any git revspec vs HEAD)
python3 <skill-dir>/scripts/validate_als.py --git-changed <repo_root> --since HEAD~2

# Force a specific CRIF (skip auto-resolution) - only for a single AL file
python3 <skill-dir>/scripts/validate_als.py <al_file> --crif <path/to/crif.csv.bz2>
```

Report back a `PASS`/`FAIL` line per AL file (the script already prints this table) plus the
overall `N/M passed`. If anything failed, open its log under `--log-dir` (default
`/tmp/al_intake_logs/<al_basename>.log`) before concluding — don't guess at the cause.

## Step 1b — Detect renamed option names and offer to update meta_data

An AL's *option names* are the per-option column headers on its `BlockName,RegisterName,...`
row (e.g. `lantxhspm_HostEP.EthMode_NtwkArb_HostEP_1_EthQoS_ptc_PaTCa_MGV800`). The repo's
`networking.ipu.anvm/meta_data/super_features/**/options/*.json` files reference them through
`"source_csv_col"`, so a renamed column silently breaks the option unless meta_data is updated too.

**Always run this after a passing validation** (it is read-only without `--apply`):

```bash
python3 <skill-dir>/scripts/check_option_renames.py --git-changed <repo_root> [--since HEAD~2]
# or explicit files:  check_option_renames.py <al_file> [<al_file> ...]
```

It compares each changed AL's header against the base revision (`HEAD`, or `--since REV`), pairs
renamed columns by position (only when the column count is unchanged), and lists every
`source_csv_col` under `<repo_root>/networking.ipu.anvm/meta_data/super_features` (override with
`--meta-dir`) that still uses an old name. Exit code 2 = stale references / unpaired removed
columns found; 0 = nothing to do.

Procedure:

1. If the script reports **no renames**, say so in the report and continue.
2. If it reports renames **and** stale meta_data references, show the user the old → new list and
   the meta_data files affected, then **ask (ask_user) whether to update meta_data**. Never pass
   `--apply` without that confirmation, in this conversation.
3. On confirmation re-run the same command with `--apply` (rewrites only the exact quoted
   `"<old>"` → `"<new>"` strings), then re-run it without `--apply` to confirm it reports nothing
   left. Review `git diff` of the meta_data dir.
4. If renamed columns exist but nothing in meta_data references them, report that and don't edit.
5. **Unpaired removed columns** (column count changed, or columns were added/removed rather than
   renamed) can't be mapped automatically — list them for the user and fix meta_data manually
   (add/remove options) only as they direct.
6. Only `source_csv_col` follows the AL column; the option *name* (`"name"`, e.g. `mgv`) and the
   feature JSON `"options"` lists stay as they are unless the user explicitly asks to rename the
   option itself (precedent: `pcie_hif_fw/options/mgv.json` has `source_csv_col: "FNIC"`).
7. The same AL in several steppings (EMULATION `R<N>` / SIMICS `vp<N>`) yields one shared rename
   map; meta_data points at `latest` paths, so renames in older steppings you did not touch are
   not reflected. No commit is performed.

## Step 2 — Propagate to another environment (requires user confirmation, every time)

**Hard rule: never invoke [copy_als_to_destination.py](./scripts/copy_als_to_destination.py) with
`--yes` until you have explicitly asked the user, in the current conversation, both (a) the exact
destination root path and (b) copy vs symlink — even if a previous intake in this same repo used
a particular answer, and even after inspecting the destination to see what convention it already
follows.** Inspecting the destination (e.g. "are the existing files there symlinks or regular
files?") is good practice to *inform* the question you ask, but it is not a substitute for asking.

Procedure:

1. Identify the candidate destination from context (sibling `*_SIMICS_A0/vp<N>` or
   `*_EMULATION_A0/R<N>` directory next to the source tree) but do **not** act on it yet.
2. Ask the user to confirm (or override) the destination root, and ask whether to copy or
   symlink. Optionally show them what the destination currently uses today (inspect for existing
   symlinks vs regular files there) as context for their decision.
3. Run a dry-run first (default behavior — omitting `--yes` only prints the plan, writes
   nothing) so you and the user can see exactly what would happen:

```bash
python3 <skill-dir>/scripts/copy_als_to_destination.py \
    --src-root  <env_root>/FLASH_s \
    --dest-root <other_env_root>/FLASH_s \
    --mode copy \
    --git-changed <repo_root> --since HEAD~2
```

4. Only after the user confirms, re-run the identical command with `--yes` appended to actually
   write the files:

```bash
python3 <skill-dir>/scripts/copy_als_to_destination.py \
    --src-root  <env_root>/FLASH_s \
    --dest-root <other_env_root>/FLASH_s \
    --mode copy --yes \
    --git-changed <repo_root> --since HEAD~2
```

   For symlinks use `--mode symlink` (add `--relative-symlink` if the user wants a relative link
   instead of absolute).
5. In `copy` mode the script preserves each destination file's pre-existing permission bits (some
   ALs in `SIMICS`/`SIMS` trees are `755`) and verifies every copy byte-for-byte with `filecmp`.
6. Report the final `N/M files applied successfully` summary and remind the user that **no
   commit is performed** — they should review `git status` in the destination repo themselves.

## Extending

- Meta_data layout different in another repo (e.g. `mev`)? Pass `--meta-dir` to
  [check_option_renames.py](./scripts/check_option_renames.py).

- New alias needed for `resolve_crif()`? Add it to `KNOWN_CRIF_ALIASES` in
  [al_intake_common.py](./scripts/al_intake_common.py) — the content-scan fallback means an
  incomplete alias table degrades gracefully rather than mis-resolving.
- New environment (e.g. a repo where `validate_auto_load.py` lives somewhere else)? Add it to
  `DEFAULT_VALIDATOR_CANDIDATES` in [validate_als.py](./scripts/validate_als.py), or just pass
  `--validator`.
