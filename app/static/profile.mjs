import { Capture } from "./capture.mjs?v=5";
import { setText, translate } from "./i18n.mjs";

const $ = (id) => document.getElementById(id);
const repetitions = 3;
const phrases = [
  ["awan pagi", "morning sky"],
  ["langit sore", "evening sky"],
  ["hujan ringan", "light rain"],
  ["jalan sunyi", "quiet street"],
  ["kebun kecil", "little garden"],
  ["laut tenang", "calm sea"],
];
const field = $("capture");

let profile;
let draft;
let capture;
let comparison;
let timer;
let unlocked = false;
let screen = "signup";
let practiceScreen = "signup";
let actionId = 0;

function error(id = "", en = "") {
  setText("profileError", id, en);
}

function show(next) {
  actionId += 1;
  screen = next;
  clearTimeout(timer);
  capture = null;
  field.disabled = true;
  field.value = "";
  setText("capturePhrase", "");
  error();
  for (const id of ["newPassword", "repeatPassword", "loginPassword"]) $(id).value = "";

  const isCapture = next === "enroll" || next === "verify";
  const panel = isCapture ? "capture" : next;
  if (next !== "bench") practiceScreen = next;
  $("profilePage").hidden = next === "bench";
  $("bench").hidden = next !== "bench";
  for (const panelName of ["signup", "ready", "login", "capture", "result", "change"]) {
    $(panelName + "Panel").hidden = panelName !== panel;
  }
  $("practiceTab").setAttribute("aria-pressed", String(next !== "bench"));
  $("benchTab").setAttribute("aria-pressed", String(next === "bench"));
  const progress = ["signup", "enroll", "change"].includes(next) ? "signup"
    : ["ready", "login"].includes(next) ? "login" : "compare";
  for (const name of ["signup", "login", "compare"]) {
    if (name === progress) $(name + "Step").setAttribute("aria-current", "step");
    else $(name + "Step").removeAttribute("aria-current");
  }
}

function showLogin(next = "login") {
  unlocked = false;
  if (profile) draft = null;
  comparison = null;
  setText("resultSummary", "");
  $("resultRows").replaceChildren();
  $("comparisonChart").replaceChildren();
  $("resultDetails").open = false;
  show(next);
  $(next === "ready" ? "startComparison" : "loginPassword").focus();
}

function choosePhrase(input) {
  const alternatives = phrases.map(([id, en]) => translate(id, en))
    .filter((option) => option !== input.value && option !== profile?.phrase);
  input.value = alternatives[Math.floor(Math.random() * alternatives.length)];
  error();
}

function validatedPhrase(input) {
  const value = input.value.trim();
  if (/^[A-Za-z0-9 .,!?'-]{4,40}$/.test(value)) return value;
  error(
    "Gunakan 4–40 karakter berupa huruf A–Z, angka, spasi, atau tanda baca . , ! ? ' -",
    "Use 4–40 characters. Choose A–Z letters, digits, spaces, or punctuation . , ! ? ' -",
  );
  input.focus();
  return null;
}

async function passwordVerifier(password, salt) {
  const key = await crypto.subtle.importKey(
    "raw", new TextEncoder().encode(password), "PBKDF2", false, ["deriveBits"],
  );
  const params = { name: "PBKDF2", salt, iterations: 600_000, hash: "SHA-256" };
  return new Uint8Array(await crypto.subtle.deriveBits(params, key, 256));
}

function timingBar(key, duration, scale) {
  const bar = document.createElement("span");
  bar.className = "timing-bar";
  const character = key === " " ? "␣" : key;
  bar.textContent = duration < 0 ? `−${character}` : character;
  if (duration === null) bar.classList.add("is-held");
  else bar.style.setProperty("--duration", `${100 * Math.abs(duration) / scale}%`);
  return bar;
}

function showCapture() {
  const typed = Math.min(capture.position, capture.challenge.length);
  const total = capture.challenge.length;
  const percent = Math.round(typed / total * 100);
  field.value = capture.challenge.slice(0, typed);
  $("captureCount").textContent = `${typed} / ${total}`;
  const meter = document.querySelector(".capture-meter");
  meter.setAttribute("aria-valuenow", String(percent));
  meter.firstElementChild.style.width = `${percent}%`;
  setText("captureStatus", ...capture.message);
  $("retryCapture").hidden = capture.status !== "invalid";
  const rows = capture.rows.filter((row) => row.key !== "Enter");
  const scale = Math.max(240, ...rows.map((row) => row.up === null ? 0 : row.up - row.down));
  $("captureTrace").replaceChildren(...rows
    .map((row) => timingBar(row.key, row.up === null ? null : row.up - row.down, scale)));
}

function beginCapture(mode) {
  show(mode);
  const enrolling = mode === "enroll";
  capture = new Capture(enrolling ? draft.phrase : profile.phrase);
  setText("captureTitle", enrolling ? "Rekam Pola Ketik" : "Verifikasi Pola Ketik",
    enrolling ? "Record Typing Pattern" : "Verify Typing Pattern");
  const number = enrolling ? draft.samples.length + 1 : 0;
  setText("captureProgress",
    enrolling ? `Rekaman ${number} dari ${repetitions}` : "Kata sandi benar. Ketik frasa yang sudah didaftarkan.",
    enrolling ? `Recording ${number} of ${repetitions}` : "Password verified. Type your registered phrase.");
  setText("capturePhrase", capture.challenge);
  field.disabled = false;
  showCapture();
  field.focus();
}

function rejectCapture(id, en) {
  clearTimeout(timer);
  capture.reject(id, en);
  showCapture();
}

function median(values) {
  const sorted = [...values].sort((left, right) => left - right);
  return sorted[Math.floor(sorted.length / 2)];
}

function completeCapture() {
  const sample = capture.timings().slice(0, capture.challenge.length).map((row, index, rows) => ({
    key: row.key,
    hold: row.hold * 1000,
    gap: index < rows.length - 1 ? row.ud * 1000 : null,
  }));

  if (screen === "enroll") {
    draft.samples.push(sample);
    if (draft.samples.length === repetitions) {
      profile = {
        ...draft.credentials,
        phrase: draft.phrase,
        reference: sample.map((row, index) => ({
          hold: median(draft.samples.map((reading) => reading[index].hold)),
          gap: row.gap === null ? null : median(draft.samples.map((reading) => reading[index].gap)),
        })),
      };
      draft = null;
      showLogin("ready");
      return;
    }
    setText("captureStatus", "Rekaman selesai.", "Recording complete.");
    $("retryCapture").hidden = false;
    setText("retryCapture", "Rekam Berikutnya", "Next Recording");
    $("retryCapture").focus();
    return;
  }

  comparison = sample;
  show("result");
  renderComparison();
  $("resultSummary").focus();
}

function renderComparison() {
  if (!comparison) return;
  const readings = comparison.map((row, index) => ({ ...row, reference: profile.reference[index] }));
  const gaps = readings.slice(0, -1);
  const largestGap = gaps.reduce((largest, row, index) => {
    const change = Math.round(row.gap - row.reference.gap);
    return Math.abs(change) > Math.abs(largest.change) ? { change, index, key: row.key } : largest;
  }, { change: 0 });
  const largestHold = readings.reduce((largest, row, index) => {
    const change = Math.round(row.hold - row.reference.hold);
    return Math.abs(change) > Math.abs(largest.change) ? { change, index, key: row.key } : largest;
  }, { change: 0 });
  const isGap = largestGap.change !== 0 && Math.abs(largestGap.change) >= Math.abs(largestHold.change);
  const { change, index, key } = isGap ? largestGap : largestHold;
  if (change) {
    const symbolId = key === " " ? "spasi" : `“${key}”`;
    const symbolEn = key === " " ? "space" : `“${key}”`;
    const measureId = isGap ? "Jeda setelah" : "Durasi menahan";
    const measureEn = isGap ? "The gap after" : "The hold time for";
    setText("resultSummary",
      `${measureId} ${symbolId} (karakter ke-${index + 1}) lebih ${change > 0 ? "panjang" : "pendek"} dari acuan.`,
      `${measureEn} ${symbolEn} (character ${index + 1}) was ${change > 0 ? "longer" : "shorter"} than the reference.`);
  } else {
    setText("resultSummary", "Ketikan sesuai acuan pada pembulatan satu milidetik.",
      "Typing matches the reference to the nearest millisecond.");
  }

  const metric = isGap ? "gap" : "hold";
  setText("chartMetric", isGap ? "Jeda ke tombol berikutnya" : "Lama tombol ditahan",
    isGap ? "Gap to the next key" : "Key hold duration");
  setText("chartNote", isGap ? "Batang lebih panjang berarti jeda atau tumpang tindih lebih lama. Tanda − menunjukkan tombol bertumpuk."
    : "Batang lebih panjang berarti tombol ditahan lebih lama.",
    isGap ? "Longer bars indicate longer gaps or overlaps. A minus sign marks overlapping keys."
      : "Longer bars mean the key was held for longer.");
  const chartRows = isGap ? gaps : readings;
  const scale = Math.max(1, ...chartRows.flatMap((row) => [Math.abs(row.reference[metric]), Math.abs(row[metric])]));
  const format = (value) => value === null ? "—" : String(Math.round(value));
  const chart = [];
  const table = [];
  readings.forEach((row, i) => {
    const name = `${i + 1}. ${row.key === " " ? translate("Spasi", "Space") : row.key}`;
    const tr = document.createElement("tr");
    const th = document.createElement("th");
    th.scope = "row";
    th.textContent = name;
    tr.append(th);
    for (const value of [row.reference.hold, row.hold, row.reference.gap, row.gap]) {
      tr.insertCell().textContent = format(value);
    }
    table.push(tr);

    if (i >= chartRows.length) return;
    const column = document.createElement("div");
    if (change && i === index) column.className = "is-highlight";
    for (const duration of [row.reference[metric], row[metric]]) {
      column.append(timingBar(row.key, duration, scale));
    }
    chart.push(column);
  });
  $("resultRows").replaceChildren(...table);
  const chartElement = $("comparisonChart");
  chartElement.replaceChildren(...chart);
  const highlight = chartElement.querySelector(".is-highlight");
  chartElement.closest(".scroll").scrollLeft = highlight
    ? Math.max(0, highlight.offsetLeft - chartElement.clientWidth / 2) : 0;
}

$("signupForm").onsubmit = async (event) => {
  event.preventDefault();
  if (screen !== "signup" || profile) return;
  error();
  const pass = $("newPassword").value;
  if (pass.trim().length < 8 || pass.length > 128) {
    error("Gunakan kata sandi dengan 8–128 karakter.", "Use an 8–128 character password.");
    $("newPassword").focus();
    return;
  }
  if (pass !== $("repeatPassword").value) {
    error("Kedua kata sandi berbeda.", "The passwords do not match.");
    $("repeatPassword").focus();
    return;
  }
  const phrase = validatedPhrase($("signupPhrase"));
  if (!phrase) return;
  if (phrase === pass) {
    error("Pilih frasa latihan yang berbeda dari kata sandi.", "Choose a practice phrase different from the password.");
    return;
  }
  const formFields = event.currentTarget.querySelector("fieldset");
  const attempt = ++actionId;
  formFields.disabled = true;
  $("newPassword").value = "";
  $("repeatPassword").value = "";
  try {
    const salt = crypto.getRandomValues(new Uint8Array(16));
    const verifier = await passwordVerifier(pass, salt);
    if (attempt !== actionId) return;
    draft = { phrase, samples: [], credentials: { salt, verifier } };
    beginCapture("enroll");
  } catch {
    if (attempt === actionId) error("Buka demo melalui localhost untuk membuat profil.",
      "Open the demo on localhost to create a profile.");
  } finally {
    formFields.disabled = false;
  }
};

$("loginForm").onsubmit = async (event) => {
  event.preventDefault();
  if (screen !== "login" || !profile) return;
  error();
  const input = $("loginPassword");
  if (!input.value) {
    error("Masukkan kata sandi latihan.", "Enter your practice password.");
    input.focus();
    return;
  }
  const formFields = event.currentTarget.querySelector("fieldset");
  const attempt = ++actionId;
  formFields.disabled = true;
  try {
    const check = passwordVerifier(input.value, profile.salt);
    input.value = "";
    const guess = await check;
    if (attempt !== actionId) return;
    if (!guess.every((byte, index) => byte === profile.verifier[index])) {
      error("Kata sandi salah. Coba lagi.", "Incorrect password. Try again.");
      return;
    }
    unlocked = true;
    beginCapture("verify");
  } catch {
    if (attempt === actionId) error("Pemeriksaan gagal. Buka demo melalui localhost.",
      "Password check failed. Open the demo on localhost.");
  } finally {
    formFields.disabled = false;
    if (attempt === actionId) input.focus();
  }
};

function showChange() {
  show("change");
  $("editedPhrase").value = profile.phrase;
  $("editedPhrase").focus();
}

$("changeForm").onsubmit = (event) => {
  event.preventDefault();
  if (screen !== "change" || !unlocked) return;
  const phrase = validatedPhrase($("editedPhrase"));
  if (!phrase) return;
  if (phrase === profile.phrase) {
    error("Pilih frasa yang berbeda dari frasa saat ini.", "Choose a phrase different from the current one.");
    return;
  }
  draft = { phrase, samples: [], credentials: { salt: profile.salt, verifier: profile.verifier } };
  beginCapture("enroll");
};

for (const type of ["keydown", "keyup"]) {
  field.addEventListener(type, (event) => {
    if (event.key === "Tab" || !capture) return;
    event.preventDefault();
    if (!["ready", "recording"].includes(capture.status)) return;
    capture.event(type, event);
    clearTimeout(timer);
    if (capture.status === "recording") {
      timer = setTimeout(() => rejectCapture("Waktu rekaman habis.", "The recording timed out."), 15000);
    }
    setText("retryCapture", "Ulangi", "Try Again");
    showCapture();
    if (capture.status === "complete") completeCapture();
  });
}
for (const type of ["paste", "drop", "beforeinput", "input", "compositionstart"]) {
  field.addEventListener(type, (event) => {
    event.preventDefault();
    if (capture && capture.status !== "complete") {
      rejectCapture("Ketik frasa secara langsung.", "Type the phrase directly.");
    }
  });
}

function interruptCapture() {
  if (capture?.status === "recording") {
    rejectCapture("Fokus berpindah dari kolom frasa.", "Focus moved away from the phrase field.");
  }
}

field.onblur = interruptCapture;
window.addEventListener("blur", interruptCapture);
document.addEventListener("visibilitychange", () => {
  if (document.hidden) interruptCapture();
});
if (navigator.maxTouchPoints > 0 && matchMedia("(pointer: coarse)").matches) $("touchHint").hidden = false;
$("touchBenchmark").onclick = () => {
  $("benchTab").click();
  $("benchTab").focus();
};
field.addEventListener("pointerdown", (event) => {
  if (event.pointerType === "touch") $("touchHint").hidden = false;
});

function openResult() {
  draft = null;
  if (comparison) {
    show("result");
    renderComparison();
  } else {
    beginCapture("verify");
  }
}

$("practiceTab").onclick = () => {
  if (screen !== "bench") return;
  if (practiceScreen === "enroll" || practiceScreen === "verify") beginCapture(practiceScreen);
  else if (practiceScreen === "result") openResult();
  else if (practiceScreen === "change") showChange();
  else if (practiceScreen === "login" || practiceScreen === "ready") showLogin(practiceScreen);
  else show("signup");
};
$("benchTab").addEventListener("click", () => { if (screen !== "bench") show("bench"); });
$("startComparison").onclick = () => showLogin();
$("generateSignup").onclick = () => choosePhrase($("signupPhrase"));
$("generateChange").onclick = () => choosePhrase($("editedPhrase"));
$("retryCapture").onclick = () => beginCapture(screen);
$("tryAgain").onclick = () => beginCapture("verify");
$("changePhrase").onclick = showChange;
$("cancelChange").onclick = openResult;
$("cancelCapture").onclick = () => {
  if (screen === "verify") {
    showLogin();
    return;
  }
  draft = null;
  if (profile) showChange();
  else show("signup");
};
$("logout").onclick = () => showLogin();
document.addEventListener("languagechange", () => {
  if (screen === "result") renderComparison();
});
