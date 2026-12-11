# How the profile works

Edit the introduction, project descriptions, tools and coding links directly. Preserve the paired `summary`, `external` and `activity` HTML comments. The updater replaces only their contents. Keep the header and selected achievement artwork under manual review. GitHub has no supported public achievements API. The cards link to the authoritative profile.

## Metric definitions

| Measure | Scope and calculation |
| --- | --- |
| Contributions | Sum GitHub calendar day counts from account creation through today, sliced by UTC calendar year. Year to date starts January 1. GitHub decides attribution and may include anonymized private activity if the account displays it. No private repository details are requested. |
| Commits | GitHub public commit search total for this author, filtered by author date from January 1 through today. Search indexes default branches and can lag. It has different attribution rules from the contribution calendar. Never add the two totals. |
| Authored PRs | All indexed public PRs by this login, including drafts. A merge timestamp identifies merged PRs. Open and closed without a merge timestamp form the other two disjoint groups. Merge percentage is 100 × merged / all authored, including open PRs, rounded to one decimal. An empty denominator displays a dash. |
| External work | Apply the same calculations after excluding targets whose current owner matches this login, ignoring case. Count distinct target repositories and distinct owners GitHub identifies as organizations. This measures public PR participation, including unmerged work. It excludes issue-only, review-only and direct-commit-only participation. Public visibility does not guarantee an open-source license. |
| Recent PRs | Show up to four latest merges by UTC merge time and four open PRs by last update. Drafts are labeled. Links open the actual PR. |
| Issues and reviews | Lifetime public issue search excludes PRs. Reviewed PRs count distinct results for the reviewed-by filter, independently of authorship. Reviews submitted count this login’s non-pending review records on those PRs, including comments submitted as reviews and dismissed reviews. Ordinary discussion comments are excluded. |
| Repositories and stars | Present totals over public repositories owned by the account, including forks and archives. Stars are summed per repository. A person starring two projects counts twice. |
| Languages | Sum GitHub Linguist bytes per language across owned public non-forks, including archives. Divide by total bytes. Display the top five plus the remainder. This measures repository composition and can include markup and notebooks. |
| Streaks | Consecutive calendar dates with positive counts, spanning year boundaries. Current ends today or yesterday to allow today to finish. Two trailing zero days reset it. Longest covers the full available calendar. |
| Activity charts | 52 Sunday-based weeks through the latest active date, with a partial final week. The line sums days by week. Calendar height and color use logarithmic daily counts relative to the peak. The snake follows active cells. Static cells remain visible without animation. |

Public search counts reflect currently visible records and can change after deletion, transfers or reindexing. The scheduled GraphQL calendar is authoritative for this README. The optional HTML view can differ. During the December 10 audit, [the hosted check](https://github.com/pawan76542987/pawan76542987/actions/runs/48555107584) reported two contributions on November 25 while the public HTML calendar showed three. No adjustment is hardcoded. The updater reads [GitHub GraphQL](https://docs.github.com/en/graphql/reference/objects#contributionscollection) one calendar year at a time and [REST search](https://docs.github.com/en/rest/search/search) for the indexed metrics. Check [workflow history](https://github.com/pawan76542987/pawan76542987/actions) for freshness. There is deliberately no daily timestamp in the README.

## Reliability and recovery

- A refresh collects and validates data before writing. A failed job leaves the last published snapshot in place. Retry from Actions after transient errors. A concurrent manual edit can cause a safe non-fast-forward rejection. Rerun against the latest branch.
- REST lists use 100 records per page. Incomplete searches, inconsistent pages, calendar gaps and GraphQL errors fail closed. If authored or reviewed PR search exceeds GitHub’s 1,000-result retrieval limit, partition by non-overlapping creation dates before continuing.
- Requests time out after 25 seconds and retry transient failures up to three times. Rate limits honor numeric retry or reset headers. Long waits fail the run. Check GitHub status, quotas, repository rules and token permissions before retrying.
- Only the README and eight generated graphics are staged. Identical output produces no commit. Bot commits use the Actions identity and there is no push trigger. The workflow serializes refreshes.
- For dependency updates, verify the new checkout commit against the official actions/checkout repository, update both immutable pins and run the checks. Review project links, internship dates and selected achievements each semester.
- GitHub supports [relative images and collapsible details](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github). The charts use local SVG with fixed contrasting surfaces. Motion is optional. GitHub image caching may delay changes.

## Audit notes · December 10, 2026

The previous README relied on external badges, statistics, trophies, quotes and a visitor counter. The trophy deployment returned HTTP 402. Other sampled widgets loaded but depended on third-party uptime. The redesign leads with internship availability, source-checked projects and linked PRs. The portfolio and StreamFlix landing pages loaded. Marketplace and campus demo links were omitted after HTTP 404 and 500 responses.

The supplied LinkedIn slug matched the portfolio and indexed profile, but direct automated access was blocked. LeetCode challenged automated requests. GeeksforGeeks displayed Pawan Mali. Confirm those profiles manually. Coding sites are linked without scraped scores. Pull Shark and Quickdraw were visible on the public GitHub profile at review time.
