# CRIF Comparison Pipeline Architecture

## Inputs

- `SCM_BRANCH`: ci-general branch containing the Jenkinsfile/helper; default `SyDK_tools`.
- `ARTIFACTORY_URL`: HTTPS Intel DevTools HW release URL containing `Osal2Csv`.
- `STEP_URL`: Intel Innersource GitHub tree URL containing branch and step path.

## Jenkins stages

1. **Checkout SCM** is governed by the Jenkins job's branch specifier `${SCM_BRANCH}` and loads `SDK/CrifComparison.groovy`.
2. **Identify step** resolves `STEP_URL` to `repo`, remote `branch`, and repository-relative `step`, then clones the resolved branch as-is. The longest matching remote branch name wins; there is no special handling or fallback for `main`.
3. **Compare CRIFs** authenticates to Artifactory, lists and decompresses CRIFs, compares contents using `--check-only`, and writes findings to `crif-report.json`. Differences do not modify the checkout.
4. **Post** sends the email and archives the resolved/report JSON.

The current flow does not clear `mini_crif`, materialize links for writes, commit, push, create a PR, or start NVMGeneration. The Python helper retains a mutating mode for callers that omit `--check-only`, but this Jenkins pipeline always enables check-only mode.

## CRIF matching

Every local `.csv.bz2` under `FLASH_s/crifs` or `FS_s/crifs`, excluding `mini_crif`, is matched against the Artifactory Osal2Csv index. Decompressed bytes are compared, not archive bytes.

Special cases:

- `hif_nocss.csv.bz2` maps to `hif-nocss/hif/hif.csv.bz2`.
- Duplicate names prefer canonical `<name>/<name>/<name>.csv.bz2` paths.
- Broken symlinks are findings and are not auto-fixed.
- Symlinked directories and files are read for comparison; check-only mode does not materialize them or modify their targets.
- `mini_crif` directories are excluded from matching and are left unchanged.

## Output contract

`crif-resolved.json`:

- `repo`
- `branch`
- `step`

On failure it may contain `fatal`, `errors`, and `messages`.

`crif-report.json`:

- `messages[]`
- `updates` number
- `errors` number
- optional `fatal`
