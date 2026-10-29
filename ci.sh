#!/usr/bin/env bash
# ci.sh — the checks to run before every commit you push or deploy (also what a CI runner would run).
#
#   ./ci.sh          every test that needs no model: all projects, the web UIs' APIs, the MCP server,
#                    its installer, `llm service`, and `llm-mcp --check` (~1-2 minutes)
#   ./ci.sh --full   also every test against the real model and the browser tests (needs `llm start`; ~30 minutes)
set -uo pipefail
cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"
full=0
[ "${1:-}" = "--full" ] && full=1

# the projects are git submodules: a clone without --recurse-submodules has empty folders
for p in commit-writer query-builder doc-chat codebase-guide mcp-server; do
  if [ -z "$(ls -A "projects/$p" 2>/dev/null)" ]; then
    echo "projects/$p is empty: the submodules aren't checked out. Run: git submodule update --init" >&2
    exit 1
  fi
done

failed=0
run() {  # name, then the command
  local name="$1"; shift
  local t0; t0=$(date +%s)
  local out; out="$("$@" 2>&1)"
  local rc=$?
  local summary; summary="$(grep -E '^(Ran [0-9]+ tests|OK|FAILED|preflight)' <<<"$out" | tr '\n' ' ')"
  if [ $rc -eq 0 ]; then printf '  ok      %-40s %4ss  %s\n' "$name" "$(( $(date +%s) - t0 ))" "$summary"
  else printf '  FAILED  %-40s %4ss  %s\n' "$name" "$(( $(date +%s) - t0 ))" "$summary"; grep -E '^(FAIL|ERROR):|Error|FAILED' <<<"$out" | head -15 | sed 's/^/      /'; failed=1; fi
}

echo "checks (no model):"
run "every project + MCP server (preflight)" bash projects/mcp-server/deploy/preflight.sh $([ $full = 1 ] && echo --full)
run "llm service + preflight detection" python3 tests/test_llm_service.py
if [ $full = 1 ]; then
  echo "checks with the model and a browser:"
  run "doc-chat web UI" python3 projects/doc-chat/tests/test_ui.py
  run "codebase-guide web UI" python3 projects/codebase-guide/tests/test_ui.py
  run "codebase-guide (all)" python3 projects/codebase-guide/tests/test_codeguide.py
else
  run "doc-chat web UI (API)" python3 projects/doc-chat/tests/test_ui.py Api
  run "codebase-guide web UI (API)" python3 projects/codebase-guide/tests/test_ui.py Api
  run "codebase-guide (offline + diff)" python3 projects/codebase-guide/tests/test_codeguide.py Offline Changes
fi
echo
if [ $failed -eq 0 ]; then echo "CI passed"; else echo "CI FAILED"; exit 1; fi
