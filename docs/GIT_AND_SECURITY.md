# Git and Repository Security

## Start local

Initialize Git locally before configuring a remote.

This provides:

- commits
- diffs
- branches
- rollback
- change history

A GitHub account is not required for local Git.

## Treat this repository as proprietary engineering material

Before pushing to any remote, confirm company policy.

A private GitHub repository is still an external hosted copy unless the organization explicitly provides/approves it.

## Do not commit credentials or secrets

Examples include:

- customer HMI/operator login workbooks
- passwords
- API keys
- VPN credentials
- certificates/private keys
- customer network credentials
- environment files containing secrets

## Project data

Project source can contain:

- customer identity
- network topology/IP addresses
- process details
- proprietary machine behavior
- commissioned settings

The default `.gitignore` excludes `Projects/` except documentation/template placeholders. Intentionally opt sanitized project material into version control only after review.

## Binary engineering files

ACD, APA/MER, executable utilities, archives, and large vendor packages are poor Git diff targets.

Keep reusable textual exports such as L5X/XML where practical.

Store authoritative binary project files according to normal company project-management policy unless there is an approved reason to version them here.

## Before first remote push

Run:

```powershell
git status
git diff --cached
git ls-files
```

Inspect the complete tracked-file list.

If a sensitive file was committed locally but never pushed, remove it from tracking and rewrite the local commit before publishing the repository.
