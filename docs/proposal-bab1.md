# BAB I PENDAHULUAN

## 1.1 Latar Belakang

Pasar kripto memiliki karakteristik volatilitas yang tinggi dan cenderung mengelompok
(*volatility clustering*), yaitu periode dengan pergerakan harga besar diikuti oleh
periode pergerakan besar berikutnya, demikian pula sebaliknya. Karakteristik ini
membuat informasi mengenai besaran risiko pergerakan harga pada horizon pendek
menjadi relevan bagi pelaku pasar, misalnya untuk penilaian risiko dan pengelolaan
eksposur. Oleh karena itu, prediksi volatilitas realisasi jangka pendek merupakan
persoalan yang berbeda dan terpisah dari prediksi arah harga.

Selain data pasar berupa harga, volume, dan jumlah transaksi, data sentimen publik
di media sosial dipandang sebagai sinyal alternatif yang berpotensi menjelaskan
bagian risiko yang tidak tertangkap oleh data pasar saja. Platform media sosial
terbuka seperti Bluesky menyediakan akses terprogram terhadap unggahan publik
sehingga sentimen dapat dihimpun secara berkala dan sah. Meskipun demikian, bukti
empiris mengenai sejauh mana sentimen publik menambah nilai prediksi volatilitas
pada horizon pendek, khususnya pada konteks pasar spot dan platform sosial selain
X, masih terbatas dan hasilnya beragam.

Di sisi lain, pengujian semacam ini sering dilakukan sebagai eksperimen terpisah
yang sulit direproduksi. Data pasar dan data sentimen dikumpulkan dengan skrip
berbeda, definisi label dan pembagian data latih–uji tidak seragam, versi model
tidak tercatat, dan hasilnya tidak disertai jaminan kesegaran, kualitas, maupun
ketertelusuran data. Akibatnya, perbandingan antarpercobaan tidak adil dan temuan
sulit diverifikasi ulang. Selain itu, eksperimen tersebut umumnya berhenti pada
notebook dan tidak operasional: tidak tersedia layanan penyajian data, pemantauan
kesehatan pipeline, prosedur pemulihan, maupun mekanisme promosi model yang dapat
diaudit.

Berdasarkan permasalahan tersebut, penelitian ini mengusulkan **BMIP (*Bitcoin
Market Intelligence Platform*)**, yaitu platform data *end-to-end* yang
mengintegrasikan seluruh tahapan dari sumber data hingga layanan prediksi dalam satu
*use case* terpadu. Platform ini menghimpun dua jenis sumber, yakni unggahan publik
Bluesky secara *batch* dan data perdagangan lima pasangan spot Binance secara
*streaming*, lalu memprosesnya melalui arsitektur *lakehouse* berlapis (bronze,
silver, gold) berbasis Apache Iceberg. Platform dilengkapi *feature store*, alur
pelatihan dan *tracking* model, layanan API, dasbor, katalog data beserta *lineage*,
serta observabilitas dan peringatan. Dengan rancangan ini, pertanyaan riset mengenai
nilai tambah fitur sentimen dan pertanyaan mengenai kualitas, kesegaran, serta
ketertelusuran data dapat dijawab secara bersamaan, terkontrol, dan dapat
direproduksi.

## 1.2 Rumusan Masalah

Berdasarkan latar belakang di atas, rumusan masalah penelitian ini adalah sebagai
berikut.

- **RM1:** Bagaimana merancang platform data *end-to-end* yang menyatukan jalur
  *batch* (data sosial) dan jalur *streaming* (data pasar) ke dalam arsitektur
  *lakehouse* berlapis, *feature store*, serta lapisan penyajian dan dasbor dalam satu
  *use case* terpadu?
- **RM2:** Bagaimana menjamin dan mengukur kualitas, kesegaran, serta ketertelusuran
  data pada setiap lapisan pipeline, termasuk penetapan *service level objective*
  kesegaran, gerbang kualitas sebelum promosi ke lapisan gold, dan pelacakan *lineage*
  dari sumber hingga keluaran?
- **RM3:** Apakah penambahan fitur sentimen publik dari Bluesky menurunkan kesalahan
  prediksi volatilitas realisasi satu jam berikutnya dibandingkan model yang hanya
  menggunakan fitur pasar, pada protokol pembagian data, definisi label, dan kode
  evaluasi yang sama?
- **RM4:** Bagaimana karakteristik *deployment* terdistribusi empat node yang
  memisahkan peran *edge*/penyimpanan, pemrosesan/pembelajaran mesin, tata kelola/UI,
  dan observabilitas, ditinjau dari ketersediaan layanan, latensi, serta kemampuan
  pemulihan?

## 1.3 Tujuan Penelitian

Tujuan penelitian ini selaras satu-ke-satu dengan rumusan masalah di atas.

- **T1:** Merancang dan mengimplementasikan platform data *end-to-end* BMIP yang
  mencakup *ingestion* dua sumber, *streaming* dan pemrosesan *batch*, *lakehouse*
  berlapis (bronze, silver, gold), *feature store*, pelatihan dan inferensi model,
  layanan API, dasbor, katalog, serta *lineage*.
- **T2:** Mengevaluasi pemenuhan jaminan kualitas, kesegaran, dan ketertelusuran data
  melalui *suite* kualitas otomatis, pengukuran kesegaran terhadap *service level
  objective*, gerbang kualitas sebelum publikasi ke gold, dan verifikasi *lineage*,
  dengan bukti yang tersimpan dan dapat direproduksi.
- **T3:** Membandingkan secara terkontrol kinerja model prediksi volatilitas realisasi
  satu jam berikutnya antara model berbasis fitur pasar saja dan model berbasis fitur
  pasar ditambah fitur sentimen, menggunakan pembagian data kronologis, definisi
  label yang sama, *snapshot* fitur yang sama, dan baseline *persistence* serta EWMA,
  dengan metrik MAE dan RMSE.
- **T4:** Mendemonstrasikan *deployment* terdistribusi empat node sesuai peran
  masing-masing node, termasuk pengujian ketersediaan layanan, latensi, serta prosedur
  dan waktu pemulihan terhadap skenario gangguan yang disengaja.

## 1.4 Batasan Masalah

Agar ruang lingkup penelitian tetap terukur dan dapat diverifikasi, ditetapkan
batasan sebagai berikut.

1. **Objek pasar:** lima pasangan spot pada Binance, yaitu `BTCUSDT`, `ETHUSDT`,
   `BNBUSDT`, `SOLUSDT`, dan `XRPUSDT`.
2. **Sumber data:** data pasar dari Binance (WebSocket *aggTrade* untuk data *streaming*
   dan data historis *klines* untuk *backfill*) serta data sosial dari API publik
   Bluesky. Sumber lain, termasuk X/Twitter, tidak digunakan.
3. **Target prediksi:** volatilitas realisasi satu jam berikutnya (`label_rv_next_1h`),
   bukan arah pergerakan harga dan bukan sinyal perdagangan. Model bersifat *pooled*
   untuk kelima pasangan.
4. **Periode data:** data historis *backfill* mencakup 10 November 2026 sampai dengan
   11 Desember 2026, ditambah data *streaming* yang berjalan selama periode pengujian.
5. **Lingkungan dan skala pengujian:** *deployment* menggunakan Docker Compose di atas
   laptop Windows 11 yang terhubung melalui Tailscale, dengan konfigurasi empat node
   (masing-masing berkapasitas 32 GB, 16 GB, 16 GB, dan 16 GB RAM) serta profil
   pengembangan satu laptop 32 GB. Penelitian ini tidak mengklaim ketersediaan tinggi
   (*high availability*) maupun replikasi geografis.
6. **Keluaran dan etika:** penelitian ini tidak melakukan eksekusi perdagangan dan
   tidak memberikan anjuran finansial. Data pribadi dari sumber sosial dianonimkan
   pada lapisan silver, dan tidak ada layanan yang diekspos ke internet publik.

## 1.5 Manfaat Penelitian

### 1.5.1 Manfaat Akademis

- Menyediakan kerangka metodologis yang mengharuskan perbandingan fitur secara
  terkontrol, yaitu pembagian data kronologis yang sama, definisi label yang sama,
  *snapshot* fitur yang sama, dan kode evaluasi yang sama, sehingga temuan mengenai
  nilai tambah sentimen, baik positif maupun negatif, dapat direproduksi dan
  diverifikasi.
- Memberikan bukti empiris mengenai peran sentimen publik dari Bluesky pada prediksi
  volatilitas jangka pendek di pasar spot Binance, yang dapat menjadi pembanding bagi
  penelitian pada platform atau pasar lain.
- Berkontribusi pada bidang rekayasa platform data melalui pemetaan yang eksplisit
  antara kebutuhan, keputusan arsitektur, dan artefak bukti, termasuk penanganan
  idempotensi, pemutaran ulang data (*replay*), serta pengukuran kesegaran dan
  ketertelusuran data.

### 1.5.2 Manfaat Praktis

- Menghasilkan cetak biru platform data *local-first* yang berbiaya rendah dan dapat
  dijalankan oleh tim kecil pada perangkat yang tersedia, tanpa ketergantungan pada
  layanan cloud terkelola.
- Menyediakan artefak yang siap dioperasikan dan diaudit, meliputi layanan API,
  dasbor analitik, katalog data, *runbook* operasi, kartu model, serta bukti pengujian,
  sehingga hasil penelitian tidak berhenti pada tahap eksperimen.
- Menyediakan alur pelatihan ulang dan promosi model berbasis gerbang evaluasi yang
  terdokumentasi, yang dapat direplikasi oleh organisasi lain untuk kebutuhan
  pemantauan dan prediksi risiko pasar jangka pendek.
