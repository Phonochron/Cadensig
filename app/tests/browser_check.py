"""Optional UI smoke check. Start the local app first. Use --screenshots to retain demo views."""

import csv
import os
import secrets
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.getenv("CADENSIG_QA_URL", "http://127.0.0.1:8000")
OUT = Path(__file__).resolve().parents[2] / "artifacts/figures/R6_demo"


def snapshot(page, name):
    if "--screenshots" in sys.argv:
        OUT.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=OUT / (name + ".png"), full_page=True)


def type_challenge(page, phrase, delay=0):
    expect(page.locator("#capture")).to_be_visible()
    expect(page.locator("#capture")).to_be_enabled()
    page.locator("#capture").focus()
    for character in phrase:
        key = "Space" if character == " " else character
        if character.isupper():
            key = "Shift+Key" + character
        page.keyboard.press(key, delay=delay)
    page.keyboard.press("Enter")


def enroll(page, phrase):
    for index in range(3):
        expect(page.locator("#capturePhrase")).to_have_text(phrase)
        if index == 1:
            page.keyboard.press("z")
            expect(page.locator("#captureStatus")).to_contain_text(
                "Character 1" if page.locator("html").get_attribute("lang") == "en"
                else "Karakter ke-1"
            )
            page.locator("#retryCapture").click()
            expect(page.locator("#captureProgress")).to_contain_text("2")
        type_challenge(page, phrase)
        if index < 2:
            page.locator("#retryCapture").click()
    expect(page.locator("#readyPanel")).to_be_visible()
    expect(page.locator("#capture")).to_be_disabled()
    page.locator("#startComparison").click()
    expect(page.locator("#loginForm")).to_be_visible()


def check_personal_flow(page, traffic):
    password = secrets.token_hex(12)
    phrase = "awan pagi"
    before = len(traffic)
    expect(page.locator("#signupForm")).to_be_visible()
    expect(page.locator("#bench")).to_be_hidden()
    expect(page.locator("#capture")).to_be_disabled()
    page.locator("#generateSignup").click()
    first = page.locator("#signupPhrase").input_value()
    assert first
    page.locator("#generateSignup").click()
    assert page.locator("#signupPhrase").input_value() != first
    page.locator('[data-language="en"]').click()
    expect(page.locator("#practiceTab")).to_have_text("Practice")
    page.locator("#generateSignup").click()
    assert page.locator("#signupPhrase").input_value() in {
        "morning sky", "evening sky", "light rain", "quiet street", "little garden", "calm sea"
    }
    page.locator("#signupPhrase").fill(phrase)
    page.locator('[data-language="id"]').click()
    expect(page.locator("#signupPhrase")).to_have_value(phrase)
    page.locator("#newPassword").fill(password)
    page.locator("#repeatPassword").fill(password)
    page.locator("#signupForm button[type=submit]").click()
    enroll(page, phrase)
    expect(page.locator("#newPassword")).to_have_value("")
    page.locator("#loginForm button[type=submit]").click()
    expect(page.locator("#profileError")).to_have_text("Masukkan kata sandi latihan.")
    expect(page.locator("#capture")).to_be_disabled()
    page.locator("#loginPassword").fill(password + "x")
    page.locator("#loginForm button[type=submit]").click()
    expect(page.locator("#profileError")).to_contain_text("Kata sandi salah")
    expect(page.locator("#capture")).to_be_disabled()
    page.locator('[data-language="en"]').click()
    expect(page.locator("#profileError")).to_contain_text("Incorrect password")
    page.locator("#loginPassword").fill(password)
    page.locator("#loginForm button[type=submit]").click()
    expect(page.locator("#captureProgress")).to_contain_text("Password verified")
    expect(page.locator("#capturePhrase")).to_have_text(phrase)
    page.locator("#capture").dispatch_event("paste")
    expect(page.locator("#captureStatus")).to_have_text("Type the phrase directly.")
    page.locator("#retryCapture").click()
    page.keyboard.down("a")
    expect(page.locator("#captureTrace .is-held")).to_have_count(1)
    page.keyboard.up("a")
    expect(page.locator("#captureTrace .timing-bar:not(.is-held)")).to_have_count(1)
    page.keyboard.press("Tab")
    expect(page.locator("#captureStatus")).to_contain_text("Focus moved away")
    page.locator("#retryCapture").click()
    type_challenge(page, phrase, delay=20)
    expect(page.locator("#resultSummary")).to_contain_text("than the reference")
    expect(page.locator("#resultSummary")).to_be_focused()
    expect(page.locator("#chartMetric")).to_be_visible()
    expect(page.locator("#comparisonChart .is-highlight")).to_have_count(1)
    assert any("\u2423" in label for label in page.locator("#comparisonChart .timing-bar").all_text_contents())
    assert page.locator("#comparisonChart > div").count() in (len(phrase) - 1, len(phrase))
    expect(page.locator("#resultRows")).to_be_hidden()
    page.locator("#resultDetails summary").click()
    expect(page.locator("#resultRows tr")).to_have_count(len(phrase))
    snapshot(page, "profile-result")

    page.locator("#changePhrase").click()
    page.locator("#editedPhrase").fill("Quiet sky")
    page.locator("#changeForm button[type=submit]").click()
    enroll(page, "Quiet sky")
    page.locator("#loginPassword").fill(password)
    page.locator("#loginForm button[type=submit]").click()
    expect(page.locator("#capturePhrase")).to_have_text("Quiet sky")
    type_challenge(page, "Quiet sky")
    expect(page.locator("#resultPanel")).to_be_visible()
    page.locator("#logout").click()
    expect(page.locator("#capture")).to_be_disabled()
    expect(page.locator("#resultRows tr")).to_have_count(0)
    assert len(traffic) == before, "Personal enrollment or login made a network request"
    assert page.evaluate("[localStorage.length, sessionStorage.length]") == [0, 0]

    page.reload()
    expect(page.locator("#signupForm")).to_be_visible()
    expect(page.locator("#loginForm")).to_be_hidden()


with sync_playwright() as automation:
    browser = automation.chromium.launch(channel="chrome")
    page = browser.new_page(viewport={"width": 1300, "height": 920})
    errors, traffic = [], []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("request", lambda req: traffic.append(req.url))
    page.goto(BASE)
    check_personal_flow(page, traffic)
    page.locator("#benchTab").click()
    expect(page.locator("#health")).to_contain_text("Model siap")
    expect(page.locator("#benchmarkTitle")).to_have_text("Evaluasi Model")
    expect(page.locator("#bench .intro")).to_contain_text("rekaman CMU")
    expect(page.locator("#claimed")).to_be_hidden()
    expect(page.locator("#scenarioGuidance")).to_contain_text("Pemilik akun")
    expect(page.locator("#accessDecision")).to_have_text("Menunggu hasil")
    assert page.locator("#claimed option").count() == 8
    page.get_by_role("button", name="Jalankan Model").click()
    expect(page.locator("#truth")).to_have_text("Pemilik akun")
    expect(page.locator("#decision")).to_have_text("Pola dinilai cocok")
    expect(page.locator("#interpret")).to_contain_text("mengenali pola ketik pemilik akun")
    expect(page.locator("#accessDecision")).to_have_text("Login diteruskan")
    expect(page.locator("#confirmDevice")).to_be_hidden()
    snapshot(page, "benchmark")
    expect(page.locator("#score")).to_be_hidden()
    page.locator("#bench .score-details summary").click()
    expect(page.locator("#score")).to_be_visible()
    page.locator(".sample-options summary").click()
    page.locator("#rep").fill("")
    page.locator(".sample-options summary").click()
    page.locator("#attempt .action").click()
    expect(page.locator("#rep")).to_be_visible()
    page.locator("#rep").fill("1")
    page.locator(".sample-options summary").click()
    expect(page.locator("#auc")).to_be_hidden()
    page.get_by_text("Hasil Uji CMU", exact=True).click()
    expect(page.locator("#distribution > span")).to_have_count(20)
    expect(page.locator("#subjectErrors tr")).to_have_count(8)
    expect(page.locator("#farInterval")).to_have_text("8.60%\u201320.61%")
    page.get_by_label("Orang lain", exact=True).check()
    expect(page.locator("#score")).to_have_text("—")
    assert page.locator("#probe option").count() == 7
    page.locator("#attempt .action").click()
    expect(page.locator("#truth")).to_have_text("Orang lain")
    expect(page.locator("#decision")).to_have_text("Pola dinilai tidak cocok")
    expect(page.locator("#interpret")).to_contain_text("meski frasanya sama")
    expect(page.locator("#accessDecision")).to_have_text("Perlu verifikasi tambahan")
    before_confirmation = len(traffic)
    page.locator("#confirmDevice").click()
    expect(page.locator("#accessDecision")).to_have_text("Akses ditahan")
    expect(page.locator("#accessDecision")).to_be_focused()
    expect(page.locator("#confirmDevice")).to_be_hidden()
    assert len(traffic) == before_confirmation, "Simulated confirmation made a request"
    for kind, label in [
        ("false_accept", "Salah terima"),
        ("false_reject", "Salah tolak"),
    ]:
        page.locator("#" + kind).click()
        expect(page.locator("#outcome")).to_have_text(label)
        expect(page.locator("#scenarioCopy")).to_contain_text("Sampel ketikan dari")
        if kind == "false_accept":
            expect(page.locator("#accessDecision")).to_have_text("Login diteruskan")
            expect(page.locator("#confirmDevice")).to_be_hidden()
            expect(page.locator("#interpret")).to_contain_text("Orang lain lolos")
        else:
            expect(page.locator("#accessDecision")).to_have_text("Perlu verifikasi tambahan")
            page.locator("#confirmDevice").click()
            expect(page.locator("#accessDecision")).to_have_text("Login diteruskan")
            expect(page.locator("#accessNote")).to_contain_text("berhasil mengonfirmasi")
    page.get_by_label("Orang lain", exact=True).check()
    expect(page.locator("#accessDecision")).to_have_text("Menunggu hasil")
    expect(page.locator("#accessNote")).to_be_empty()
    page.locator("#batch summary").click()
    page.locator("#runBatch").click()
    expect(page.locator("#batchStatus")).to_contain_text("20/20 percobaan")
    with page.expect_download() as downloaded:
        page.locator("#exportSession").click()
    with downloaded.value.path().open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    batch = [row for row in rows if row["source"] == "batch"]
    assert len(batch) == 20
    assert sum(row["genuine"] == "true" for row in batch) == 10
    assert (
        len({(r["claimed"], r["probe"], r["session"], r["repetition"]) for r in batch})
        == 20
    )
    counts = {
        "TrueAccept": sum(
            r["genuine"] == "true" and r["accepted"] == "true" for r in batch
        ),
        "FalseReject": sum(
            r["genuine"] == "true" and r["accepted"] == "false" for r in batch
        ),
        "FalseAccept": sum(
            r["genuine"] == "false" and r["accepted"] == "true" for r in batch
        ),
        "TrueReject": sum(
            r["genuine"] == "false" and r["accepted"] == "false" for r in batch
        ),
    }
    for kind, count in counts.items():
        expect(page.locator("#batch" + kind)).to_have_text(str(count))
    expect(page.locator("#batchRates")).to_contain_text(
        f"Salah terima {10 * counts['FalseAccept']:.2f}% ({counts['FalseAccept']}/10)"
    )
    assert sum(row["source"] == "replay" for row in rows) == 2
    assert all("features" not in row and "key" not in row for row in rows)
    page.locator('[data-language="en"]').click()
    expect(page.locator("#benchmarkTitle")).to_have_text("Model Evaluation")
    expect(page.locator("#health")).to_have_text("Model ready")
    expect(page.locator("#outcome")).to_have_text("—")
    page.locator('[data-language="id"]').click()
    page.set_viewport_size({"width": 375, "height": 812})
    for mode in ("bench", "practice"):
        page.locator("#" + mode + "Tab").click()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#benchTab").click()
    snapshot(page, "benchmark-mobile")
    waiting = []
    page.route("**/api/benchmark/verify", lambda route: waiting.append(route))
    page.locator("#attempt .action").click()
    expect(page.locator("#decision")).to_contain_text("Membandingkan pola")
    expect(page.locator("#attempt .action")).to_be_disabled()
    waiting[0].continue_()
    expect(page.locator("#truth")).to_have_text("Orang lain")
    expect(page.locator("#interpret")).to_be_in_viewport()
    page.unroute("**/api/benchmark/verify")
    page.route(
        "**/api/benchmark/verify",
        lambda route: route.fulfill(status=500, body="unavailable"),
    )
    page.locator("#attempt .action").click()
    expect(page.locator("#decision")).to_have_text("Pemeriksaan gagal")
    expect(page.locator("#accessDecision")).to_have_text("Login belum diteruskan")
    expect(page.locator("#confirmDevice")).to_be_hidden()
    page.route(
        "**/api/model", lambda route: route.fulfill(status=503, body="unavailable")
    )
    page.reload()
    page.locator("#benchTab").click()
    expect(page.locator("#health")).to_have_text("Model belum siap")
    expect(page.locator("#attempt .action")).to_be_disabled()
    page.locator("#practiceTab").click()
    expect(page.locator("#signupForm")).to_be_visible()
    page.unroute("**/api/model")
    page.locator("#benchTab").click()
    page.locator("#retry").click()
    expect(page.locator("#health")).to_contain_text("Model siap")
    assert not errors, errors
    assert all(url.startswith(BASE + "/") or url.startswith("data:") for url in traffic)
    mobile = browser.new_page(
        viewport={"width": 375, "height": 812}, has_touch=True, is_mobile=True
    )
    mobile.goto(BASE)
    expect(mobile.locator("#signupForm")).to_be_visible()
    assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(mobile.locator("#touchBenchmark")).to_be_visible()
    mobile.locator("#touchBenchmark").click()
    expect(mobile.locator("#bench")).to_be_visible()
    browser.close()
    print(
        "PASS: Chrome session enrollment, password gate, phrase changes, bilingual feedback, no personal network/storage, benchmark replay, batch CSV, and model recovery."
    )
