import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { Capture, phrase } from "../static/capture.mjs";

const evt = (key, code, timeStamp, extra = {}) => ({ key, code, timeStamp, ...extra });
function sequence({ shiftCode = "ShiftLeft", shiftUp = 45 } = {}) {
  const events = [];
  const symbols = [...phrase, "Enter"];
  symbols.forEach((key, i) => {
    const code =
      key === "Enter"
        ? "Enter"
        : key === "."
          ? "Period"
          : key === "5"
            ? "Digit5"
            : "Key" + key.toUpperCase();
    if (key === "R") {
      events.push(
        ["keydown", evt("Shift", shiftCode, i * 100 - 3)],
        ["keyup", evt("Shift", shiftCode, i * 100 + shiftUp)],
      );
    }
    events.push(
      ["keydown", evt(key, code, i * 100, { shiftKey: key === "R" })],
      [
        "keyup",
        evt(key === "R" && shiftUp < 40 ? "r" : key, code, i * 100 + (i === 0 ? 120 : 40)),
      ],
    );
  });
  return events.sort((a, b) => a[1].timeStamp - b[1].timeStamp);
}

test("physical chord, Return, ordered H/DD/UD in seconds and negative overlap", () => {
  const c = new Capture();
  for (const [type, e] of sequence()) c.event(type, e);
  assert.equal(c.status, "complete");
  const rows = c.timings();
  assert.deepEqual(
    rows.map((r) => r.key),
    [...phrase, "Enter", "Shift"],
  );
  assert.equal(rows[0].hold, 0.12);
  assert.equal(rows[0].dd, 0.1);
  assert.equal(rows[0].ud, -0.02);
  assert.equal(rows[10].dd, null);
  assert.equal(rows[10].hold, 0.04);
  assert.equal(rows[11].hold, 0.048);
  c.reset();
  assert.deepEqual(c.timings(), []);
  assert.equal(c.shifts.length, 0);
});

test("a user phrase can include spaces and more than one uppercase letter", () => {
  const capture = new Capture("Air Biru");
  let timestamp = 0;
  for (const [key, code] of [
    ["A", "KeyA"], ["i", "KeyI"], ["r", "KeyR"], [" ", "Space"],
    ["B", "KeyB"], ["i", "KeyI"], ["r", "KeyR"], ["u", "KeyU"], ["Enter", "Enter"],
  ]) {
    const shifted = /^[A-Z]$/.test(key);
    if (shifted) capture.event("keydown", evt("Shift", "ShiftLeft", timestamp++));
    capture.event("keydown", evt(key, code, timestamp++, { shiftKey: shifted }));
    capture.event("keyup", evt(key, code, timestamp++));
    if (shifted) capture.event("keyup", evt("Shift", "ShiftLeft", timestamp++));
  }
  const rows = capture.timings();
  assert.equal(capture.status, "complete");
  assert.deepEqual(rows.map((row) => row.key), [..."Air Biru", "Enter", "Shift", "Shift"]);
  assert.equal(rows.at(-2).down, 0);
});

for (const [name, event] of Object.entries({
  wrong: evt("x", "KeyX", 0),
  backspace: evt("Backspace", "Backspace", 0),
  repeat: evt(".", "Period", 0, { repeat: true }),
  ime: evt(".", "Period", 0, { isComposing: true }),
  unsupported: evt(".", "", 0),
}))
  test(name, () => {
    const c = new Capture();
    c.event("keydown", event);
    assert.equal(c.status, "invalid");
    assert.equal(c.rows.length, 0);
  });

test("incomplete release and uppercase without Shift cannot complete a capture", () => {
  for (const drop of [
    ([type, e]) => type === "keyup" && e.key === "Enter",
    ([, e]) => e.key === "Shift",
  ]) {
    const c = new Capture();
    for (const [type, e] of sequence().filter((e) => !drop(e))) c.event(type, e);
    assert.notEqual(c.status, "complete");
    assert.deepEqual(c.timings(), []);
  }
});


const cmuNames = ["period", "t", "i", "e", "five", "Shift.r", "o", "a", "n", "l", "Return"];
const chordColumns = [
  "DD.five.Shift.r", "UD.five.Shift.r", "H.Shift.r", "DD.Shift.r.o", "UD.Shift.r.o",
];

// Compare candidate boundary conventions only inside this synthetic test.
function candidateTimings(rows, chordDown, chordUp) {
  const keys = rows.slice(0, cmuNames.length);
  keys[5] = { down: chordDown, up: chordUp };
  const entries = [];
  keys.forEach((key, i) => {
    const name = cmuNames[i];
    entries.push(["H." + name, key.up - key.down]);
    if (keys[i + 1]) {
      const transition = name + "." + cmuNames[i + 1];
      entries.push(["DD." + transition, keys[i + 1].down - key.down]);
      entries.push(["UD." + transition, keys[i + 1].down - key.up]);
    }
  });
  return Object.fromEntries(entries);
}

for (const shiftCode of ["ShiftLeft", "ShiftRight"]) {
  for (const shiftUp of [15, 45]) {
    test(shiftCode + (shiftUp < 40 ? " released before R" : " released after R"), () => {
      const capture = new Capture();
      for (const [type, event] of sequence({ shiftCode, shiftUp })) capture.event(type, event);
      assert.equal(capture.status, "complete");
      const rows = capture.timings();
      const [, , , , , r] = rows;
      const shift = rows.at(-1);
      assert.equal(shift.code, shiftCode);
      assert.equal(r.code, "KeyR");
      assert.equal(r.key, "R");

      const rOnly = candidateTimings(rows, r.down, r.up);
      const fullChord = candidateTimings(rows, Math.min(shift.down, r.down), Math.max(shift.up, r.up));
      const lock = JSON.parse(readFileSync(new URL("../../configs/evaluation_lock.json", import.meta.url)));
      assert.deepEqual(Object.keys(rOnly), lock.feature_names);
      assert.equal(lock.feature_names.filter((name) => !chordColumns.includes(name)).length, 26);
      for (const name of lock.feature_names) {
        if (!chordColumns.includes(name)) assert.equal(rOnly[name], fullChord[name], name);
      }
      assert.ok(Math.abs(rOnly["H.Shift.r"] - 0.040) < 1e-12);
      assert.ok(Math.abs(fullChord["H.Shift.r"] - (shiftUp > 40 ? 0.048 : 0.043)) < 1e-12);
      assert.notEqual(rOnly["DD.five.Shift.r"], fullChord["DD.five.Shift.r"]);
      for (const vector of [rOnly, fullChord]) {
        for (const [left, right] of [["five", "Shift.r"], ["Shift.r", "o"]]) {
          assert.ok(Math.abs(vector["DD." + left + "." + right] -
            vector["H." + left] - vector["UD." + left + "." + right]) < 1e-12);
        }
      }
    });
  }
}
