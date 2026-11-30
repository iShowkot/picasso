# PICASSO — agent instructions

Picasso is a one-file bash tool (`picasso`) that conjures and destroys throwaway local
CMS sites (Joomla, WordPress, Drupal) with Docker. Each site is its own Docker Compose
project (web + MariaDB), on its own port, and burning a site removes everything.

Read this file fully before touching anything. Follow "Rules" strictly.

## Files

| File | Purpose |
|---|---|
| `picasso` | The tool (bash, macOS-compatible: bash 3.2, no GNU-only flags). |
| `seed.sql` | Dummy shop data for Joomla + EasyStore. `PFX` is a placeholder for the Joomla table prefix. |
| `PICASSO.md` | This file. |

Installed copy lives in `~/.picasso/` (`picasso`, `seed.sql`, `catalog.txt`, `presets/`, `sites/<name>/`).
Per site: `~/.picasso/sites/<name>/{.picasso,.env,docker-compose.yml}`; compose project name is `picasso-<name>`.

## Prerequisites

- Host needs only **bash, curl and Docker** (macOS or Linux; Windows via WSL). No Node, Homebrew or python3 required.
- Docker: if missing, `picasso rise` offers to download and install it (Homebrew cask if present, otherwise the
  Docker.dmg from docker.com; Linux uses get.docker.com with sudo). On first launch Docker Desktop shows terms and a
  helper/password prompt that a human must accept once. If Docker is installed but stopped, picasso starts it
  (`open -a Docker`) and waits (up to 90s, 5 min right after a fresh install).
- Product zips (not in the repo; licensed) in `~/Downloads/joomla`: `com_sppagebuilder_free*`, `com_sppagebuilder_pro*`,
  `easystore_free*`, `easystore_pro*` (.zip). Override with `--zips=/path`.

## Install (once)

```
bash <folder-with-picasso>/picasso install     # copies to ~/.picasso, adds alias to ~/.zshrc (and ~/.bashrc if present)
# then open a NEW terminal tab (or: source ~/.zshrc)
picasso roll
```

Or from GitHub: `curl -fsSL https://raw.githubusercontent.com/iShowkot/picasso/main/install.sh | bash`. Update later with `picasso update`.

## Commands

```
picasso rise jm <name> [--bare] [--no-seed] [--no-helix] [--ext=a.zip,b.zip]   # Joomla 5 (jm = joomla), full stack by default
picasso rise wp <name> [--plugins=a,b,@preset] [--theme=slug] [--preset=p] [--no-ask]   # WordPress (wp = wordpress)
picasso rise dr <name>                                  # Drupal 10 (dr = drupal); finish in web installer
picasso burn <name>        # delete containers + DB volume + files (asks: type the name)
picasso scorch             # burn ALL sites (asks: type SCORCH)
picasso sleep <name> / picasso wake <name>
picasso roll               # list sites, kind, URL, awake/asleep (also printed after EVERY command; bare `picasso` too)
picasso live               # auto-refreshing list for a spare terminal tab
picasso peek <name>        # open the site in the browser, already logged in (Joomla/WordPress)
picasso preset [name] [a,b,c]   # list / show / save reusable plugin lists, used as @name
```

- Names: lowercase letters, digits, dashes.
- Ports start at 8081 and increase; site URL is `http://localhost:<port>`.
- Login for Joomla/WordPress: `admin` / `Admin#Test12345`. Drupal DB (installer): db/user/password `drupal`, host `db`.
- **Joomla installs everything by default, with no questions**, in this order: SP Page Builder Free, SP Page Builder Pro,
  EasyStore Free, EasyStore Pro (each newest matching zip in the zips folder, Free first so Pro installs over it),
  Helix Ultimate (template + system plugin; local `plg_system_helixultimate*.zip` / `helixultimate_template*.zip` in the zips
  folder win, otherwise the newest normal `vX.Y.Z` GitHub release of JoomShaper/helix-ultimate is downloaded, skipping
  `j3`/`security` builds; needs internet; parsed with awk), then makes Helix the default template and loads `seed.sql`
  (4 categories, 3 brands, 3 tags, 12 products; some on sale/featured, one out of stock).
  Flags: `--bare` = plain Joomla only; `--no-seed` = skip dummy data; `--no-helix` = skip Helix; `--store` is accepted and ignored.
  The run ends with an "Installed" list and a "Needs attention" list: report both honestly.
- **Auto-open + auto-login**: when `rise` finishes, the default browser opens the site's admin already logged in
  (`--no-open` to skip). Joomla gets a system plugin `picassologin`, WordPress a mu-plugin `picasso-login.php`; both log in `admin`
  when the URL carries `?picasso_login=<token>` (random per site, stored as `TOKEN=` in the site's `.picasso` file) and redirect to
  the dashboard. `picasso peek <name>` / `picasso wake <name>` reopen it the same way. Drupal opens its web installer (no auto-login).
  Sites are bound to `127.0.0.1` only, so neither the site nor the login link is reachable from the network.
  If the helper fails, the run says so under "Needs attention": log in manually with the default credentials.
- **Upload limits** (all site kinds): `php-picasso.ini` is mounted into every web container (upload_max_filesize / post_max_size
  512M, memory_limit 1024M, 600s execution). For Joomla, `com_media`'s own `upload_maxsize` is also set to 512 (MB) in the DB.
- WordPress with no `--plugins`: shows a numbered menu (built-in products plus any extra `slug|Label` lines in
  `~/.picasso/catalog.txt`). It never asks about themes: the site keeps WordPress's default theme unless
  `--theme=slug` is passed. Zip names found in Downloads work too (`--plugins=my-pro.zip`).
- Several store plugins on one site can conflict; prefer one site per store plugin.

## How to do the same, as an agent

1. **Check Docker**: `docker info`. If the daemon is down, `open -a Docker` and poll `docker info` (up to ~90s).
   If you can only control the GUI, launch Docker Desktop from Finder > Applications and look for first-run prompts.
2. **Install**: run `picasso install` once. Do not hand-edit `~/.picasso`.
3. **Create**: run `picasso rise ...` with all options on the command line plus `--no-ask`
   (agents usually have no TTY; the interactive menu only appears when stdin is a terminal).
   First run pulls images (several minutes). Success prints `🔥 '<name>' has risen → URL`.
4. **Verify**: `curl -s -o /dev/null -w '%{http_code}' http://localhost:<port>/` returns 200/30x; open
   `/administrator` (Joomla) or `/wp-admin` (WordPress) and log in. For `--store`, in the Joomla admin
   check Components > EasyStore > Products shows 12 products, System > Templates shows Helix Ultimate as default,
   and (optional) the Media manager accepts a file above 10 MB.
5. **Browser**: an agent without a desktop can pass `--no-open` and open `picasso peek <name>`'s URL itself.
6. **Finish the storefront (Joomla)**: the seed does not create a menu item. In admin: Menus > Main Menu >
   New > EasyStore > Products (shop) and publish it; check the front end lists the products.
7. **Burn only when asked**: `picasso burn <name>` is irreversible. Never burn or `scorch` a site
   the user did not ask you to remove, and never `docker system prune` / `docker volume rm` outside picasso projects.

## Gotchas (learned the hard way)

- Terminal/IDE apps may be click-only for computer-use agents: you cannot type into Terminal. Either use a
  real shell tool on the machine, or ask the user to paste the one command.
- A sandboxed Linux VM shell is NOT the Mac: it cannot reach the Mac's Docker or `localhost`.
- Joomla table prefix is random; `picasso` detects it (`SHOW TABLES LIKE '%easystore_products'`) and
  substitutes it for `PFX` in `seed.sql`.
- EasyStore categories are a nested set: a `ROOT` row (created by the installer) must exist; seed children use
  `parent_id=<root id>`, `lft/rgt` 1..8, and ROOT's `rgt` is raised to 9.
- Joomla CLI install: `php cli/joomla.php extension:install --path=/zips/<file>.zip` run as `www-data`
  (the zips folder is mounted read-only at `/zips`). Pro zips may want a license key; fall back to `_free_` zips.
- WordPress CLI container runs as uid 33 (`user: "33:33"`) so it can write the shared volume.
- WordPress runs on `http://localhost:<port>`; loopback self-requests from inside the container fail
  (harmless Site Health warning).
- Plugin slugs confirmed on WordPress.org: `kirki-ecommerce`, `fluent-cart`, `woocommerce`, `tutor`, `surecart`.

- Pro zips may require a license key for updates/features; they install fine for local testing. If Free and Pro conflict on a
  product, Pro usually installs over Free as an upgrade; if it does not, rerun with only the Pro zip in the folder.
- If the shell reports upload limits still low, check `docker compose -p picasso-<name> exec web php -i | grep upload_max`.

## Extending

- **New site kind**: add `rise_<kind>()` (write a `docker-compose.yml` into `$dir`, `dc "$name" up -d`,
  wait for HTTP, call `rose "$name"`), add its short alias in the `case "$type"` list in `cmd_rise`, a line in
  `help`, and a login hint in `rose` and `cmd_peek`.
- **New menu plugin**: add a `slug|Label` line to `~/.picasso/catalog.txt`.
- **Different admin password / seed data**: edit `ADMIN_PASS` at the top of `picasso`, or `seed.sql`
  (keep the `PFXeasystore_*` table names), then re-run `picasso install`.

## Rules

1. Confirm with the user before any destructive action (`burn`, `scorch`, deleting Docker images/volumes/containers).
2. Never delete or modify Docker resources that don't belong to a `picasso-*` project unless the user explicitly says so.
3. Report real results: if a `rise` step prints `!!` or a timeout, say so — do not claim success.
4. Do not store or print the user's real credentials; picasso's defaults are throwaway test values only.

## Gotcha: zips must be installed from a writable folder
Joomla unpacks a package into a new folder next to the zip. `/zips` is mounted read-only, so
`extension:install --path=/zips/x.zip` fails with only "Unable to install extension". picasso copies each
zip to Joomla's `tmp/` first (`zip_install`) and installs from there. Helix works by `--url` because
Joomla downloads it into `tmp/` itself.


## Maintainer note: keep these in sync when commands change
1. Edit `picasso` (help text + dispatcher) and bump `VERSION`.
2. Update README.md / this file, and regenerate `docs/picasso-command-guide.pdf` (run the generator; page 1 = core commands, page 2 = extras).
3. Push to `main`. Installed users run `picasso update` to receive the new script and PDF (`picasso guide` opens it).


## Product zips: newest build, automatic
- Search root: `~/Downloads` (3 folders deep), or `--zips=`. Each zip's name is split into a stem and a version
  (`tutor-pro-3.3.0 (1).zip` -> stem `tutor-pro`, version 3.3.0). Exact stem match only, so
  `tutor-lms-elementor-addons` never counts as Tutor LMS.
- Newest = highest version (alpha < beta < rc < release), then newest file date.
- Only the chosen builds are copied into `~/.picasso/sites/<name>/zips`, which is what the container sees as `/zips`.
- Joomla stems: `com-sppagebuilder-free/pro`, `easystore-free/pro`, Helix `plg-system-helixultimate`, `helixultimate-template`.
- WordPress products are the `PRODUCTS` table at the top of the script: `key|Label|stems|pro`. A `pro` product also
  installs `<stem>-pro`; if that zip is missing it warns and installs the free one. Free falls back to wordpress.org (`key`).
- Add a product: add a line to `PRODUCTS`, bump `VERSION`, regenerate the PDF with `python3 docs/make-guide.py`.
