#!/usr/bin/env bash
# Build and deploy the private explorer website. Google login (IAP) guards it: only the people in VIEWERS get in.
# Never add --allow-unauthenticated: it shows owner names and data we may not publish.
set -euo pipefail
P=acasta-claims; R=northamerica-northeast1; DB=$P:$R:claims-db
VIEWERS=${VIEWERS:-$(gcloud config get account 2>/dev/null)}   # comma-separated emails
IMAGE=$R-docker.pkg.dev/$P/jobs/explorer:$(date +%Y%m%d%H%M%S)
cd "$(dirname "$0")/.."
gcloud services enable iap.googleapis.com cloudresourcemanager.googleapis.com --project=$P
IAP=$(gcloud projects describe $P --format='value(projectNumber)')
curl -sS --fail -X POST -H "Authorization: Bearer $(gcloud auth print-access-token)" -H 'Content-Length: 0' \
  "https://serviceusage.googleapis.com/v1beta1/projects/$IAP/services/iap.googleapis.com:generateServiceIdentity" >/dev/null
gcloud builds submit explorer --project=$P --region=$R --tag="$IMAGE" --quiet
gcloud run deploy explorer --project=$P --region=$R --image="$IMAGE" --quiet --no-allow-unauthenticated --iap \
  --service-account=claims-explorer@$P.iam.gserviceaccount.com --set-cloudsql-instances=$DB \
  --set-env-vars=DB_HOST=/cloudsql/$DB --set-secrets=DB_PASSWORD=claims-explorer-password:latest \
  --cpu=1 --memory=512Mi --min-instances=0 --max-instances=2 --timeout=60
gcloud run services add-iam-policy-binding explorer --project=$P --region=$R --quiet \
  --member=serviceAccount:service-$IAP@gcp-sa-iap.iam.gserviceaccount.com --role=roles/run.invoker >/dev/null
for v in ${VIEWERS//,/ }; do
  gcloud iap web add-iam-policy-binding --project=$P --region=$R --resource-type=cloud-run --service=explorer --quiet \
    --member=user:$v --role=roles/iap.httpsResourceAccessor --condition=None >/dev/null
done
gcloud run services describe explorer --project=$P --region=$R --format='value(status.url)'
