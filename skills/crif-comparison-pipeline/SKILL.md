---
name: crif-comparison-pipeline
description: "Use when the CrifComparison Jenkins pipeline fails or has incorrect STEP_URL branch resolution, Artifactory comparison, CRIF findings, read-only behavior, report, or email; also use for legacy build logs involving PR or NVMGeneration stages."
argument-hint: "<jenkins_console_text_path> [--json]"
---

# CrifComparison Jenkins Pipeline

Everything needed to debug and extend the CRIF comparison pipeline in [ci-general](../../../../ci-general):
[SDK/CrifComparison.groovy](/home/sleonarx/ci-general/SDK/CrifComparison.groovy) and
[SDK/crif_compare.py](/home/sleonarx/ci-general/SDK/crif_compare.py).

## Current Behavior

The current pipeline resolves the repository, branch, and step from `STEP_URL`, compares CRIF contents with Artifactory in check-only mode, emails the findings, and archives the reports. It does not modify CRIF or `mini_crif` files, commit or push, create a PR, or run NVMGeneration. The comparison helper supports writes when called without `--check-only`, but the Jenkins pipeline always supplies that flag.

The branch named in `STEP_URL` is resolved against remote refs (the longest matching branch name wins) and is the branch cloned and checked. There is no special `main` handling or fallback to `main`. `SCM_BRANCH` selects the ci-general revision containing the pipeline and helper; it does not select the product branch.

## When to Use

- A `CrifComparison` Jenkins build is red or unexpectedly unstable.
- URL branch/step resolution is wrong.
- Artifactory listing or download authentication fails.
- A CRIF symlink is reported broken in a current check-only run.
- A legacy run fails to materialize a CRIF symlink or clear mini-CRIF folders safely.
- A current run unexpectedly modifies CRIF or `mini_crif` files, pushes, creates a PR, or starts NVMGeneration.
- A legacy build log includes PR creation or NVMGeneration stages and needs historical diagnosis.
- A parameter, email, report, retry, or comparison feature is being added.

## Usage / Procedure

### 1. Diagnose a Jenkins console log

Save `consoleText` locally, then run:

```bash
python3 <skill-dir>/scripts/diagnose_crif_pipeline_log.py <jenkins_console_text_path>
python3 <skill-dir>/scripts/diagnose_crif_pipeline_log.py <jenkins_console_text_path> --json
```

The parser reports stages, checked-out revision, build result, legacy NVMGeneration build numbers,
PR references, and known failure signatures. Current runs should have only Identify step and
Compare CRIFs stages. It does not infer success from stage names alone; pair it with
`crif-resolved.json`, `crif-report.json`, and the email report.

### 2. Read the current implementation first

Read these files together:

- [SDK/CrifComparison.groovy](/home/sleonarx/ci-general/SDK/CrifComparison.groovy): parameters, stages, resolved-branch checkout, check-only invocation, credentials, email, and report archival.
- [SDK/crif_compare.py](/home/sleonarx/ci-general/SDK/crif_compare.py): GitHub URL resolution, Artifactory discovery/download, decompressed CRIF comparison, and the optional mutating mode. The Jenkins pipeline uses `--check-only`.
- [tests/test_crif_compare.py](/home/sleonarx/ci-general/tests/test_crif_compare.py): Python behavior and compatibility coverage.
- [tests/test_crif_pipeline.groovy](/home/sleonarx/ci-general/tests/test_crif_pipeline.groovy): pipeline stages and report formatting.
- [tests/test_crif_pipeline_flow.groovy](/home/sleonarx/ci-general/tests/test_crif_pipeline_flow.groovy): clean/error/update email flow, branch handling, and absence of pushes or downstream builds.

For archived logs from older pipeline revisions, distinguish legacy PR/NVMGeneration stages from the current check-only flow. Do not treat `NVMGeneration.groovy` as owned by CrifComparison.

### 3. Reproduce locally before patching

```bash
cd /home/sleonarx/ci-general
python3 tests/test_crif_compare.py
java -cp /tmp/copilot-groovy-all-2.4.21.jar groovy.ui.GroovyMain tests/test_crif_pipeline.groovy
java -cp /tmp/copilot-groovy-all-2.4.21.jar groovy.ui.GroovyMain tests/test_crif_pipeline_flow.groovy
```

For a real Python 3.6 runtime, use the project-compatible interpreter if available. The helper must remain runnable by the agent's older Python because Jenkins previously failed on `capture_output`, `is_relative_to`, and `dirs_exist_ok`.

### 4. Verify the boundary before changing code

- **Jenkins parameter boundary:** `SCM_BRANCH` selects the ci-general revision, not the product step branch.
- **GitHub URL boundary:** the URL branch is resolved against real remote refs; the longest matching branch wins and the remainder is the product step path. Clone and check that branch as-is; do not fall back to `main` or create a work branch.
- **Artifactory boundary:** `ARTIFACTORY_URL` must lead to a release whose `Osal2Csv` tree is readable. Use `sdk_sie` credentials on this Jenkins controller.
- **Product repo boundary:** only `FLASH_s/crifs` and `FS_s/crifs` are compared, and `mini_crif` is excluded from CRIF matching.
- **Check-only boundary:** differences are findings only. The pipeline passes `--check-only`, so it does not write CRIFs, clear `mini_crif`, or materialize symlinks for writing.
- **Git/PR/NVM boundary:** the current pipeline only clones and reads the product branch. It does not commit, push, create a PR, or call NVMGeneration.

## Feature Change Checklist

1. Add a failing test for the new behavior.
2. Patch only the owning boundary: Python helper or one Groovy stage.
3. Run Python tests, Groovy flow tests, and a syntax/diagnostic check.
4. If testing a pipeline change in Jenkins, set `SCM_BRANCH` to the revision containing that change.
5. Rebuild with the same `SCM_BRANCH`, `ARTIFACTORY_URL`, and `STEP_URL`.
6. Inspect `crif-resolved.json`, `crif-report.json`, the email, and the resolved product branch. Do not expect a PR or NVMGeneration build.

## Reference Files

- [references/architecture.md](./references/architecture.md): parameters and stage-by-stage data flow.
- [references/known-issues.md](./references/known-issues.md): observed failures and root-cause fixes.
