# http.kids

HTTP status codes, explained by parenting. Every page unfurls as a big image card in Slack.

- `https://http.kids/404` – the page (title, caption, image)
- `https://http.kids/404.jpg` – just the 1200×630 picture

## How it works

`data/codes.yaml` holds every status code: name, caption, and a [Pexels](https://www.pexels.com/license/)
photo ID. `build.py` downloads each photo, crops it to 1200×630, prints the code on it, and writes a
static site into `site/`. The GitHub Action in `.github/workflows/deploy.yml` runs that build on
every push to `main` and publishes it to GitHub Pages.

To change a joke or a photo, edit one line in `codes.yaml` and push. If a crop cuts off a face,
add `focus: 0.2` (closer to the top) or `focus: 0.7` (closer to the bottom) to that line.

Local preview:

```sh
pip install -r requirements.txt
python build.py            # or: python build.py --placeholders  (no downloads)
python -m http.server -d site 8000
```

## One-time setup

### 1. GitHub

1. Create a **public** repo named `http.kids` under `svvitale` and push these files to `main`.
2. Repo **Settings → Pages → Build and deployment → Source: GitHub Actions**.
3. The first push runs the workflow (Actions tab). When it's green, the site is live at
   `https://svvitale.github.io/http.kids/` (links will point at http.kids until DNS is set).
4. **Settings → Pages → Custom domain:** enter `http.kids` and save.
5. Optional but recommended: verify the domain under your GitHub account
   **Settings → Pages → Add a domain** so nobody else can claim it.

### 2. DNS at name.com

In name.com go to **My Domains → http.kids → Manage DNS Records**, delete any default
`A`/`AAAA`/`ALIAS` records for the bare domain (name.com parking), then add:

| Type | Host | Answer |
|------|------|--------|
| A | *(blank)* | 185.199.108.153 |
| A | *(blank)* | 185.199.109.153 |
| A | *(blank)* | 185.199.110.153 |
| A | *(blank)* | 185.199.111.153 |
| AAAA | *(blank)* | 2606:50c0:8000::153 |
| AAAA | *(blank)* | 2606:50c0:8001::153 |
| AAAA | *(blank)* | 2606:50c0:8002::153 |
| AAAA | *(blank)* | 2606:50c0:8003::153 |
| CNAME | www | svvitale.github.io |

Then, once GitHub shows the DNS check passing (can take up to an hour), tick
**Enforce HTTPS** in Settings → Pages.

### 3. Test the Slack unfurl

Paste `https://http.kids/418` into a Slack DM to yourself. Slack caches unfurls for a while, so if
you change an image later, add `?v=2` to the link to see the new version.

## Notes

- GitHub Pages always returns `200 OK` for these pages (static hosting can't send custom status
  codes). That's what Slack needs to unfurl them anyway. Unknown URLs get `404.html` with a real 404.
- Photos: Pexels license – free for commercial use, no attribution required (we link each one anyway).
  Don't sell the photos themselves unmodified (e.g. as prints/stickers); merch should use your own art.
- `.kids` domains follow the DotKids content guidelines (no adult content, alcohol, gambling, etc.).
  Keep any future ads or sponsors family-safe.
