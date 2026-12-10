# Publish the profile

The profile appears when the public repository named `pawan76542987` contains this README on its default branch. Review and merge the feature branch when ready. Until then the public profile stays unchanged.

1. Check **Settings → Actions → General**. Allow GitHub Actions and the pinned GitHub-owned checkout action.
2. After merge, open **Actions → Refresh public profile → Run workflow** and select the default branch. Inspect the run even if there is no commit. The workflow skips other branches.
3. Expect a scheduled run around **03:23 UTC (08:53 IST)** daily. GitHub may delay scheduled jobs or disable schedules after 60 days of repository inactivity. Re-enable the workflow from Actions if needed.
4. On the profile, choose **Customize your pins**. Suggested order is [AI Tutor](https://github.com/pawan76542987/main), [marketplace](https://github.com/pawan76542987/demo-website), [FixMyCampus](https://github.com/pawan76542987/fixmycampus), [StreamFlix](https://github.com/pawan76542987/StreamFlix) and [portfolio](https://github.com/pawan76542987/portfolio-website). Leave room for the next substantial project.

## Permissions and cost

No custom secrets, PAT, paid service, package installation or external chart host is required. GitHub supplies a short-lived `GITHUB_TOKEN`. The refresh job requests contents write for the generated commit and read access to issues and pull requests for searches and reviews. The pull request check runs offline tests. On branches in this repository it also runs the collector and renderer with read-only access to contents, issues and pull requests. This checks live GraphQL calendar data and cross-repository REST results without publishing. Neither workflow persists checkout credentials.

The scheduled job makes a normal fast-forward push to the default branch **after you merge the workflow**. If repository rules prohibit bot pushes, the job will fail safely. Keep protections in place and run the local refresh on a review branch instead, or adopt a separate reviewed PR publishing process. No force push or branch protection bypass is used.

Standard GitHub-hosted Linux runners are [free for public repositories](https://docs.github.com/en/billing/concepts/product-billing/github-actions). The refresh has a 15-minute timeout. API quotas still apply.

## Local checks

From the repository root with Python 3.10 or newer, run

```sh
python3 -m unittest discover -s tests -v
python3 -m scripts.update --public-calendar
git diff --check
git diff --stat
```

The optional public mode reads GitHub’s English contribution calendar HTML and public REST endpoints. It needs no credentials and is subject to the lower anonymous quota. HTML changes can break this mode. The scheduled command is `python3 -m scripts.update`, which uses authenticated GraphQL for the calendar. Never paste a token into a tracked file or a command line. See [maintenance](MAINTENANCE.md) for definitions and failure handling.
