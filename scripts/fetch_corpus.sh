#!/usr/bin/env bash
# Fetches a small, fixed subset of two public docs repos into ./corpus
# (gitignored). Uses sparse + blob:none clones so bandwidth stays tiny
# (~10MB total). Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p corpus
cd corpus

if [ ! -d k8s-website ]; then
  git clone --depth 1 --filter=blob:none --sparse https://github.com/kubernetes/website k8s-website
  (cd k8s-website && git sparse-checkout set \
      content/en/docs/concepts/workloads \
      content/en/docs/concepts/services-networking \
      content/en/docs/concepts/configuration \
      content/en/docs/concepts/storage \
      content/en/docs/tasks/configure-pod-container)
fi

if [ ! -d terraform-docs ]; then
  git clone --depth 1 --filter=blob:none --sparse https://github.com/hashicorp/web-unified-docs terraform-docs
  (cd terraform-docs && git sparse-checkout set \
      content/terraform/v1.17.x/docs/language/backend \
      content/terraform/v1.17.x/docs/language/block \
      content/terraform/v1.17.x/docs/language/data-sources \
      content/terraform/v1.17.x/docs/language/expressions \
      content/terraform/v1.17.x/docs/language/files \
      content/terraform/v1.17.x/docs/language/import \
      content/terraform/v1.17.x/docs/language/manage-sensitive-data \
      content/terraform/v1.17.x/docs/language/meta-arguments \
      content/terraform/v1.17.x/docs/language/modules \
      content/terraform/v1.17.x/docs/language/providers \
      content/terraform/v1.17.x/docs/language/resources \
      content/terraform/v1.17.x/docs/language/state \
      content/terraform/v1.17.x/docs/language/syntax \
      content/terraform/v1.17.x/docs/language/values \
      content/terraform/v1.17.x/docs/intro \
      content/terraform/v1.17.x/docs/cli/init \
      content/terraform/v1.17.x/docs/cli/workspaces)
fi

echo "k8s docs:      $(find k8s-website -name '*.md' | wc -l) files"
echo "terraform docs: $(find terraform-docs -name '*.mdx' | wc -l) files"
