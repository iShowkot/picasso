# picasso

Create and delete throwaway **Joomla, WordPress and Drupal** sites on your own computer with Docker.
No agent, no Local app — just a command.

```
picasso rise jm shop     # new Joomla site (SP Page Builder, EasyStore, Helix + dummy shop)
picasso rise wp blog     # new WordPress site (asks which plugins)
picasso burn shop        # delete it
picasso                  # list what's running
```

## Install (macOS / Linux)

1. Docker is needed — if it's missing, picasso offers to download and install it for you on first use (or install [Docker Desktop](https://www.docker.com/products/docker-desktop/) yourself).
2. In Terminal:
   ```
   curl -fsSL https://raw.githubusercontent.com/iShowkot/picasso/main/install.sh | bash
   ```
   (or download the ZIP from GitHub, unzip, and run `bash install.sh`)
3. Open a new Terminal tab and run `picasso help`.

Every new site opens in your browser already logged in. Test login: `admin` / `Admin#Test12345`.

## Product zips (automatic)
Keep product zips anywhere in `~/Downloads` (subfolders are fine). picasso finds them by name and always
uses the **newest build**: highest version in the file name, then the newest download.

- **Joomla:** SP Page Builder Free + Pro, EasyStore Free + Pro are installed every time.
- **WordPress menu:** Tutor LMS, Kirki and Growfund install the free plugin *and* their Pro zip.
  Kirki eCommerce, FluentCart, WooCommerce and SureCart install on their own.
  If there's no local zip for the free plugin, it comes from wordpress.org.

The menu shows which file it will use next to each item. Use `--zips=/other/folder` to search somewhere else.
Licensed zips aren't included in this repo.

## Printable guide
[docs/picasso-command-guide.pdf](docs/picasso-command-guide.pdf) — a 3-page beginner command guide you can print. After install, run `picasso guide` to open it.

## Update
Run `picasso update`. It fetches the newest script and guide and prints `Updated picasso X -> Y`.

Agent runbook: see [PICASSO.md](PICASSO.md).
