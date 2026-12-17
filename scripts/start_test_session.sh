#!/usr/bin/env bash
# Run the copilot on YOUR computer and expose it with a free Cloudflare quick tunnel.
# Data stays in ./copilot.db on your disk: no sleep, no cold start, no data loss on redeploy.
# Keep this computer awake and online for the whole session.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] && set -a && . ./.env && set +a
: "${EXPERT_TOKEN:?set EXPERT_TOKEN in .env}"
: "${TESTER_ACCESS_CODE:?set TESTER_ACCESS_CODE in .env}"
for v in "$EXPERT_TOKEN" "$TESTER_ACCESS_CODE"; do
  case "$(echo "$v" | tr '[:upper:]' '[:lower:]')" in change-me|changeme|secret|password|test|1234)
    echo "EXPERT_TOKEN / TESTER_ACCESS_CODE still have placeholder values. Set real ones in .env."; exit 1;; esac
done
mkdir -p backups && [ -f copilot.db ] && cp copilot.db "backups/copilot-$(date +%Y%m%d-%H%M%S).db" || true
uvicorn copilot.app:app --host 127.0.0.1 --port 8000 &
APP=$!
trap 'kill $APP' EXIT
sleep 2
echo "Starting tunnel. When it prints https://<something>.trycloudflare.com, share:"
echo "   testers:  https://<something>.trycloudflare.com/?code=${TESTER_ACCESS_CODE}"
echo "   you:      https://<something>.trycloudflare.com/expert"
cloudflared tunnel --url http://127.0.0.1:8000
