#!/usr/bin/env bash
# Build the loader and update the Cloud Run job. Run a load with:
#   gcloud run jobs execute load --project=acasta-claims --region=northamerica-northeast1 --args=load,qc
set -euo pipefail
P=acasta-claims; R=northamerica-northeast1
IMAGE=$R-docker.pkg.dev/$P/jobs/loader:$(date +%Y%m%d%H%M%S)
cd "$(dirname "$0")/.."
gcloud builds submit . --project=$P --region=$R --tag="$IMAGE" --quiet
gcloud run jobs deploy load --project=$P --region=$R --image="$IMAGE" --quiet \
  --service-account=claims-loader@$P.iam.gserviceaccount.com --set-cloudsql-instances=$P:$R:claims-db \
  --set-env-vars=DB_HOST=/cloudsql/$P:$R:claims-db,RAW_BUCKET=$P-raw --set-secrets=DB_PASSWORD=claims-db-password:latest,EXPLORER_PASSWORD=claims-explorer-password:latest \
  --cpu=2 --memory=4Gi --max-retries=0 --task-timeout=6h --args=load,nb
