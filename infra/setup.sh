#!/usr/bin/env bash
# Creates the Google Cloud resources for this project. Already run on 2026-12-23.
# Each step is skipped if the resource exists, so it is safe to re-run.
set -euo pipefail
P=acasta-claims
R=northamerica-northeast1   # Montréal
BILLING=$(gcloud billing projects describe $P --format='value(billingAccountName.basename())')
SA=claims-loader@$P.iam.gserviceaccount.com
g() { gcloud --project=$P --quiet "$@"; }

# Raw files, unchanged and versioned. Private.
g storage buckets describe gs://$P-raw >/dev/null 2>&1 ||
  g storage buckets create gs://$P-raw --location=$R --uniform-bucket-level-access --public-access-prevention
g storage buckets update gs://$P-raw --versioning

# Database. No network is allowed in; access goes through the Cloud SQL connector.
g sql instances describe claims-db >/dev/null 2>&1 ||
  g sql instances create claims-db --database-version=POSTGRES_17 --edition=enterprise --region=$R \
    --tier=db-g1-small --storage-type=SSD --storage-size=30 --storage-auto-increase \
    --backup --backup-start-time=07:00 --retained-backups-count=7 --deletion-protection --ssl-mode=ENCRYPTED_ONLY
# Cap automatic disk growth at 60 GB so a bug can't run up the bill (gcloud has no flag for this).
curl -sS --fail -X PATCH -H "Authorization: Bearer $(gcloud auth print-access-token)" -H 'Content-Type: application/json' \
  -d '{"settings":{"storageAutoResizeLimit":"60"}}' "https://sqladmin.googleapis.com/v1/projects/$P/instances/claims-db" >/dev/null
sleep 5
for op in $(g sql operations list --instance=claims-db --filter='status!=DONE' --format='value(name)'); do g sql operations wait "$op" --timeout=600; done
g sql databases describe claims --instance=claims-db >/dev/null 2>&1 || g sql databases create claims --instance=claims-db

# Password lives only in Secret Manager.
if ! g secrets describe claims-db-password >/dev/null 2>&1; then
  PW=$(openssl rand -hex 24)
  printf %s "$PW" | g secrets create claims-db-password --replication-policy=user-managed --locations=$R --data-file=-
  g sql users create loader --instance=claims-db --password="$PW"
fi

# Identity used by the load jobs, with only the access it needs.
g iam service-accounts describe $SA >/dev/null 2>&1 || { g iam service-accounts create claims-loader; sleep 10; }
g projects add-iam-policy-binding $P --member=serviceAccount:$SA --role=roles/cloudsql.client --condition=None >/dev/null
g storage buckets add-iam-policy-binding gs://$P-raw --member=serviceAccount:$SA --role=roles/storage.objectAdmin >/dev/null
g secrets add-iam-policy-binding claims-db-password --member=serviceAccount:$SA --role=roles/secretmanager.secretAccessor >/dev/null

# The explorer website: its own identity and a read-only database user. The loader's `init` creates that user.
WEB=claims-explorer@$P.iam.gserviceaccount.com
g iam service-accounts describe $WEB >/dev/null 2>&1 || { g iam service-accounts create claims-explorer; sleep 10; }
g secrets describe claims-explorer-password >/dev/null 2>&1 ||
  openssl rand -hex 24 | tr -d '\n' | g secrets create claims-explorer-password --replication-policy=user-managed --locations=$R --data-file=-
g projects add-iam-policy-binding $P --member=serviceAccount:$WEB --role=roles/cloudsql.client --condition=None >/dev/null
for sa in $SA $WEB; do g secrets add-iam-policy-binding claims-explorer-password --member=serviceAccount:$sa --role=roles/secretmanager.secretAccessor >/dev/null; done

# New projects run builds as the default compute account, which starts with no access.
g projects add-iam-policy-binding $P --member=serviceAccount:$(gcloud projects describe $P --format='value(projectNumber)')-compute@developer.gserviceaccount.com \
  --role=roles/cloudbuild.builds.builder --condition=None >/dev/null

g artifacts repositories describe jobs --location=$R >/dev/null 2>&1 ||
  g artifacts repositories create jobs --repository-format=docker --location=$R

# Alert at 50, 90 and 100% of about US$60 (the billing account is in Canadian dollars).
g billing budgets list --billing-account=$BILLING --format='value(displayName)' | grep -qx claims-monthly ||
  g billing budgets create --billing-account=$BILLING --display-name=claims-monthly --budget-amount=83CAD \
    --filter-projects=projects/$P --threshold-rule=percent=0.5 --threshold-rule=percent=0.9 --threshold-rule=percent=1.0
echo done
