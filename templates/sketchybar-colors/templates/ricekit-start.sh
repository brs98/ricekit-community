#!/bin/sh
# Start, recolor or reload SketchyBar and prove that its IPC server responds.
#
# A theme switch on a running RiceKit bar recolors it in place
# (ricekit-bar-recolor.sh). Everything else - SketchyBar not running, a config
# of your own, an older bar layout, or a failed recolor - takes the full path:
# start SketchyBar, or reload its configuration.

set -u

# AeroSpace's starter runs this script at startup with --aerospace-startup.
# Then it does nothing unless RiceKit's sketchybar-colors config is enabled, so a look
# that was turned off does not come back when AeroSpace opens at login or by
# hand. RiceKit's own reload hooks run it without the flag. A missing or
# unreadable state file keeps the old behaviour.
if [ "${1:-}" = "--aerospace-startup" ]; then
  ricekit_state="${RICEKIT_DATA_DIR:-$HOME/.config/ricekit}/state.toml"
  if [ -r "$ricekit_state" ] && ! grep -Eq '^name = "sketchybar-colors"$' "$ricekit_state"; then
    exit 0
  fi
fi

resolve_sketchybar() {
  if [ -n "${RICEKIT_SKETCHYBAR_BIN:-}" ]; then
    if [ -x "$RICEKIT_SKETCHYBAR_BIN" ]; then
      printf '%s\n' "$RICEKIT_SKETCHYBAR_BIN"
      return 0
    fi
    return 1
  fi

  for candidate in /opt/homebrew/bin/sketchybar /usr/local/bin/sketchybar; do
    if [ -x "$candidate" ]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done

  command -v sketchybar 2>/dev/null || return 1
}

run_bounded() {
  run_bounded_for 0.5 "$@"
}

# Run a command, killing it after $1 seconds (exit status 124).
run_bounded_for() {
  limit=$1
  shift
  timeout_file="$(mktemp "${TMPDIR:-/tmp}/ricekit-command-timeout.XXXXXX")" || return 1
  rm -f "$timeout_file"
  "$@" &
  command_pid=$!
  (
    sleep "$limit"
    : >"$timeout_file"
    kill -TERM "$command_pid" 2>/dev/null || exit 0
    sleep 0.2
    kill -KILL "$command_pid" 2>/dev/null || true
  ) &
  watchdog_pid=$!

  wait "$command_pid"
  command_status=$?
  kill "$watchdog_pid" 2>/dev/null || true
  wait "$watchdog_pid" 2>/dev/null || true
  if [ -e "$timeout_file" ]; then
    rm -f "$timeout_file"
    return 124
  fi
  rm -f "$timeout_file"
  return "$command_status"
}

probe_dir="$(mktemp -d "${TMPDIR:-/tmp}/ricekit-sketchybar.XXXXXX")" || {
  echo "RiceKit: could not create a temporary directory for SketchyBar readiness checks." >&2
  exit 1
}
trap 'rm -rf "$probe_dir"' EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

SKETCHYBAR_BIN="$(resolve_sketchybar)" || {
  echo "RiceKit: SketchyBar is unavailable. Install it with: brew trust --formula felixkratz/formulae/sketchybar 2>/dev/null; brew install FelixKratz/formulae/sketchybar" >&2
  exit 127
}

same_user_process_exists() {
  pgrep -U "$(id -u)" -x sketchybar >/dev/null 2>&1
}

query_responds() {
  query_target=$1
  response_file="$probe_dir/query-$query_target.json"

  same_user_process_exists || return 1
  if ! run_bounded "$SKETCHYBAR_BIN" --query "$query_target" >"$response_file" 2>/dev/null; then
    return 1
  fi
  LC_ALL=C grep -Eq '^[[:space:]]*\{' "$response_file"
}

# Which RiceKit bar the default sketchybarrc builds, if any: "bar" for the
# current starter (it sources ricekit-bar.sh), "legacy" for the starter from
# sketchybar-colors 1.2 and earlier, or nothing for a config of the user's own.
ricekit_starter_kind() {
  starter_path="$HOME/.config/sketchybar/sketchybarrc"
  [ -f "$starter_path" ] || return 1
  if grep -Fq -- 'ricekit-bar.sh' "$starter_path"; then
    echo bar
  elif grep -Fq -- '--add item ricekit.brand left' "$starter_path"; then
    echo legacy
  else
    return 1
  fi
}

runtime_responds() {
  query_responds bar || return 1
  case "$(ricekit_starter_kind)" in
    bar) query_responds ricekit.menu ;;
    legacy) query_responds ricekit.brand ;;
    *) return 0 ;;
  esac
}

# The exact commands of the starter RiceKit creates. Comments and blank lines
# may change; any other line means a config of the user's own, which a reload
# has to rebuild.
starter_is_unchanged() {
  expected='CONFIG_DIR="${CONFIG_DIR:-$HOME/.config/sketchybar}"
. "$CONFIG_DIR/colors.sh"
. "$CONFIG_DIR/ricekit-bar.sh"'
  actual="$(grep -Ev '^[[:space:]]*(#|$)' "$HOME/.config/sketchybar/sketchybarrc" 2>/dev/null)"
  [ "$actual" = "$expected" ]
}

# Recolor the running bar in place when it was built from the current
# ricekit-bar.sh: ricekit-bar.sh stamps its own checksum into the hidden
# ricekit.layout item, so a changed layout (a template update) still reloads.
recolor_in_place() {
  config_dir="$HOME/.config/sketchybar"
  [ "$(ricekit_starter_kind)" = bar ] || return 1
  starter_is_unchanged || return 1
  [ -f "$config_dir/ricekit-bar-recolor.sh" ] || return 1
  layout="ricekit-layout-$(cksum <"$config_dir/ricekit-bar.sh" | awk '{ print $1 "-" $2 }')" || return 1
  case "$layout" in
    ricekit-layout-[0-9]*-[0-9]*) ;;
    *) return 1 ;;
  esac
  query_responds ricekit.layout || return 1
  LC_ALL=C grep -Fq "\"$layout\"" "$probe_dir/query-ricekit.layout.json" || return 1
  # Rendering a new theme's icons can take a few seconds the first time. The
  # recolor's own SketchyBar call fails unless the server answers and every
  # RiceKit item exists, so its success is the readiness proof; querying right
  # after it would race the item scripts its --update starts.
  CONFIG_DIR="$config_dir" RICEKIT_SKETCHYBAR_BIN="$SKETCHYBAR_BIN" \
    run_bounded_for 10 bash "$config_dir/ricekit-bar-recolor.sh"
}

reload_config() {
  default_config="$HOME/.config/sketchybar/sketchybarrc"
  if ricekit_starter_kind >/dev/null; then
    run_bounded "$SKETCHYBAR_BIN" --reload "$default_config"
  else
    run_bounded "$SKETCHYBAR_BIN" --reload
  fi
}

if recolor_in_place >/dev/null 2>&1; then
  exit 0
fi

started_pid=""
if query_responds bar; then
  if ! reload_config >/dev/null 2>&1; then
    echo "RiceKit: SketchyBar is running, but its configuration reload failed." >&2
    exit 1
  fi
elif same_user_process_exists; then
  echo "RiceKit: a SketchyBar process exists but its bar is not responding. Stop it and apply the Rice again." >&2
  exit 1
else
  log_dir="$HOME/Library/Logs"
  mkdir -p "$log_dir"
  nohup "$SKETCHYBAR_BIN" >"$log_dir/RiceKit-sketchybar.log" 2>&1 &
  started_pid=$!
fi

attempt=0
while [ "$attempt" -lt 15 ]; do
  if runtime_responds; then
    exit 0
  fi
  if [ -n "$started_pid" ] && ! kill -0 "$started_pid" 2>/dev/null; then
    wait "$started_pid"
    start_status=$?
    echo "RiceKit: SketchyBar exited before its bar became queryable (status $start_status). See ~/Library/Logs/RiceKit-sketchybar.log." >&2
    exit 1
  fi
  attempt=$((attempt + 1))
  # The bar's config adds its items a moment after the daemon answers. Poll
  # often: the same 1.5 second window, but no fixed wait once it is ready.
  sleep 0.1
done

if [ -n "$started_pid" ]; then
  kill "$started_pid" 2>/dev/null || true
fi
echo "RiceKit: SketchyBar did not become queryable within the verification window. See ~/Library/Logs/RiceKit-sketchybar.log." >&2
exit 1
