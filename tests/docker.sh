#!/bin/bash
# Checks how picasso finds, starts, repairs and installs Docker, against stand-in commands (no real Docker needed).
# Run: bash tests/docker.sh
here="$(cd "$(dirname "$0")/.." && pwd)"; T="$(mktemp -d)"; pass=0; fail=0
mkdir -p "$T/bin"
cat > "$T/fakedocker" <<'S'
#!/bin/bash
case "$1" in --version) echo "Docker version 99";; info) [ -f "$T_UP" ] && exit 0 || exit 1;; esac
S
chmod +x "$T/fakedocker"
printf '#!/bin/bash\necho Darwin\n' > "$T/bin/uname"
printf '#!/bin/bash\n[ "$1" = -a ] && { ( sleep 3; touch "$T_UP" ) & }\nexit 0\n' > "$T/bin/open"
printf '#!/bin/bash\n[ -f "$T_APPOPEN" ]\n' > "$T/bin/pgrep"
printf '#!/bin/bash\nexit 0\n' > "$T/bin/osascript"; printf '#!/bin/bash\nexit 0\n' > "$T/bin/mdfind"; printf '#!/bin/bash\nexit 0\n' > "$T/bin/pkill"
printf '#!/bin/bash\n[ -n "$T_PS" ] && echo "$T_PS/Contents/MacOS/com.docker.backend"\nexit 0\n' > "$T/bin/ps"
chmod +x "$T/bin/"*
# everything else from the system, except any real docker
mkdir -p "$T/sys"; for d in /bin /usr/bin; do for f in "$d"/*; do b="$(basename "$f")"; [ "$b" = docker ] || [ -e "$T/sys/$b" ] || ln -s "$f" "$T/sys/$b"; done; done
sed -n '/^docker_up() {/,/^# ---------- product zips/p' "$here/picasso" | sed '$d' > "$T/fn.sh"
mkapp() { mkdir -p "$1/Contents/Resources/bin" "$1/Contents/MacOS"; : > "$1/Contents/Info.plist"; cp "$T/fakedocker" "$1/Contents/Resources/bin/docker"; }
run() {  # name, expected words in order, setup code
  local name="$1" want="$2" out; rm -rf "$T/home" "$T/up" "$T/appopen" "$T/vol"; mkdir -p "$T/home"
  out="$(HOME="$T/home" T_UP="$T/up" T_APPOPEN="$T/appopen" T="$T" PATH="$T/bin:$T/sys" SETUP="$3" bash -c '
    note(){ echo "NOTE:$*"; }; die(){ echo "DIE:$*"; exit 1; }
    mkapp() { mkdir -p "$1/Contents/Resources/bin" "$1/Contents/MacOS"; : > "$1/Contents/Info.plist"; cp "$T/fakedocker" "$1/Contents/Resources/bin/docker"; }
    install_docker(){ echo INSTALL; mkapp "$HOME/Applications/Docker.app"; }
    source "$T/fn.sh"; eval "$SETUP"; DOCKER_WAIT=14 ensure_docker && echo READY' 2>&1 | tr '\n' ' ')"
  if echo "$out" | grep -qE "$want"; then pass=$((pass+1)); echo "PASS $name"; else fail=$((fail+1)); echo "FAIL $name: $out"; fi
}
run "no Docker: installs, starts"            'INSTALL .*Starting Docker.*READY' ''
run "in ~/Applications, closed: starts it"   '^NOTE:Starting Docker .*READY'     'mkapp "$HOME/Applications/Docker.app"'
run "already running: touches nothing"       '^READY'                            'mkapp "$HOME/Applications/Docker.app"; touch "$T_UP"'
run "running from an unusual folder: found"  '^READY'                            'mkapp "$T/vol/Docker.app"; export T_PS="$T/vol/Docker.app"; touch "$T_UP" "$T_APPOPEN"'
run "damaged and closed: replaced"           'Removing the damaged Docker .*INSTALL .*READY' 'mkapp "$HOME/Applications/Docker.app"; printf "#!/bin/bash\nexit 1\n" > "$HOME/Applications/Docker.app/Contents/Resources/bin/docker"'
run "odd install but open: never removed"    '^NOTE:(Accept|Waiting|Starting)[^I]*$|^READY' 'mkapp "$HOME/Applications/Docker.app"; rm "$HOME/Applications/Docker.app/Contents/Info.plist"; touch "$T_APPOPEN" "$T_UP"'
run "terms not accepted: says so"            'Accept Docker'           'mkapp "$HOME/Applications/Docker.app"; touch "$T_APPOPEN"'
rm -rf "$T"; echo "$pass passed, $fail failed"; [ $fail = 0 ]
