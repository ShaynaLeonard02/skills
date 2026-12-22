---
name: crif-comparison-pipeline
description: "Use when the CrifComparison Jenkins pipeline fails, needs a feature, or has wrong PR, Artifactory, symlink, mini_CRIF, or NVMGeneration behavior."
argument-hint: "<jenkins_console_text_path> [--json]"
---

# CrifComparison Jenkins Pipeline

Everything needed to debug and extend the CRIF comparison pipeline in [ci-general](../../../../ci-general):
[SDK/CrifComparison.groovy](/home/sleonarx/ci-general/SDK/CrifComparison.groovy) and
[SDK/crif_compare.py](/home/sleonarx/ci-general/SDK/crif_compare.py).

## When to Use

- A `CrifComparison` Jenkins build is red or unexpectedly unstable.
- URL branch/step resolution is wrong.
- Artifactory listing or download authentication fails.
- A CRIF symlink is reported broken or is not materialized safely.
- Mini-CRIF folders are not emptied or are left dangling.
- A PR is missing, duplicated, pushed to the wrong branch, or cannot be looked up.
- NVMGeneration receives wrong `BRANCH`, `REPO_NAME`, or `PR_ID` values.
- A parameter, email, report, retry, or comparison feature is being added.

## Usage / Procedure

### 1. Diagnose a Jenkins console log

Save `consoleText` locally, then run:

```bash
python3 <skill-dir>/scripts/diagnose_crif_pipeline_log.py <jenkins_console_text_path>
python3 <skill-dir>/scripts/diagnose_crif_pipeline_log.py <jenkins_console_text_path> --json
```

The parser reports stages, checked-out revision, build result, NVMGeneration build number,
PR references, and known failure signatures. It does not infer success from stage names alone;
pair it with `crif-resolved.json` and `crif-report.json` artifacts.

### 2. Read the current implementation first

Read these files together:

- [SDK/CrifComparison.groovy](/home/sleonarx/ci-general/SDK/CrifComparison.groovy): parameters, stages, Jenkins credentials, PR API calls, downstream build, email.
- [SDK/crif_compare.py](/home/sleonarx/ci-general/SDK/crif_compare.py): GitHub URL resolution, Artifactory discovery/download, decompressed CRIF comparison, symlinks, and mini-CRIF cleanup.
- [tests/test_crif_compare.py](/home/sleonarx/ci-general/tests/test_crif_compare.py): Python behavior and compatibility coverage.
- [tests/test_crif_pipeline.groovy](/home/sleonarx/ci-general/tests/test_crif_pipeline.groovy): downstream parameters and report formatting.
- [tests/test_crif_pipeline_flow.groovy](/home/sleonarx/ci-general/tests/test_crif_pipeline_flow.groovy): clean/error/update/NVM-failure stage routing.

Do not treat `NVMGeneration.groovy` as owned by this pipeline. It is the downstream integration contract.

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
- **GitHub URL boundary:** the URL branch is resolved against real remote refs; the longest matching branch wins and the remainder is the product step path.
- **Artifactory boundary:** `ARTIFACTORY_URL` must lead to a release whose `Osal2Csv` tree is readable. Use `sdk_sie` credentials on this Jenkins controller.
- **Product repo boundary:** only `FLASH_s/crifs` and `FS_s/crifs` are compared, and `mini_crif` is excluded from CRIF matching.
- **Update boundary:** mini-CRIFs are cleared only when at least one real CRIF update occurs. Error-only runs do not commit or call NVMGeneration.
- **Git boundary:** materialize a directory symlink before writing a CRIF; never modify its shared target.
- **PR boundary:** a push branch is `comparing-crifs-<build>` only for a URL whose resolved branch is `main`; otherwise the URL branch remains the work branch.
- **NVM boundary:** pass `BRANCH`, `REPO_NAME`, and `PR_ID` exactly and wait for the downstream result.

## Feature Change Checklist

1. Add a failing test for the new behavior.
2. Patch only the owning boundary: Python helper or one Groovy stage.
3. Run Python tests, Groovy flow tests, and a syntax/diagnostic check.
4. Commit to `dev/sleonarx/crifs` and push before rebuilding Jenkins if Jenkins branch is not yet updated.
5. Rebuild with the same `SCM_BRANCH`, `ARTIFACTORY_URL`, and `STEP_URL`.
6. Inspect `crif-resolved.json`, `crif-report.json`, PR, NVMGeneration build, and email before declaring the run fixed.

## Reference Files

- [references/architecture.md](./references/architecture.md): parameters and stage-by-stage data flow.
- [references/known-issues.md](./references/known-issues.md): observed failures and root-cause fixes.
