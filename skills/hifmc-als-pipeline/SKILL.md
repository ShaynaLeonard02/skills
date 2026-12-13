---
name: hifmc-als-pipeline
description: 'Explain, debug, fix, and extend the Azure DevOps HIFMC autoload pipeline in Tools/run_generate_hifmc_als.yml and its generate_hifmc_als.yml template. Use when asked to analyze a failed build/log, fix template parameters or topology handling, change source branches/repos, add a topology/output, alter artifact or email behavior, or improve failure detection.'
argument-hint: "<azure_build_log_or_build_url> | a question or requested change to the HIFMC AL pipeline"
---

# HIFMC AL Pipeline — Debug & Change Guide

This skill covers the Azure DevOps pipeline wrapper `Tools/run_generate_hifmc_als.yml` and the
template it includes, `Tools/generate_hifmc_als.yml`. The wrapper selects the agent pool and variable
group and invokes the template; the template clones the HIFMC source, generates topology outputs,
and publishes the `hifmc_output` artifact. This is separate from `Tools/GenerateHIFMC.yml`, which
validates HIF/HIF-NOCSS register-description ALs against OSALs and runs `generate_hifmc.py`.

## When to Use

- A run fails, hangs, publishes an empty or unexpected `hifmc_output`, or sends an incorrect email.
- The pipeline cannot resolve its template parameters, branch, token, or Python environment.
- HIFMC output is missing, comes from the wrong repository/branch/topology, or has unexpected names.
- You want to add a supported repo/topology or change clone, generation, artifact, or notification behavior.
- You want a review of a proposed change to either YAML file.

## Usage / Procedure

Examples:

```text
Use the hifmc-als-pipeline skill to diagnose this run: <Azure build URL or downloaded log path>
Use the hifmc-als-pipeline skill to add topology XYZ to Tools/generate_hifmc_als.yml
Use the hifmc-als-pipeline skill to review the wrapper/template parameter wiring
```

### 1. Identify which pipeline file and failure phase

Read the live wrapper and included template before diagnosing or editing. Separate template/YAML
compile errors from runtime failures:

1. Template expansion or queue-time errors: compare wrapper `template.parameters` with the
   template's declared `parameters` first.
2. Clone and checkout errors: check the selected source repo, branch, credential masking, network,
   and whether a previous checkout directory is interfering.
3. Generator errors: identify the topology and `hifmc_db.py` invocation, then inspect the full
   error output above the first nonzero return.
4. Artifact or notification errors: follow the `output` and `failureDetected` pipeline variables
   through the task logging commands and task conditions.

Use the Azure build log as evidence. Do not infer success from a green artifact task if generation
errors were logged earlier. Do not expose tokens or credential-bearing clone URLs in reports.

### 2. Understand the current topology flow

The template currently maps `repoName` as follows:

| `repoName` | Local topology | Output folder | Source repository | Additional generation |
|---|---|---|---|---|
| `MMG` | `mmg` | `output_mmg` | `networking.ipu.firmware` (`ucode/hif-shared/hifmc_db`) | Renames `*_mmg*.csv` outputs when present; otherwise intends to use `output` |
| `CNIC` | `bts` | `output_bts` | `firmware.ethernet.imc-fw-row` (`hif-shared/hifmc_db`) | Also generates `row` and `fnic`, then places their CSVs in subfolders under `output_bts` |
| `LWC` | `lwc` | `output_lwc` | `firmware.ethernet.imc-fw-row` (`hif-shared/hifmc_db`) | No additional topology |

Each topology runs `hifmc_db.py` with autoload, header, and memory-buffer generation options. The
template publishes the selected output directory as artifact `hifmc_output`; a failure email is
conditioned on job/task failure or the `failureDetected` pipeline variable.

### 3. Check current wiring and likely failure points

The checked-in wrapper/template pair has a parameter mismatch worth checking first:

- The template declares `repoName` and `branch`.
- The wrapper passes `token`, `venv_path`, `Build.Repository.LocalPath`, and `repoName`, but does
  not pass `branch`.
- The template reads `branch` as a template parameter and reads `token` and `venv_path` as pipeline
  variables. Confirm Azure's template parameter validation and variable-group setup for the actual
  run before changing either side. Keep the contract explicit: declare parameters that are passed,
  pass all required parameters, and avoid passing unused values.

Also inspect these code paths when the symptom points there:

- **MMG output selection:** `handle_mmg_csv` writes an `output` pipeline variable, but the script
  later unconditionally writes `output` again using `OUTPUT_DIR`. Verify which value wins and
  whether the published directory contains the intended files.
- **Failure propagation:** the task has `continueOnError: true`; generator failures assign a
  shell-local `failureDetected=1`, while later task conditions read a pipeline variable. Check
  whether a `##vso[task.setvariable ...]` command actually propagates the failure before relying on
  the artifact/email conditions.
- **Timeout handling:** `generate_hifmc.py` in this template is invoked under `timeout` with `|| true`.
  A timeout or nonzero exit can therefore be masked unless output validation catches it. Verify the
  generated files and exit-status handling before treating the run as successful.
- **Checkout state:** the script removes the local `hifmc` directory before cloning. Confirm this
  path is intended and that it cannot contain user data or another required checkout on the agent.
- **File copying:** CNIC uses `cp` globs for ROW/FNIC CSVs. Check whether each expected output
  directory exists and whether empty globs are handled as intended by the agent's shell.

Treat these as code-reading risks, not confirmed causes. Tie the diagnosis to the specific build log
and reproduce the relevant path before changing behavior.

### 4. Make a focused change

| Requested change | Owning location |
|---|---|
| Change trigger, agent pool, variable group, or template arguments | `Tools/run_generate_hifmc_als.yml` |
| Add/adjust repo-to-topology/source/output mapping | `PROJECT MAPPING` and source clone selection in `Tools/generate_hifmc_als.yml` |
| Change generator arguments or add topology invocations | `MAIN RUN` and CNIC special-handling section in `Tools/generate_hifmc_als.yml` |
| Change output directory selection | `handle_mmg_csv` and the final `output` variable assignment |
| Change artifact publishing or failed-run email | `PublishBuildArtifacts@1` and `SendEmail@0` conditions/inputs |

Keep branch names, repository URLs, topology names, and output paths aligned across the mapping,
clone, generation, and publish stages. Do not put credentials in YAML literals or logs; use the
existing secret variable mechanism and preserve masking.

### 5. Validate the change

- Check the YAML syntax and Azure DevOps template expansion, especially the parameter names and
  required values. A generic YAML parser alone does not validate Azure template expressions.
- Exercise each affected mapping with a non-production branch and confirm clone, checkout, selected
  topology, output contents, and artifact path in the build log.
- For failure-path edits, force or simulate a generator error and verify the job result, artifact
  condition, and email condition all agree with the intended behavior.
- For additions, verify the expected CSVs and any generated headers/memory-buffer outputs are in the
  published directory; do not rely only on a successful command line.
- Review the final YAML diff and ensure no secret values or unrelated pipeline changes were added.

No live build should be triggered against a production branch or credential scope unless the user
has requested that run.