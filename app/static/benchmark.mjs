import { setText as set, translate } from "./i18n.mjs";

const $ = (id) => document.getElementById(id);
const options = (id, values) => $(id).replaceChildren(...values.map((value) => new Option(value, value)));
const rate = (value) => (100 * value).toFixed(2) + "%";
const position = (score) => (1 + score) * 50 + "%";
const scenario = () => document.querySelector("input[name=scenario]:checked").value;
const sessionResults = [];
const requestErrors = {
  422: ["Periksa sampel, sesi, dan nomor percobaan.", "Check the sample, session, and attempt number."],
  503: ["Model atau data CMU belum siap. Periksa panduan instalasi lokal.",
    "The model or CMU data is unavailable. Check the local setup guide."],
};
const defaultError = ["Server gagal merespons. Coba lagi.", "The server failed to respond. Try again."];
let identities = [];
let busy = false;
let ready = false;

function controls() {
  $("inputs").disabled = busy || !ready;
  $("runBatch").disabled = busy || !ready;
  $("exportSession").disabled = busy || !sessionResults.length;
}

function updateProbes() {
  options("probe", identities.filter((identity) =>
    (identity === $("claimed").value) === (scenario() === "genuine")));
}

function explainScenario() {
  const claim = $("claimed").value;
  const probe = $("probe").value;
  const owner = scenario() === "genuine";
  set("scenarioGuidance", owner ? "Pemilik akun mengetik frasa yang sama seperti saat pendaftaran."
    : "Orang lain mengetik frasa yang sama dengan pemilik akun.",
    owner ? "The account owner types the same phrase used to enroll."
      : "Someone else types the same phrase as the account owner.");
  set("scenarioCopy", `Akun ${claim} · Sampel ketikan dari ${probe}`, `Account ${claim} · Sample typed by ${probe}`);
}

function showAccess(state, label, note = ["", ""]) {
  $("accessDecision").dataset.state = state;
  set("accessDecision", ...label);
  set("accessNote", ...note);
}

function resetResult() {
  set("score", "—");
  set("decision", "Menunggu pemeriksaan", "Waiting for model");
  set("truth", "—");
  set("outcome", "—");
  set("interpret", "Jalankan model untuk melihat keputusan simulasi.",
    "Run the model to see the simulated decision.");
  showAccess("waiting", ["Menunggu hasil", "Waiting for result"]);
  $("stepUp").hidden = true;
  $("confirmDevice").onclick = null;
  $("point").hidden = true;
}

async function request(path, config) {
  const response = await fetch("/api/" + path, { ...config, signal: AbortSignal.timeout(15000) });
  if (!response.ok) throw Error(String(response.status));
  return response.json();
}

function renderEvidence(evidence) {
  const totals = [evidence.genuine_bins, evidence.impostor_bins].map(
    (bins) => bins.reduce((sum, count) => sum + count, 0),
  );
  const pairs = evidence.genuine_bins.map((count, index) => [
    count / totals[0], evidence.impostor_bins[index] / totals[1],
  ]);
  const max = Math.max(...pairs.flat());
  $("distribution").replaceChildren(...pairs.map(([genuine, impostor]) => {
    const bin = document.createElement("span");
    for (const [kind, value] of [["genuine", genuine], ["impostor", impostor]]) {
      const bar = document.createElement("em");
      bar.className = kind;
      bar.style.height = 100 * value / max + "%";
      bin.append(bar);
    }
    return bin;
  }));
  $("distribution").hidden = false;
  $("scoreLegend").hidden = false;

  for (const [metric, interval] of Object.entries(evidence.intervals)) {
    const format = metric === "roc_auc" ? (value) => value.toFixed(4) : rate;
    set(metric + "Interval", format(interval.lower) + "–" + format(interval.upper));
  }
  $("subjectErrors").replaceChildren(...evidence.subject_errors.map((subject) => {
    const row = document.createElement("tr");
    const identity = document.createElement("th");
    identity.scope = "row";
    identity.textContent = subject.identity;
    row.append(identity);
    for (const [errors, trials] of [
      [subject.false_accepts, subject.impostor_trials], [subject.false_rejects, subject.genuine_trials],
    ]) {
      row.insertCell().textContent = errors + "/" + trials + " · " + rate(errors / trials);
    }
    return row;
  }));
  $("evidenceDetails").hidden = false;
  $("replay").hidden = !Object.keys(evidence.hard_cases).length;
  for (const [kind, attempt] of Object.entries(evidence.hard_cases)) {
    $(kind).hidden = false;
    $(kind).onclick = () => replay(attempt);
  }
}

async function connect() {
  $("retry").hidden = true;
  ready = false;
  controls();
  set("health", "Menghubungkan…", "Connecting…");
  set("issue", "");
  try {
    const [model, enrollment] = await Promise.all([request("model"), request("benchmark/identities")]);
    identities = enrollment.identities;
    options("claimed", identities);
    options("session", [5, 6, 7, 8]);
    updateProbes();
    explainScenario();
    set("enroll", `Pola acuan dibuat dari ${enrollment.samples_per_identity} sampel pada sesi 1–4.`,
      `Each reference uses ${enrollment.samples_per_identity} samples from sessions 1–4.`);
    set("threshold", model.threshold.toFixed(6));
    $("threshold").dataset.exact = model.threshold;
    updateThresholdTitle();
    $("limit").hidden = false;
    $("limit").style.left = position(model.threshold);
    set("architecture", model.architecture);
    set("auc", model.roc_auc.toFixed(4));
    set("far", rate(model.far));
    set("frr", rate(model.frr));
    set("health", "Model siap", "Model ready");
    ready = true;
    controls();
    set("batchStatus", "Siap memulai uji.", "Ready to start the test.");
  } catch (error) {
    set("health", "Model belum siap", "Model unavailable");
    set("enroll", "Pola acuan belum tersedia.", "Reference patterns unavailable.");
    set("issue", ...(requestErrors[error.message] ?? defaultError));
    $("retry").hidden = false;
    return;
  }
  if (!$("evidenceDetails").hidden) return;
  try {
    renderEvidence(await request("benchmark/summary"));
    set("evidenceStatus", "");
  } catch {
    set("evidenceStatus", "Arsip evaluasi R5 diperlukan untuk grafik skor, contoh kesalahan, dan tabel per akun.",
      "The R5 evaluation archive is required for the score chart, error examples, and per-account results.");
  }
}

function verify(attempt) {
  return request("benchmark/verify", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(attempt),
  });
}

function category(result) {
  if (result.accepted) return result.genuine ? "TrueAccept" : "FalseAccept";
  return result.genuine ? "FalseReject" : "TrueReject";
}

function applyLoginPolicy(result) {
  if (result.accepted) {
    showAccess("granted", ["Login diteruskan", "Login proceeds"]);
    return;
  }

  showAccess("review", ["Perlu verifikasi tambahan", "Additional verification required"]);
  $("stepUp").hidden = false;
  $("confirmDevice").onclick = () => {
    // The benchmark supplies the identity; device ownership is scripted for the demo.
    if (result.genuine) {
      showAccess("granted", ["Login diteruskan", "Login proceeds"],
        ["Pemilik akun berhasil mengonfirmasi perangkat terdaftar.", "The owner confirmed the registered device."]);
    } else {
      showAccess("held", ["Akses ditahan", "Access held"],
        ["Orang lain tidak memiliki perangkat terdaftar dalam skenario ini.", "This person does not have the registered device in this scenario."]);
    }
    $("stepUp").hidden = true;
    $("accessDecision").focus();
  };
}

async function runAttempt(attempt, source) {
  if (busy) return;
  busy = true;
  controls();
  resetResult();
  set("decision", "Membandingkan pola…", "Comparing patterns…");
  set("issue", "");
  try {
    const result = await verify(attempt);
    sessionResults.push({ source, ...result });
    set("score", result.similarity.toFixed(6));
    set("decision", result.accepted ? "Pola dinilai cocok" : "Pola dinilai tidak cocok",
      result.accepted ? "Pattern matches" : "Pattern does not match");
    set("truth", result.genuine ? "Pemilik akun" : "Orang lain", result.genuine ? "Account owner" : "Another person");
    if (result.correct) {
      set("outcome", "Benar", "Correct");
      set("interpret", result.genuine
        ? "Skor memenuhi batas cocok. Model mengenali pola ketik pemilik akun."
        : "Skor di bawah batas cocok. Model mendeteksi ketikan orang lain meski frasanya sama.",
        result.genuine
          ? "The score meets the threshold. The model recognized the account owner's pattern."
          : "The score is below the threshold. The model detected a different typist using the same phrase.");
    } else {
      set("outcome", result.accepted ? "Salah terima" : "Salah tolak", result.accepted ? "False accept" : "False reject");
      set("interpret", result.accepted
        ? "Orang lain lolos karena model keliru menganggap polanya cocok."
        : "Pemilik akun harus menjalani pemeriksaan tambahan karena model keliru.",
        result.accepted
          ? "Another person gets through because the model incorrectly judged the pattern to match."
          : "The account owner needs another check because the model incorrectly rejected the pattern.");
    }
    applyLoginPolicy(result);
    $("point").style.left = position(result.similarity);
    $("point").hidden = false;
    $("interpret").scrollIntoView({ block: "nearest" });
  } catch (error) {
    set("decision", "Pemeriksaan gagal", "Model check failed");
    showAccess("waiting", ["Login belum diteruskan", "Login paused"]);
    set("issue", ...(requestErrors[error.message] ?? defaultError));
    $("retry").hidden = false;
  } finally {
    busy = false;
    controls();
  }
}

function replay(attempt) {
  $("claimed").value = attempt.claimed;
  document.querySelector('input[name=scenario][value="' + attempt.scenario + '"]').checked = true;
  updateProbes();
  $("probe").value = attempt.probe;
  $("session").value = attempt.session;
  $("rep").value = attempt.repetition;
  explainScenario();
  runAttempt(attempt, "replay");
}

function drawBatch() {
  const selected = new Map();
  const pick = (values) => values[Math.floor(Math.random() * values.length)];
  for (const scenario of ["genuine", "impostor"]) {
    const start = selected.size;
    while (selected.size < start + 10) {
      const claimed = pick(identities);
      const probe = scenario === "genuine" ? claimed : pick(identities.filter((id) => id !== claimed));
      const session = 5 + Math.floor(Math.random() * 4);
      const repetition = 1 + Math.floor(Math.random() * 50);
      selected.set([claimed, probe, session, repetition].join("/"), { claimed, probe, scenario, session, repetition });
    }
  }
  return [...selected.values()];
}

function renderBatch(counts) {
  for (const [key, value] of Object.entries(counts)) set("batch" + key, value);
  const impostors = counts.FalseAccept + counts.TrueReject;
  const genuine = counts.FalseReject + counts.TrueAccept;
  const fraction = (errors, total) => total ? rate(errors / total) + " (" + errors + "/" + total + ")" : "—";
  const far = fraction(counts.FalseAccept, impostors);
  const frr = fraction(counts.FalseReject, genuine);
  set("batchRates", `Salah terima ${far} · Salah tolak ${frr}`, `False accept ${far} · False reject ${frr}`);
}

async function runBatch() {
  if (busy) return;
  busy = true;
  controls();
  const counts = { TrueAccept: 0, FalseReject: 0, FalseAccept: 0, TrueReject: 0 };
  let completed = 0;
  renderBatch(counts);
  set("batchStatus", "Memeriksa 0/20…", "Checking 0/20…");
  try {
    for (const attempt of drawBatch()) {
      const result = await verify(attempt);
      sessionResults.push({ source: "batch", ...result });
      counts[category(result)]++;
      renderBatch(counts);
      completed += 1;
      set("batchStatus", `Memeriksa ${completed}/20…`, `Checking ${completed}/20…`);
    }
    set("batchStatus", "Selesai · 20/20 percobaan", "Complete · 20/20 attempts");
  } catch (error) {
    const [id, en] = requestErrors[error.message] ?? defaultError;
    set("batchStatus", `Berhenti setelah ${completed}/20 percobaan. ${id}`, `Stopped after ${completed}/20 attempts. ${en}`);
  } finally {
    busy = false;
    controls();
  }
}

function exportSession() {
  const columns = ["source", "model", "claimed", "probe", "scenario", "session", "repetition",
    "similarity", "threshold", "accepted", "genuine", "correct"];
  // All columns contain numbers, booleans or validated identifiers and enums.
  const lines = [columns, ...sessionResults.map((row) => columns.map((key) => row[key]))];
  const url = URL.createObjectURL(new Blob([lines.map((row) => row.join(",")).join("\r\n") + "\r\n"],
    { type: "text/csv" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = "cadensig-benchmark-session.csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

$("retry").onclick = connect;
$("runBatch").onclick = runBatch;
$("exportSession").onclick = exportSession;
$("rep").addEventListener("invalid", () => {
  $("rep").closest("details").open = true;
});
$("attempt").oninput = (event) => {
  resetResult();
  if (event.target.id === "claimed" || event.target.name === "scenario") updateProbes();
  explainScenario();
};
$("attempt").onsubmit = (event) => {
  event.preventDefault();
  runAttempt({
    claimed: $("claimed").value,
    scenario: scenario(),
    probe: $("probe").value,
    session: Number($("session").value),
    repetition: Number($("rep").value),
  }, "manual");
};
function updateThresholdTitle() {
  const threshold = $("threshold");
  if (threshold.dataset.exact) {
    threshold.title = translate("Batas skor sebelum pembulatan ", "Unrounded score threshold ") + threshold.dataset.exact;
  }
}

document.addEventListener("languagechange", updateThresholdTitle);
$("benchTab").addEventListener("click", connect, { once: true });
resetResult();
renderBatch({ TrueAccept: 0, FalseReject: 0, FalseAccept: 0, TrueReject: 0 });
