// Render the four email Code nodes with sample data, outside n8n, to check them in a browser.
// Usage: node n8n/emails/preview.mjs <output-folder>
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const out = process.argv[2];
if (!out) {
  console.error("Usage: node n8n/emails/preview.mjs <output-folder>");
  process.exit(1);
}
mkdirSync(out, { recursive: true });

// What the n8n nodes named in each "Inputs" block return, with invented values.
const nodes = {
  "Register once": { request_id: 42 },
  "Normalize message": { received_at: "2026-12-18T10:41:09Z" },
  "Resolve target safely": { classification: { first_name: "Alex" } },
  "Configure Django and tenant": {
    request_id: 42,
    first_name: "Alex",
    reason: "This request was sent on behalf of another person.\nOnly the person concerned can ask us to erase their data.",
  },
  "Store per-source evidence": {
    certificate_url: "https://nemi.example.org/certificates/abc123/",
    certificate_sha256: "9f2c4e1b7a6d3c0e8f5b2a1d4c7e0f3a6b9c2d5e8f1a4b7c0d3e6f9a2b5c8d1e",
  },
  "Check every approved object": {
    results: [
      { system: "supabase", object: "customers", found: 1 },
      { system: "supabase", object: "orders", found: 2 },
      { system: "supabase", object: "newsletter_subscriptions", found: 1 },
      { system: "airtable", object: "contacts", found: 1 },
    ],
  },
};
const $ = (name) => ({ item: { json: nodes[name] } });

for (const name of ["acknowledgement", "needs_info", "confirmation", "refusal"]) {
  const code = readFileSync(join(here, `${name}.js`), "utf8");
  const { json } = new Function("$", "$json", code)($, { send: true });
  writeFileSync(join(out, `${name}.html`), json.html);
  console.log(`${name}: "${json.subject}" -> ${join(out, `${name}.html`)}`);
}
