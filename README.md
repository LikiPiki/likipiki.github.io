# Likipiki Blog — [likipiki.ru](https://likipiki.ru/)

My [Hugo](https://gohugo.io/) blog using the
[PaperMod](https://github.com/adityatelange/hugo-PaperMod) theme.

## Requirements

- [Hugo 0.174.0](https://github.com/gohugoio/hugo/releases/tag/v0.174.0),
  matching `HUGO_VERSION` in [the deployment workflow](.github/workflows/hugo.yml).
- Git, including the PaperMod submodule pinned by this repository.
- Python 3 for the generated site check (standard library only).

## Local development

```bash
git clone --recurse-submodules https://github.com/LikiPiki/likipiki.github.io.git
cd likipiki.github.io
hugo version
hugo server
```

Open the local URL printed by Hugo (normally `http://localhost:1313/`).
Use `hugo server -D` to include draft posts.

For an existing clone, initialize the theme with:

```bash
git submodule update --init --recursive
```

## Creating a post

The default archetype is [`archetypes/default.md`](archetypes/default.md).

```bash
hugo new content posts/my-post.md
```

For `content/posts/my-post.md`, put photos in `content/posts/my-post/` and use
`![Description](/posts/my-post/photo.jpg)`. Match the filename's case exactly.
Hugo generates WebP previews up to 1440 px wide for JPEGs. Standalone photos
and post covers link to the original files. Keep those originals in Git;
generated previews are build output.

## Production build and deployment

```bash
python3 scripts/test_check_site.py
hugo --minify --panicOnWarning --printPathWarnings
python3 scripts/check-site.py public
diff -qr content/posts/files public/posts/files
```

The generated site is written to `public/`. Generated files are ignored by Git.
The offline checker validates internal links, anchors, assets (including `srcset`)
and web manifest URLs. Paths are case-sensitive even on macOS. The last command
checks the published firmware downloads byte for byte against the originals.

Pull requests to `main` run the same build and checks as production. Only pushes
to `main` and manual runs on `main` upload the checked site and deploy to GitHub
Pages. Only the deployment job has permission to publish.

## Updating Hugo and the theme

[Dependabot](.github/dependabot.yml) checks monthly for GitHub Actions updates
(one grouped pull request) and PaperMod submodule updates (a separate pull
request). Review the build and theme changes before merging.

[Check Hugo releases](.github/workflows/hugo-updates.yml) compares the pinned
version with the latest stable release on the first of each month at 07:17 UTC.
It maintains one `Update Hugo` issue and closes it when the site catches up.
Run it manually from Actions on `main` to check sooner.

Update `HUGO_VERSION` and `HUGO_SHA256` in the workflow together. Use the checksum
for `hugo_<version>_linux-amd64.deb` from the Hugo release checksums file and
the same Hugo version locally. PaperMod is pinned to a specific commit; to fetch
its latest `master` revision:

```bash
git submodule update --remote --checkout themes/PaperMod
hugo --minify --panicOnWarning
```

Review the theme changes and check the home page, posts, archive, search, code
highlighting, and light/dark themes before committing the new submodule revision.
The current theme requires Hugo 0.158.0 or newer.

PaperMod builds the search index at `/index.json` and searches it in the browser.
`[params.search]` in `config.toml` selects the indexed fields. Check a title
(`Jorne`), a tag (`keyboard`) and a query typed while the index is still loading.

Local template overrides live in `layouts/archives.html` and `layouts/_partials/`.
They preserve Russian dates and month names and load Yandex Metrika using the
counter configured in `config.toml`.

## Contribution

Fork the repository, make your changes, check the production build, and open a
pull request.

---

You can find me on Telegram: [t.me/likipiki](https://t.me/likipiki).
