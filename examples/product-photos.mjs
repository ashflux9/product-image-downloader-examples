// Download product photos named by SKU, and list the products with photo problems.
// Usage: APIFY_TOKEN=... node product-photos.mjs
// Needs Node.js 18 or newer and nothing else.
import { writeFile } from 'node:fs/promises';

const API = process.env.APIFY_API_URL ?? 'https://api.apify.com/v2';
const PHOTOS = 'https://raw.githubusercontent.com/scikit-image/scikit-image/v0.25.0/skimage/data';

// Your own rows, for example from a database. Any column names work.
const rows = [
    { SKU: 'MUG-01', photo1: `${PHOTOS}/coffee.png`, photo2: `${PHOTOS}/chelsea.png` },
    { SKU: 'MUG-02', photo1: `${PHOTOS}/coffee.png` },
    { SKU: 'HAT-01' },
];

async function call(path, body) {
    const response = await fetch(`${API}/${path}`, {
        method: body ? 'POST' : 'GET',
        headers: { Authorization: `Bearer ${process.env.APIFY_TOKEN}`, 'Content-Type': 'application/json' },
        body: body && JSON.stringify(body),
    });
    const text = await response.text();
    if (!response.ok) throw new Error(`Apify answered with error ${response.status}: ${text}`);
    return text ? JSON.parse(text) : null;
}

if (!process.env.APIFY_TOKEN) throw new Error('Set APIFY_TOKEN first.');

const { data: dataset } = await call('datasets', {});
await call(`datasets/${dataset.id}/items`, rows);

// maxTotalChargeUsd is the spending limit for this run.
let { data: run } = await call('actors/ashflux9~product-image-downloader/runs?maxTotalChargeUsd=1', {
    datasetId: dataset.id,
    linkColumns: ['photo1', 'photo2'],
    nameColumn: 'SKU',
    checkPhotos: true,
    minPhotoPixels: 500,
});
while (['READY', 'RUNNING', 'TIMING-OUT', 'ABORTING'].includes(run.status)) {
    ({ data: run } = await call(`actor-runs/${run.id}?waitForFinish=60`));
}
if (run.status !== 'SUCCEEDED') throw new Error(`The run ended as ${run.status}.`);

const records = `key-value-stores/${run.defaultKeyValueStoreId}/records`;
const summary = await call(`${records}/OUTPUT`);
for (const [index, url] of summary.zipUrls.entries()) {
    const zip = await fetch(url);
    if (!zip.ok) throw new Error(`The ZIP could not be downloaded: error ${zip.status}`);
    await writeFile(`photos-${index + 1}.zip`, Buffer.from(await zip.arrayBuffer()));
}
console.log(`${summary.saved} photos saved, ${summary.failed} links failed`);

for (const { product, problems } of await call(`${records}/PHOTO-CHECK.json`)) {
    console.log(`${product}: ${problems.join('; ') || 'OK'}`);
}
