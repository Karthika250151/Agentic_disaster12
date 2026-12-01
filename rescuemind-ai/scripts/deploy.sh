#!/usr/bin/env bash
# Usage: PROJECT=my-gcp-project REGION=asia-south1 ./scripts/deploy.sh
# The service is publicly invokable (needed for Firebase Hosting rewrites) because the API enforces Firebase Auth + RBAC itself.
# Prerequisites: gcloud + firebase CLI logged in; billing enabled; APIs enabled (see docs/security.md).
set -euo pipefail
: "${PROJECT:?set PROJECT}"; REGION="${REGION:-asia-south1}"
gcloud iam service-accounts create rescuemind-api --project "$PROJECT" 2>/dev/null || true
SA="rescuemind-api@$PROJECT.iam.gserviceaccount.com"
for role in roles/datastore.user roles/secretmanager.secretAccessor roles/logging.logWriter; do
  gcloud projects add-iam-policy-binding "$PROJECT" --member "serviceAccount:$SA" --role "$role" --quiet >/dev/null
done
gcloud run deploy rescuemind-api --project "$PROJECT" --region "$REGION" --source . \
  --service-account "$SA" --memory 2Gi --cpu 2 --max-instances 5 --concurrency 20 --timeout 300 \
  --set-env-vars "AUTH_MODE=firebase,STORE_BACKEND=firestore,SEED_DEMO=false,GOOGLE_CLOUD_PROJECT=$PROJECT,CORS_ORIGINS=https://$PROJECT.web.app" \
  --set-secrets "GEMINI_API_KEY=gemini-api-key:latest" --allow-unauthenticated
(cd frontend && npm ci && npm run build)
firebase deploy --only hosting --project "$PROJECT"
