# CRIF Comparison Pipeline Known Issues

## Build #1: older Python APIs

**Symptom:** `__init__() got an unexpected keyword argument 'capture_output'` while resolving the step URL.

**Root cause:** the Jenkins agent used an older Python than the helper assumed.

**Fix:** replace `capture_output`, `text`, `is_relative_to`, and `dirs_exist_ok` usage with Python 3.6-compatible patterns. Verified with a standalone Python 3.6.15 interpreter.

## Build #2: wrong Artifactory credential ID

**Symptom:** `Could not find credentials entry with ID 'sys_sysfw2_win_cred'`.

**Root cause:** the pipeline used an ID declared in the shared source but absent from this Jenkins controller.

**Fix:** use the controller credential `sdk_sie` for Artifactory username/password binding.

## Build #3: GitHub lookup proxy failure

**Symptom:** GitHub lookup emitted `curl -x null`, then `script returned exit code 5` after the CRIF branch was pushed.

**Root cause:** the shared `github.groovy` helper had no proxy value in this pipeline environment.

**Fix:** use direct credential-bound curl calls with `--proxy http://proxy-dmz.intel.com:912` for PR lookup and creation. Avoid interpolating the token into Groovy string expressions.

## GitHub branch behavior

- A URL on `main` uses `comparing-crifs-<build number>`.
- Any other URL branch is kept as the work branch.
- The Jenkins `SCM_BRANCH` parameter controls which ci-general branch supplies the Jenkinsfile/helper; it does not choose the product step branch.

## Diagnostic distinction

- Error-only: no commit, no PR, no NVMGeneration.
- Updates plus errors: commit/PR/NVMGeneration may proceed, with findings preserved in the email.
- Fatal comparison failure: no PR/NVM handoff; report is archived and the build fails.
