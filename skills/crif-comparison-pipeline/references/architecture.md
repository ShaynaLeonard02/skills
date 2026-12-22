# CRIF Comparison Pipeline Architecture

## Inputs

- `SCM_BRANCH`: ci-general branch containing the Jenkinsfile/helper; default `SyDK_tools`.
- `ARTIFACTORY_URL`: HTTPS Intel DevTools HW release URL containing `Osal2Csv`.
- `STEP_URL`: Intel Innersource GitHub tree URL containing branch and step path.

## Jenkins stages

1. **Checkout SCM** is governed by the Jenkins job's branch specifier `${SCM_BRANCH}` and loads `SDK/CrifComparison.groovy`.
2. **Identify step** resolves the GitHub URL to `repo`, remote `branch`, and repository-relative `step`, clones the product repo, and creates `comparing-crifs-<build>` for `main` branches.
3. **Compare CRIFs** authenticates to Artifactory, lists/decompresses CRIFs, updates differing files, and writes `crif-report.json`.
4. **Create PR** is conditional on at least one real CRIF update. It clears mini-CRIF folders, stages/commits the step, pushes the work branch, and creates/reuses a PR against `main`.
5. **Run NVMGeneration** is conditional on PR ID and calls `/SDK/NVMGeneration` with `BRANCH`, `REPO_NAME`, and `PR_ID`.
6. **Post** sends the email and archives the resolved/report JSON.

## CRIF matching

Every local `.csv.bz2` under `FLASH_s/crifs` or `FS_s/crifs`, excluding `mini_crif`, is matched against the Artifactory Osal2Csv index. Decompressed bytes are compared, not archive bytes.

Special cases:

- `hif_nocss.csv.bz2` maps to `hif-nocss/hif/hif.csv.bz2`.
- Duplicate names prefer canonical `<name>/<name>/<name>.csv.bz2` paths.
- Broken symlinks are findings and are not auto-fixed unless the CRIF target is resolved successfully.
- Directory/file symlinks are materialized inside the product checkout before writing; their original targets are not modified.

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
