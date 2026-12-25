import assert from "node:assert/strict";
import test from "node:test";
import { patternLayout, ROW_GUTTER, visibleChannels } from "../web/classic/core/pattern.js";

test("a view that fits every channel does not scroll", () => {
  for (const [channels, width] of [[4, 640], [6, 640], [8, 640], [8, 460]]) {
    const layout = patternLayout(channels, width);
    assert.equal(layout.width, width);
    assert.ok(layout.chans * layout.step + 2 * ROW_GUTTER + 1 <= width);
  }
});

test("a view that is too narrow keeps the compact cells and widens the pattern", () => {
  const layout = patternLayout(28, 390);
  assert.equal(layout.chans, 28);
  assert.equal(layout.layoutChans, 12);
  assert.ok(layout.step < 60, "cell width comes from the view, not from the scrolled width");
  assert.equal(layout.width, 28 * layout.step + 2 * ROW_GUTTER + 1);
});

test("odd channel counts are drawn in pairs like FT2", () => {
  assert.equal(patternLayout(7, 640).chans, 8);
});

test("the channel range counts only whole channels", () => {
  assert.deepEqual(visibleChannels(28, 50, 0, 402), { first: 0, end: 8 });
  assert.deepEqual(visibleChannels(28, 50, 25, 402), { first: 1, end: 8 });
  assert.deepEqual(visibleChannels(28, 50, 49.5, 402), { first: 1, end: 9 }, "fractional offset at a channel edge");
  assert.deepEqual(visibleChannels(28, 50, 999, 402), { first: 20, end: 28 }, "scrolled to the end");
  assert.deepEqual(visibleChannels(27, 50, 999, 402), { first: 20, end: 27 }, "the padding channel is not counted");
});
