import assert from "node:assert/strict";
import test from "node:test";
import { LOGOS } from "../web/classic/core/logos.js";

test("published Amazon and Zhipu company names have visible pixel-art marks", () => {
  assert.equal(LOGOS["Zhipu (Z.ai)"], LOGOS.Zhipu);
  for (const name of ["Amazon", "Zhipu", "Zhipu (Z.ai)"]) {
    const logo = LOGOS[name];
    assert.equal(logo.px.length, 16);
    assert.ok(logo.px.some((row) => row.includes("w")));
    for (const row of logo.px) {
      assert.equal(row.length, 16);
      for (const pixel of row) assert.ok(pixel === "." || pixel in logo.pal);
    }
  }
});
