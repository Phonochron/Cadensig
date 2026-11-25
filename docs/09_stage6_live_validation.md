# Tahap 6 · Validasi capture browser dan rencana pilot

Status evaluasi adalah **verifikasi teknis sintetis**. Profil latihan di aplikasi membandingkan ketikan dalam mode deskriptif. Kesetaraan `Shift.r` terhadap CMU, performa lintas keyboard fisik, dan pencocokan identitas dari ketikan langsung masih memerlukan bukti tambahan. [Panduan aplikasi](../app/README.md#practice-profile)

## Batas pemetaan CMU

Benchmark dan tesis CMU menjelaskan 10 karakter, tombol Return, satu perangkat pencatat waktu eksternal, serta rumus H, DD, dan UD. Sumber tersebut belum menetapkan pasangan event mentah yang membentuk satu interval `Shift.r`. Untuk menetapkan konvensi aslinya, diperlukan implementasi ekstraksi asli, catatan teknis eksplisit, atau trace referensi yang berpasangan dengan nilai fitur. [Dokumentasi benchmark](https://www.cs.cmu.edu/~keystroke/) · [Tesis CMU, bagian 4.3.1](https://csd.cmu.edu/sites/default/files/phd-thesis/CMU-CS-12-100.pdf#page=86)

Capture menyimpan Shift dan R sebagai dua tombol fisik. Lima fitur yang batasnya bergantung pada definisi chord adalah `DD.five.Shift.r`, `UD.five.Shift.r`, `H.Shift.r`, `DD.Shift.r.o`, dan `UD.Shift.r.o`. Untuk 26 kolom lain, urutan karakter dan rumus waktunya sama pada dua kandidat batas sintetis. Ini memeriksa aritmetika dan urutan, sementara kesetaraan resolusi serta latensi antar alat ukur juga perlu pengukuran.

Fixture membandingkan dua hipotesis. Hipotesis pertama memakai event R saja. Hipotesis kedua memakai penekanan paling awal dan pelepasan paling akhir dari chord Shift+R. Pada trace yang sama, hipotesis pertama menghasilkan hold **40 ms**. Hipotesis kedua menghasilkan **43 ms** saat Shift dilepas lebih dulu dan **48 ms** saat Shift dilepas belakangan. Kedua hipotesis memenuhi `DD = H + UD`. Karena itu, identitas aritmetika pada CSV final tidak bisa memilih hipotesis yang dipakai CMU.

## Hasil verifikasi teknis

- Sebelas tes Node lulus, termasuk empat kombinasi Shift kiri/kanan dan urutan pelepasan. Fixture juga memeriksa Return, overlap, dan urutan 31 kolom.
- Audit baca-saja pada **20.400 baris** CSV CMU yang lolos verifikasi hash menghasilkan residual maksimum **8,882 × 10⁻¹⁶ detik** pada masing-masing transisi `five → Shift.r` dan `Shift.r → o`, yaitu skala pembulatan float.
- Chrome menyelesaikan capture saat Shift kanan dilepas sebelum R. Selama capture otomatis, tidak ada permintaan jaringan, entri localStorage, atau entri sessionStorage. Empat tes R5 juga lulus, termasuk 102 keputusan replay B0 yang cocok dengan arsip.

## Desain pilot lintas keyboard untuk persetujuan

1. **Kalibrasi alat.** Periksa event browser menggunakan sekuens sintetis dengan waktu yang diketahui. Untuk uji fisik, gunakan log referensi independen yang mengamati stimulus yang sama. Ukur event hilang, resolusi waktu, dan galat interval. Bekukan toleransi dari hasil kalibrasi sebelum mengumpulkan data partisipan. Kalibrasi alat saat ini belum menyelesaikan definisi chord historis CMU.
2. **Kondisi berpasangan.** Usulkan dua keyboard fisik, A dan B, pada komputer, browser, dan layout yang sama. Setiap partisipan menggunakan keduanya dalam dua sesi pada hari berbeda. Seimbangkan urutan A–B dan B–A. Setelah latihan yang sama, jadwalkan 10 percobaan per keyboard per sesi menggunakan frasa publik dan Return. Hitung percobaan tidak valid dalam penyebut tingkat keberhasilan.
3. **Ringkasan deskriptif.** Catat konfigurasi perangkat, browser, layout, urutan kondisi, jumlah capture valid, dan alasan kegagalan. Bandingkan median hold, DD, UD, dan waktu total per kondisi di dalam setiap partisipan. Laporkan selisih antarkeyboard dan antarsesi secara terpisah. Jika konvensi chord masih belum terverifikasi, batasi perbandingan fitur terstruktur pada kolom yang konvensinya jelas.
4. **Gate self-enrollment.** Setelah pemetaan dan pilot terverifikasi serta persetujuan mencakup evaluasi pencocokan identitas, usulkan studi baru untuk 5 atau 10 sampel enrollment. Pisahkan sesi enrollment dari probe, gunakan pemisahan partisipan untuk kalibrasi dan evaluasi, lalu ukur FAR/FRR lintas perangkat dari ambang live yang dikalibrasi tersendiri.

## Draf untuk pengajuan kaji etik

**Status draf.** Isi jumlah partisipan, pihak yang berwenang, kontak, durasi, lokasi penyimpanan yang disetujui kampus, dan tanggal retensi bersama pembimbing. Ajukan protokol, instrumen, materi persetujuan, rencana pengelolaan data, dan dukungan pembimbing sebelum rekrutmen. Pedoman BINUS meminta keputusan tertulis dari komite sebelum rekrutmen atau pengumpulan. [Pedoman kaji etik BINUS](https://binus.ac.id/techtransfer/ethical-clearance/)

### Informasi untuk calon partisipan

- Tujuan riset adalah mengukur perubahan timing saat mengetik frasa publik pada dua keyboard di dua sesi. Keikutsertaan sukarela dan tidak memengaruhi nilai atau akses akun. Partisipan boleh melewati latihan atau berhenti.
- Data usulan meliputi waktu tekan dan lepas pada kolom tantangan, kode perangkat, sesi, dan ID partisipan acak. Gunakan frasa publik yang diberikan. Kolom tantangan tidak meminta kata sandi pribadi.
- Pola ketik dapat mengandung karakteristik yang bisa dipakai untuk membedakan individu. Timbul risiko keterkaitan kembali dengan identitas, serta ketidaknyamanan ringan dari pengulangan mengetik. Hasil yang dibagikan berupa ringkasan agregat.
- Peneliti menyimpan data pada lokasi terenkripsi dengan akses yang dibatasi ke tim yang disetujui. Simpan bukti persetujuan dan kunci penghubung identitas secara terpisah. Catat batas penarikan dan tanggal penghapusan sesuai persetujuan komite. Jangan menaruh file partisipan, identitas, atau bukti persetujuan di repository.
- Sediakan kontak peneliti dan pembimbing, cara meminta salinan, cara menarik data yang masih dapat dikaitkan, serta batas penarikan setelah agregasi. Catat persetujuan eksplisit melalui mekanisme yang disetujui komite. Perilaku yang memungkinkan identifikasi unik termasuk dalam penjelasan data biometrik UU PDP. [UU No. 27 Tahun 2022, Pasal 4 dan 20–24](https://peraturan.bpk.go.id/Download/224884/UU%20Nomor%2027%20Tahun%202022.pdf)

### Pernyataan persetujuan yang diusulkan

> Saya telah membaca informasi studi dan berkesempatan bertanya. Saya memahami kegiatan, penggunaan dan penyimpanan data timing, risiko, serta cara berhenti atau menarik data sesuai informasi studi. Saya mengikuti studi dan menyetujui pemrosesan data timing untuk tujuan yang dijelaskan secara sukarela.

Dokumen versi yang disetujui perlu menyertakan ruang ID partisipan, keputusan, tanggal, dan cara pencatatan persetujuan. Antarmuka demo saat ini menyimpan capture di memori tab. Instrumen pengumpulan untuk pilot perlu diajukan, diuji, dan dikendalikan terpisah.

## Jalankan pemeriksaan teknis

```sh
node --test app/tests/test_capture.mjs
uv run --locked --group notebooks python -m experiments.stage6_cmu_check
```

Pemeriksaan CSV memakai file CMU lokal dan mencetak maksimum residual agregat. Pemeriksaan Chrome yang dijelaskan pada [panduan aplikasi](../app/README.md#testing-and-evidence) memakai input otomatis. Pemeriksaan ini menguji capture dan privasi di browser, termasuk urutan pelepasan tombol, tanpa merepresentasikan uji dua keyboard fisik.
