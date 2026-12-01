// The challenge field feeds this state machine. The benchmark fixture keeps the CMU phrase.
export const phrase = ".tie5Roanl";

export class Capture {
  constructor(challenge = phrase) {
    this.challenge = challenge;
    this.keys = [...challenge, "Enter"];
    this.reset();
  }

  reset() {
    this.rows = [];
    this.active = new Map();
    this.shifts = [];
    this.position = 0;
    this.lastTime = -Infinity;
    this.status = "ready";
    this.message = ["Siap. Ketik frasa yang ditampilkan.", "Ready. Type the phrase shown."];
  }

  reject(indonesian, english) {
    this.reset();
    this.status = "invalid";
    this.message = [indonesian, english];
  }

  event(type, e) {
    if (this.status === "invalid" || this.status === "complete") return;
    if (!e.code || e.code === "Unidentified" || e.key === "Unidentified")
      return this.reject("Tombol tidak dikenali. Gunakan keyboard fisik.", "Key not recognized. Use a physical keyboard.");
    if (e.isComposing || e.ctrlKey || e.altKey || e.metaKey || e.repeat)
      return this.reject("Ketik setiap karakter tanpa pintasan.", "Type each character without shortcuts.");
    if (!Number.isFinite(e.timeStamp) || e.timeStamp < this.lastTime)
      return this.reject("Urutan waktu penekanan tombol tidak terbaca.", "The key event timestamps are invalid.");
    this.lastTime = e.timeStamp;
    if (type === "keydown") {
      if (this.active.has(e.code)) {
        return this.reject("Lepaskan tombol sebelum menekannya lagi.", "Release the key before pressing it again.");
      }
      const modifier = e.key === "Shift";
      if (!modifier) {
        const expected = this.keys[this.position];
        if (e.key !== expected) {
          const position = this.position + 1;
          return this.reject(
            expected === "Enter" ? "Frasa sudah lengkap. Ulangi dan akhiri dengan Enter."
              : `Karakter ke-${position} belum sesuai. Coba ketik ulang frasa.`,
            expected === "Enter" ? "The phrase is complete. Try again and finish with Enter."
              : `Character ${position} does not match. Try typing the phrase again.`,
          );
        }
        if (/^[A-Z]$/.test(e.key) && !this.shifts.some((shift) => this.active.get(shift.code) === shift))
          return this.reject("Tahan Shift untuk huruf kapital.", "Hold Shift for uppercase letters.");
      }
      const row = { key: e.key, code: e.code, down: e.timeStamp, up: null };
      if (modifier) this.shifts.push(row);
      else {
        this.rows.push(row);
        this.position++;
      }
      this.active.set(e.code, row);
      this.status = "recording";
      this.message = this.position === this.keys.length
        ? ["Lepaskan semua tombol.", "Release all keys."]
        : ["Merekam ritme ketik…", "Recording typing rhythm…"];
    } else {
      const row = this.active.get(e.code);
      if (!row) return this.reject("Penekanan tombol tidak terbaca.", "A key press was missed.");
      row.up = e.timeStamp;
      this.active.delete(e.code);
      if (this.position === this.keys.length && this.active.size === 0) {
        this.status = "complete";
        this.message = ["Rekaman selesai.", "Recording complete."];
      }
    }
  }

  timings() {
    if (this.status !== "complete") return [];
    const origin = Math.min(this.rows[0].down, this.shifts[0]?.down ?? Infinity);
    const measure = (row, next) => ({
      key: row.key,
      code: row.code,
      down: (row.down - origin) / 1000,
      up: (row.up - origin) / 1000,
      hold: (row.up - row.down) / 1000,
      dd: next ? (next.down - row.down) / 1000 : null,
      ud: next ? (next.down - row.up) / 1000 : null,
    });
    return [
      ...this.rows.map((row, index) => measure(row, this.rows[index + 1])),
      ...this.shifts.map((row) => measure(row, null)),
    ];
  }
}
