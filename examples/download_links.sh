#!/usr/bin/env bash
# Download a list of image links in one API call and print one CSV row per link.
# Usage: APIFY_TOKEN=... ./download_links.sh
set -euo pipefail

curl --silent --show-error --fail-with-body \
  "https://api.apify.com/v2/actors/ashflux9~product-image-downloader/run-sync-get-dataset-items?format=csv&fields=status,fileName,width,height,problem,fileUrl&maxTotalChargeUsd=0.5" \
  -H "Authorization: Bearer ${APIFY_TOKEN:?Set APIFY_TOKEN first}" \
  -H "Content-Type: application/json" \
  -d '{
    "links": [
      "https://raw.githubusercontent.com/scikit-image/scikit-image/v0.25.0/skimage/data/astronaut.png",
      "https://raw.githubusercontent.com/scikit-image/scikit-image/v0.25.0/skimage/data/coffee.png"
    ],
    "imageSize": "square",
    "imagePixels": 1000,
    "imageFormat": "jpg"
  }'
