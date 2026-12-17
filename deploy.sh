#!/usr/bin/env bash
set -euo pipefail

RELEASE="webapp"
NAMESPACE="webapp"
CHART="./helm/webapp"

if ! command -v helm >/dev/null 2>&1; then
  echo "Error: Helm is not installed."
  exit 1
fi

if helm status "$RELEASE" -n "$NAMESPACE" >/dev/null 2>&1; then
  echo "Release '$RELEASE' exists, upgrading"
  helm upgrade "$RELEASE" "$CHART" --namespace "$NAMESPACE" --force-conflicts
else
  echo "Release '$RELEASE' does not exist, installing"
  helm install "$RELEASE" "$CHART" --namespace "$NAMESPACE" --create-namespace
fi

helm status "$RELEASE" -n "$NAMESPACE"