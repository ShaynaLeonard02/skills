# Skills

This is the master library of every skill I've built. Each skill lives in its own folder here,
following the same layout the assistant expects for a project skill:

```
skills/<skill-name>/
├── SKILL.md        # required — frontmatter (name, description, argument-hint) + "When to Use"
│                    # + "Usage / Procedure" (how to invoke it) + any deeper reference docs
└── scripts/         # optional — the actual implementation the SKILL.md procedure calls into
```

**Rule: every skill's `SKILL.md` must have a "When to Use" section and a "Usage / Procedure"
section with copy-pasteable invocation examples.** That's the "how to use it" requirement — kept
inside the skill itself (not a separate doc) so it can never drift out of sync with the skill.

## Index

| Skill | Description | Invoke example |
|---|---|---|
| [csr-checks](./csr-checks/SKILL.md) | Address sanity checks on CNIC register definition files (overlaps, out-of-range, intra-IP conflicts) | `python3 <skill-dir>/scripts/check_addr_conflicts.py` |
| [extract-csr-access](./extract-csr-access/SKILL.md) | Extract fully RO / WO / sensitive registers from MMG AL register CSVs | `python3 <skill-dir>/scripts/extract_ro_registers.py` |
| [generate-hifmc-als](./generate-hifmc-als/SKILL.md) | Generate HIF-MC autoload CSVs via `hifmc_db.py` and copy them into mmg / mmg-800 / cnic | `python3 <skill-dir>/scripts/generate_hifmc_als.py <target_repo_path>` |
| [al-intake](./al-intake/SKILL.md) | Validate AL/NVM CSV changes against their CRIF (erase+regen mini_crif) and, only after user confirms path+method, propagate to another environment | `python3 <skill-dir>/scripts/validate_als.py --git-changed <repo_root> --since HEAD~2` |
| [create-step](./create-step/SKILL.md) | Create a new stepping/environment directory (EMULATION/R<N>, SIMICS/vp<N>, or a hybrid step mixing two steppings) for mmg-800 / mmg / mev / cnic | `python3 <skill-dir>/scripts/build_step.py --base-root <dir> --dest-root <dir> --mode copy\|symlink` |
| [align-step-to-manifest](./align-step-to-manifest/SKILL.md) | Align an existing MMG800 step's ALs to manifest-pinned IP revisions and audit CRIF/SIMICS symlinks | `/align-step-to-manifest <config-repo> <emulation-step> <manifest.xml>` |
| [nvmgeneration-pipeline](./nvmgeneration-pipeline/SKILL.md) | Explain/debug the NVMGeneration.groovy Jenkins pipeline (PR-bundle checker-status logic); log forensics + known-bug history | `python3 <skill-dir>/scripts/diagnose_pipeline_log.py <jenkins_console_log>` |
| [crif-comparison-pipeline](./crif-comparison-pipeline/SKILL.md) | Debug/fix/extend the CrifComparison Jenkins pipeline (STEP_URL branch resolution, read-only CRIF comparison, reports/email, legacy PR/NVMGeneration logs) | `python3 <skill-dir>/scripts/diagnose_crif_pipeline_log.py <jenkins_console_text>` |
| [caching-pipeline](./caching-pipeline/SKILL.md) | Explain/debug/fix the nightly CachingPipeline.groovy Jenkins job (MMG800/CNIC step caching, generate/generate_anvm, squash+PR); log forensics + known-issue history | `python3 <skill-dir>/scripts/diagnose_caching_log.py <jenkins_console_log>` |
| [al-validation-pipeline](./al-validation-pipeline/SKILL.md) | Explain/debug/fix the al_validation.groovy Jenkins job (OSAL/AUTO_LOAD resolution, mini_crif erase, validate_auto_load.py run, log.txt/email result); log forensics + architecture/quirks reference | `python3 <skill-dir>/scripts/diagnose_al_validation_log.py <jenkins_console_log>` |
| [compare-drop-to-github-pipeline](./compare-drop-to-github-pipeline/SKILL.md) | Explain/debug/fix the compare_drop_to_github.groovy Jenkins job (clones sdk-tools, runs compare_drops2github.py to diff an IP drop against GitHub + an optional Artifactory release); log forensics + CSV schema + known-bug reference | `python3 <skill-dir>/scripts/diagnose_compare_drop_log.py <jenkins_console_log>` |
| [reset-nvm-cache](./reset-nvm-cache/SKILL.md) | Clear both root-level NVM hash caches and create a local commit without including unrelated staged changes | `/reset-nvm-cache <target_repo_path>` |
| [update-nvm-generator-utils](./update-nvm-generator-utils/SKILL.md) | Clone or refresh nvm-team-utils and sync its working tree into an explicitly selected NVM Generator repo | `/update-nvm-generator-utils <nvm_generator_repo_path>` |

## Installing a skill into a repo

This library repo is a **source of truth**, not itself a place the assistant auto-discovers
skills from. To make a skill invocable in a given project, it needs to exist under that project's
`.github/skills/<name>/`. Use the installer from the repo root:

```bash
./install.sh <skill-name> <target-repo-path> [--copy]
```

- Default: creates a **symlink** `<target-repo>/.github/skills/<skill-name>` → this repo's copy,
  so edits here are picked up everywhere instantly (recommended while iterating on a skill).
- `--copy`: copies the folder instead of symlinking (use this if the target repo needs a
  self-contained, version-pinned snapshot — e.g. before a release/tag).

## Adding a new skill

1. `mkdir -p skills/<new-skill-name>/scripts`
2. Write `SKILL.md` with YAML frontmatter (`name`, `description`, `argument-hint`), a
   "When to Use" section, and a "Usage / Procedure" section with real invocation examples.
3. Put any supporting scripts under `scripts/`.
4. Add a row to the Index table above.
5. Install it into whichever repo(s) need it: `./install.sh <new-skill-name> <target-repo>`.
