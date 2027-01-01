# ericstager.com

The public website for Trailhead, DiscProof and Pipit: plain HTML and one stylesheet, with no build step.
`README.md` has the file layout and how to preview, edit and convert images.

## Publishing

**Merging to `main` publishes the site** within a couple of minutes. Work on a branch and open a PR; Eric merges.

- Describe only what people can get today. When a PR announces a release, say in the PR to merge it after the
  release is published. An app with no release keeps its "In development" badge.
- The repo is public too. Screenshots use sample data, and the only contact addresses are bugs@ericstager.com
  for bug reports and feedback@ericstager.com for everything else.

## Making a change

- **App version:** it's in three places: the badge on the app's page, the badge on its card in the home page, and the
  download page (`<app>/download/`), which also has the release date, file links, sizes, checksums and update notes.
- **Header and footer:** they're copied into the four main pages and the two download pages, so change all six.
- **Colours and sizes:** use the tokens at the top of `assets/site.css`. They match the apps' design system.
- **User guides** (`<app>/guide/`): edit and build them in the app's repo, then copy them in with
  `tools/install_guide.py`.
- **New screenshots:** update the alt text and caption to describe what the new image shows.
- **Self-contained:** fonts, icons and images are served from `assets/`, and the main pages use no JavaScript.

A change is done when you've run `tools/screenshots.py`, looked at every page it changed at desktop and phone size,
and followed each new link.

## Agent skills

- **Issues:** GitHub Issues through `gh`. See `docs/agents/issue-tracker.md`.
- **Triage labels:** the five defaults. See `docs/agents/triage-labels.md`.
- **Domain docs:** `GLOSSARY.md` and `docs/adr/`, once they exist. See `docs/agents/domain.md`.
