# Three LOOPLY contributors on one laptop

Use one clone per person. A clone remembers the Git author and SSH alias, so routine work does not require changing the global Git account. The browser profile determines who opens or reviews a pull request. Each person completes their own sign-in and records their actual work.

## Already configured on the grading laptop

| Member / account | Local folder under the appdev directory | Starting branch |
| --- | --- | --- |
| John Benedict A. Martinez · `execuu` | `final-proj` | `feat/workspace-integration` |
| Ronnith S. Gornal · `ronndc` | `looply-gornal` | `feat/accounts-and-access` |
| Dane Jesimiell B. Rocil · `Dane-15` | `looply-rocil` | `feat/instructor-acceptance` |

The grading repository lists both teammates with write access. Each member clone uses its own SSH identity, repository-local Git name and GitHub noreply address. In the correct folder, use `git status --short --branch`, `git var GIT_AUTHOR_IDENT` and `git remote get-url --push origin` before starting. The member branches begin at the integrated preview. Push them after the named member has made a real change. For PRs and approvals, use that person's signed-in browser profile. SSH authentication for Git and the browser account are separate.

## Setting up a different laptop

1. The owner adds Gornal and Rocil as collaborators on the grading repository. Each member accepts using their own account.
2. Each member creates an SSH key on the laptop under a **new** filename and adds its public `.pub` file to their own GitHub account under **Settings → SSH and GPG keys**. Keep the private key on the device. For example, Gornal can use `ssh-keygen -t ed25519 -f ~/.ssh/looply_gornal` and select a passphrase.
3. Give each key its own host alias in `~/.ssh/config`. Append an entry for each new key, keeping any existing entries. Example for Gornal:

   ```sshconfig
   Host github-looply-gornal
       HostName github.com
       User git
       IdentityFile ~/.ssh/looply_gornal
       IdentitiesOnly yes
   ```

   Use `github-looply-rocil` and Rocil's own key for the second member. The owner uses the alias `github-execuu` on the grading laptop.

4. Verify the account named in GitHub's SSH greeting, then create a separate clone and set the local commit identity. Replace the email placeholder with the member's own GitHub-verified or GitHub noreply address. GitHub’s successful SSH test normally prints a greeting and exits with status 1 because GitHub does not provide a shell.

   ```sh
   ssh -T git@github-looply-gornal
   git clone git@github-looply-gornal:execuu/looply.git looply-gornal
   cd looply-gornal
   git config --local user.name "Ronnith S. Gornal"
   git config --local user.email "GORNAL_VERIFIED_EMAIL"
   git config --local user.useConfigOnly true
   git var GIT_AUTHOR_IDENT
   git remote get-url --push origin
   ```

   Rocil follows the same steps in `looply-rocil` using the corresponding alias, name and verified address. Keep the owner’s existing checkout for the scaffold, integration and Martinez’s work.

## Each feature

Until the integrated preview is reviewed, `main` contains the starting point. To work on top of the preview before it merges, fetch it and branch from `origin/feat/workspace-integration`. Set the PR base to `feat/workspace-integration` as well. After the preview merges, new branches and PRs should start from updated `main`.

```sh
git fetch origin
git switch -c feat/accounts-and-access origin/feat/workspace-integration
git var GIT_AUTHOR_IDENT
# Work on the assigned change in this clone, then review the actual files.
git status --short
git diff
git add -p
git diff --cached
git commit -m "feat(accounts): describe the verified change"
git push -u origin HEAD
```

Use the owner’s clone for `feat/bottle-verification` and Rocil’s clone for `feat/academic-incentives` when those branch names are available. Check `git branch -r` and choose a narrower feature branch if the planned name already exists. For new files, stage the intended file paths explicitly. Open the PR in the author’s browser profile. The assigned reviewer opens the PR in their own profile, runs the affected checks, and records their actual findings. Merge once CI and the genuine review pass. Do not merge the scaffold and integration PRs blindly; their feature histories overlap. The integrated PR lists the related milestones.

## Before handing over the laptop

Run `git status` and `git log -1 --format='%h %an <%ae> %s'` in the current clone. Leave the other member's clone and browser profile ready for them. If the owner is demonstrating the branching workflow alone, describe it as an owner-run practice exercise. Individual course evidence comes from the members’ own changes, explanations and reviews.
