#!/bin/bash
# Health check for the deployed USF-Guesser API.
# Usage: ./test.sh [url]   (defaults to the Terraform app_url output)

URL="${1:-$(terraform output -raw app_url)}"
TRIES=36
WAIT=10

for i in $(seq 1 "$TRIES"); do
  if curl -fsS --max-time 5 "$URL"; then
    echo
    echo "PASS: $URL is healthy (attempt $i)"
    exit 0
  fi
  echo "Attempt $i/$TRIES failed, retrying in ${WAIT}s..."
  sleep "$WAIT"
done

echo "FAIL: $URL did not become healthy"
exit 1
