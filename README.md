# 🪪 Scan KTP / Kartu Keluarga — OCR ke Google Sheets

Aplikasi web untuk mengekstrak NIK dan Nama dari foto KTP/KK secara otomatis menggunakan AI (Gemini Vision), lalu menyimpan langsung ke Google Sheets atau Excel.

---

## ✅ Fitur

- Upload foto KTP atau KK (bisa banyak sekaligus)
- AI otomatis baca NIK (16 digit) dan Nama
- Untuk KK: ekstrak SEMUA anggota keluarga
- Edit manual hasil sebelum disimpan
- Simpan langsung ke Google Sheets
- Atau download sebagai file Excel
- Bisa diakses dari HP lewat browser

---

## 🚀 Deploy ke Streamlit Community Cloud (GRATIS)

### Step 1 — Siapkan GitHub Repo
1. Buat akun GitHub (jika belum)
2. Buat repo baru, misal: `scan-ktp-kk`
3. Upload semua file ini ke repo tersebut

### Step 2 — Deploy
1. Buka https://share.streamlit.io
2. Login dengan akun Google/GitHub
3. Klik **"New app"**
4. Pilih repo `scan-ktp-kk`
5. Main file path: `app.py`
6. Klik **Deploy**
7. Tunggu ~2 menit → dapat URL seperti: `https://scan-ktp-kk-xxxx.streamlit.app`

### Step 3 — Dapatkan Gemini API Key (GRATIS)
1. Buka https://ai.google.dev
2. Klik "Get API key" → Create API key
3. Copy API key (format: `AIza...`)
4. Paste di sidebar aplikasi saat digunakan

---

## 📊 Setup Google Sheets (untuk simpan otomatis)

### A. Buat Google Sheet
1. Buka https://sheets.google.com
2. Buat spreadsheet baru
3. Copy URL-nya

### B. Aktifkan Google Sheets API
1. Buka https://console.cloud.google.com
2. Buat project baru (atau pakai yang ada)
3. Cari "Google Sheets API" → Enable
4. Cari "Google Drive API" → Enable

### C. Buat Service Account
1. Di Cloud Console → IAM & Admin → Service Accounts
2. Klik "Create Service Account"
3. Isi nama, klik Create
4. Klik service account yang dibuat
5. Tab "Keys" → Add Key → Create new key → JSON
6. File `credentials.json` akan terdownload

### D. Share Sheet ke Service Account
1. Buka `credentials.json`, catat `client_email` (format: `xxx@xxx.iam.gserviceaccount.com`)
2. Buka Google Sheet Anda
3. Klik Share → paste `client_email` → beri akses **Editor**

### E. Gunakan di Aplikasi
1. Upload `credentials.json` di sidebar aplikasi
2. Paste URL Google Sheet
3. Klik "Simpan ke Google Sheets"

---

## 📱 Akses dari HP
Cukup buka URL Streamlit dari browser HP (Chrome/Safari), tidak perlu install apapun.

---

## 🛠️ Jalankan Lokal (Opsional)
```bash
pip install -r requirements.txt
streamlit run app.py
```
