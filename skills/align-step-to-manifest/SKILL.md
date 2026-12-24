---
name: align-step-to-manifest
description: "Use when aligning an existing MMG800 NVM-generator-config step or hybrid release to an Artifactory manifest, replacing AL or CRIF symlinks, or auditing the corresponding SIMICS step."
argument-hint: "<config-repo> <emulation-step> <manifest.xml> [<simics-step>]"
---

# Align an Existing Step to a Manifest

## When to Use

Use for an existing MMG800 EMULATION release whose ALs must come from the IP
repository revisions in a release manifest, or when asked to materialize its
CRIF symlinks or check a corresponding SIMICS step. For creating a new step,
use `create-step`; for AL/CRIF validation, use `al-intake`.

## Usage / Procedure

Example request: `Align MMG800/EMULATION/R28_R29_hybrid_1.1 in <config-repo>
to <manifest.xml>, replace AL and CRIF symlinks, and audit
MMG800/SIMICS/vp28_vp29_hybrid_1.1.` These names are examples, not defaults.

1. Establish the exact config repo, branch, EMULATION step, manifest, and
   requested scope. Obtain the SIMICS step only if a SIMICS audit or edit is
   requested. Check `git status --short --branch`; preserve all existing staged,
   unstaged, and untracked changes. Inventory symlinks, their literal and
   resolved targets, broken links, directory links, and regular files separately
   under each requested `FLASH_s` and `FS_s` `ALs`/`crifs` tree. Do not follow
   directory symlinks while walking without identifying them explicitly.
2. Parse the supplied XML with an XML parser. Map each IP to its manifest
   `project` repository and exact `revision` commit SHA; `dest-branch` is not a
   substitute for the SHA. Check the release and manifest correspond; investigate
   discrepancies instead of assuming that a filename or release label is proof.
   Map every target AL to its actual IP repository, including shared repositories
   and secure ALs. Flag missing, ambiguous, or duplicate projects and mappings.
3. Read the current `mmg800-al-compare-pipe` skill, `Tools/mmg800_config.json`,
   and relevant comparison code for product-to-HW folder mappings, source paths,
   topology/channel groups, multiple repos, allowed renames, secure ALs, and
   applicability. For example, ECQ and ICQ use COSQ, and
   `ecq_init.nvm.csv` may map to `mmg_ecq_init.nvm.csv`. Do not assume that a
   rule from another release applies without checking current config and the
   actual SHA. A comparison ignore rule is not permission to delete or alter an
   AL. For an undocumented rename (such as a product-specific prefix), gather
   evidence and resolve ambiguity with the user before applying it.
4. Fetch or use local IP repositories at the exact manifest SHAs. Verify each
   checkout's `git rev-parse HEAD`; a branch head or latest commit is insufficient.
   Use temporary sparse checkouts if useful, preserving existing worktrees and
   credentials. A source may itself be a symlink: fetch its in-repository target
   at the same commit, verify it resolves to the intended file, and copy its
   content, not the symlink text. Never follow an unverified external target.
5. Before modifying the product tree, build a complete per-file map containing
   destination, repo, commit, source path, rename, and original symlink target.
   Require exactly one verified source per requested AL. Preserve product-side
   destination names and the source bytes unless a specific content adjustment
   is explicitly authorized. Report missing or ambiguous files; do not guess.
   Do not overwrite pre-existing regular files unless expressly requested.
6. For requested CRIF symlinks, resolve and copy their actual current targets;
   the manifest's AL SHA does not establish CRIF provenance. Include mini-CRIF
   files only if they are within scope. Broken links and directory symlinks need
   explicit handling; do not treat a directory link as an ordinary file. Stage
   all verified copies before replacing links, use atomic replacement without
   writing through symlinks, and preserve other release trees.
7. Verify every replacement is a regular file and byte-identical to its recorded
   source, each IP checkout matches its manifest SHA, and no requested AL/CRIF
   links remain. Verify the complete changed-path set against the original
   inventory and inspect `git status` for accidental cache or other changes.
   Comparison normalization of `@IPName` or trailing blank lines is useful for
   diagnosis, but is not byte-identity and must not hide a content difference.
   Validate ALs against CRIFs using `al-intake` when requested or required;
   disclose if validation or mini-CRIF regeneration was not performed.

### Optional SIMICS Audit

If requested, inspect all links in the specified SIMICS step, including links
to directories, and list literal targets, resolved targets, and broken links.
Classify AL/CRIF paths separately from metadata and environment-specific files.
Check each link against its **expected corresponding** EMULATION path, including
variant and relative subpath; being anywhere within the requested release is
not enough. Directory symlinks can hide many descendants: audit the directory
link itself and its effective contents without recursing into cycles. Report
regular files and expected exceptions separately. Audit is read-only unless the
user explicitly authorizes replacements or retargeting.

### Optional Cleanup and Git

Never delete `mini_crif` directories or their SIMICS links, regenerate caches,
change `latest`, commit, or push merely because a previous run did so. Do each
only when requested for this run. Before an authorized deletion, inventory the
exact affected paths and distinguish directory symlinks from real directories.
For `latest`, verify the requested target directories and use relative links;
make a separate commit if requested. Stage only explicitly intended paths,
review staged additions/deletions and unrelated generated caches, then commit or
push only with authorization. Report the branch, commit and push status, checks,
remaining exceptions, and any unvalidated ALs.