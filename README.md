# ericstager.com

The website for Trailhead, DiscProof and Pipit. It is a plain static site: HTML files, one stylesheet,
fonts and images. No build step and nothing to install.

```
index.html              home page
trailhead/index.html    one folder per app, so the address is ericstager.com/trailhead/
discproof/index.html
pipit/index.html
trailhead/download/     each released app's download page: files, install steps, checksums, source
discproof/download/
trailhead/guide/        each app's user manual, one self-contained page built in the app's repo
discproof/guide/
assets/site.css         all styling; the design tokens (colours, sizes, spacing) are at the top
assets/img/             app logos (SVG) and screenshots (WebP)
assets/store/<app>/     screenshots that software centres load (PNG); released apps name these addresses, so keep them
assets/fonts/           Inter and JetBrains Mono (SIL Open Font License)
tools/install_guide.py  copies in an app's manual and adds a link back to the app's page
tools/screenshots.py    saves pictures of the main and download pages at desktop and phone size, in preview/
CNAME                   tells GitHub Pages to serve the site at ericstager.com
```

## Preview on your computer

```bash
cd ericstager.com          # this folder
python3 -m http.server 8000
```

Then open http://localhost:8000 in a browser. Press Ctrl+C in the terminal to stop.
(Opening `index.html` directly also works, but the links between pages only behave
like the real site through the little server.)

## Edit

- Text: open the page's `index.html` in any text editor and change the words between the tags.
- Colours and sizes: only in the `:root { … }` block at the top of `assets/site.css`. They are the
  same tokens as the apps' design system.
- Screenshots: put a new image in `assets/img/` and change the `src="…"` that points to it.
  To convert a PNG: `magick shot.png -quality 88 assets/img/shot.webp`.
- Software centre screenshots: when an app's store screenshots change, copy the new ones over the old in
  `assets/store/<app>/`, under the same names. The app's `.metainfo.xml` lists them.
- A user guide: build it in the app's repo with `tools/build_manual.py`, then here run, for example,
  `python3 tools/install_guide.py discproof ~/Projects/discproof/build/discproof-manual.html`. It copies the
  manual to `discproof/guide/` and adds a "DiscProof website" link at the top of its contents.
- A new release: update the version, date, file links, sizes, checksums, update notes and release notes in `<app>/download/index.html`,
  and the version badges on the app's page and the home page. Publish the release first: the links name its files.
- An app's first release: copy another app's `download/` page, and replace the "Coming soon" card on its page with
  cards that link there.

## Publish (GitHub Pages, free)

1. Push this folder to a public GitHub repository.
2. In the repository: Settings > Pages > Source: "Deploy from a branch", branch `main`, folder `/ (root)`.
3. At your domain registrar, add DNS records for `ericstager.com`:
   - four `A` records: `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
   - a `CNAME` record for `www` pointing to `<your-github-username>.github.io`
4. Back in Settings > Pages, enter `ericstager.com` as the custom domain, wait for the check to pass,
   then tick "Enforce HTTPS".

After that, every push to `main` updates the live site within a minute or two.

## License

The code (HTML, CSS, scripts) is MIT; the page text and screenshots are all rights reserved. Fonts,
icons, the app logos and the Trailhead guide keep their own licenses. Details in [LICENSE](LICENSE).
