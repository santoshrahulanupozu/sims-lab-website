# Lab website

A static website for a research group — home, members, research, equipment,
publications, teaching, news, join us and contact.

Everything the site displays lives in plain JSON files under `content/`.
`build.py` turns those into finished HTML in `_site/`. There is nothing to
install: Python 3.12+ is the only requirement, and GitHub builds and publishes
the site automatically on every push.

## Editing the site

| What you want to change | File to edit |
| --- | --- |
| Lab name, institution, accent colour, footer links | `content/site.json` |
| Front page: hero, intro, highlights, statistics | `content/home.json` |
| People, grouped by role, their research interests, plus the alumni table | `content/members.json` |
| Research areas and funding | `content/research.json` |
| Instruments and facilities | `content/equipment.json` |
| Publication list | `content/publications.json` |
| Courses, teaching philosophy, photo gallery, awards | `content/teaching.json` |
| News items | `content/news.json` |
| Open positions | `content/join.json` |
| Address, email, office, map | `content/contact.json` |

Photos and figures go in `assets/img/`. Refer to them from JSON as
`assets/img/filename.jpg`.

To take a page off the site, add its filename to `hidden_pages` in
`content/site.json`. It then disappears from the navigation and is not
published at all, so no stale URL stays reachable — but its content file is
kept, so deleting the name from `hidden_pages` brings the page straight back.
The Equipment and Join us pages are switched off this way.

In text fields you can use a small amount of Markdown: `**bold**`, `*italic*`
and `[link text](https://example.com)`.

These files can be edited directly on github.com — open the file, click the
pencil icon, commit, and the site rebuilds itself a minute later.

## Previewing locally

```
python build.py --serve
```

Then open <http://localhost:8000>. Re-run the command after editing content.
To build without serving, just `python build.py`.

## Publishing on GitHub Pages

1. Create a repository on GitHub and push this folder to it on the `main` branch.
2. In the repository, go to **Settings → Pages** and set **Source** to
   **GitHub Actions**.
3. Push any change. The workflow in `.github/workflows/deploy.yml` builds the
   site and publishes it; the URL appears under Settings → Pages.

### Moving the repository to another account later

The site can live in a student's account first and be handed over afterwards.
On github.com go to **Settings → General → Transfer ownership** and enter the
professor's username. The full history, the content files and the Actions
workflow move with it; the old URL redirects to the new one.

Two things to redo after a transfer: switch **Settings → Pages → Source** back
to **GitHub Actions** in the new account, and note that the published address
changes from `https://OLD-USER.github.io/REPO/` to
`https://NEW-USER.github.io/REPO/` unless a custom domain is used.

### Using a custom domain

Create a file named `CNAME` in this folder containing only the domain, e.g.
`www.example.org`, then point the domain's DNS at GitHub Pages as described in
GitHub's documentation. `build.py` copies the file into the published site.

## Project layout

```
build.py                    the generator — no dependencies
content/*.json              all site content
templates/base.html         the shared page shell
assets/css/style.css        all styling (accent colour comes from site.json)
assets/js/main.js           mobile navigation only
assets/img/                 photos and figures
_site/                      generated output — never edit, never committed
.github/workflows/deploy.yml  builds and publishes on push
```
