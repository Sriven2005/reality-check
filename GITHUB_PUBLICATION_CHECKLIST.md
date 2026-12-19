# GitHub Publication Checklist

Nothing has been committed or published. This list is a pre-publication review, not permission to publish.

## Current repository state

- **VERIFIED:** Local Git repository exists on branch `master`.
- **VERIFIED:** No commits or remote are configured; there is no GitHub URL to verify.
- **VERIFIED:** Source, tests, and docs are currently untracked. `.gitignore` excludes `.env`, `.venv`, project `data`, logs, caches, and local database files.
- **NOT VERIFIED:** Public repository creation, remote accessibility, secret history, license choice, screenshot inclusion, GitHub Actions, or release readiness.

## Before the first commit

- [ ] Confirm the GitHub organization/account and repository name with the owners.
- [ ] Choose the license with the owners; do not publish as open source without this decision.
- [ ] Review every untracked file and remove only generated material that the owners agree should not be part of the source repository. Do not delete user data as part of this review.
- [ ] Keep `.env`, `.venv`, all `data/` contents, Hindsight database files, local logs, caches, and temporary files out of Git.
- [ ] Run `git check-ignore` for `.env`, `.venv`, `data/reality_check.db`, `data/hindsight-pg0`, logs, and local audit-test data.
- [ ] Inspect `.env.example` to confirm all credentials are blank placeholders.
- [ ] Run a secret scan over tracked and untracked text; inspect matches manually. Do not rely only on a token-pattern scan.
- [ ] Confirm the current README accurately states setup requirements, deterministic analysis, optional/unverified Groq, Hindsight's role, Band evidence, and limitations.
- [ ] Verify setup commands on a clean supported Windows environment without including local database artifacts.
- [ ] Add approved screenshots only after checking for personal information, API credentials, local paths, and account details.
- [ ] Review architecture, test, and submission documents for outdated status claims before staging.
- [ ] Have a project owner approve the exact staged file list.

## Before pushing or publishing

- [ ] Confirm branch name and remote URL with the owner.
- [ ] Check `git status --short`, staged diff, and ignored files.
- [ ] Re-scan commit contents and Git history for secrets and local data.
- [ ] Confirm the chosen visibility and license; no visibility change is authorized by this checklist.
- [ ] Obtain explicit owner approval before commit, push, repository creation, public visibility, release, or submission.
- [ ] After publication, verify the public README links and clone/setup instructions from a separate browser/account if possible.
- [ ] Add the verified GitHub URL to the social draft and final submission checklist.

## Commands for the owner to run after review

From PowerShell in the project root:

```powershell
git status --short --branch
git check-ignore -v .env .venv data/reality_check.db data/hindsight-pg0 logs
git diff --cached --stat
git diff --cached --check
```

The commands above inspect the repository; they do not stage, commit, or publish files.
