# Product image downloader examples

Working examples for a common shop job: you have a CSV file or database table with photo links, and you want the photos as files named by SKU, plus a list of the products whose photos are missing, broken, too small or repeated.

The examples call the [Product Image Downloader](https://apify.com/ashflux9/product-image-downloader) on Apify through its API. I make that tool. It costs money to use beyond Apify's free allowance, see [Cost](#cost). For a handful of links, `curl` or `wget` is enough.

| Example | What it shows | Needs |
| --- | --- | --- |
| [download_links.sh](examples/download_links.sh) | One API call: links in, square 1000 x 1000 JPGs out | curl |
| [product_photos.py](examples/product_photos.py) | CSV file in, photos named by SKU and a problem list out | Python 3.9+ |
| [product-photos.mjs](examples/product-photos.mjs) | The same from rows in your own code | Node.js 18+ |

There are no packages to install.

## Try it

1. Make a free [Apify account](https://console.apify.com/sign-up) and create an API token under **Settings**, **API & Integrations**. It is shown only once, so copy it.
2. Run the Python example with the sample list in this repository:

```bash
git clone https://github.com/ashflux9/product-image-downloader-examples.git
cd product-image-downloader-examples/examples
export APIFY_TOKEN=your_token
python product_photos.py products.csv
```

The [sample list](examples/products.csv) has five products, with some problems put in on purpose:

```text
5 photos saved in photos, 1 links failed
MUG-01: Too small: 600 x 400 (MUG-01-1.png), 451 x 300 (MUG-01-2.png); Same photo as SKU MUG-02; Same photo as SKU CAT-01
MUG-02: Too small: 600 x 400; Same photo as SKU MUG-01
CAT-01: 1 of 2 links failed; Too small: 451 x 300 (CAT-01-1.png); Same photo as SKU MUG-01
HAT-01: No photo link
```

The photos are in `photos/photos-1.zip` as `MUG-01-1.png`, `MUG-01-2.png`, `MUG-02.png` and so on. SUIT-01 is not listed because its photo is fine.

The script ends with exit code 2 when a product has a problem and 0 when all are fine, so a scheduled job can warn you.

### Options

```bash
python product_photos.py my-products.csv --name-column "Item number" --min-pixels 1000 --max-cost 5 --out my-photos
```

`--max-cost` is a spending limit in US dollars. The run stops before reaching it and still packs the photos it has.

**Shopify exports:** use the handle column for `--name-column`, not the SKU. Extra photos sit in rows of their own that have no SKU.

## How the API calls work

1. `POST /v2/datasets` creates a place for your rows, and `POST /v2/datasets/{id}/items` sends them.
2. `POST /v2/actors/ashflux9~product-image-downloader/runs` starts the job with the input below.
3. `GET /v2/actor-runs/{id}?waitForFinish=60` waits for it.
4. The run's key-value store then has these records:

| Record | Content |
| --- | --- |
| `OUTPUT` | Counts, and links to every ZIP part |
| `PHOTO-CHECK.json` | One object per product: `product`, `photosFound`, `photosSaved`, `fileNames`, `smallestPhoto`, `problems` |
| `PHOTO-CHECK.xlsx` | Your own list with the problems next to each product |

The run's dataset has one row per link, with `status`, `fileName`, `fileUrl`, `width`, `height` and `problem`.

`download_links.sh` does it all in one call, which Apify stops waiting for after 300 seconds. Use the other way for long lists.

### Useful input fields

| Field | Meaning |
| --- | --- |
| `links` | A list of links, if you have no table |
| `datasetId` | Rows you sent, or the results of another Apify tool |
| `spreadsheet` | A link to a CSV, Excel or shared Google Sheets file |
| `linkColumns` | Columns with photo links. Left out, columns named like image, photo, picture or gallery are used |
| `nameColumn` | Column for the file names, such as SKU |
| `checkPhotos` | `true` makes the problem list. Needs a table, not only `links` |
| `minPhotoPixels` | Photos whose shorter side is below this are reported. Default 1000 |
| `imageSize`, `imagePixels` | `keep`, `fit` (shrink) or `square` (white background), and the size. Default `keep`, 1200 |
| `imageFormat` | `keep`, `jpg`, `png` or `webp` |

The [full list](https://apify.com/ashflux9/product-image-downloader/input-schema) is on Apify.

## Good to know

- Repeated photos are found only when the files are exactly identical, not when a picture was resized or saved again.
- Links must open without signing in, and each file can be up to 100 MB.
- Results stay in your own Apify account and are deleted after your plan's storage period.
- Only download photos you own or may use.

## Cost

$0.002 per saved file on Apify's free plan, so about $2 for 1,000 photos, and less on paid plans. Files over 10 MB cost the same again for each further 10 MB. Links that fail and the photo check are free. Each run also has a start fee of $0.00005. The [tool's page](https://apify.com/ashflux9/product-image-downloader) has the current price.

## Questions

Open an issue here if an example does not work. The code is under the [MIT license](LICENSE). The sample photos are linked from the [scikit-image](https://github.com/scikit-image/scikit-image) project.
