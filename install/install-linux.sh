#!/bin/sh
# Portflow coach dashboard installeren op Linux (spec 020, I1-I8).
#
#   Installeren of bijwerken:
#     curl -fsSL https://github.com/petersnoek-hu/portflow-coach-dashboard/releases/latest/download/install-linux.sh | sh
#   Verwijderen:
#     curl -fsSL https://github.com/petersnoek-hu/portflow-coach-dashboard/releases/latest/download/install-linux.sh | sh -s -- --verwijderen
#
# Gebruikersinstallatie zonder sudo. Voor tests kunnen mappen en downloadadres worden omgezet met
# PORTFLOW_INSTALL_ROOT, PORTFLOW_APPLICATIONS, PORTFLOW_ICONS, PORTFLOW_RELEASE_URL,
# PORTFLOW_PORT en PORTFLOW_NO_START.
set -eu

REPO="petersnoek-hu/portflow-coach-dashboard"
BASE="${PORTFLOW_RELEASE_URL:-https://github.com/$REPO/releases/latest/download}"
NAME="Portflow coach dashboard"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
ROOT="${PORTFLOW_INSTALL_ROOT:-$DATA_HOME/$NAME}"
APPLICATIONS="${PORTFLOW_APPLICATIONS:-$DATA_HOME/applications}"
ICONS="${PORTFLOW_ICONS:-$DATA_HOME/icons/hicolor/256x256/apps}"
STARTER="$APPLICATIONS/portflow-coach-dashboard.desktop"
ICON="$ICONS/portflow-coach-dashboard.png"
PORT="${PORTFLOW_PORT:-5050}"
ZIP="portflow-coach-dashboard.zip"
PYTHON_VERSION="3.13"

# I8 – logboek -----------------------------------------------------------------------------
LOG="$PWD/install.log"
if ! { : >> "$LOG"; } 2> /dev/null; then LOG="$HOME/install.log"; fi

log() {
    stamp="$(date '+%Y-%m-%d %H:%M:%S')"
    printf '%s\n' "$*" | while IFS= read -r line; do
        printf '%s [%s] %s\n' "$stamp" "$PWD" "$line"
    done >> "$LOG" 2> /dev/null || true
}

say() { printf '%s\n' "$*"; if [ -n "$*" ]; then log "MELDING: $*"; fi; }
step() { printf '\n→ %s\n' "$*"; log "STAP: $*"; }
check() { log "CONTROLE: $1: $2"; }
fail() {
    printf '\n✗ %s\n' "$*" >&2
    log "FOUT: $*"
    printf '  Wat er gebeurde, staat in %s\n' "$LOG" >&2
    exit 1
}

run() {
    log "OPDRACHT: $*"
    status=0
    output="$("$@" 2>&1 < /dev/null)" || status=$?
    if [ -n "$output" ]; then log "$(printf '%s\n' "$output" | sed 's/^/  | /')"; fi
    log "AFLOOP: exitcode $status"
    return "$status"
}

ask() {
    answer=""
    if [ -t 1 ] && [ -r /dev/tty ]; then
        printf '%s [j/n] ' "$1" > /dev/tty
        read -r answer < /dev/tty || answer=""
    fi
    log "VRAAG: $1 ANTWOORD: ${answer:-(geen)}"
    case "$answer" in j|J|ja|Ja|JA|y|Y|yes|Yes|YES) return 0 ;; *) return 1 ;; esac
}

finish() {
    code=$?
    if [ -n "${TMP:-}" ] && [ -d "$TMP" ]; then rm -rf "$TMP"; fi
    if [ "${DONE:-0}" != 1 ] && [ "${FRESH:-0}" = 1 ]; then
        rm -rf "$ROOT/venv"
        log "OPGERUIMD: $ROOT/venv"
    fi
    if [ "$code" = 0 ]; then log "EINDE: gelukt"; else log "EINDE: mislukt (exitcode $code)"; fi
    log "=================================================================="
}
trap finish EXIT

log "=================================================================="
log "Portflow coach dashboard – installatiescript Linux, gestart met: ${*:-(geen opties)}"
log "Systeem: $(uname -srv) ($(uname -m)), gebruiker $(id -un)"
log "Programma en gegevens: $ROOT; starter: $STARTER; downloads: $BASE; poort: $PORT"

installed_running() {
    ps -eo args= | grep -F "$ROOT/app/app.py" | grep -v grep | grep -q .
}

installation_pids() {
    ps -eo pid=,args= | grep -F "$ROOT/" | grep -v grep \
        | sed 's/^[[:space:]]*\([0-9][0-9]*\).*/\1/'
}

stop_running() {
    if installed_running; then
        check "geïnstalleerd dashboard draait" "ja"
        say "  Het dashboard draait nog; het wordt gestopt."
        run curl -fsS --max-time 2 -X POST "http://127.0.0.1:$PORT/afsluiten" || true
        sleep 2
    else
        check "geïnstalleerd dashboard draait" "nee"
    fi
    # Stop ook de inlogbrowser die een profiel uit de installatie gebruikt, maar niet eigen browsers.
    pids="$(installation_pids)"
    check "processen van de installatie" "${pids:-geen}"
    for pid in $pids; do run kill "$pid" || true; done
    [ -z "$pids" ] || sleep 1
}

other_on_port() {
    curl -fsS --max-time 2 "http://127.0.0.1:$PORT/versie" 2> /dev/null \
        | grep -q '"portflow-coach-dashboard"' && ! installed_running
}

student_count() {
    if [ ! -f "$ROOT/data/dashboard.sqlite3" ]; then echo geen; return; fi
    "$ROOT/venv/bin/python" -c 'import sqlite3, sys; print(sqlite3.connect(sys.argv[1]).execute("SELECT COUNT(*) FROM students").fetchone()[0])' \
        "$ROOT/data/dashboard.sqlite3" 2> /dev/null || echo onbekend
}

choices_saved() {
    [ -f "$ROOT/data/dashboard.sqlite3" ] || return 1
    count="$("$ROOT/venv/bin/python" -c 'import sqlite3, sys; print(sqlite3.connect(sys.argv[1]).execute("SELECT COUNT(*) FROM settings WHERE key IN (\x27login_browser\x27, \x27dashboard_browser\x27)").fetchone()[0])' \
        "$ROOT/data/dashboard.sqlite3" 2> /dev/null || echo 0)"
    [ "${count:-0}" -gt 0 ]
}

choose() {
    CHOSEN=0
    if [ -t 1 ] && [ -r /dev/tty ]; then
        while :; do
            printf '\n%s\n' "$1" > /dev/tty
            i=0
            printf '%s\n' "$3" | tr '|' '\n' | while IFS= read -r option; do
                i=$((i + 1))
                printf '  %s) %s\n' "$i" "$option" > /dev/tty
            done
            total="$(printf '%s\n' "$3" | tr '|' '\n' | wc -l | tr -d ' ')"
            printf 'Kies 1-%s (Enter = %s): ' "$total" "$2" > /dev/tty
            read -r answer < /dev/tty || answer=""
            case "$answer" in
                "") CHOSEN=0; break ;;
                *[!0-9]*) ;;
                *) if [ "$answer" -ge 1 ] && [ "$answer" -le "$total" ]; then CHOSEN="$answer"; break; fi ;;
            esac
            printf 'Kies een nummer van 1 tot %s, of druk op Enter.\n' "$total" > /dev/tty
        done
    fi
    log "VRAAG: $1 ANTWOORD: $(if [ "$CHOSEN" = 0 ]; then echo "Enter ($2)"; else echo "$CHOSEN"; fi)"
}

# --verwijderen ---------------------------------------------------------------------------
if [ "${1:-}" = "--verwijderen" ]; then
    say "Portflow coach dashboard verwijderen"
    stop_running
    run rm -rf "$ROOT/app" "$ROOT/app-oud" "$ROOT/app-nieuw" "$ROOT/app-mislukt" "$ROOT/venv" || true
    for path in "$STARTER" "$ICON"; do
        if [ -e "$path" ]; then run rm -f "$path" || true; fi
    done
    KEPT=""
    for path in "$ROOT/app" "$ROOT/app-oud" "$ROOT/app-nieuw" "$ROOT/app-mislukt" "$ROOT/venv" "$STARTER" "$ICON"; do
        if [ -e "$path" ]; then KEPT="$KEPT\n  $path"; fi
    done
    if [ -n "$KEPT" ]; then
        say "Niet alles kon worden verwijderd; dit staat er nog:$KEPT"
        say "Sluit het dashboard en voer dit daarna nog een keer uit."
    else
        say "Het programma en de starter zijn verwijderd."
    fi
    if [ -d "$ROOT/data" ] && ask "Ook je gegevens verwijderen (studenten, instellingen, Portflow-verbinding)?"; then
        run rm -rf "$ROOT"
        say "Je gegevens zijn verwijderd."
    elif [ -d "$ROOT/data" ]; then
        say "Je gegevens blijven staan in: $ROOT/data"
    fi
    say "Het logboek staat in $LOG"
    if [ -n "$KEPT" ]; then exit 1; fi
    exit 0
fi

say "Portflow coach dashboard installeren"

ARCH="$(uname -m)"
check "processorarchitectuur" "$ARCH"
[ "$ARCH" = "x86_64" ] || fail "Deze installer ondersteunt Linux op x86_64. Je systeem gebruikt $ARCH."

# Systeemcommando's en browsercontrole ----------------------------------------------------
step "Systeemcommando's controleren"
for command in curl unzip sha256sum; do
    if ! command -v "$command" > /dev/null 2>&1; then
        case "$command" in
            curl) hint="Installeer curl met het pakketbeheer van je Linux-distributie." ;;
            unzip) hint="Installeer unzip met het pakketbeheer van je Linux-distributie." ;;
            sha256sum) hint="Installeer coreutils met het pakketbeheer van je Linux-distributie." ;;
        esac
        fail "Het commando '$command' ontbreekt. $hint"
    fi
    check "$command" "$(command -v "$command")"
done

find_program() {
    for command in "$@"; do
        found="$(command -v "$command" 2> /dev/null || true)"
        if [ -n "$found" ] && [ -x "$found" ]; then printf '%s\n' "$found"; return 0; fi
    done
    for path in "$@"; do
        case "$path" in /*) if [ -x "$path" ]; then printf '%s\n' "$path"; return 0; fi ;; esac
    done
    return 1
}

step "Browsers controleren"
LOGIN_IDS=""
LOGIN_NAMES=""
for id in chrome edge firefox; do
    case "$id" in
        chrome)
            name="Chrome"
            browser="$(find_program google-chrome google-chrome-stable chrome /usr/bin/google-chrome /usr/bin/google-chrome-stable /opt/google/chrome/chrome /opt/google/chrome/google-chrome || true)" ;;
        edge)
            name="Edge"
            browser="$(find_program microsoft-edge microsoft-edge-stable msedge /usr/bin/microsoft-edge /opt/microsoft/msedge/microsoft-edge || true)" ;;
        firefox)
            name="Firefox"
            browser="$(find_program firefox /usr/bin/firefox /opt/firefox/firefox /usr/lib/firefox/firefox || true)" ;;
    esac
    if [ -n "$browser" ]; then
        LOGIN_IDS="$LOGIN_IDS $id"
        LOGIN_NAMES="$LOGIN_NAMES|$name"
        check "$name" "gevonden: $browser"
    else
        check "$name" "niet gevonden"
    fi
done
if [ -z "$LOGIN_IDS" ]; then
    fail "Het dashboard heeft Chrome, Edge of Firefox nodig om in te loggen bij Portflow.
  Installeer er een en voer deze regel daarna opnieuw uit:
    Chrome:  https://www.google.com/chrome/
    Edge:    https://www.microsoft.com/edge
    Firefox: https://www.mozilla.org/firefox/"
fi

# Vereiste XDG-mappen en commandovariabelen vooraf opslaan.
mkdir -p "$ROOT" "$DATA_HOME"
TMP="$(mktemp -d)"
FRESH=0
[ -d "$ROOT/app" ] || FRESH=1
DONE=0
check "eerdere installatie" "$([ "$FRESH" = 1 ] && echo nee || echo "ja, in $ROOT/app")"

# U7 – resten van eerdere, mislukte pogingen opruimen; een vastgelopen update herstellen.
if [ ! -d "$ROOT/app" ] && [ -d "$ROOT/app-oud" ]; then
    check "app ontbreekt, app-oud staat er wel" "vastgelopen update; app-oud wordt teruggezet"
    run mv "$ROOT/app-oud" "$ROOT/app" || true
fi
CLEANED=""
for left in "$ROOT/app-nieuw" "$ROOT/app-mislukt" "$ROOT/data/bijwerken/$ZIP"; do
    if [ -e "$left" ]; then run rm -rf "$left" && CLEANED="$CLEANED ${left##*/}" || true; fi
done
check "resten van eerdere pogingen opgeruimd" "${CLEANED:-geen}"

# uv ---------------------------------------------------------------------------------------
step "Hulpprogramma uv controleren"
UV="$(command -v uv || true)"
if [ -z "$UV" ] && [ -x "$HOME/.local/bin/uv" ]; then UV="$HOME/.local/bin/uv"; fi
check "uv" "${UV:-niet gevonden}"
if [ -z "$UV" ]; then
    say "  uv wordt geïnstalleerd (in je eigen gebruikersmap)."
    run sh -c 'curl -fsSL https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh' \
        || fail "uv kon niet worden geïnstalleerd. Controleer je internetverbinding en probeer het opnieuw."
    UV="$HOME/.local/bin/uv"
    [ -x "$UV" ] || fail "uv is geïnstalleerd, maar niet gevonden in $HOME/.local/bin."
fi
run "$UV" --version || true

# Release ophalen en controleren ------------------------------------------------------------
step "Nieuwste versie downloaden"
run curl -fsSL "$BASE/$ZIP" -o "$TMP/$ZIP" \
    && run curl -fsSL "$BASE/$ZIP.sha256" -o "$TMP/$ZIP.sha256" \
    || fail "Downloaden is niet gelukt. Controleer je internetverbinding en probeer het opnieuw."
EXPECTED="$(awk '{print $1; exit}' "$TMP/$ZIP.sha256")"
ACTUAL="$(sha256sum "$TMP/$ZIP" | awk '{print $1}')"
check "controlesom" "verwacht $EXPECTED, gevonden $ACTUAL"
[ -n "$EXPECTED" ] && [ "$EXPECTED" = "$ACTUAL" ] || fail "De download is beschadigd (de controlesom klopt niet). Probeer het opnieuw."
mkdir "$TMP/app"
run unzip -q "$TMP/$ZIP" -d "$TMP/app" || fail "Uitpakken is niet gelukt."
[ -f "$TMP/app/app.py" ] || fail "De download bevat geen dashboard."
[ -f "$TMP/app/install/icon.png" ] || fail "De download bevat geen Linux-icoon."
VERSION="$(sed -n 's/^VERSION = "\(.*\)"/\1/p' "$TMP/app/dashboard/version.py")"
check "versie in de download" "${VERSION:-onbekend}"
printf '{"uv": "%s"}\n' "$UV" > "$TMP/app/.installed"

# Python en pakketten -----------------------------------------------------------------------
step "Python en pakketten installeren (de eerste keer ongeveer 100 MB)"
mkdir -p "$ROOT/data"
run env UV_PROJECT_ENVIRONMENT="$ROOT/venv" "$UV" sync --frozen --no-dev --python "$PYTHON_VERSION" \
    --python-preference only-managed --project "$TMP/app" \
    || fail "Python of de pakketten konden niet worden geïnstalleerd. Controleer je internetverbinding en probeer het opnieuw."

# Bestaande gegevens overnemen --------------------------------------------------------------
STUDENTS="$(student_count)"
check "studenten in $ROOT/data" "$STUDENTS"
if [ "$STUDENTS" != geen ] && [ "$STUDENTS" != 0 ]; then
    check "gegevens overnemen" "niet nodig, de gegevens van de installatie blijven staan"
else
    SOURCE=""
    if [ -f "$PWD/data/dashboard.sqlite3" ]; then
        check "gegevens in $PWD/data" "ja"
        if ask "Gegevens gevonden in $PWD/data. Overnemen (een kopie; het origineel blijft staan)?"; then SOURCE="$PWD/data"; fi
    elif [ -t 1 ] && [ -r /dev/tty ]; then
        printf '\nHeb je het dashboard al eerder vanuit een map gebruikt? Typ of plak het pad van die map\nen druk op Enter. Alleen Enter slaat dit over: ' > /dev/tty
        read -r FOLDER < /dev/tty || FOLDER=""
        log "VRAAG: map met eerdere gegevens ANTWOORD: ${FOLDER:-(overgeslagen)}"
        if [ -n "$FOLDER" ]; then
            if [ -f "$FOLDER/data/dashboard.sqlite3" ]; then SOURCE="$FOLDER/data"
            elif [ -f "$FOLDER/dashboard.sqlite3" ]; then SOURCE="$FOLDER"
            else say "  Daar staan geen gegevens van het dashboard; je begint met een lege database."
            fi
        fi
    fi
    if [ -n "$SOURCE" ]; then
        stop_running
        if [ -f "$ROOT/data/dashboard.sqlite3" ]; then
            ASIDE="$ROOT/data-voor-overnemen-$(date '+%Y%m%d-%H%M%S')"
            run mv "$ROOT/data" "$ASIDE" || fail "De lege gegevensmap kon niet opzij worden gezet."
            say "  De lege gegevens van de installatie staan apart in $ASIDE."
            mkdir -p "$ROOT/data"
        fi
        run cp -R "$SOURCE/." "$ROOT/data/" || fail "Je gegevens konden niet worden gekopieerd."
        for profile in browser-profile browser-profile-edge; do
            run rm -f "$ROOT/data/$profile/SingletonLock" "$ROOT/data/$profile/SingletonSocket" "$ROOT/data/$profile/SingletonCookie"
        done
        run rm -f "$ROOT/data/browser-profile-firefox/parent.lock"
        say "  Gegevens overgenomen uit $SOURCE."
    fi
fi

# Eenmalige browserkeuze --------------------------------------------------------------------
if choices_saved; then
    check "browserkeuze" "staat al in de database; niets gevraagd"
else
    step "Browsers kiezen"
    say "  Je kunt dit later wijzigen in Instellingen › Browsers."
    set -- $LOGIN_IDS
    LOGIN=auto
    if [ "$#" -gt 1 ]; then
        FIRST="${LOGIN_NAMES#|}"; FIRST="${FIRST%%|*}"
        choose "Met welke browser wil je inloggen bij Portflow?" "automatisch, nu $FIRST" "${LOGIN_NAMES#|}"
        if [ "$CHOSEN" != 0 ]; then eval "LOGIN=\${$CHOSEN}"; fi
    fi
    DASH_IDS="os-default same-as-login"
    DASH_NAMES="Standaardbrowser van Linux|Zelfde als de inlogbrowser"
    for id in $LOGIN_IDS; do
        case "$id" in chrome) name="Chrome" ;; edge) name="Edge" ;; firefox) name="Firefox" ;; esac
        DASH_IDS="$DASH_IDS $id"
        DASH_NAMES="$DASH_NAMES|$name"
    done
    choose "In welke browser wil je het dashboard openen?" "standaardbrowser" "$DASH_NAMES"
    set -- $DASH_IDS
    DASHBOARD=os-default
    if [ "$CHOSEN" != 0 ]; then eval "DASHBOARD=\${$CHOSEN}"; fi
    printf '{"login_browser": "%s", "dashboard_browser": "%s"}\n' "$LOGIN" "$DASHBOARD" > "$ROOT/data/browserkeuze.json"
    check "browserkeuze" "inloggen: $LOGIN, dashboard: $DASHBOARD"
fi

# Nieuwe code op zijn plek; de vorige versie blijft als app-oud staan.
stop_running
if [ -d "$ROOT/app" ]; then
    run rm -rf "$ROOT/app-oud"
    run mv "$ROOT/app" "$ROOT/app-oud"
fi
run mv "$TMP/app" "$ROOT/app"

# Linux starter en app-icoon ----------------------------------------------------------------
step "Starter in het toepassingenmenu maken"
run mkdir -p "$APPLICATIONS" "$ICONS" "$ROOT/data"
run cp "$ROOT/app/install/icon.png" "$ICON" || fail "Het app-icoon kon niet worden geïnstalleerd."
cat > "$ROOT/start" <<'LAUNCH'
#!/bin/sh
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
nohup "$ROOT/venv/bin/python" "$ROOT/app/app.py" >> "$ROOT/data/dashboard.log" 2>&1 < /dev/null &
LAUNCH
run chmod +x "$ROOT/start"
EXEC_PATH="$(printf '%s' "$ROOT/start" | sed 's/\\/\\\\/g; s/"/\\"/g')"
cat > "$STARTER" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Portflow coach dashboard
Comment=Dashboard voor coaches en gildemeesters
Exec="$EXEC_PATH"
Icon=$ICON
Terminal=false
Categories=Education;Office;
StartupNotify=true
DESKTOP
log "GESCHREVEN: $STARTER en $ICON"

DONE=1

# Eerste start ------------------------------------------------------------------------------
step "Dashboard starten"
STARTED=0
if [ -n "${PORTFLOW_NO_START:-}" ]; then
    log "OVERGESLAGEN: starten (PORTFLOW_NO_START)"
elif other_on_port; then
    check "ander dashboard op poort $PORT" "ja"
    say "  Op poort $PORT draait al een ander dashboard (bijvoorbeeld de ontwikkelversie)."
    say "  Stop dat eerst; open daarna het geïnstalleerde dashboard via het toepassingenmenu."
else
    run "$ROOT/start" && STARTED=1 || say "  Het dashboard kon niet automatisch worden gestart; open het via het toepassingenmenu."
fi
say ""
if [ "$STARTED" = 1 ]; then
    say "Klaar. Versie ${VERSION:-?} is geïnstalleerd en het dashboard opent in je browser."
else
    say "Klaar. Versie ${VERSION:-?} is geïnstalleerd."
fi
say "Je vindt het voortaan in het toepassingenmenu als \"$NAME\"."
say "Het logboek van deze installatie staat in $LOG"
