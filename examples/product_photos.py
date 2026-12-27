"""Download every product photo in a CSV file, named by SKU, and list the products with photo problems.

Usage: APIFY_TOKEN=... python product_photos.py products.csv
Needs Python 3.9 or newer and nothing else.
"""
import argparse
import csv
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

API = os.environ.get("APIFY_API_URL", "https://api.apify.com/v2")
ACTOR = "ashflux9~product-image-downloader"


def call(path, body=None):
    """Send one request to the Apify API and return the answer. Requests with a body are sent as POST."""
    request = urllib.request.Request(
        f"{API}/{path}",
        data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {os.environ['APIFY_TOKEN']}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.loads(response.read() or "null")
    except urllib.error.HTTPError as error:
        sys.exit(f"Apify answered with error {error.code}: {error.read().decode()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv_file")
    parser.add_argument("--name-column", default="SKU", help="column used for the file names")
    parser.add_argument("--min-pixels", type=int, default=500, help="report photos whose shorter side is below this")
    parser.add_argument("--max-cost", type=float, default=1, help="spending limit for this run, in US dollars")
    parser.add_argument("--out", type=Path, default=Path("photos"), help="folder for the ZIP files")
    args = parser.parse_args()
    if not os.environ.get("APIFY_TOKEN"):
        sys.exit("Set APIFY_TOKEN first.")

    # 1. Send the rows. They could just as well come from a database or your shop's API.
    with open(args.csv_file, newline="", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    dataset_id = call("datasets", {})["data"]["id"]
    for start in range(0, len(rows), 1000):
        call(f"datasets/{dataset_id}/items", rows[start:start + 1000])

    # 2. Start the run and wait until it has finished.
    run = call(f"actors/{ACTOR}/runs?maxTotalChargeUsd={args.max_cost}", {
        "datasetId": dataset_id,
        "nameColumn": args.name_column,
        "checkPhotos": True,
        "minPhotoPixels": args.min_pixels,
    })["data"]
    while run["status"] in ("READY", "RUNNING", "TIMING-OUT", "ABORTING"):
        run = call(f"actor-runs/{run['id']}?waitForFinish=60")["data"]
    if run["status"] != "SUCCEEDED":
        sys.exit(f"The run ended as {run['status']}: https://console.apify.com/actors/runs/{run['id']}")

    # 3. Save the photos. Large batches come as several ZIP files.
    store = f"key-value-stores/{run['defaultKeyValueStoreId']}/records"
    summary = call(f"{store}/OUTPUT")
    args.out.mkdir(parents=True, exist_ok=True)
    for number, url in enumerate(summary["zipUrls"], 1):
        urllib.request.urlretrieve(url, args.out / f"photos-{number}.zip")
    print(f"{summary['saved']} photos saved in {args.out}, {summary['failed']} links failed")
    if summary["stoppedBySpendingLimit"]:
        print("The spending limit was reached, so some photos are missing. Raise --max-cost to get them all.")

    # 4. List the products that need attention. The exit code lets a scheduled job notice them.
    products = call(f"{store}/PHOTO-CHECK.json")
    with_problems = [product for product in products if product["problems"]]
    for product in with_problems:
        print(f"{product['product']}: {'; '.join(product['problems'])}")
    sys.exit(2 if with_problems else 0)


if __name__ == "__main__":
    main()
