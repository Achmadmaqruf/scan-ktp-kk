import streamlit as st
from google import genai
from google.genai import types
import json
import re
import gspread
from google.oauth2.service_account import Credentials
from PIL import Image
import io
import pandas as pd
from datetime import datetime
import base64

# ─────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────
st.set_page_config(
    page_title="Scan KTP / KK",
    page_icon="🪪",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─────────────────────────────────────────
# CUSTOM CSS
# ─────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', sans-serif;
}

.main { background: #f0f4f8; }

.stApp {
    background: linear-gradient(135deg, #e8f4fd 0%, #f0f4f8 50%, #e8f0fe 100%);
}

/* Header Card */
.header-card {
    background: linear-gradient(135deg, #1e40af 0%, #1d4ed8 50%, #2563eb 100%);
    border-radius: 20px;
    padding: 28px 32px;
    color: white;
    margin-bottom: 24px;
    box-shadow: 0 10px 40px rgba(29, 78, 216, 0.3);
}
.header-card h1 { font-size: 1.8rem; font-weight: 700; margin: 0; }
.header-card p { margin: 4px 0 0 0; opacity: 0.85; font-size: 0.95rem; }

/* Stat cards */
.stat-row { display: flex; gap: 16px; margin-bottom: 20px; }
.stat-card {
    background: white;
    border-radius: 14px;
    padding: 16px 20px;
    flex: 1;
    box-shadow: 0 2px 12px rgba(0,0,0,0.06);
    border-left: 4px solid #2563eb;
}
.stat-card.green { border-left-color: #16a34a; }
.stat-card.orange { border-left-color: #ea580c; }
.stat-num { font-size: 2rem; font-weight: 700; color: #1e293b; line-height: 1; }
.stat-label { font-size: 0.78rem; color: #64748b; margin-top: 4px; font-weight: 500; text-transform: uppercase; letter-spacing: 0.05em; }

/* Upload zone */
.upload-section {
    background: white;
    border-radius: 16px;
    padding: 24px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.06);
    margin-bottom: 20px;
}

/* Result table */
.result-section {
    background: white;
    border-radius: 16px;
    padding: 24px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.06);
}

/* Badge */
.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 600;
}
.badge-ktp { background: #dbeafe; color: #1e40af; }
.badge-kk { background: #dcfce7; color: #15803d; }

/* Sidebar */
section[data-testid="stSidebar"] {
    background: white;
    border-right: 1px solid #e2e8f0;
}

/* Buttons */
.stButton > button {
    border-radius: 10px !important;
    font-weight: 600 !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}

/* Success/error */
.stSuccess, .stError, .stWarning, .stInfo {
    border-radius: 12px !important;
}

div[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; }

.section-title {
    font-size: 1rem;
    font-weight: 700;
    color: #1e293b;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    gap: 8px;
}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────
# SESSION STATE
# ─────────────────────────────────────────
if "data_rows" not in st.session_state:
    st.session_state.data_rows = []
if "total_saved" not in st.session_state:
    st.session_state.total_saved = 0


# ─────────────────────────────────────────
# SIDEBAR — KONFIGURASI
# ─────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Konfigurasi")
    st.markdown("---")

    # Gemini API Key
    st.markdown("**🤖 Gemini API Key**")
    gemini_key = st.text_input(
        "API Key",
        type="password",
        placeholder="AIza...",
        help="Dapatkan gratis di https://ai.google.dev",
        label_visibility="collapsed"
    )

    st.markdown("---")
    st.markdown("**📊 Tujuan Simpan**")
    save_target = st.radio(
        "Pilih tujuan:",
        ["Google Sheets", "Excel (Download)"],
        label_visibility="collapsed"
    )

    if save_target == "Google Sheets":
        st.markdown("**🔗 URL Google Sheet**")
        sheet_url = st.text_input(
            "URL",
            placeholder="https://docs.google.com/spreadsheets/d/...",
            label_visibility="collapsed"
        )
        st.markdown("**🔑 Service Account JSON**")
        sa_file = st.file_uploader(
            "Upload credentials.json",
            type=["json"],
            label_visibility="collapsed",
            help="Dari Google Cloud Console → Service Account"
        )
        st.markdown("""
        <div style='background:#f0f9ff;border-radius:10px;padding:12px;font-size:0.78rem;color:#0369a1;margin-top:8px;'>
        📖 <b>Cara dapat credentials:</b><br>
        1. Google Cloud Console<br>
        2. Enable Google Sheets API<br>
        3. Create Service Account<br>
        4. Download JSON key<br>
        5. Share Sheet ke email SA
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("**🗑️ Kelola Data**")
    if st.button("🧹 Bersihkan Semua Data", use_container_width=True):
        st.session_state.data_rows = []
        st.rerun()

    st.markdown("---")
    st.markdown("""
    <div style='font-size:0.75rem;color:#94a3b8;text-align:center;'>
    Scan KTP/KK v1.0<br>
    Powered by Gemini Vision AI
    </div>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────
st.markdown("""
<div class="header-card">
    <h1>🪪 Scan KTP / Kartu Keluarga</h1>
    <p>Upload foto KTP atau KK → AI baca NIK & Nama → Simpan ke Google Sheets / Excel</p>
</div>
""", unsafe_allow_html=True)

# Stat bar
total_data = len(st.session_state.data_rows)
st.markdown(f"""
<div class="stat-row">
    <div class="stat-card">
        <div class="stat-num">{total_data}</div>
        <div class="stat-label">Total Data Terscan</div>
    </div>
    <div class="stat-card green">
        <div class="stat-num">{st.session_state.total_saved}</div>
        <div class="stat-label">Total Tersimpan</div>
    </div>
    <div class="stat-card orange">
        <div class="stat-num">{total_data - st.session_state.total_saved}</div>
        <div class="stat-label">Belum Disimpan</div>
    </div>
</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────
# FUNGSI UTAMA
# ─────────────────────────────────────────
def extract_with_gemini(image_bytes, api_key):
    """Kirim gambar ke Gemini Vision, ekstrak NIK dan Nama."""
    client = genai.Client(api_key=api_key)

    image = Image.open(io.BytesIO(image_bytes))
    # Convert to bytes for API
    buf = io.BytesIO()
    image.save(buf, format="JPEG")
    img_bytes = buf.getvalue()

    prompt = """Kamu adalah OCR spesialis dokumen identitas Indonesia.
    
Analisis gambar ini dan ekstrak data identitas. 

Jika ini KTP (Kartu Tanda Penduduk):
- Ekstrak 1 NIK (16 digit) dan 1 Nama

Jika ini KK (Kartu Keluarga):
- Ekstrak SEMUA anggota keluarga (NIK 16 digit + Nama masing-masing)
- Nomor KK (16 digit) juga ekstrak sebagai baris pertama dengan nama "KEPALA KELUARGA: [nama KK]"

Kembalikan HANYA JSON array seperti ini, tanpa komentar apapun:
[
  {"nik": "3271010101900001", "nama": "BUDI SANTOSO", "jenis_dokumen": "KTP"},
  {"nik": "3271015005850002", "nama": "SITI RAHAYU", "jenis_dokumen": "KK"}
]

Aturan penting:
- NIK harus tepat 16 digit angka
- Nama dalam huruf kapital
- Jika NIK tidak jelas, isi dengan "?" 
- Jika tidak ada dokumen identitas valid, kembalikan array kosong []
- jenis_dokumen isi "KTP" atau "KK"
"""

    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[
            types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"),
            prompt
        ]
    )
    raw = response.text.strip()

    # Bersihkan markdown jika ada
    raw = re.sub(r"```json|```", "", raw).strip()

    try:
        data = json.loads(raw)
        return data, None
    except json.JSONDecodeError:
        # Coba ekstrak JSON dari teks
        match = re.search(r'\[.*?\]', raw, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group())
                return data, None
            except:
                pass
        return [], f"Gagal parse respons AI: {raw[:200]}"


def save_to_google_sheets(rows, sheet_url, sa_json_content):
    """Simpan baris data ke Google Sheets."""
    try:
        creds_dict = json.loads(sa_json_content)
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive"
        ]
        creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
        client = gspread.authorize(creds)

        # Buka spreadsheet
        sheet = client.open_by_url(sheet_url).sheet1

        # Cek apakah header sudah ada
        existing = sheet.get_all_values()
        if not existing or existing[0] != ["NIK", "NAMA", "JENIS DOKUMEN", "WAKTU SCAN"]:
            if not existing:
                sheet.append_row(["NIK", "NAMA", "JENIS DOKUMEN", "WAKTU SCAN"])
            else:
                sheet.insert_row(["NIK", "NAMA", "JENIS DOKUMEN", "WAKTU SCAN"], 1)

        # Append data
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for row in rows:
            sheet.append_row([
                row.get("nik", ""),
                row.get("nama", ""),
                row.get("jenis_dokumen", ""),
                now
            ])
        return True, f"{len(rows)} data berhasil disimpan ke Google Sheets"
    except Exception as e:
        return False, str(e)


def rows_to_excel(rows):
    """Convert data ke Excel bytes."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    df = pd.DataFrame([{
        "NIK": r.get("nik", ""),
        "NAMA": r.get("nama", ""),
        "JENIS DOKUMEN": r.get("jenis_dokumen", ""),
        "WAKTU SCAN": now
    } for r in rows])
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Data KTP KK")
        ws = writer.sheets["Data KTP KK"]
        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col) + 4
            ws.column_dimensions[col[0].column_letter].width = min(max_len, 50)
    return buf.getvalue()


# ─────────────────────────────────────────
# UPLOAD & SCAN
# ─────────────────────────────────────────
col_upload, col_result = st.columns([1, 1], gap="large")

with col_upload:
    st.markdown("""<div class="upload-section">""", unsafe_allow_html=True)
    st.markdown('<div class="section-title">📷 Upload Foto KTP / KK</div>', unsafe_allow_html=True)

    if not gemini_key:
        st.warning("⚠️ Masukkan Gemini API Key di sidebar terlebih dahulu.")

    uploaded_files = st.file_uploader(
        "Pilih foto (bisa lebih dari satu)",
        type=["jpg", "jpeg", "png", "webp", "heic"],
        accept_multiple_files=True,
        label_visibility="collapsed"
    )

    if uploaded_files:
        st.markdown(f"**{len(uploaded_files)} foto dipilih**")
        # Preview thumbnail
        cols = st.columns(min(len(uploaded_files), 3))
        for i, f in enumerate(uploaded_files[:3]):
            with cols[i]:
                st.image(f, use_container_width=True, caption=f.name[:20])
        if len(uploaded_files) > 3:
            st.caption(f"+ {len(uploaded_files)-3} foto lainnya")

    scan_btn = st.button(
        "🔍 Scan & Ekstrak Data",
        use_container_width=True,
        disabled=not (uploaded_files and gemini_key),
        type="primary"
    )

    if scan_btn and uploaded_files and gemini_key:
        progress = st.progress(0, text="Memulai scan...")
        new_rows = []
        errors = []

        for i, uf in enumerate(uploaded_files):
            progress.progress((i) / len(uploaded_files), text=f"Memproses {uf.name}...")
            img_bytes = uf.read()
            results, err = extract_with_gemini(img_bytes, gemini_key)
            if err:
                errors.append(f"{uf.name}: {err}")
            else:
                new_rows.extend(results)

        progress.progress(1.0, text="Selesai!")

        if new_rows:
            st.session_state.data_rows.extend(new_rows)
            st.success(f"✅ Berhasil ekstrak **{len(new_rows)} data** dari {len(uploaded_files)} foto")

        if errors:
            for e in errors:
                st.error(f"❌ {e}")

        st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

    # Tips
    st.markdown("""
    <div style='background:#f8fafc;border-radius:12px;padding:16px;margin-top:8px;font-size:0.82rem;color:#475569;'>
    <b>💡 Tips foto yang baik:</b><br>
    • Pastikan teks NIK & Nama terbaca jelas<br>
    • Hindari pantulan cahaya / silau<br>
    • Foto dalam kondisi terang<br>
    • KK: pastikan semua baris terlihat<br>
    • Format: JPG, PNG, WEBP, HEIC
    </div>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────
# TABEL HASIL & EDIT
# ─────────────────────────────────────────
with col_result:
    st.markdown("""<div class="result-section">""", unsafe_allow_html=True)
    st.markdown('<div class="section-title">📋 Hasil Scan & Edit</div>', unsafe_allow_html=True)

    if st.session_state.data_rows:
        # Editable dataframe
        df_edit = pd.DataFrame(st.session_state.data_rows)
        # Pastikan kolom ada
        for col in ["nik", "nama", "jenis_dokumen"]:
            if col not in df_edit.columns:
                df_edit[col] = ""

        df_display = df_edit[["nik", "nama", "jenis_dokumen"]].copy()
        df_display.columns = ["NIK", "NAMA", "JENIS DOKUMEN"]

        edited_df = st.data_editor(
            df_display,
            use_container_width=True,
            num_rows="dynamic",
            column_config={
                "NIK": st.column_config.TextColumn("NIK", width="medium", max_chars=16),
                "NAMA": st.column_config.TextColumn("NAMA", width="large"),
                "JENIS DOKUMEN": st.column_config.SelectboxColumn(
                    "Jenis",
                    options=["KTP", "KK"],
                    width="small"
                )
            },
            hide_index=False,
            key="data_editor"
        )

        # Sync edit back ke session state
        st.session_state.data_rows = edited_df.rename(columns={
            "NIK": "nik", "NAMA": "nama", "JENIS DOKUMEN": "jenis_dokumen"
        }).to_dict("records")

        st.markdown("</div>", unsafe_allow_html=True)

        # ─── TOMBOL SIMPAN ───
        st.markdown("<br>", unsafe_allow_html=True)

        if save_target == "Google Sheets":
            can_save = bool(sheet_url and sa_file)
            if not can_save:
                st.info("ℹ️ Lengkapi URL Sheet dan upload credentials.json di sidebar untuk menyimpan.")

            if st.button(
                "💾 Simpan ke Google Sheets",
                use_container_width=True,
                type="primary",
                disabled=not can_save
            ):
                with st.spinner("Menyimpan ke Google Sheets..."):
                    sa_content = sa_file.read().decode("utf-8")
                    ok, msg = save_to_google_sheets(
                        st.session_state.data_rows,
                        sheet_url,
                        sa_content
                    )
                if ok:
                    st.success(f"✅ {msg}")
                    st.session_state.total_saved += len(st.session_state.data_rows)
                    st.session_state.data_rows = []
                    st.rerun()
                else:
                    st.error(f"❌ Gagal: {msg}")

        else:
            # Excel download
            excel_bytes = rows_to_excel(st.session_state.data_rows)
            fname = f"data_ktp_kk_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            st.download_button(
                label="⬇️ Download Excel",
                data=excel_bytes,
                file_name=fname,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                type="primary"
            )

    else:
        st.markdown("""
        <div style='text-align:center;padding:60px 20px;color:#94a3b8;'>
            <div style='font-size:3rem;margin-bottom:16px;'>📄</div>
            <div style='font-size:1rem;font-weight:600;margin-bottom:8px;'>Belum ada data</div>
            <div style='font-size:0.85rem;'>Upload foto KTP atau KK di sebelah kiri,<br>lalu klik tombol Scan</div>
        </div>
        """, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)