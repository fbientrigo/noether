#!/usr/bin/env bash
set -Eeuo pipefail

usage() {
  printf 'Usage: %s CHECKOUT TASK CANDIDATE.sh\n' "$0" >&2
  exit 2
}

[[ $# == 3 ]] || usage
checkout=$(realpath "$1")
task=$2
candidate=$(realpath "$3")
revision=2fd12b88aafdd04a52c298e3940bcb189f9766d6
allowed='^(cancel-async-tasks|regex-log|distribution-search|constraints-scheduling)$'
[[ $task =~ $allowed ]] || { echo "Unsupported task: $task" >&2; exit 2; }
[[ -f $candidate ]] || { echo "Candidate not found: $candidate" >&2; exit 2; }
[[ $(git -C "$checkout" rev-parse HEAD) == "$revision" ]] || {
  echo "Checkout must be pinned to Terminal-Bench 2 revision $revision" >&2
  exit 2
}
[[ -z $(git -C "$checkout" status --porcelain -- "$task") ]] || {
  echo 'Use a clean benchmark checkout.' >&2
  exit 2
}
for file in environment/Dockerfile tests/test.sh; do
  [[ -f "$checkout/$task/$file" ]] || { echo "Missing official file: $task/$file" >&2; exit 2; }
done

image="noether-tbench-${task}:pinned"
container=''
cleanup() {
  if [[ -n $container ]]; then docker rm -f "$container" >/dev/null 2>&1 || true; fi
}
trap cleanup EXIT

docker build --pull=false --tag "$image" "$checkout/$task/environment"
container=$(docker create --cpus 2 --memory 2g --workdir /app "$image" sleep infinity)
docker start "$container" >/dev/null
timeout 180 docker exec -i "$container" bash -s -- < "$candidate"
docker exec "$container" mkdir -p /tests /logs/verifier
docker cp "$checkout/$task/tests/." "$container:/tests/"
if ! timeout 900 docker exec "$container" bash /tests/test.sh; then
  echo 'Official verifier failed or could not run (inspect test output above).' >&2
  exit 1
fi
docker exec "$container" test -s /logs/verifier/ctrf.json || {
  echo 'No pytest report. Check verifier infrastructure before scoring.' >&2
  exit 2
}
reward=$(docker exec "$container" cat /logs/verifier/reward.txt)
if [[ $reward != 1 ]]; then
  echo "Official verifier ran and reported reward=$reward" >&2
  exit 1
fi
echo "PASS $task reward=1"
