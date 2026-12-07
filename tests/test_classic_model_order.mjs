import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { modelItems } from "../web/classic/core/ui.js";

const metadata = JSON.parse(await readFile(new URL("../data/site/model-metadata.json", import.meta.url)));

test("every model has a valid sourced release date for newest-first ordering", () => {
  for (const [key, model] of Object.entries(metadata)) {
    const date = model.release_date;
    assert.match(date ?? "", /^\d{4}-\d{2}-\d{2}$/, `${key} needs a verified release date`);
    assert.equal(new Date(date).toISOString().slice(0, 10), date, `${key} has an invalid date`);
    assert.match(model.source_url ?? "", /^https:\/\//, `${key} needs a release source`);
  }
});

test("MiniMax picker orders models by release date and keeps the selected attempt", () => {
  const keys = ["minimax-m2.7", "minimax-m3", "minimax-m3.1-flash", "minimax-m4"];
  const runs = keys.map((key) => {
    const model = { key, releaseDate: metadata[key].release_date };
    const run = { slug: key, label: key, score: 50, model, isBest: true };
    model.best = run;
    return run;
  });
  const alternate = { ...runs[1], slug: "m3-alternate", isBest: false };
  const data = { makers: [{ name: "MiniMax", runs: [...runs, alternate] }], bySlug: { [alternate.slug]: alternate } };
  assert.deepEqual(modelItems(data, "MiniMax", alternate.slug).map((item) => item.value),
    ["minimax-m4", "minimax-m3.1-flash", "m3-alternate", "minimax-m2.7"]);
});
