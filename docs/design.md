# Design System & UI Architecture: FinAdvisor AI

## 1. Design Philosophy & Core Principles

Sistem desain ini dibangun untuk memancarkan kepercayaan, privasi, dan kecerdasan analitik. Pendekatan visual kita menjauhi gaya "SaaS Template" (bayangan tebal, warna neon, *glassmorphism* berlebih). 

* **The Data-Ink Ratio:** Elemen visual yang tidak merepresentasikan data finansial harus diminimalkan. Gunakan *whitespace* sebagai pemisah utama, bukan garis tebal atau kotak berwarna.
* **Ambient AI (Asisten Tak Terlihat):** Hapus paradigma "Jendela Chat AI". Interaksi AI disajikan melalui antarmuka *Command Palette* (Cmd+K), *inline text highlights*, dan *smart summaries* di dalam kartu data.
* **Tactile & Editorial:** UI harus terasa seperti membaca laporan keuangan cetak kelas atas yang interaktif. Border harus sangat setipis rambut (*hairline*), dan hierarki didorong murni oleh bobot tipografi dan kontras warna yang subtil.
* **Predictable Variants:** Setiap komponen harus memiliki *state* yang absolut (Default, Hover, Focus-Visible, Disabled, Loading) tanpa transisi animasi yang berlebihan (maks 150ms `ease-out`).

---

## 2. Design Tokens & Color Palette

Warna tidak digunakan untuk dekorasi, melainkan untuk status finansial dan interaksi hirarkis. Kita menggunakan palet yang sangat terkendali (*muted & sophisticated*).

### Foundation Colors
* **Background Base:** `#F8F9FA` (Alabaster) - Warna dasar halaman, lebih hangat dari abu-abu standar.
* **Surface / Card:** `#FFFFFF` (Pure White) - Elevasi level 1.
* **Surface Elevated:** `#F1F3F5` (Soft Ash) - Elevasi level 2 (untuk *Command Palette* atau *Dropdown*).

### Typography Colors
* **Text Primary (High Contrast):** `#111827` (Obsidian) - Untuk metrik angka utama dan H1.
* **Text Secondary (Medium Contrast):** `#4B5563` (Steel) - Untuk label tabel, deskripsi, dan metadata.
* **Text Tertiary (Low Contrast):** `#9CA3AF` (Muted) - Untuk *placeholder* dan *timestamp*.

### Semantic & Financial Colors (Tuned for Accessibility)
* **Income / Positive:** `#059669` (Deep Emerald) - Jangan gunakan hijau terang (*lime*).
* **Expense / Alert:** `#DC2626` (Crimson Red) - Digunakan secara hemat hanya untuk *overspending guard* dan peringatan AI.
* **AI Insight Accent:** `#CA8A04` (Muted Gold) - Warna eksklusif yang HANYA digunakan saat agen AI memberikan rekomendasi atau *reasoning* (XAI).

---

## 3. Typography Architecture

Sistem tipografi dirancang untuk keterbacaan data numerik (*tabular numbers*) dan kepadatan informasi yang tinggi.

* **Primary Typeface:** `Geist` atau `Inter Tight` (Clean, neo-grotesque).
* **Data/Monospace Typeface:** `JetBrains Mono` atau `Geist Mono` - **Wajib** digunakan untuk semua *output* angka finansial (saldo, nominal transaksi) agar kolom tabel sejajar secara vertikal.

### Type Scale (Fluid / Base 16px)
* **Display / Metric Value:** `3.5rem (56px)`, Font-weight: 300, Tracking: `-0.02em`, `font-variant-numeric: tabular-nums`.
* **H1 (Page Title):** `1.5rem (24px)`, Font-weight: 500, Tracking: `-0.01em`.
* **H2 (Card Title):** `1.125rem (18px)`, Font-weight: 500.
* **Body (Base):** `0.875rem (14px)`, Font-weight: 400, Line-height: `1.6`.
* **Caption (Microcopy):** `0.75rem (12px)`, Font-weight: 500, Text-transform: `UPPERCASE`, Letter-spacing: `0.05em`.

---

## 4. Layout, Grid & Spatial System

Menerapkan sistem *Auto-Layout* absolut berbasis kelipatan 4px (The 4pt Grid System) untuk konsistensi ritme vertikal dan horizontal.

* **Macro Layout (Page):** Maksimal lebar kontainer `1280px` (Desktop) diposisikan di tengah, dengan *padding* lateral statis `40px` (Desktop) dan `16px` (Mobile).
* **Micro Spacing (Tokens):**
    * `space-3xs` (4px): Jarak antara ikon dan label.
    * `space-2xs` (8px): Jarak antar elemen list (contoh: *list* transaksi).
    * `space-md` (16px): *Padding* standar dalam form/input.
    * `space-xl` (32px): Jarak antar komponen *Card* di *dashboard*.
* **Borders & Radii:** * Borders: Secara eksklusif gunakan `1px solid #E5E7EB`. Hindari shadow eksternal sebisa mungkin. 
    * Border Radius: Sangat tajam. Gunakan `4px (rounded-sm)` untuk *button/input* dan `8px (rounded-md)` untuk kontainer utama. JANGAN gunakan *rounded-full* kecuali untuk *Avatar*.

---

## 5. UI Component Specifications

### 5.1. Action Elements (Buttons)
Dirancang untuk terasa mekanis dan definitif.
* **Primary Action (Save/Execute):** Background `#111827`, Text `#FFFFFF`, `border-radius: 4px`, Padding: `8px 16px`. Hover state: Translasi Y `-1px` dengan shadow internal.
* **Secondary/Ghost Action (Cancel/Filter):** Background `Transparent`, Border `1px solid #D1D5DB`, Text `#4B5563`. Hover state: Background `#F3F4F6`.
* **AI Trigger Button (Command):** Background `#FDF6E3` (Very soft gold tint), Border `1px solid #FDE047`, menyertakan ikon AI khusus (*sparkle* kustom, bukan *bot icon* standar).

### 5.2. Data Input (Forms & Command Palette)
* **Input Fields:** Border `0` pada *default state*, namun memiliki garis bawah tebal (*bottom border*) 1px `#D1D5DB`. Saat `focus`, ubah garis bawah menjadi 2px `#111827`. Tanpa *glow* biru bawaan *browser*.
* **Command Copilot (Kunci Interaksi Utama):** Sebuah *modal* melayang di tengah layar (*backdrop blur* statis 4px) dengan *input field* berukuran teks H2. Ini adalah tempat pengguna mengetik: *"Catat pengeluaran gojek 40 ribu"*.

### 5.3. Display Components (Cards & Data Viz)
* **Metric Cards:** Tinggi statis. Tidak ada bayangan. Hanya dipisahkan oleh *hairline border*. Jika kartu menampung wawasan AI (XAI), tambahkan garis batas vertikal kiri (3px) berwarna emas redup (`#CA8A04`).
* **Transaction Table:** Zebra-striping dilarang. Gunakan garis bawah horizontal tipis (`#F3F4F6`) antar baris. Saat di-*hover*, *background* baris menjadi `#F9FAFB`.
* **Data Visualization:** JANGAN gunakan warna bawaan *library* grafik (seperti Chart.js default *rainbow*). Gunakan palet gradasi monokrom untuk kategori (Slate 900, Slate 700, Slate 500, Slate 300).

---

## 6. AI Interaction Patterns (The "Not-a-Bot" Rule)
* **No Chat Bubbles:** Balasan dari AI *backend* (FastAPI) tidak dirender sebagai balon obrolan hijau/biru seperti WhatsApp.
* **Inline Resolution:** Saat AI mengurai kalimat "Makan malam 100rb", UI merendernya sebagai tabel *receipt* yang terstruktur (Kategori: Makanan, Nominal: Rp 100.000) yang meminta satu klik "Konfirmasi" dari pengguna sebelum mengeksekusi *query* ke MySQL.
* **Proactive Alerting:** Jika deteksi *overspending* aktif, peringatan tidak muncul sebagai *pop-up* yang mengganggu, melainkan sebagai spanduk (*banner*) tipis berlatar belakang Crimson Red yang mendorong elemen UI lain ke bawah.