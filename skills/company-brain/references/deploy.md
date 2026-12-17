# Deploying the vault

The vault is plain files. Where it lives decides history, conflicts, access control and how other tools reach it.

| Option | Best for | History & review | Concurrent writers | Remote access |
|---|---|---|---|---|
| **Git: Bitbucket / GitHub / GitLab** (default) | any team | full (commits, PRs, CODEOWNERS) | yes, merges | clone |
| **Git + central MCP on Google Cloud Run** | teams with people/tools that should read the brain without cloning it | full | yes | MCP over HTTPS + dashboard |
| **NAS share** | very small teams already on a NAS, no Git | none (NAS snapshots only) | one at a time | VPN / SMB |

Pick Bitbucket when the company already uses Atlassian (same accounts and permissions as Jira), otherwise the Git host they use for code.

## Git (Bitbucket, GitHub, GitLab)

1. Create a **private** repository, e.g. `company-brain`. Only employees get access.
2. Push the vault (`bootstrap.md` §6).
3. Protect `main`:
   - Bitbucket: Repository settings → Branch restrictions → `main`: prevent deletion and rewriting history; optionally require a pull request for changes to protected paths with "Default reviewers" = admins (Bitbucket Cloud honours `CODEOWNERS` with the code-owners feature on Premium; otherwise use default reviewers).
   - GitHub: Settings → Branches → rule for `main`: block force pushes; "Require review from Code Owners" (put `CODEOWNERS` in `.github/` or the root).
   - GitLab: Settings → Repository → Protected branches + Code owners approval (Premium).
4. Fill `CODEOWNERS` with the admins for `/brain.yaml`, `/company/`, `/playbooks/`, `/integrations/`, `/CLAUDE.md`, `/_system/`.

**Direct pushes vs pull requests.** The hooks commit at session end and push when `sync.auto_push: true`. Day-to-day notes (projects, people logs, lessons, worklog) go straight to `main`: that's what keeps the brain current. Changes to protected paths go through pull requests reviewed by code owners; the local guard hook already stops non-admin agents from editing them. If the company wants *every* change reviewed, set `auto_push: false` and have people push branches.

**Conflicts.** Session start runs `git pull --rebase --autostash`. If a rebase conflicts, it is aborted, the local work is kept, and the next session start tells the agent to help the person resolve it. Generated files (`_portfolio.md` etc.) can always be resolved by taking either side and running `digest`.

**Hours and personal data in Git.** `worklog/` holds confirmed hours per person and the cards hold skills. Everyone with repository access can read them: that is the point (planning), but decide it consciously. A company that wants hours visible to managers only can keep the vault for everything else and set `worklog.push` so hours go only to the ticketing system (`git rm -r --cached worklog/` and add `worklog/` to `.gitignore`; reports then work per machine only).

## Git + central MCP server on Google Cloud Run

Keep the Git repository as the source of truth, and run the read-only MCP server (`mcp-server.md`) on Cloud Run with a read-only token to the repository. People and tools then connect to `https://<service>/mcp` with a bearer token; managers open `https://<service>/dashboard`.

- Cloud Run scales to zero: cost is near zero for a small team.
- Secrets (MCP token, Git URL with read token) in Secret Manager.
- For stricter access, put the service behind Identity-Aware Proxy and keep the token as a second layer.
- Writes still happen through Git (agents with the vault checked out).

Google's own Git hosting (Cloud Source Repositories) is closed to new customers, so the repository stays on Bitbucket, GitHub or GitLab.

## NAS

`init --hosting nas` in a shared folder (SMB/AFP/NFS), mounted on every machine at the same path if possible; each person runs `setup --vault <mount>`. Hooks skip Git. Limits: no history (enable NAS snapshots), no merge (two people saving the same file: last write wins), access only on the office network or VPN. Good to start; move to Git when the team grows: `git init` in the folder, commit, push, and set `hosting: git`.

## Backups

Git hosts keep the history; still mirror the repository (a scheduled `git clone --mirror` to another host or storage bucket). On a NAS, snapshots are the only history: turn them on before the first day.
