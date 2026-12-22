# CRIF Comparison Pipeline Known Issues

## Build #1: older Python APIs

**Symptom:** `__init__() got an unexpected keyword argument 'capture_output'` while resolving the step URL.

**Root cause:** the Jenkins agent used an older Python than the helper assumed.

**Fix:** replace `capture_output`, `text`, `is_relative_to`, and `dirs_exist_ok` usage with Python 3.6-compatible patterns. Verified with a standalone Python 3.6.15 interpreter.

## Build #2: wrong Artifactory credential ID

**Symptom:** `Could not find credentials entry with ID 'sys_sysfw2_win_cred'`.

**Root cause:** the pipeline used an ID declared in the shared source but absent from this Jenkins controller.

**Fix:** use the controller credential `sdk_sie` for Artifactory username/password binding.

## Legacy Build #3: GitHub lookup proxy failure

**Symptom:** GitHub lookup emitted `curl -x null`, then `script returned exit code 5` after the CRIF branch was pushed.

**Root cause:** the shared `github.groovy` helper had no proxy value in this pipeline environment.

**Historical fix:** older revisions used direct credential-bound curl calls with `--proxy http://proxy-dmz.intel.com:912` for PR lookup and creation. The current pipeline has no PR lookup or creation stage; this signature only applies to older SCM revisions.

## Current branch and check-only behavior

- The branch in `STEP_URL` is resolved against actual remote refs; the longest matching branch name is used and the remaining path is the product step.
- The resolved branch is cloned and checked as-is. There is no special `main` handling or fallback branch.
- Differences are reported only. The Jenkins invocation uses `--check-only`, so CRIF files and `mini_crif` directories are not modified.
- The current pipeline does not commit, push, create a PR, or run NVMGeneration.
- The Jenkins `SCM_BRANCH` parameter controls which ci-general branch supplies the Jenkinsfile/helper; it does not choose the product step branch.

## Legacy log distinction

- Logs from older pipeline revisions may contain `Create PR`, `Run NVMGeneration`, push failures, and `comparing-crifs-<build>` branches. Treat those as legacy behavior; they are not part of the current flow.
- Current comparison mismatches appear in `crif-report.json` and the email without changing checkout files.
- Fatal URL/comparison failures are reported by email; the pipeline's `post always` block archives the reports when available.
