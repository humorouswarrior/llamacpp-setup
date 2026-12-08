#!/usr/bin/env bash
# Deploy (or update) the hosted demos of doc-chat, codebase-guide and the llm-mcp playground on the VM that already
# runs the Cred demo (its Caddy serves them; see Cred-Support-Agent/deploy/vm). Run from this repository:
#
#   CLOUD_KEY_FILE=~/.config/cred-demo/groq_key deploy/demo/deploy.sh ubuntu@203.0.113.7 [ssh key]
#
# It builds one image here from projects/ (the VM has 1 GB of memory) and streams it to the VM, copies compose.yaml
# and policy.json to ~/llm-demo, writes the cloud API key over ssh's stdin into a file only the containers' user can
# read (never on a command line), writes the Caddy site for docchat., codeguide. and tools.<ip-with-dashes>.sslip.io,
# reloads Caddy, starts the services and waits until all three answer over HTTPS.
set -euo pipefail

target="${1:?usage: deploy.sh user@host [ssh-key]}"
key="${2:-$HOME/.ssh/oracle_cred}"
host="${target#*@}"
base="${SITE_BASE:-${host//./-}.sslip.io}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
projects="$(cd "$here/../../projects" && pwd)"
ssh_=(ssh -i "$key" -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15 "$target")
: "${CLOUD_KEY_FILE:?set CLOUD_KEY_FILE to a file holding the cloud API key}"

for d in "$projects"/{codebase-guide,doc-chat,query-builder,commit-writer,mcp-server}; do
  [[ -z "$(git -C "$d" status --porcelain)" ]] || echo "note: $(basename "$d") has uncommitted changes, and they ARE in the image" >&2
done

remote_arch="$("${ssh_[@]}" uname -m)"
[[ "$remote_arch" == "$(uname -m)" ]] || { echo "VM is $remote_arch, this machine is $(uname -m)" >&2; exit 1; }
"${ssh_[@]}" 'sudo docker network inspect vm_default >/dev/null && test -d /srv/caddy-sites' \
  || { echo "deploy the Cred demo first (its network vm_default and /srv/caddy-sites)" >&2; exit 1; }

echo "== building the image"
DOCKER_BUILDKIT=0 docker build -q -f "$here/Dockerfile" -t llm-tools-demo:deploy "$projects" >/dev/null
echo "== streaming it to the VM"
docker save llm-tools-demo:deploy | gzip -1 | "${ssh_[@]}" 'gunzip | sudo docker load -q'

echo "== settings"
tar -C "$here" -c compose.yaml policy.json | "${ssh_[@]}" 'mkdir -p ~/llm-demo && tar -x -C ~/llm-demo'
printf 'SITE_BASE=%s\nDOCCHAT_MODEL=%s\nCODEGUIDE_MODEL=%s\nMCP_MODEL=%s\n' "$base" \
  "${DOCCHAT_MODEL:-openai/gpt-oss-120b}" "${CODEGUIDE_MODEL:-openai/gpt-oss-20b}" "${MCP_MODEL:-openai/gpt-oss-20b}" \
  | "${ssh_[@]}" 'umask 077 && cat > ~/llm-demo/.env'
tr -d '[:space:]' < "$CLOUD_KEY_FILE" | "${ssh_[@]}" \
  'sudo rm -f ~/llm-demo/cloud_key && sudo install -o 10001 -g 10001 -m 400 /dev/stdin ~/llm-demo/cloud_key'
sed "s/SITE_BASE/$base/g" "$here/llm-tools.caddy" | "${ssh_[@]}" 'sudo tee /srv/caddy-sites/llm-tools.caddy >/dev/null'

echo "== starting"
"${ssh_[@]}" 'cd ~/llm-demo && sudo docker compose up -d --remove-orphans && sudo docker image prune -f >/dev/null \
  && sudo docker exec vm-caddy-1 caddy reload --config /etc/caddy/Caddyfile'

echo "== waiting for HTTPS"
for name in docchat codeguide tools; do
  ok=""
  for _ in $(seq 1 30); do
    if curl -fsS -m 10 -o /dev/null "https://$name.$base/"; then ok=1; break; fi
    sleep 10
  done
  [[ -n "$ok" ]] && echo "live: https://$name.$base/" || { echo "not answering: https://$name.$base/ (sudo docker compose logs in ~/llm-demo)" >&2; exit 1; }
done
