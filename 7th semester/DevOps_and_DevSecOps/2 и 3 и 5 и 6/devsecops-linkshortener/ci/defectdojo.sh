#!/bin/sh
set -eu

report=$1
test_id=$2
case "$test_id" in
    ''|*[!0-9]*) echo "Expected a numeric DefectDojo test ID" >&2; exit 1 ;;
esac
: "${DEFECTDOJO_URL:?Set DEFECTDOJO_URL}"
: "${DEFECTDOJO_API_KEY:?Set DEFECTDOJO_API_KEY}"

curl --fail-with-body --silent --show-error --max-time 120 \
    --header "Authorization: Token $DEFECTDOJO_API_KEY" \
    --form-string "scan_type=Dependency Track Finding Packaging Format (FPF) Export" \
    --form-string "test=$test_id" \
    --form-string "close_old_findings=true" \
    --form-string "close_old_findings_product_scope=false" \
    --form-string "active=true" \
    --form-string "minimum_severity=Info" \
    --form-string "commit_hash=${CI_COMMIT_SHA:-}" \
    --form "file=@$report;type=application/json" \
    "${DEFECTDOJO_URL%/}/api/v2/reimport-scan/"
