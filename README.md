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

## Joomla products
Put your product zips (SP Page Builder Free/Pro, EasyStore Free/Pro) in `~/Downloads/joomla`,
or pass `--zips=/path/to/folder`. Zips aren't included in this repo.

## Printable guide
[docs/picasso-command-guide.pdf](docs/picasso-command-guide.pdf) — a 4-page beginner-friendly command guide you can print. After install, run `picasso guide` to open it.

## Update
Run `picasso update`. It fetches the newest script and guide and prints `Updated picasso X -> Y`.

Agent runbook: see [PICASSO.md](PICASSO.md).
