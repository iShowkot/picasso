#!/usr/bin/env python3
"""picasso window server: a tiny local web server that gives picasso buttons instead of commands.

Standard library only (Python 3.7+). It listens on 127.0.0.1 only, every request needs a random token,
and every button simply runs the same `picasso` command you could type. It quits by itself when no window
is open and nothing is running.
"""
import atexit
import json
import os
import socket
import re
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOME = os.path.expanduser("~")
PH = os.environ.get("PICASSO_HOME", os.path.join(HOME, ".picasso"))
BIN = os.environ.get("PICASSO_BIN", os.path.join(PH, "picasso"))
SITES = os.path.join(PH, "sites")
LOGS = os.path.join(PH, "logs")
UI_DIR = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(UI_DIR, "index.html")
SKIP_FLAG = os.path.join(PH, "ui-no-domains")
PREP_MARK = os.path.join(PH, "prepared")
PREP_SKIP = {"on": False}   # "Skip for now" on a failed setup: stop offering setup until the window is opened again
IS_MAC = sys.platform == "darwin"
DOMAIN = os.environ.get("PICASSO_DOMAIN", "picasso")
DNS_PORT = "53535"
IDLE_AFTER_BEAT = 45      # seconds without a heartbeat (after the first one) before we quit
IDLE_BEFORE_BEAT = 240    # grace for the window to open the first time
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
RESERVED = ("router", "picasso")

TOKEN = os.environ.get("PICASSO_UI_TOKEN") or secrets.token_hex(12)
STARTED = time.time()
state_lock = threading.RLock()
last_beat = [0.0]
server_ref = [None]
PORT_HOLDER = [0]


# ---------------------------------------------------------------- helpers
def log(*a):
    sys.stderr.write(time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a) + "\n")
    sys.stderr.flush()


_docker_extra = {"t": 0.0, "dirs": []}


def docker_extra_dirs():
    """Folders holding a docker command from a Docker Desktop that is not in a usual place (found by where it runs from, or by Spotlight). Looked up at most once a minute."""
    if time.time() - _docker_extra["t"] < 60:
        return _docker_extra["dirs"]
    _docker_extra["t"] = time.time()
    apps = []
    if sys.platform == "darwin":
        for cmd in (["ps", "-axo", "command="], ["mdfind", "kMDItemCFBundleIdentifier == 'com.docker.docker'"]):
            try:
                out = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                                     timeout=6, universal_newlines=True).stdout
            except Exception:  # noqa
                continue
            for line in out.splitlines():
                m = re.match(r"^(/.*?Docker\.app)(/Contents/.*)?$", line.strip()) if cmd[0] == "mdfind" else re.match(r"^(/[^ ]*Docker\.app)/Contents/", line)
                if m and m.group(1) not in apps:
                    apps.append(m.group(1))
    _docker_extra["dirs"] = [a + "/Contents/Resources/bin" for a in apps if os.access(a + "/Contents/Resources/bin/docker", os.X_OK)]
    return _docker_extra["dirs"]


def child_env(extra=None):
    env = dict(os.environ)
    home = os.path.expanduser("~")   # every place a docker command can live: Docker Desktop (also when installed for one user), OrbStack, Rancher, Homebrew
    front = ["/opt/homebrew/bin", "/usr/local/bin", "/Applications/Docker.app/Contents/Resources/bin",
             home + "/Applications/Docker.app/Contents/Resources/bin", home + "/.docker/bin", home + "/.orbstack/bin", home + "/.rd/bin",
             "/usr/bin", "/bin", "/usr/sbin", "/sbin"] + docker_extra_dirs()
    env["PATH"] = (env.get("PATH", "") + ":" if env.get("PATH") else "") + ":".join(front)
    env["PICASSO_PLAIN"] = "1"
    env["PICASSO_NOOPEN"] = "1"
    env["PICASSO_HOME"] = PH
    env["TERM"] = "dumb"
    env["NO_COLOR"] = "1"
    if os.path.exists(SKIP_FLAG):
        env["PICASSO_DOMAINS"] = "0"
    if extra:
        env.update(extra)
    return env


def run(cmd, timeout=15, env=None):
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                           timeout=timeout, env=env or child_env(), universal_newlines=True)
        return r.returncode, r.stdout
    except FileNotFoundError:
        return 127, ""
    except subprocess.TimeoutExpired:
        return 124, ""
    except Exception as e:  # noqa
        return 1, str(e)


PREFS_PATH = os.path.join(PH, "ui-prefs.json")


def load_prefs():
    try:
        with open(PREFS_PATH, "r") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save_tulip_pref(t):
    """Remember how often the user wants tulips (numbers only, clamped)."""
    def num(v, lo, hi, dflt):
        try:
            return max(lo, min(hi, float(v)))
        except (TypeError, ValueError):
            return dflt
    d = load_prefs()
    d["tulip"] = {"f": num(t.get("f"), 0.25, 4, 1), "bias": num(t.get("bias"), -5, 5, 0), "ign": num(t.get("ign"), 0, 9, 0), "mode": t.get("mode") if t.get("mode") in ("often", "sometimes", "never") else "often"}
    try:
        os.makedirs(PH, exist_ok=True)
        with open(PREFS_PATH, "w") as f:
            json.dump(d, f)
    except OSError:
        pass


CONFIG_KEYS = ("REPO", "BRANCH", "ZIPS_DEFAULT", "ADMIN_USER", "ADMIN_PASS", "ADMIN_MAIL", "SAMPLE_DATA")
CONFIG_DEFAULTS = {"REPO": "iShowkot/picasso", "BRANCH": "main", "ZIPS_DEFAULT": os.path.join(os.path.expanduser("~"), "Downloads"),
                   "ADMIN_USER": "admin", "ADMIN_PASS": "Admin#Test12345", "ADMIN_MAIL": "admin@example.com",
                   "SAMPLE_DATA": "https://cdn.jsdelivr.net/gh/iShowkot/ecommerce-sample-data@main"}
CONFIG_VALUE = re.compile(r"^[A-Za-z0-9._@#:/+%~-]*$")


def read_config():
    out = {}
    try:
        with open(os.path.join(PH, "config")) as f:
            for line in f:
                k, _, v = line.rstrip("\r\n").partition("=")
                if k in CONFIG_KEYS and CONFIG_VALUE.match(v.replace(" ", "") if k == "ZIPS_DEFAULT" else v):
                    out[k] = v
    except OSError:
        pass
    return out


def set_config(key, value, reset):
    keys = CONFIG_KEYS if key == "all" else (key,)
    if key != "all" and key not in CONFIG_KEYS:
        return 400, {"error": "Not a setting."}
    if not reset and key == "ADMIN_PASS" and len(value) < 12:
        return 400, {"error": "The password needs at least 12 characters."}
    if not reset and not CONFIG_VALUE.match((value or "").replace(" ", "") if key == "ZIPS_DEFAULT" else (value or "")):
        return 400, {"error": "Use letters, digits and . _ @ # : / + % ~ - only."}
    for k in keys:
        rc, out = run([BIN, "config", k] + (["--reset"] if reset else [value]), timeout=20)
        if rc != 0:
            return 400, {"error": (error_from_tail(out.splitlines()) or "Couldn't save.")[:120]}
    return 200, {"ok": True}


def first_name():
    try:
        import pwd
        full = pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0].strip()
        name = full.split()[0] if full else ""
    except Exception:  # noqa
        name = ""
    if not name:
        name = os.environ.get("USER", "") or "friend"
    return name[:1].upper() + name[1:]


LATEST = {"v": ""}


def _vkey(v):
    try:
        return tuple(int(x) for x in v.split("."))
    except ValueError:
        return ()


def check_latest():
    """Ask GitHub which picasso is newest. Quiet: any failure just means 'no news'."""
    try:
        repo, branch = "iShowkot/picasso", "main"
        try:  # ~/.picasso/config can point a fork at its own repo
            with open(os.path.join(PH, "config")) as f:
                for line in f:
                    k, _, v = line.strip().partition("=")
                    if k == "REPO" and re.match(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$", v):
                        repo = v
                    elif k == "BRANCH" and re.match(r"^[A-Za-z0-9._/-]+$", v):
                        branch = v
        except OSError:
            pass
        head = ""
        for br in ([branch, "main"] if branch == "stable" else [branch]):   # a fork without a "stable" branch follows main
            try:
                req = urllib.request.Request("https://raw.githubusercontent.com/%s/%s/picasso" % (repo, br),
                                             headers={"User-Agent": "picasso-window"})
                with urllib.request.urlopen(req, timeout=6) as r:
                    head = r.read(6000).decode("utf-8", "replace")
                break
            except Exception:  # noqa
                continue
        m = re.search(r'^VERSION="([^"]+)"', head, re.M)
        if m:
            LATEST["v"] = m.group(1)
    except Exception:  # noqa
        pass


def code_watch_loop():
    """`picasso update` in Terminal replaces this file while the old code keeps running, so the window would keep old behaviour.
    When the file changes and nothing is in progress, start over (same port and token, so an open window carries on)."""
    try:
        born = os.path.getmtime(os.path.abspath(__file__))
    except OSError:
        return
    while True:
        time.sleep(5)
        try:
            if os.path.getmtime(os.path.abspath(__file__)) == born:
                continue
            time.sleep(20)   # let the update finish (and let `picasso ui` restart us itself, which it does when it runs)
            with state_lock:
                working = any(getattr(j, "status", "") == "running" for j in jobs.values() if j)
            if working or busy_now():
                continue
            restart_self()
        except Exception as e:  # noqa
            log("code watch:", e)


def latest_loop():
    while True:
        if not os.environ.get("PICASSO_NO_UPDATE_CHECK"):
            check_latest()
        time.sleep(3 * 3600)


def newer_version():
    cur, new = _vkey(picasso_version()), _vkey(LATEST["v"])
    return LATEST["v"] if cur and new and new > cur else ""


def picasso_version():
    try:
        with open(BIN, "r", errors="replace") as f:
            for line in f:
                m = re.match(r'^VERSION="([^"]+)"', line)
                if m:
                    return m.group(1)
    except OSError:
        pass
    return "?"


def parse_kv(path):
    d = {}
    try:
        with open(path, "r", errors="replace") as f:
            for line in f:
                if "=" in line:
                    k, v = line.rstrip("\n").split("=", 1)
                    d[k] = v
    except OSError:
        pass
    return d


def read_sites():
    out = []
    try:
        names = sorted(os.listdir(SITES))
    except OSError:
        return out
    for name in names:
        d = parse_kv(os.path.join(SITES, name, ".picasso"))
        if not d.get("TYPE"):
            continue
        host = d.get("HOST", "")
        url = "http://" + host if host else "http://localhost:" + d.get("PORT", "")
        out.append({"name": name, "type": d.get("TYPE"), "url": url, "friendly": bool(host),
                    "port": d.get("PORT", ""), "token": d.get("TOKEN", ""),
                    "user": d.get("USER") or "admin", "pass": d.get("PASS") or "Admin#Test12345"})
    return out


def building_elsewhere(name):
    """True while a `picasso rise` for this site is still running (started here or in Terminal)."""
    try:
        with open(os.path.join(SITES, name, ".building")) as f:
            pid = int(f.read().strip() or 0)
        if pid <= 0:
            return False
        os.kill(pid, 0)
        return True
    except (OSError, ValueError):
        return False


def site_by_name(name):
    for s in read_sites():
        if s["name"] == name:
            return s
    return None


# ---------------------------------------------------------------- docker
_docker_cache = {"t": 0.0, "mode": "off", "running": set()}


def docker_installed():
    path = child_env()["PATH"]
    return (bool(shutil.which("docker", path=path)) or os.path.isdir("/Applications/Docker.app")
            or os.path.isdir(os.path.expanduser("~/Applications/Docker.app")))


def docker_where():
    """' · from <folder>' for Health, so a wrong guess about where Docker lives is visible at a glance."""
    exe = shutil.which("docker", path=child_env()["PATH"])
    if not exe:
        return ""
    try:
        exe = os.path.realpath(exe)
    except OSError:
        pass
    m = re.match(r"^(.*?/[^/]+\.app)/", exe)
    where = (m.group(1) if m else os.path.dirname(exe)).replace(os.path.expanduser("~"), "~", 1)
    return " · " + where


def docker_state(force=False):
    with state_lock:
        if not force and time.time() - _docker_cache["t"] < 2.0:
            return _docker_cache["mode"], _docker_cache["running"]
    mode, running = "off", set()
    if not docker_installed():
        mode = "missing"
    else:
        rc, out = run(["docker", "ps", "--format", '{{.Label "com.docker.compose.project"}}'], timeout=8)
        if rc == 0:
            mode = "running"
            running = set(x.strip() for x in out.splitlines() if x.strip())
    with state_lock:
        _docker_cache.update({"t": time.time(), "mode": mode, "running": running})
    return mode, running


def resolver_ok():
    try:
        with open("/etc/resolver/" + DOMAIN, "r") as f:
            return ("port " + DNS_PORT) in f.read()
    except OSError:
        return False


def domains_needed():
    return IS_MAC and os.environ.get("PICASSO_DOMAINS", "1") != "0" and not os.path.exists(SKIP_FLAG) and not resolver_ok()


# ---------------------------------------------------------------- jobs
class Job(object):
    def __init__(self, kind, name, cmd, options=None):
        self.id = secrets.token_hex(4)
        self.kind = kind
        self.name = name
        self.cmd = cmd
        self.options = options or {}
        self.started = time.time()
        self.finished = None
        self.status = "running"      # running | ok | fail | stopped
        self.pct = 0
        self.a = 0
        self.b = 0
        self.label = "Starting"
        self.rc = None
        self.tail = []
        self.proc = None
        self.error = ""
        self.warnings = []
        self.result = {}
        self.stopping = False
        self.note = ""
        self.statusfile = os.path.join(LOGS, ".status-%s.txt" % self.id)

    def to_json(self):
        end = self.finished or time.time()
        return {"id": self.id, "kind": self.kind, "name": self.name, "status": self.status, "pct": self.pct,
                "a": self.a, "b": self.b, "label": self.label, "elapsed": int(end - self.started),
                "error": self.error, "warnings": self.warnings, "result": self.result,
                "options": self.options, "note": self.note}


jobs = {"rise": None, "tool": None}
rise_queue = []     # builds waiting for the current one (a list of cleaned options)
quick = {}          # name -> {"action": str, "started": float}
quick_errors = {}   # name -> (message, time)


def read_status(job):
    try:
        with open(job.statusfile, "r", errors="replace") as f:
            parts = f.read().strip().split("|", 3)
        if len(parts) == 4:
            job.pct = max(job.pct, min(99, int(parts[0] or 0))) if job.status == "running" else job.pct
            job.a = int(parts[1] or 0)
            job.b = int(parts[2] or 0)
            if parts[3].strip():
                job.label = parts[3].strip()
    except (OSError, ValueError):
        pass


def parse_log(name):
    """Warnings and PICASSO_RESULT values from the newest run in ~/.picasso/logs/<name>.log."""
    path = os.path.join(LOGS, name + ".log")
    warnings, results = [], {}
    try:
        with open(path, "r", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return warnings, results
    start = 0
    for i, line in enumerate(lines):
        if line.startswith("=== picasso "):
            start = i
    for line in lines[start:]:
        if line.startswith("!! ") or line.startswith("Warning: "):
            if re.search(r" on line \d+", line):
                continue
            w = re.sub(r"^(!! |Warning: )", "", line).strip()
            if w and w not in warnings:
                warnings.append(w)
        m = re.search(r"PICASSO_RESULT (\w+)=(.*)$", line)
        if m:
            vals = results.setdefault(m.group(1), [])
            if m.group(2) not in vals:
                vals.append(m.group(2))
    return warnings[:6], results


def error_from_tail(tail):
    for line in reversed(tail):
        if "✗" in line:
            return line.replace("✗", "").strip()
    for line in reversed(tail):
        if line.strip():
            return line.strip()
    return ""


def start_process(job, extra_env=None):
    os.makedirs(LOGS, exist_ok=True)
    try:
        os.remove(job.statusfile)
    except OSError:
        pass
    env = child_env({"PICASSO_STATUS": job.statusfile})
    if extra_env:
        env.update(extra_env)
    job.proc = subprocess.Popen(job.cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                env=env, start_new_session=True, universal_newlines=True, bufsize=1)

    def reader():
        try:
            for line in job.proc.stdout:
                job.tail.append(line.rstrip("\n"))
                if len(job.tail) > 300:
                    del job.tail[:100]
        except Exception:  # noqa
            pass

    t = threading.Thread(target=reader, daemon=True)
    t.start()
    while job.proc.poll() is None:
        read_status(job)
        time.sleep(0.4)
    t.join(timeout=3)
    read_status(job)
    job.rc = job.proc.returncode
    return job.rc


def run_rise(job):
    rc = start_process(job)
    with state_lock:
        job.finished = time.time()
        warnings, results = parse_log(job.name)
        job.warnings = warnings
        job.result = results
        if job.stopping:
            job.status = "stopped"
        elif rc == 0:
            job.status = "ok"
            job.pct = 100
            job.label = "Ready"
        else:
            job.status = "fail"
            job.error = error_from_tail(job.tail) or "Something went wrong."
        _docker_cache["t"] = 0.0
    if job.status == "ok" and rise_queue:
        threading.Timer(12.5, advance_queue).start()


def run_tool(job):
    before = picasso_version()
    rc = start_process(job)
    with state_lock:
        job.finished = time.time()
        job.warnings, job.result = parse_log(job.name)
        if rc == 0:
            job.status = "ok"
            job.pct = 100
            job.label = "Done"
            if job.kind == "update":
                after = picasso_version()
                job.note = ("Updated %s → %s" % (before, after)) if after != before else "You already have the newest picasso (%s)" % after
                job.result = {"changed": [after != before]}
        else:
            job.status = "fail"
            job.error = error_from_tail(job.tail) or "Something went wrong."
        _docker_cache["t"] = 0.0
    if job.kind == "update" and job.status == "ok" and job.result.get("changed") == [True]:
        threading.Thread(target=restart_self, daemon=True).start()


def restart_self():
    """After an update the server code may be new: start over on the same port and token so the window keeps working."""
    time.sleep(1.5)
    log("restarting after update")
    os.environ["PICASSO_UI_PORT"] = str(PORT_HOLDER[0])
    os.environ["PICASSO_UI_TOKEN"] = TOKEN
    try:
        os.remove(os.path.join(PH, "ui.json"))
    except OSError:
        pass
    try:
        server_ref[0].server_close()
    except Exception:  # noqa
        pass
    os.execv(sys.executable, [sys.executable] + sys.argv)


def run_quick(name, action):
    cmd = [BIN, action, name] + (["-y"] if action == "burn" else [])
    # A background update check uses the site's database; stopping or removing the site under it would start it back up half-way.
    for _ in range(180):
        with state_lock:
            if (plugs.get(name) or {}).get("status") not in ("checking", "updating"):
                break
        time.sleep(0.5)
    job = Job(action, name, cmd)
    rc = start_process(job)
    with state_lock:
        quick.pop(name, None)
        if rc != 0:
            quick_errors[name] = (error_from_tail(job.tail) or "That didn't work. Try again.", time.time())
        else:  # it worked, with something the person should know (for example: port 80 is taken, so the .picasso address won't open)
            note = next((str(l)[3:].strip() for l in reversed(list(job.tail)) if str(l).startswith("!! ")), "")
            if note:
                quick_errors[name] = (note[:200], time.time())
        _docker_cache["t"] = 0.0


def burn_after_stop(job):
    """Stop a rise in progress, then remove the half-made site."""
    proc = job.proc
    job.stopping = True
    try:
        os.killpg(proc.pid, signal.SIGINT)
    except Exception:  # noqa
        pass
    for _ in range(40):
        if proc.poll() is not None:
            break
        time.sleep(0.5)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except Exception:  # noqa
            pass
    # run_rise finishes on its own; wait for it, then burn
    for _ in range(40):
        if job.finished:
            break
        time.sleep(0.25)
    if site_by_name(job.name) or os.path.isdir(os.path.join(SITES, job.name)):
        with state_lock:
            quick[job.name] = {"action": "burn", "started": time.time()}
        run_quick(job.name, "burn")
    advance_queue()


# ---------------------------------------------------------------- state & actions
def state_json():
    mode, running = docker_state()
    sites = []
    with state_lock:
        rise = jobs["rise"]
        tool = jobs["tool"]
        building = rise.name if rise and rise.status == "running" else None
        for s in read_sites():
            awake = None if mode != "running" else ("picasso-" + s["name"]) in running
            busy = quick.get(s["name"], {}).get("action")
            err = None
            if s["name"] in quick_errors:
                msg, t = quick_errors[s["name"]]
                if time.time() - t < 20:
                    err = msg
                else:
                    quick_errors.pop(s["name"], None)
            if building == s["name"] or (not busy and building_elsewhere(s["name"])):
                busy = "building"
            sites.append({"name": s["name"], "type": s["type"], "url": s["url"], "friendly": s["friendly"],
                          "awake": awake, "busy": busy, "error": err})
        if rise and rise.status == "ok" and rise.finished and time.time() - rise.finished > 1800:
            jobs["rise"] = rise = None
        out = {"version": picasso_version(), "docker": mode, "mac": IS_MAC, "sites": sites,
               "rise": rise.to_json() if rise else None, "queue": [q["name"] for q in rise_queue], "tool": tool.to_json() if tool else None,
               "domains": {"needed": domains_needed()}, "latest": newer_version(), "prep": {"needed": not PREP_SKIP["on"] and (((not os.path.exists(PREP_MARK)) and not sites) or mode == "missing")},
               "user": first_name(), "prefs": load_prefs(), "config": {"set": read_config(), "def": CONFIG_DEFAULTS}, "plugins": {k: v for k, v in plugs.items() if any(x["name"] == k for x in sites)}}
    return out


def products():
    rc, out = run([BIN, "products"], timeout=25)
    items = []
    if rc == 0:
        for line in out.splitlines():
            p = line.split("|")
            if len(p) >= 3 and re.match(r"^[a-z0-9-]+$", p[0]):
                items.append({"key": p[0], "label": p[1], "where": p[2], "missing": "NOT FOUND" in p[2]})
    return items


def health():
    mode, running = docker_state(force=True)
    sites = read_sites()
    checks = []
    checks.append({"id": "docker", "label": "Docker", "ok": mode == "running",
                   "detail": {"running": "Running", "off": "Not running", "missing": "Not installed"}[mode] + docker_where()})
    has_friendly = any(s["friendly"] for s in sites)
    fix = None
    if mode != "running":
        fix = "docker"
    if mode == "running" and has_friendly:
        names = [x for x in run(["docker", "ps", "--filter", "label=com.docker.compose.project=picasso-router",
                                 "--format", "{{.Names}}"], timeout=8)[1].splitlines() if x.strip()]
        ok = len(names) >= 2
        checks.append({"id": "router", "label": "Address router", "ok": ok,
                       "detail": "Running" if ok else "Stopped, so .%s addresses show an error" % DOMAIN})
        if not ok:
            fix = fix or "fix"
    if IS_MAC and os.environ.get("PICASSO_DOMAINS", "1") != "0" and not os.path.exists(SKIP_FLAG):
        ok = resolver_ok()
        checks.append({"id": "resolver", "label": "Friendly addresses (.%s)" % DOMAIN, "ok": ok,
                       "detail": "Set up" if ok else "Not set up yet (needs your Mac password once)"})
        if not ok:
            fix = fix or "domains"
    elif os.path.exists(SKIP_FLAG):
        checks.append({"id": "resolver", "label": "Friendly addresses (.%s)" % DOMAIN, "ok": True, "detail": "Turned off"})
    asleep = [s["name"] for s in sites if mode == "running" and ("picasso-" + s["name"]) not in running]
    if sites:
        checks.append({"id": "sites", "label": "Sites", "ok": True,
                       "detail": ("%d awake" % (len(sites) - len(asleep))) + (", %d asleep" % len(asleep) if asleep else "")})
    return {"checks": checks, "fix": fix, "version": picasso_version()}


def open_url(url):
    cmd = ["open", url] if IS_MAC else ["xdg-open", url]
    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, env=child_env())
        return True
    except Exception:  # noqa
        return False


def setup_domains():
    if not IS_MAC:
        return False, "Only on a Mac."
    script = ('do shell script "mkdir -p /etc/resolver; printf \'nameserver 127.0.0.1\\\\nport %s\\\\n\' > /etc/resolver/%s" '
              'with prompt "Picasso wants to set up friendly site addresses like blog.%s (one time)." '
              'with administrator privileges') % (DNS_PORT, DOMAIN, DOMAIN)
    rc, out = run(["osascript", "-e", script], timeout=180)
    if rc != 0 or not resolver_ok():
        if "canceled" in out.lower() or "cancelled" in out.lower():
            return False, "Cancelled. Nothing was changed."
        return False, "Couldn't set it up. You can skip it and use localhost addresses."
    return True, "Done"


def start_rise(opts):
    name = str(opts.get("name", "")).strip()
    kind = opts.get("type")
    if not NAME_RE.match(name) or name.endswith("-") or len(name) > 40:
        return 400, {"error": "Use lowercase letters, numbers and dashes only (up to 40, no dash at the end)."}
    if name in RESERVED:
        return 400, {"error": "That name is reserved. Pick another."}
    if kind not in ("jm", "wp"):
        return 400, {"error": "Choose Joomla or WordPress."}
    with state_lock:
        cur = jobs["rise"]
        if os.path.exists(os.path.join(SITES, name)) or any(q.get("name") == name for q in rise_queue):
            return 409, {"error": "A site called '%s' already exists." % name}
        if cur and cur.status == "running":
            if len(rise_queue) >= 5:
                return 409, {"error": "Five sites are already waiting. Let some finish first."}
            rise_queue.append(clean_opts(opts, name, kind))
            return 200, {"ok": True, "queued": len(rise_queue), "after": cur.name}
        for other in read_sites():
            if building_elsewhere(other["name"]):
                return 409, {"error": "Picasso is already building '%s'." % other["name"]}
        return _launch_rise(clean_opts(opts, name, kind))


def clean_opts(opts, name, kind):
    return {"name": name, "type": kind, "plugins": [p for p in opts.get("plugins", []) if isinstance(p, str) and re.match(r"^[a-z0-9-]+$", p)],
            "shop": bool(opts.get("shop", True)), "bare": bool(opts.get("bare"))}


def _launch_rise(opts):
    """Start a build. Caller holds state_lock and has checked the name."""
    name, kind = opts["name"], opts["type"]
    if True:
        cmd = [BIN, "rise", kind, name, "--no-ask", "--no-open"]
        if kind == "wp":
            plugins = [p for p in opts.get("plugins", []) if isinstance(p, str) and re.match(r"^[a-z0-9-]+$", p)]
            if plugins:
                cmd.append("--plugins=" + ",".join(plugins))
        if kind == "jm" and opts.get("bare"):
            cmd.append("--bare")
        if not opts.get("shop", True):
            cmd.append("--no-seed")
        cmd.append("--plain")
        job = Job("rise", name, cmd, {"type": kind, "plugins": opts.get("plugins", []), "shop": bool(opts.get("shop", True)),
                                      "bare": bool(opts.get("bare"))})
        jobs["rise"] = job
    threading.Thread(target=run_rise, args=(job,), daemon=True).start()
    return 200, {"ok": True}


def advance_queue():
    """Start the next waiting site once the current one is done and out of the way."""
    with state_lock:
        cur = jobs["rise"]
        if not rise_queue:
            return
        if cur and cur.status == "running":
            return
        if cur and cur.status == "fail":
            return                      # the person decides what to do with a failed build first
        if cur and cur.status == "ok" and cur.finished and time.time() - cur.finished < 12:
            threading.Timer(12.5 - (time.time() - cur.finished), advance_queue).start()
            return                      # give the window a moment to open the finished site's admin
        while rise_queue:
            nxt = rise_queue.pop(0)
            if os.path.exists(os.path.join(SITES, nxt["name"])):
                continue
            jobs["rise"] = None
            _launch_rise(nxt)
            return


def start_tool(kind):
    with state_lock:
        cur = jobs["tool"]
        if cur and cur.status == "running":
            return 409, {"error": "Picasso is busy."}
        cmd = [BIN, {"fix": "fix", "update": "update", "prepare": "prepare"}[kind]]
        job = Job(kind, kind, cmd)
        jobs["tool"] = job
    threading.Thread(target=run_tool, args=(job,), daemon=True).start()
    return 200, {"ok": True}


def start_quick(name, action):
    if action not in ("sleep", "wake", "burn") or not NAME_RE.match(name or ""):
        return 400, {"error": "Not a valid request."}
    with state_lock:
        if not site_by_name(name):
            return 404, {"error": "No such site."}
        cur = jobs["rise"]
        if cur and cur.status == "running" and cur.name == name:
            return 409, {"error": "That site is still being built."}
        if building_elsewhere(name):
            return 409, {"error": "That site is still being built."}
        if name in quick:
            return 409, {"error": "Already working on it."}
        quick[name] = {"action": {"sleep": "sleeping", "wake": "waking", "burn": "burning"}[action], "started": time.time()}
        quick_errors.pop(name, None)
    threading.Thread(target=run_quick, args=(name, action), daemon=True).start()
    return 200, {"ok": True}


# ---------------------------------------------------------------- plugins / extensions (checked and updated from a site's details)
plugs = {}      # site name -> {"status": checking|updating|ok|fail, "items": [...], "error": str, "id": str, "t": float}


def parse_plug_items(out):
    for line in reversed(out.splitlines()):
        if line.startswith("PLUG_JSON "):
            try:
                raw = json.loads(line[len("PLUG_JSON "):])
            except ValueError:
                return None
            items = []
            for r in raw:
                upd = str(r.get("update", r.get("update_version", "")) or "")
                if upd.lower() in ("none", "false", "0", "null"):
                    upd = ""
                items.append({"id": str(r.get("id", r.get("name", ""))), "name": str(r.get("name") if "id" in r else r.get("title") or r.get("name", "")),
                              "version": str(r.get("version", "")), "update": upd, "element": str(r.get("element", r.get("name", "")))})
            return items
    return None


def run_plugins(name, action, pid):
    rc, out = run([BIN, "plugins", name, action] + ([pid] if action == "update" else []), timeout=900 if action == "update" else 180)
    with state_lock:
        cur = plugs.get(name) or {}
        items = parse_plug_items(out)
        if rc == 0 and items is not None:
            plugs[name] = {"status": "ok", "items": items, "error": "", "id": "", "t": time.time(), "done": action}
        else:
            err = error_from_tail(out.splitlines()) or "That didn't work. Try again."
            plugs[name] = {"status": "fail", "items": cur.get("items", []), "error": err[:160], "id": "", "t": time.time()}


def start_plugins(name, action, pid):
    if action not in ("check", "update") or not NAME_RE.match(name or ""):
        return 400, {"error": "Not a valid request."}
    if action == "update" and not re.match(r"^[A-Za-z0-9._-]+$", pid or ""):
        return 400, {"error": "Not a valid request."}
    with state_lock:
        s = site_by_name(name)
        if not s:
            return 404, {"error": "No such site."}
        if name in quick or building_elsewhere(name) or (jobs["rise"] and jobs["rise"].status == "running" and jobs["rise"].name == name):
            return 409, {"error": "That site is busy."}
        cur = plugs.get(name)
        if cur and cur["status"] in ("checking", "updating"):
            return 409, {"error": "Already working on it."}
        plugs[name] = {"status": "checking" if action == "check" else "updating", "items": (cur or {}).get("items", []), "error": "", "id": pid or "", "t": time.time()}
    threading.Thread(target=run_plugins, args=(name, action, pid), daemon=True).start()
    return 200, {"ok": True}


def busy_now():
    with state_lock:
        if quick or any(v["status"] in ("checking", "updating") for v in plugs.values()):
            return True
        return any(j and j.status == "running" for j in jobs.values())


# ---------------------------------------------------------------- http
class Handler(BaseHTTPRequestHandler):
    server_version = "picasso-ui"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # quiet
        pass

    def _host_ok(self):
        host = (self.headers.get("Host") or "").lower()
        return host in ("127.0.0.1:%d" % PORT_HOLDER[0], "localhost:%d" % PORT_HOLDER[0])

    def _send(self, code, body, ctype="application/json; charset=utf-8", page=False):
        if not isinstance(body, bytes):
            body = (json.dumps(body) if ctype.startswith("application/json") else body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if page:
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src data:; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def _authed(self):
        if not self._host_ok():
            return False
        origin = self.headers.get("Origin")
        if origin and origin not in ("http://127.0.0.1:%d" % PORT_HOLDER[0], "http://localhost:%d" % PORT_HOLDER[0]):
            return False
        return secrets.compare_digest(self.headers.get("X-Token", "").encode("utf-8", "replace"), TOKEN.encode("utf-8"))

    def do_GET(self):
        path, _, query = self.path.partition("?")
        if path == "/favicon.ico":
            return self._send(204, b"", "image/x-icon")
        if path == "/ping":
            if "beat=1" in query:
                last_beat[0] = time.time()
            return self._send(200, "ok", "text/plain")
        if path == "/":
            if not self._host_ok() or ("t=" + TOKEN) not in query.split("&"):
                return self._send(403, "Open picasso from the picasso window or run: picasso ui", "text/plain")
            try:
                with open(INDEX, "r", encoding="utf-8") as f:
                    html = f.read()
            except OSError:
                return self._send(500, "picasso's window files are missing. Run: picasso update", "text/plain")
            last_beat[0] = time.time()
            return self._send(200, html.replace("__TOKEN__", TOKEN), "text/html; charset=utf-8", page=True)
        if not path.startswith("/api/") or not self._authed():
            return self._send(403, {"error": "Not allowed."})
        last_beat[0] = time.time()
        if path == "/api/state":
            return self._send(200, state_json())
        if path == "/api/products":
            return self._send(200, {"items": products()})
        if path == "/api/health":
            return self._send(200, health())
        if path == "/api/log":
            name = ""
            for part in query.split("&"):
                if part.startswith("name="):
                    name = part[5:]
            if not NAME_RE.match(name):
                return self._send(400, {"error": "bad name"})
            try:
                with open(os.path.join(LOGS, name + ".log"), "r", errors="replace") as f:
                    lines = f.read().splitlines()
                start = 0
                for i, line in enumerate(lines):
                    if line.startswith("=== picasso "):
                        start = i
                text = "\n".join(lines[start:][-60:])
            except OSError:
                text = "No log yet."
            return self._send(200, {"text": text})
        return self._send(404, {"error": "Not found."})

    def do_POST(self):
        path = self.path.partition("?")[0]
        if not path.startswith("/api/") or not self._authed():
            return self._send(403, {"error": "Not allowed."})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n).decode("utf-8")) if n else {}
        except Exception:  # noqa
            return self._send(400, {"error": "Bad request."})
        last_beat[0] = time.time()
        if path == "/api/rise":
            code, out = start_rise(body)
            return self._send(code, out)
        if path in ("/api/sleep", "/api/wake", "/api/burn"):
            code, out = start_quick(str(body.get("name", "")), path.rsplit("/", 1)[1])
            return self._send(code, out)
        if path == "/api/open":
            s = site_by_name(str(body.get("name", "")))
            if not s:
                return self._send(404, {"error": "No such site."})
            url = s["url"]
            if body.get("where") == "admin":
                if s["type"] == "joomla":
                    url += "/administrator/?picasso_login=" + s["token"]
                else:
                    url += "/?picasso_login=" + s["token"]
            return self._send(200, {"ok": open_url(url)})
        if path == "/api/prefs":
            if isinstance(body.get("tulip"), dict):
                save_tulip_pref(body["tulip"])
            return self._send(200, {"ok": True})
        if path == "/api/dismiss":
            with state_lock:
                for k in ("rise", "tool"):
                    j = jobs[k]
                    if j and j.status != "running":
                        jobs[k] = None
            advance_queue()
            return self._send(200, {"ok": True})
        if path == "/api/stop":
            with state_lock:
                j = jobs["rise"]
            if not j or j.status != "running":
                return self._send(409, {"error": "Nothing to stop."})
            threading.Thread(target=burn_after_stop, args=(j,), daemon=True).start()
            return self._send(200, {"ok": True})
        if path == "/api/burn-leftover":
            # remove a half-made site after a failed build
            name = str(body.get("name", ""))
            if NAME_RE.match(name) and os.path.isdir(os.path.join(SITES, name)):
                with state_lock:
                    quick[name] = {"action": "burn", "started": time.time()}
                threading.Thread(target=run_quick, args=(name, "burn"), daemon=True).start()
            with state_lock:
                j = jobs["rise"]
                if j and j.status != "running" and j.name == name:
                    jobs["rise"] = None
            advance_queue()
            return self._send(200, {"ok": True})
        if path == "/api/docker/start":
            ok = False
            if IS_MAC:
                # by name first; then by where it actually is (Docker in the user's own Applications folder isn't always known by name)
                apps = ["/Applications/Docker.app", os.path.expanduser("~/Applications/Docker.app")] + [d[:-len("/Contents/Resources/bin")] for d in docker_extra_dirs()]
                for cmd in [["open", "-a", "Docker"]] + [["open", a] for a in apps if os.path.isdir(a)]:
                    if run(cmd, timeout=15)[0] == 0:
                        ok = True
                        break
            return self._send(200, {"ok": ok})
        if path == "/api/docker/get":
            return self._send(200, {"ok": open_url("https://www.docker.com/products/docker-desktop/")})
        if path == "/api/fix":
            code, out = start_tool("fix")
            return self._send(code, out)
        if path == "/api/check":
            check_latest()
            return self._send(200, {"ok": True, "latest": newer_version()})
        if path == "/api/config":
            code, out = set_config(str(body.get("key") or ""), str(body.get("value") or ""), bool(body.get("reset")) or not body.get("value"))
            return self._send(code, out)
        if path == "/api/plugins":
            code, out = start_plugins(body.get("name"), body.get("action"), body.get("id"))
            return self._send(code, out)
        if path == "/api/prepare" and body.get("skip"):
            try:
                open(PREP_MARK, "w").write("skipped\n")
            except OSError:
                pass
            PREP_SKIP["on"] = True
            return self._send(200, {"ok": True})
        if path == "/api/pick-folder":
            if not IS_MAC:
                return self._send(400, {"error": "Only on a Mac."})
            rc, out = run(["osascript", "-e", 'tell me to activate', "-e",
                           'POSIX path of (choose folder with prompt "Where are your plugin zips?")'], timeout=300)
            path_ = out.strip().splitlines()[-1].rstrip("/") if rc == 0 and out.strip() else ""
            return self._send(200, {"ok": bool(path_), "path": path_ if path_.startswith("/") else ""})
        if path == "/api/prepare":
            code, out = start_tool("prepare")
            return self._send(code, out)
        if path == "/api/update":
            code, out = start_tool("update")
            return self._send(code, out)
        if path == "/api/domains/setup":
            ok, msg = setup_domains()
            return self._send(200, {"ok": ok, "message": msg})
        if path == "/api/domains/skip":
            try:
                open(SKIP_FLAG, "w").write("skipped\n")
            except OSError:
                pass
            return self._send(200, {"ok": True})
        if path == "/api/domains/unskip":
            try:
                os.remove(SKIP_FLAG)
            except OSError:
                pass
            return self._send(200, {"ok": True})
        if path == "/api/report":
            rc, out = run([BIN, "doctor"], timeout=90)
            return self._send(200, {"text": out})
        return self._send(404, {"error": "Not found."})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def write_ui_json(port):
    path = os.path.join(PH, "ui.json")
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"port": port, "token": TOKEN, "pid": os.getpid()}, f)
    os.replace(tmp, path)


def cleanup():
    try:
        path = os.path.join(PH, "ui.json")
        with open(path) as f:
            if json.load(f).get("pid") == os.getpid():
                os.remove(path)
    except Exception:  # noqa
        pass


def port_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1.5):
            return True
    except OSError:
        return False


def router_heal_loop():
    """If the address router is down while sites that use it are awake, and nothing else holds port 80, start it again quietly."""
    last = 0.0
    time.sleep(40)
    while True:
        try:
            mode, running = docker_state(True)
            need = mode == "running" and any(s["friendly"] and ("picasso-" + s["name"]) in running for s in read_sites())
            if need and time.time() - last > 600 and not busy_now():
                names = [x for x in run(["docker", "ps", "--filter", "label=com.docker.compose.project=picasso-router",
                                         "--format", "{{.Names}}"], timeout=8)[1].splitlines() if x.strip()]
                if len(names) < 2 and not port_open(80):
                    last = time.time()
                    log("router is down; starting it again")
                    run([BIN, "fix"], timeout=180)
        except Exception as e:  # noqa
            log("router heal:", e)
        time.sleep(60)


def plugins_loop():
    """Quietly look for plugin / extension updates on awake sites: soon after start, then every few hours."""
    time.sleep(25)
    while True:
        try:
            mode, running = docker_state(True)
            if mode == "running":
                for s in read_sites():
                    if ("picasso-" + s["name"]) not in running:
                        continue
                    with state_lock:
                        cur = plugs.get(s["name"])
                        if cur and time.time() - cur["t"] < 3 * 3600:
                            continue
                    if start_plugins(s["name"], "check", "")[0] == 200:
                        for _ in range(240):
                            time.sleep(1)
                            with state_lock:
                                if plugs.get(s["name"], {}).get("status") not in ("checking", "updating"):
                                    break
        except Exception as e:  # noqa
            log("plugin check:", e)
        time.sleep(30 * 60)


def idle_watch(httpd):
    while True:
        time.sleep(3)
        if busy_now():
            continue
        now = time.time()
        if last_beat[0]:
            if now - last_beat[0] > IDLE_AFTER_BEAT:
                break
        elif now - STARTED > IDLE_BEFORE_BEAT:
            break
    log("no window open and nothing running: quitting")
    httpd.shutdown()


def main():
    os.makedirs(PH, exist_ok=True)
    os.makedirs(LOGS, exist_ok=True)
    want = int(os.environ.pop("PICASSO_UI_PORT", "0") or 0)
    os.environ.pop("PICASSO_UI_TOKEN", None)
    httpd = None
    for attempt in range(20):
        try:
            httpd = Server(("127.0.0.1", want), Handler)
            break
        except OSError:
            if not want:
                raise
            time.sleep(0.5)
    if httpd is None:
        httpd = Server(("127.0.0.1", 0), Handler)
    PORT_HOLDER[0] = httpd.server_address[1]
    server_ref[0] = httpd
    write_ui_json(PORT_HOLDER[0])
    atexit.register(cleanup)
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: threading.Thread(target=httpd.shutdown, daemon=True).start())
    threading.Thread(target=idle_watch, args=(httpd,), daemon=True).start()
    threading.Thread(target=plugins_loop, daemon=True).start()
    threading.Thread(target=code_watch_loop, daemon=True).start()
    threading.Thread(target=router_heal_loop, daemon=True).start()
    threading.Thread(target=latest_loop, daemon=True).start()
    log("picasso window server on 127.0.0.1:%d (picasso %s)" % (PORT_HOLDER[0], picasso_version()))
    try:
        httpd.serve_forever()
    finally:
        cleanup()


if __name__ == "__main__":
    main()
