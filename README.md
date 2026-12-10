# picasso

Create and delete throwaway **Joomla and WordPress** sites on your own computer with Docker.
No agent, no Local app — just a command.

```
picasso ui               # open the picasso window: buttons instead of commands
picasso rise jm mysite   # new Joomla site (SP Page Builder, EasyStore, Helix + dummy shop)
picasso rise wp mysite   # new WordPress site (asks which plugins)
picasso burn mysite      # delete it (you type the name to confirm)
picasso                  # list your sites and whether they're awake or asleep
```

<p align="center"><img src="docs/window.png" width="440" alt="The picasso window"> <img src="docs/settings.png" width="440" alt="Settings"></p>

`mysite` is the name you give your site: small letters, numbers and dashes, like `kirki-test`.

## Install (macOS / Linux)

1. Docker is needed. If it's missing, picasso installs it automatically the first time you use it, without asking.
   Docker Desktop then shows its terms and asks for your Mac password once.
   (You can also install [Docker Desktop](https://www.docker.com/products/docker-desktop/) yourself.)
2. In Terminal:
   ```
   curl -fsSL https://raw.githubusercontent.com/iShowkot/picasso/main/install.sh | bash
   ```
   (or download the ZIP from GitHub, unzip, and run `bash install.sh`)
3. Open a new Terminal tab and run `picasso help`.

Every new site opens in your browser already logged in, at its own address like **http://shop.picasso**
(Mac only; the first time, macOS asks for your password once). `http://localhost:<port>` always works too.
Test login: `admin` / `Admin#Test12345`.

## The picasso window (no commands)
Run `picasso ui` once, or open **Picasso** from Launchpad afterwards. You get your sites as cards with
**Open, Admin (already logged in), Sleep/Wake and Burn**, a **+ New site** button (name, Joomla or WordPress,
optional plugins), live progress while a site builds, and a small **Health** page that fixes Docker or address
problems and updates picasso. Closing the window never stops a build.
Designers: open `ui/index.html` in any browser for a demo with sample data (see PICASSO.md, "Changing the UI").
The first time, picasso builds the little window on your own Mac (a few seconds, needs Apple's Command Line Tools,
which macOS offers to install if they're missing). If that isn't possible it uses a Chrome app window or your browser instead.

## What you see (in Terminal)
Every command shows one progress bar with the current step, real counts where picasso has them
(products 92/148, orders 12/24) and a timer. The details go to a log in `~/.picasso/logs/`.
When it finishes you get a summary card: address, login, what was installed, and anything that needs a look.
The WordPress plugin menu is a checklist: ↑↓ to move, Space to tick, Enter to start.
Press Ctrl+C to stop a `rise`; picasso offers to burn the half-made site.
Agents and scripts get plain one-line-per-step output automatically (or add `--plain`).

## Ready-made shops
WordPress sites with **WooCommerce** or **Kirki eCommerce** don't start empty. picasso sets the store up for the US
(USD, San Francisco address, pounds and inches for WooCommerce, US shipping) and imports the sample catalog from
[ecommerce-sample-data](https://github.com/iShowkot/ecommerce-sample-data): products, variations and photos.
WooCommerce also gets offline payments (cash on delivery, check) so you can test checkout.

They also get **sample orders** from eight US customers, spread over the last two months, in different states
(completed, processing, shipped, on hold, pending, cancelled, refunded), so the orders screens and reports aren't empty.

Skip products and orders with `--no-seed`, or just the orders with `--no-orders`.
Already have a WordPress shop site? `picasso stock <name>` adds the same setup, products and orders to it.
**FluentCart** and **SureCart** aren't pre-filled yet (see PICASSO.md for why).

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
[docs/picasso-command-guide.pdf](docs/picasso-command-guide.pdf) — a 3-page illustrated beginner guide you can print:
setup and everyday commands, the life of a site (awake, asleep, burned), then extras and troubleshooting. After install, run `picasso guide` to open it.

## Update
Run `picasso update`. It fetches the newest script and guide and prints `Updated picasso X -> Y`.

Agent runbook: see [PICASSO.md](PICASSO.md).

## Settings
Nothing to set up: picasso works out of the box. To change something, run `picasso config` to see the settings,
`picasso config ZIPS_DEFAULT ~/Zips` to change one, or `picasso config KEY --reset` to go back. They live in
`~/.picasso/config`: the zips folder, the test login, the sample shop data (`off` to skip it) and, for forks, `REPO` and
`BRANCH` that updates follow. Your own plugin menu goes in `~/.picasso/products`, one `key|Label|zip stems|pro` per line.

## For your own computer only
picasso is for **local test sites**. The sites use a fixed test login (`admin` / `Admin#Test12345`), and the picasso
window only listens on your own computer. Don't put a picasso site on the internet, and don't use it for real data.

## Your own plugins and themes
picasso never ships paid plugins. Free ones come from wordpress.org or Joomla's own sources. For Pro or other paid
plugins, download the zip yourself and keep it in your Downloads folder; picasso picks the newest matching zip when you ask for it.

## Not affiliated
picasso is an independent open-source tool. It is not affiliated with or endorsed by WordPress, Joomla, Docker,
WooCommerce, Tutor LMS, Kirki, Growfund, FluentCart or SureCart. Those names belong to their owners and are used here
only to say what picasso works with.

## Stable and main

Updates follow the `stable` branch, which moves only after a version has been tried. To get every change first, run
`picasso config BRANCH main` (back again: `picasso config BRANCH --reset`).

## Contributing
Issues and pull requests are welcome, with no promises on timing. If something goes wrong, run `picasso report` and
paste the output into your issue (it has no passwords). See PICASSO.md for how the pieces fit together.

## License
[MIT](LICENSE). Use it, change it, share it.
