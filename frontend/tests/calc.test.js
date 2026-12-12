import test from "node:test";
import assert from "node:assert/strict";
import {
  combinationQuantity, combinationsToSubmit, finishCombination, orderTotal, problems, toPayload, validQuantity,
} from "../src/utils/calc.js";
import { elapsed } from "../src/utils/format.js";

const prices = { 1: 120, 2: 130, 3: 130, 4: 100 };
const line = (food_id, quantity) => ({ food_id, quantity });

test("specification example totals 1190", () => {
  const combos = [{ lines: [line(1, 2), line(2, 1)] }, { lines: [line(3, 3), line(4, 1)] },
    { lines: [line(4, 2), line(3, 1)] }];
  assert.equal(orderTotal(combos, (id) => prices[id]), 1190);
});

test("combination count sums food quantities", () => {
  assert.equal(combinationQuantity([line(1, 2), line(2, 1)]), 3);
  assert.equal(combinationQuantity([line(3, 3), line(4, 1)]), 4);
  assert.equal(combinationQuantity([]), 0);
});

test("rejects bad quantities and empty orders", () => {
  for (const q of [0, -1, 1.5, "", "abc", "1e3", 1000]) assert.equal(validQuantity(q), false, String(q));
  assert.ok(problems([{ lines: [] }]));
  assert.ok(problems([{ lines: [line(1, 1)] }, { lines: [] }]));
  assert.ok(problems([{ lines: [line(1, "0")] }]));
  assert.equal(problems([{ lines: [line(1, "2")] }]), null);
});

test("payload never contains prices", () => {
  assert.deepEqual(toPayload([{ lines: [line(1, "2")] }]),
    { combinations: [{ items: [{ food_id: 1, quantity: 2 }] }] });
});

test("Wolittii rejects an empty combination and saves a nonempty one locally", () => {
  const empty = [{ lines: [] }];
  const rejected = finishCombination(empty);
  assert.ok(rejected.error);
  assert.equal(rejected.combos, empty);

  const current = [{ lines: [line(1, 2), line(2, 1)] }];
  const finished = finishCombination(current);
  assert.equal(finished.error, null);
  assert.deepEqual(finished.combos, [...current, { lines: [] }]);
  assert.deepEqual(current[0].lines, [line(1, 2), line(2, 1)]);
});

test("Ergi submits all completed combinations and ignores its empty next-combination slot", () => {
  assert.ok(combinationsToSubmit([{ lines: [] }]).error);
  const ready = combinationsToSubmit([
    { lines: [line(1, 2)] },
    { lines: [line(2, 1), line(3, 2)] },
    { lines: [] },
  ]);
  assert.equal(ready.error, null);
  assert.equal(ready.combos.length, 2);
  assert.deepEqual(toPayload(ready.combos), {
    combinations: [
      { items: [{ food_id: 1, quantity: 2 }] },
      { items: [{ food_id: 2, quantity: 1 }, { food_id: 3, quantity: 2 }] },
    ],
  });
});

test("elapsed time format", () => {
  assert.equal(elapsed(3_725_000), "01:02:05");
  assert.equal(elapsed(90_061_000), "1d 01:01:01");
  assert.equal(elapsed(-5000), "00:00:00");
});
