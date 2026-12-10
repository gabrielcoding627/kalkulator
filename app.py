import io
import math
import re
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Kalkulator Harga Jual Shopee Pro", layout="wide")

# --- TEMA WARNA BIRU ---
st.markdown(
    """
    <style>
        .blue-banner {
            background: linear-gradient(90deg, #1E3A8A 0%, #2563EB 55%, #3B82F6 100%);
            padding: 18px 24px;
            border-radius: 12px;
            color: #FFFFFF;
            margin-bottom: 20px;
            box-shadow: 0 4px 14px rgba(37, 99, 235, 0.28);
        }
        .blue-banner h1 {
            color: #FFFFFF !important;
            margin: 0;
            font-size: 1.75rem;
            font-weight: 700;
        }
        .blue-banner p {
            color: #DBEAFE;
            margin: 4px 0 0 0;
            font-size: 0.95rem;
        }
        .stDownloadButton > button, .stButton > button {
            background-color: #2563EB !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
        }
        .stDownloadButton > button:hover, .stButton > button:hover {
            background-color: #1D4ED8 !important;
            color: #FFFFFF !important;
        }
        .section-title {
            color: #1D4ED8;
            font-size: 1.2rem;
            font-weight: 700;
            border-left: 5px solid #2563EB;
            padding-left: 10px;
            margin: 18px 0 12px 0;
        }
        .kpi-card {
            padding: 16px;
            border-radius: 12px;
            border: 1px solid #BFDBFE;
            background-color: #EFF6FF;
            margin-bottom: 12px;
            min-height: 118px;
        }
        .kpi-label {
            font-size: 0.85rem;
            font-weight: 600;
            color: #1E40AF;
            margin-bottom: 6px;
        }
        .kpi-value {
            font-size: 1.45rem;
            font-weight: 800;
            color: #0F172A;
        }
        .kpi-sub {
            font-size: 0.78rem;
            color: #475569;
            margin-top: 6px;
        }
        .kpi-primary {
            background: linear-gradient(135deg, #DBEAFE 0%, #EFF6FF 100%);
            border: 2px solid #2563EB;
        }
        .kpi-primary .kpi-value { color: #1D4ED8; }
        .kpi-warn {
            background-color: #FEF3C7;
            border: 1px solid #F59E0B;
        }
        .kpi-warn .kpi-label { color: #92400E; }
        .kpi-warn .kpi-value { color: #B45309; }
        .kpi-profit {
            background-color: #DCFCE7;
            border: 2px solid #22C55E;
        }
        .kpi-profit .kpi-label { color: #166534; }
        .kpi-profit .kpi-value { color: #15803D; }
        .kpi-loss {
            background-color: #FEE2E2;
            border: 2px solid #EF4444;
        }
        .kpi-loss .kpi-label { color: #991B1B; }
        .kpi-loss .kpi-value { color: #DC2626; }
        .kpi-badge {
            display: inline-block;
            margin-top: 6px;
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 700;
        }
        .badge-blue { background-color: #2563EB; color: #FFFFFF; }
        .badge-green { background-color: #16A34A; color: #FFFFFF; }
        .badge-red { background-color: #DC2626; color: #FFFFFF; }
    </style>
    <div class="blue-banner">
        <h1>Kalkulator Harga Jual Shopee Pro (Auto Iklan Real & Anti Rugi)</h1>
        <p>Tentukan harga jual ideal, titik impas (BEP), Max ACOS / Min ROAS — bisa tarik data Iklan Shopee asli per produk tanpa pukul rata.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


def norm_text(s):
    return re.sub(r"\s+", " ", str(s).strip().lower())


def parse_rupiah(series):
    def clean_val(v):
        s = str(v).strip()
        if not s or s.lower() in ("nan", "none", "-"):
            return 0.0
        s = re.sub(r"[^\d.,-]", "", s)
        if not s:
            return 0.0
        if "." in s and "," in s:
            if s.rfind(",") > s.rfind("."):
                s = s.replace(".", "").replace(",", ".")
            else:
                s = s.replace(",", "")
        elif "." in s:
            parts = s.split(".")
            if len(parts) > 2 or (len(parts) == 2 and len(parts[1]) == 3):
                s = s.replace(".", "")
        elif "," in s:
            parts = s.split(",")
            if len(parts) > 2 or (len(parts) == 2 and len(parts[1]) == 3):
                s = s.replace(",", "")
            else:
                s = s.replace(",", ".")
        try:
            return float(s)
        except ValueError:
            return 0.0

    return series.apply(clean_val)


def cari_kolom(columns, kandidat):
    cols_lower = {str(c).strip().lower(): c for c in columns}
    for k in kandidat:
        if k.lower() in cols_lower:
            return cols_lower[k.lower()]
    for k in kandidat:
        for cl, orig in cols_lower.items():
            if k.lower() in cl:
                return orig
    return None


def cari_kolom_biaya_iklan(columns):
    cols_lower = {str(c).strip().lower(): c for c in columns}
    for k in ["biaya", "pengeluaran", "total biaya", "biaya iklan", "expense"]:
        if k in cols_lower:
            return cols_lower[k]
    larangan = [
        "per", "klik", "konversi", "persentase", "%",
        "cpc", "cir", "acos", "roas", "efektif", "modal",
    ]
    for cl, orig in cols_lower.items():
        if ("biaya" in cl or "expense" in cl or "pengeluaran" in cl) and not any(
            x in cl for x in larangan
        ):
            return orig
    return None


def cari_kolom_penjualan_iklan(columns):
    cols_lower = {str(c).strip().lower(): c for c in columns}
    for k in [
        "omzet penjualan",
        "penjualan",
        "penjualan dari iklan",
        "gmv",
        "sales",
        "broad gmv",
    ]:
        if k in cols_lower:
            return cols_lower[k]
    larangan = [
        "langsung", "direct", "produk", "terjual", "jumlah",
        "konversi", "per", "tingkat", "%", "biaya",
    ]
    for cl, orig in cols_lower.items():
        if ("penjualan" in cl or "omzet" in cl or "gmv" in cl or "sales" in cl) and not any(
            x in cl for x in larangan
        ):
            return orig
    return None


def cari_kolom_acos(columns):
    cols_lower = {str(c).strip().lower(): c for c in columns}
    for k in [
        "persentase biaya iklan (acos)",
        "persentase biaya iklan",
        "acos",
        "cir",
        "expense ratio",
        "rasio biaya iklan",
    ]:
        if k in cols_lower:
            return cols_lower[k]
    for cl, orig in cols_lower.items():
        if "acos" in cl or "cir" in cl or "persentase biaya iklan" in cl:
            return orig
    return None


def baca_laporan_iklan(uploaded_ads):
    """Membaca file export Iklan Shopee (.csv/.xlsx) dan otomatis melewati baris info toko di atas."""
    if uploaded_ads.name.lower().endswith(".csv"):
        raw = uploaded_ads.getvalue()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("latin1")
        lines = text.splitlines()
        header_idx = 0
        for i, line in enumerate(lines[:35]):
            low = line.lower()
            if ("biaya" in low or "expense" in low or "pengeluaran" in low) and (
                "nama iklan" in low
                or "nama produk" in low
                or "kode produk" in low
                or "urutan" in low
                or "status" in low
            ):
                header_idx = i
                break
        header_line = lines[header_idx] if lines else ""
        sep = ";" if header_line.count(";") > header_line.count(",") else ","
        df_ads = pd.read_csv(
            io.StringIO("\n".join(lines[header_idx:])), sep=sep, dtype=str
        )
    else:
        raw_df = pd.read_excel(uploaded_ads, header=None, dtype=str)
        header_idx = 0
        for i in range(min(35, len(raw_df))):
            row_txt = " ".join(raw_df.iloc[i].fillna("").astype(str).tolist()).lower()
            if ("biaya" in row_txt or "expense" in row_txt or "pengeluaran" in row_txt) and (
                "nama iklan" in row_txt
                or "nama produk" in row_txt
                or "kode produk" in row_txt
                or "urutan" in row_txt
                or "status" in row_txt
            ):
                header_idx = i
                break
        df_ads = raw_df.iloc[header_idx + 1 :].copy().reset_index(drop=True)
        df_ads.columns = [str(c).strip() for c in raw_df.iloc[header_idx].tolist()]

    df_ads.columns = [str(c).strip() for c in df_ads.columns]
    return df_ads


def bulatkan_harga(harga, mode):
    if harga <= 0:
        return 0.0
    if mode == "Naik ke Rp 100":
        return float(math.ceil(harga / 100.0) * 100)
    if mode == "Naik ke Rp 500":
        return float(math.ceil(harga / 500.0) * 500)
    if mode == "Naik ke Rp 1.000":
        return float(math.ceil(harga / 1000.0) * 1000)
    if mode == "Harga Psikologis (...900)":
        if harga <= 900:
            return 900.0
        return float(math.ceil((harga - 900.0) / 1000.0) * 1000 + 900)
    return round(float(harga), 0)


def hitung_rincian_harga(
    hpp,
    biaya_packing,
    biaya_proses_pcs,
    cadangan_retur_pcs,
    p_admin,
    p_gox,
    p_pajak,
    p_aff,
    p_iklan,
    p_voucher,
    mode_target,
    nilai_target,
    mode_bulat,
    persen_diskon_coret=0.0,
    biaya_iklan_rp=0.0,
):
    biaya_tetap_non_iklan = hpp + biaya_packing + biaya_proses_pcs + cadangan_retur_pcs
    biaya_tetap = biaya_tetap_non_iklan + biaya_iklan_rp
    total_persen_biaya = p_admin + p_gox + p_pajak + p_aff + p_iklan + p_voucher
    r = total_persen_biaya / 100.0
    r_non_iklan = (p_admin + p_gox + p_pajak + p_aff + p_voucher) / 100.0

    if r >= 1.0:
        return {
            "error": f"Total potongan ({total_persen_biaya:.1f}%) mencapai 100% atau lebih. Tidak mungkin untung."
        }

    harga_bep = biaya_tetap / (1.0 - r)

    if mode_target == "Nominal Rupiah (Rp)":
        harga_mentah = (biaya_tetap + nilai_target) / (1.0 - r)
    else:
        m = nilai_target / 100.0
        if (r + m) >= 1.0:
            return {
                "error": (
                    f"Total potongan ({total_persen_biaya:.1f}%) + Target Margin ({nilai_target:.1f}%) "
                    f"= {total_persen_biaya + nilai_target:.1f}% (harus di bawah 100%)."
                )
            }
        harga_mentah = biaya_tetap / (1.0 - r - m)

    harga_jual = bulatkan_harga(harga_mentah, mode_bulat)

    rp_admin = harga_jual * (p_admin / 100.0)
    rp_gox = harga_jual * (p_gox / 100.0)
    rp_pajak = harga_jual * (p_pajak / 100.0)
    rp_aff = harga_jual * (p_aff / 100.0)
    rp_iklan = harga_jual * (p_iklan / 100.0) + biaya_iklan_rp
    rp_voucher = harga_jual * (p_voucher / 100.0)

    total_potongan_persen = rp_admin + rp_gox + rp_pajak + rp_aff + (harga_jual * (p_iklan / 100.0)) + rp_voucher
    profit_bersih = harga_jual - biaya_tetap - total_potongan_persen
    margin_persen = (profit_bersih / harga_jual * 100.0) if harga_jual > 0 else 0.0
    persen_iklan_efektif = (rp_iklan / harga_jual * 100.0) if harga_jual > 0 else 0.0

    max_acos = (
        ((harga_jual * (1.0 - r_non_iklan) - biaya_tetap_non_iklan) / harga_jual * 100.0)
        if harga_jual > 0
        else 0.0
    )
    min_roas = (100.0 / max_acos) if max_acos > 0 else 0.0

    if 0 < persen_diskon_coret < 99:
        harga_coret = bulatkan_harga(
            harga_jual / (1.0 - persen_diskon_coret / 100.0), mode_bulat
        )
    else:
        harga_coret = harga_jual

    return {
        "error": None,
        "biaya_tetap": biaya_tetap,
        "total_persen_biaya": total_persen_biaya,
        "harga_bep": math.ceil(harga_bep),
        "harga_mentah": harga_mentah,
        "harga_jual": harga_jual,
        "harga_coret": harga_coret,
        "rp_admin": rp_admin,
        "rp_gox": rp_gox,
        "rp_pajak": rp_pajak,
        "rp_aff": rp_aff,
        "rp_iklan": rp_iklan,
        "persen_iklan_efektif": persen_iklan_efektif,
        "rp_voucher": rp_voucher,
        "total_potongan_semua": (
            rp_admin
            + rp_gox
            + rp_pajak
            + rp_aff
            + rp_iklan
            + rp_voucher
            + biaya_packing
            + biaya_proses_pcs
            + cadangan_retur_pcs
        ),
        "profit_bersih": profit_bersih,
        "margin_persen": margin_persen,
        "max_acos": max_acos,
        "min_roas": min_roas,
    }


def simulasi_harga_manual(
    harga_uji,
    hpp,
    biaya_packing,
    biaya_proses_pcs,
    cadangan_retur_pcs,
    p_admin,
    p_gox,
    p_pajak,
    p_aff,
    p_iklan,
    p_voucher,
    biaya_iklan_rp=0.0,
):
    biaya_tetap_non_iklan = hpp + biaya_packing + biaya_proses_pcs + cadangan_retur_pcs
    biaya_tetap = biaya_tetap_non_iklan + biaya_iklan_rp
    r = (p_admin + p_gox + p_pajak + p_aff + p_iklan + p_voucher) / 100.0
    r_non_iklan = (p_admin + p_gox + p_pajak + p_aff + p_voucher) / 100.0
    potongan_rp = harga_uji * r + biaya_iklan_rp
    profit = harga_uji - biaya_tetap_non_iklan - potongan_rp
    margin = (profit / harga_uji * 100.0) if harga_uji > 0 else 0.0
    max_acos = (
        ((harga_uji * (1.0 - r_non_iklan) - biaya_tetap_non_iklan) / harga_uji * 100.0)
        if harga_uji > 0
        else 0.0
    )
    min_roas = (100.0 / max_acos) if max_acos > 0 else 0.0
    return profit, margin, max_acos, min_roas, potongan_rp


def warna_profit(col):
    styles = []
    for v in col:
        if pd.isna(v):
            styles.append("")
        elif v > 0:
            styles.append("background-color: #DCFCE7; color: #166534; font-weight: 700;")
        elif v < 0:
            styles.append("background-color: #FEE2E2; color: #991B1B; font-weight: 700;")
        else:
            styles.append("color: #64748B;")
    return styles


# --- SIDEBAR: PENGATURAN BIAYA PRESISI ---
with st.sidebar:
    st.markdown(
        "<h2 style='color:#1D4ED8; margin-top:0;'>Pengaturan Biaya Shopee</h2>",
        unsafe_allow_html=True,
    )
    persen_admin = st.number_input(
        "Biaya Admin Shopee (%)", min_value=0.0, max_value=90.0, value=10.0, step=0.5
    )
    persen_gox = st.number_input(
        "Biaya GOX / Gratis Ongkir Xtra (%)",
        min_value=0.0,
        max_value=90.0,
        value=9.0,
        step=0.5,
    )
    persen_pajak = st.number_input(
        "Pajak Shopee / PPh 22 (%)", min_value=0.0, max_value=50.0, value=0.5, step=0.1
    )
    persen_affiliate = st.number_input(
        "Komisi Affiliate Default (%)",
        min_value=0.0,
        max_value=50.0,
        value=0.0,
        step=0.5,
        help="Dipakai di Tab Satuan, dan di Tab Massal hanya jika file HPP/Profit tidak punya kolom Affiliate (%).",
    )
    persen_voucher = st.number_input(
        "Voucher Toko / Promo Penjual (%)",
        min_value=0.0,
        max_value=50.0,
        value=0.0,
        step=0.5,
        help="Opsional jika sering kasih voucher toko (ditanggung penjual).",
    )

    st.divider()
    st.markdown(
        "<h3 style='color:#1D4ED8; margin-top:0;'>Biaya Tetap & Risiko Retur</h3>",
        unsafe_allow_html=True,
    )
    biaya_proses_order = st.number_input(
        "Biaya Proses per Pesanan (Rp)", min_value=0, value=1250, step=50
    )
    rata2_qty_order = st.number_input(
        "Rata-rata Qty per Pesanan (Pcs)",
        min_value=1.0,
        max_value=100.0,
        value=1.0,
        step=0.5,
        help="Jika 1 pembeli biasanya beli 1 pcs biarkan 1. Jika rata-rata beli 2 pcs per checkout, isi 2 agar biaya proses dibagi 2.",
    )
    biaya_packing = st.number_input(
        "Biaya Packing / Lakban per Pcs (Rp)", min_value=0, value=500, step=100
    )

    c_r1, c_r2 = st.columns(2)
    persen_retur = c_r1.number_input(
        "Risiko Retur (%)",
        min_value=0.0,
        max_value=50.0,
        value=2.0,
        step=0.5,
        help="Estimasi berapa % paket yang retur/gagal kirim (misal 2% = 2 dari 100 paket).",
    )
    biaya_per_paket_retur = c_r2.number_input(
        "Biaya / Paket Retur",
        min_value=0,
        value=10000,
        step=1000,
        help="Ongkir retur + kerugian packing per 1 paket retur.",
    )

    biaya_proses_pcs = biaya_proses_order / rata2_qty_order
    cadangan_retur_pcs = (biaya_per_paket_retur * (persen_retur / 100.0)) / rata2_qty_order

    st.caption(
        f"Biaya proses/pcs: **Rp {biaya_proses_pcs:,.0f}** • "
        f"Cadangan retur/pcs: **Rp {cadangan_retur_pcs:,.0f}**"
    )

    st.divider()
    st.markdown(
        "<h3 style='color:#1D4ED8; margin-top:0;'>Pembulatan Harga Jual</h3>",
        unsafe_allow_html=True,
    )
    mode_bulat = st.selectbox(
        "Format Pembulatan (Selalu ke atas biar untung tidak berkurang):",
        [
            "Naik ke Rp 100",
            "Naik ke Rp 500",
            "Naik ke Rp 1.000",
            "Harga Psikologis (...900)",
            "Tanpa Pembulatan",
        ],
        index=0,
    )

# --- 2 TAB UTAMA ---
tab1, tab2 = st.tabs(
    ["1. Kalkulator Satuan & Cek Harga", "2. Hitung Massal (Auto Upload Iklan Shopee)"]
)

# =========================================================
# TAB 1: KALKULATOR SATUAN & SIMULASI
# =========================================================
with tab1:
    st.markdown(
        '<div class="section-title">1. Input Modal (HPP), Iklan Real & Target Untung</div>',
        unsafe_allow_html=True,
    )

    in1, in2, in3 = st.columns([1.1, 1.2, 1.1])
    with in1:
        hpp_satuan = st.number_input(
            "HPP / Modal Produk per Pcs (Rp)",
            min_value=0,
            value=10000,
            step=500,
        )
    with in2:
        mode_target = st.radio(
            "Target untung pakai:",
            ["Nominal Rupiah (Rp)", "Margin Bersih (%)"],
            horizontal=True,
        )
    with in3:
        if mode_target == "Nominal Rupiah (Rp)":
            nilai_target = st.number_input(
                "Target Untung Bersih / Pcs (Rp)",
                min_value=0,
                value=4000,
                step=500,
            )
        else:
            nilai_target = st.number_input(
                "Target Margin Bersih (%)",
                min_value=0.0,
                max_value=80.0,
                value=20.0,
                step=1.0,
            )

    # Baris 2 input: Pengaturan Iklan Fleksibel + Diskon Coret
    ad1, ad2, ad3 = st.columns([1.4, 1.0, 1.0])
    with ad1:
        mode_iklan_satuan = st.selectbox(
            "Mode Biaya Iklan Produk Ini:",
            [
                "Tanpa Iklan / Organik (0%)",
                "Input ACOS / Biaya Iklan (%)",
                "Input Target ROAS (x)",
                "Biaya Iklan Tetap (Rp / pcs)",
            ],
            index=1,
        )
    with ad2:
        p_iklan_satuan = 0.0
        rp_iklan_tetap_satuan = 0.0
        if mode_iklan_satuan == "Tanpa Iklan / Organik (0%)":
            st.number_input("Biaya Iklan (%)", value=0.0, disabled=True)
        elif mode_iklan_satuan == "Input ACOS / Biaya Iklan (%)":
            p_iklan_satuan = st.number_input(
                "ACOS / Biaya Iklan Real (%)",
                min_value=0.0,
                max_value=80.0,
                value=15.0,
                step=0.5,
                help="Masukkan ACOS atau rasio iklan real produk ini (misal 17.5% atau 21.4%).",
            )
        elif mode_iklan_satuan == "Input Target ROAS (x)":
            roas_in = st.number_input(
                "Target ROAS Shopee (x)",
                min_value=1.2,
                max_value=100.0,
                value=6.0,
                step=0.5,
                help="Contoh: ROAS 5x = iklan 20%, ROAS 6x = iklan 16,67%, ROAS 10x = iklan 10%.",
            )
            p_iklan_satuan = 100.0 / roas_in
            st.caption(f"Setara ACOS: **{p_iklan_satuan:.2f}%**")
        else:
            rp_iklan_tetap_satuan = st.number_input(
                "Biaya Iklan per Pcs Terjual (Rp)",
                min_value=0,
                value=2500,
                step=250,
            )
    with ad3:
        diskon_coret = st.number_input(
            "Simulasi Diskon Coret (%)",
            min_value=0.0,
            max_value=90.0,
            value=0.0,
            step=5.0,
            help="Isi misal 30 jika ingin pasang diskon 30% di etalase Shopee.",
        )

    res = hitung_rincian_harga(
        hpp=hpp_satuan,
        biaya_packing=biaya_packing,
        biaya_proses_pcs=biaya_proses_pcs,
        cadangan_retur_pcs=cadangan_retur_pcs,
        p_admin=persen_admin,
        p_gox=persen_gox,
        p_pajak=persen_pajak,
        p_aff=persen_affiliate,
        p_iklan=p_iklan_satuan,
        p_voucher=persen_voucher,
        mode_target=mode_target,
        nilai_target=nilai_target,
        mode_bulat=mode_bulat,
        persen_diskon_coret=diskon_coret,
        biaya_iklan_rp=rp_iklan_tetap_satuan,
    )

    if res["error"]:
        st.error(res["error"])
    else:
        st.markdown(
            '<div class="section-title">2. Hasil Rekomendasi Harga Jual</div>',
            unsafe_allow_html=True,
        )

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            st.markdown(
                f"""
                <div class="kpi-card kpi-warn">
                    <div class="kpi-label">Harga BEP (Anti Rugi / Untung Rp 0)</div>
                    <div class="kpi-value">Rp {res['harga_bep']:,.0f}</div>
                    <div class="kpi-sub">Jangan jual di bawah harga ini!</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k2:
            sub_coret = (
                f"Harga awal Rp {res['harga_coret']:,.0f} (diskon {diskon_coret:.0f}%)"
                if diskon_coret > 0
                else f"Harga mentah: Rp {res['harga_mentah']:,.0f}"
            )
            st.markdown(
                f"""
                <div class="kpi-card kpi-primary">
                    <div class="kpi-label">Rekomendasi Harga Jual</div>
                    <div class="kpi-value">Rp {res['harga_jual']:,.0f}</div>
                    <span class="kpi-badge badge-blue">{sub_coret}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k3:
            p_cls = "kpi-profit" if res["profit_bersih"] >= 0 else "kpi-loss"
            b_cls = "badge-green" if res["profit_bersih"] >= 0 else "badge-red"
            st.markdown(
                f"""
                <div class="kpi-card {p_cls}">
                    <div class="kpi-label">Profit Bersih per Pcs</div>
                    <div class="kpi-value">Rp {res['profit_bersih']:,.0f}</div>
                    <span class="kpi-badge {b_cls}">Margin Bersih {res['margin_persen']:.1f}%</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k4:
            roas_txt = f"Min ROAS {res['min_roas']:.2f}x" if res["min_roas"] > 0 else "-"
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">Batas Aman Iklan (Break-Even)</div>
                    <div class="kpi-value">Max {res['max_acos']:.1f}%</div>
                    <div class="kpi-sub">{roas_txt} • Lewat batas ini langsung rugi.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # --- TABEL RINCIAN POTONGAN & SIMULASI LEVEL IKLAN ---
        col_bedah, col_sim = st.columns([1.15, 1.0])
        with col_bedah:
            st.markdown(
                '<div class="section-title">3. Bedah Biaya per 1 Pcs Terjual</div>',
                unsafe_allow_html=True,
            )
            hj = res["harga_jual"] if res["harga_jual"] > 0 else 1.0
            rincian_rows = [
                ("Harga Jual ke Pembeli", 100.0, res["harga_jual"]),
                ("(-) HPP / Modal Produk", hpp_satuan / hj * 100, -hpp_satuan),
                ("(-) Biaya Packing", biaya_packing / hj * 100, -biaya_packing),
                ("(-) Biaya Proses Pesanan (per pcs)", biaya_proses_pcs / hj * 100, -biaya_proses_pcs),
                ("(-) Cadangan Risiko Retur", cadangan_retur_pcs / hj * 100, -cadangan_retur_pcs),
                ("(-) Biaya Admin Shopee", persen_admin, -res["rp_admin"]),
                ("(-) Biaya GOX / Gratis Ongkir Xtra", persen_gox, -res["rp_gox"]),
                ("(-) Pajak Shopee / PPh 22", persen_pajak, -res["rp_pajak"]),
                ("(-) Komisi Affiliate", persen_affiliate, -res["rp_aff"]),
                ("(-) Biaya Iklan", res["persen_iklan_efektif"], -res["rp_iklan"]),
                ("(-) Voucher Toko", persen_voucher, -res["rp_voucher"]),
                ("(=) SISA PROFIT BERSIH / PCS", res["margin_persen"], res["profit_bersih"]),
            ]
            df_rincian = pd.DataFrame(
                rincian_rows, columns=["Komponen", "% dari Harga", "Nominal (Rp)"]
            )
            st.dataframe(
                df_rincian.style.format(
                    {"% dari Harga": "{:.2f}%", "Nominal (Rp)": "Rp {:,.0f}"}
                ),
                use_container_width=True,
                hide_index=True,
            )

        with col_sim:
            st.markdown(
                '<div class="section-title">Simulasi Beda Level Iklan</div>',
                unsafe_allow_html=True,
            )
            skenario_list = []
            for lvl_lbl, lvl_pct in [
                ("Tanpa Iklan (0%)", 0.0),
                ("Iklan Ringan (5% / ROAS 20x)", 5.0),
                ("Iklan Normal (10% / ROAS 10x)", 10.0),
                ("Iklan Sedang (15% / ROAS 6.7x)", 15.0),
                ("Iklan Kenceng (20% / ROAS 5x)", 20.0),
                ("Iklan Gaspol (25% / ROAS 4x)", 25.0),
            ]:
                s_res = hitung_rincian_harga(
                    hpp=hpp_satuan,
                    biaya_packing=biaya_packing,
                    biaya_proses_pcs=biaya_proses_pcs,
                    cadangan_retur_pcs=cadangan_retur_pcs,
                    p_admin=persen_admin,
                    p_gox=persen_gox,
                    p_pajak=persen_pajak,
                    p_aff=persen_affiliate,
                    p_iklan=lvl_pct,
                    p_voucher=persen_voucher,
                    mode_target=mode_target,
                    nilai_target=nilai_target,
                    mode_bulat=mode_bulat,
                )
                if not s_res["error"]:
                    skenario_list.append(
                        {
                            "Skenario Iklan": lvl_lbl,
                            "BEP (Anti Rugi)": s_res["harga_bep"],
                            "Rekomendasi Harga": s_res["harga_jual"],
                            "Profit / Pcs": s_res["profit_bersih"],
                        }
                    )
            if skenario_list:
                st.dataframe(
                    pd.DataFrame(skenario_list).style.format(
                        {
                            "BEP (Anti Rugi)": "Rp {:,.0f}",
                            "Rekomendasi Harga": "Rp {:,.0f}",
                            "Profit / Pcs": "Rp {:,.0f}",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

    # --- SIMULASI CEK HARGA JUAL SENDIRI / KOMPETITOR ---
    st.divider()
    st.markdown(
        '<div class="section-title">4. Cek Cepat: "Kalau gw jual di harga Rp X, untung atau rugi?"</div>',
        unsafe_allow_html=True,
    )
    default_uji = int(res["harga_jual"]) if not res["error"] else int(hpp_satuan * 1.5)
    s1, s2, s3 = st.columns([1.2, 1.4, 1.4])
    with s1:
        harga_uji = st.number_input(
            "Masukkan Harga Jual yang Mau Dicek (Rp):",
            min_value=0,
            value=default_uji,
            step=500,
        )

    prof_uji, marg_uji, acos_uji, roas_uji, pot_uji = simulasi_harga_manual(
        harga_uji=harga_uji,
        hpp=hpp_satuan,
        biaya_packing=biaya_packing,
        biaya_proses_pcs=biaya_proses_pcs,
        cadangan_retur_pcs=cadangan_retur_pcs,
        p_admin=persen_admin,
        p_gox=persen_gox,
        p_pajak=persen_pajak,
        p_aff=persen_affiliate,
        p_iklan=p_iklan_satuan,
        p_voucher=persen_voucher,
        biaya_iklan_rp=rp_iklan_tetap_satuan,
    )

    with s2:
        uji_cls = "kpi-profit" if prof_uji >= 0 else "kpi-loss"
        uji_badge = "badge-green" if prof_uji >= 0 else "badge-red"
        uji_lbl = "UNTUNG" if prof_uji >= 0 else "RUGI / BONCOS"
        st.markdown(
            f"""
            <div class="kpi-card {uji_cls}">
                <div class="kpi-label">Hasil di Harga Rp {harga_uji:,.0f} ({uji_lbl})</div>
                <div class="kpi-value">Rp {prof_uji:,.0f} / pcs</div>
                <span class="kpi-badge {uji_badge}">Margin {marg_uji:.1f}%</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with s3:
        roas_uji_txt = f"Min ROAS {roas_uji:.2f}x" if roas_uji > 0 else "Tidak kuat iklan"
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Batas Aman Iklan di Harga Ini</div>
                <div class="kpi-value">Max ACOS {acos_uji:.1f}%</div>
                <div class="kpi-sub">{roas_uji_txt} • Total potongan %+iklan: Rp {pot_uji:,.0f}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if prof_uji < 0 and not res["error"]:
        selisih_naik = res["harga_bep"] - harga_uji
        st.warning(
            f"Harga Rp {harga_uji:,.0f} masih **RUGI Rp {abs(prof_uji):,.0f}/pcs**. "
            f"Minimal naikkan harga sebesar **Rp {selisih_naik:,.0f}** (jadi **Rp {res['harga_bep']:,.0f}**) agar impas."
        )

# =========================================================
# TAB 2: HITUNG MASSAL (AUTO UPLOAD LAPORAN IKLAN SHOPEE)
# =========================================================
with tab2:
    st.markdown(
        '<div class="section-title">Hitung Harga Jual Massal (Iklan Real per Produk)</div>',
        unsafe_allow_html=True,
    )
    st.info(
        "Upload **Master HPP** (atau langsung **Laporan Profit Lengkap `.xlsx`** dari aplikasi oren) di kotak #1, "
        "lalu upload **Laporan Iklan Shopee** di kotak #2 biar persentase iklan tiap produk otomatis terisi sesuai data asli. "
        "**Produk yang tidak diiklan otomatis jadi 0%**."
    )

    u_m1, u_m2 = st.columns(2)
    with u_m1:
        file_massal = st.file_uploader(
            "1. Upload Master HPP atau Laporan Profit Lengkap (.xlsx / .csv)",
            type=["xlsx", "csv"],
            help="Bisa pakai master_hpp_shopee.xlsx atau laporan_profit_shopee.xlsx dari aplikasi profit.",
        )
    with u_m2:
        file_ads_massal = st.file_uploader(
            "2. Upload Laporan Iklan Shopee (.csv / .xlsx) — Otomatis isi iklan real!",
            type=["csv", "xlsx"],
            help="Shopee Seller Centre -> Iklan Shopee -> Ekspor Data. Produk tanpa iklan otomatis 0%.",
        )

    b1, b2, b3 = st.columns([1.2, 1.0, 1.0])
    with b1:
        mode_target_massal = st.radio(
            "Target Untung Massal:",
            ["Nominal Rupiah (Rp)", "Margin Bersih (%)"],
            horizontal=True,
            key="mode_massal",
        )
    with b2:
        if mode_target_massal == "Nominal Rupiah (Rp)":
            default_target_massal = st.number_input(
                "Default Untung / Pcs (Rp):",
                min_value=0,
                value=4000,
                step=500,
                key="val_massal_rp",
            )
        else:
            default_target_massal = st.number_input(
                "Default Margin (%):",
                min_value=0.0,
                max_value=80.0,
                value=20.0,
                step=1.0,
                key="val_massal_pct",
            )
    with b3:
        diskon_coret_massal = st.number_input(
            "Diskon Coret Massal (%) — opsional:",
            min_value=0.0,
            max_value=90.0,
            value=0.0,
            step=5.0,
            key="coret_massal",
        )

    ada_harga_sekarang = False
    ada_omzet_file = False

    if file_massal is not None:
        try:
            df_in = (
                pd.read_csv(file_massal)
                if file_massal.name.lower().endswith(".csv")
                else pd.read_excel(file_massal)
            )
            col_p = cari_kolom(df_in.columns, ["Nama Produk", "Produk"])
            col_v = cari_kolom(df_in.columns, ["Variasi", "Nama Variasi"])
            col_h = cari_kolom(df_in.columns, ["HPP / Pcs (Rp)", "HPP per Pcs (Rp)", "HPP", "Modal"])
            col_i = cari_kolom(df_in.columns, ["Iklan (%)", "Biaya Iklan (%)", "ACOS (%)"])
            col_a = cari_kolom(df_in.columns, ["Affiliate (%)", "Biaya Affiliate (%)"])
            col_omz = cari_kolom(df_in.columns, ["Omzet (Rp)", "Total Harga Produk"])
            col_qty = cari_kolom(df_in.columns, ["Terjual", "Jumlah", "Qty"])

            if not col_p or not col_h:
                st.error("File #1 harus punya minimal kolom 'Nama Produk' dan 'HPP / Pcs (Rp)'.")
                st.stop()

            iklan_awal = parse_rupiah(df_in[col_i]) if col_i else pd.Series([0.0] * len(df_in))
            aff_awal = (
                parse_rupiah(df_in[col_a])
                if col_a
                else pd.Series([float(persen_affiliate)] * len(df_in))
            )

            df_base = pd.DataFrame(
                {
                    "Nama Produk": df_in[col_p].fillna("").astype(str).str.strip(),
                    "Variasi": (
                        df_in[col_v].fillna("-").astype(str).str.strip() if col_v else "-"
                    ),
                    "HPP / Pcs (Rp)": parse_rupiah(df_in[col_h]),
                    "Iklan (%)": iklan_awal,
                    "Affiliate (%)": aff_awal,
                    "Target Untung": float(default_target_massal),
                }
            )

            if col_omz:
                df_base["_omzet_ref"] = parse_rupiah(df_in[col_omz])
                ada_omzet_file = (df_base["_omzet_ref"] > 0).any()
            if col_omz and col_qty:
                qty_ref = parse_rupiah(df_in[col_qty])
                df_base["_harga_sekarang"] = [
                    round(o / q, 0) if q > 0 else 0.0
                    for o, q in zip(df_base["_omzet_ref"], qty_ref)
                ]
                ada_harga_sekarang = any(v > 0 for v in df_base["_harga_sekarang"])

            if col_i and (iklan_awal > 0).any() and file_ads_massal is None:
                st.success(
                    f"Kolom **Iklan (%)** langsung dimuat otomatis dari file {file_massal.name} "
                    f"({int((iklan_awal > 0).sum())} baris pakai iklan, sisanya 0%)."
                )
        except Exception as e:
            st.error(f"Gagal membaca file #1: {e}")
            st.stop()
    else:
        df_base = pd.DataFrame(
            [
                {
                    "Nama Produk": "Legging Anak (Organik)",
                    "Variasi": "S - M",
                    "HPP / Pcs (Rp)": 7000.0,
                    "Iklan (%)": 0.0,
                    "Affiliate (%)": float(persen_affiliate),
                    "Target Untung": float(default_target_massal),
                },
                {
                    "Nama Produk": "Legging Dewasa Rayon (Iklan Sedang)",
                    "Variasi": "Standar",
                    "HPP / Pcs (Rp)": 12000.0,
                    "Iklan (%)": 15.0,
                    "Affiliate (%)": float(persen_affiliate),
                    "Target Untung": float(default_target_massal),
                },
                {
                    "Nama Produk": "Legging Dewasa Rayon (Iklan Kenceng)",
                    "Variasi": "Jumbo",
                    "HPP / Pcs (Rp)": 15000.0,
                    "Iklan (%)": 21.4,
                    "Affiliate (%)": float(persen_affiliate),
                    "Target Untung": float(default_target_massal),
                },
            ]
        )

    # --- COCOKKAN FILE LAPORAN IKLAN SHOPEE OTOMATIS (JIKA DI-UPLOAD DI KOTAK #2) ---
    mode_sumber_iklan = "ACOS Shopee (Biaya ÷ Penjualan Iklan)"
    if file_ads_massal is not None:
        try:
            df_ads_m = baca_laporan_iklan(file_ads_massal)
            ads_cols = list(df_ads_m.columns)
            def_nama = cari_kolom(ads_cols, ["Nama Iklan", "Nama Produk", "Product Name", "Ad Name"])
            def_biaya = cari_kolom_biaya_iklan(ads_cols)
            def_jual = cari_kolom_penjualan_iklan(ads_cols)
            def_acos = cari_kolom_acos(ads_cols)

            if not def_nama or (not def_biaya and not def_acos):
                st.error(
                    "Kolom 'Nama Iklan' atau 'Biaya / ACOS' tidak ditemukan di file Laporan Iklan Shopee."
                )
                st.write("Kolom yang terbaca:", ads_cols)
            else:
                if ada_omzet_file and def_biaya:
                    mode_sumber_iklan = st.radio(
                        "Cara hitung % Iklan dari File Iklan Shopee:",
                        [
                            "Rasio Iklan Real (Biaya Iklan ÷ Omzet Pesanan Selesai — paling akurat)",
                            "ACOS Shopee (Biaya Iklan ÷ Penjualan di Dashboard Iklan)",
                        ],
                        horizontal=True,
                    )

                with st.expander("Sesuaikan Kolom File Iklan Shopee (Opsional)"):
                    ac1, ac2, ac3 = st.columns(3)
                    kol_nama = ac1.selectbox(
                        "Kolom Nama Iklan/Produk:", ads_cols, index=ads_cols.index(def_nama)
                    )
                    kol_biaya = (
                        ac2.selectbox(
                            "Kolom Biaya Iklan (Rp):", ads_cols, index=ads_cols.index(def_biaya)
                        )
                        if def_biaya
                        else None
                    )
                    kol_jual = (
                        ac3.selectbox(
                            "Kolom Penjualan Iklan (Rp):", ads_cols, index=ads_cols.index(def_jual)
                        )
                        if def_jual
                        else None
                    )

                ads_c = df_ads_m.copy()
                ads_c["_nama"] = ads_c[kol_nama].fillna("").astype(str).str.strip()
                ads_c["_norm"] = ads_c["_nama"].map(norm_text)
                ads_c["_biaya"] = parse_rupiah(ads_c[kol_biaya]) if kol_biaya else 0.0
                ads_c["_jual"] = parse_rupiah(ads_c[kol_jual]) if kol_jual else 0.0

                if def_acos:
                    raw_acos_str = ads_c[def_acos].fillna("").astype(str)
                    acos_num = parse_rupiah(raw_acos_str)
                    # Jika dari Excel tersimpan desimal (misal 0.1752 tanpa simbol %), kalikan 100
                    if (not raw_acos_str.str.contains("%").any()) and (0 < acos_num.max() <= 1.0):
                        acos_num = acos_num * 100.0
                    ads_c["_acos_col"] = acos_num
                else:
                    ads_c["_acos_col"] = 0.0

                ads_c = ads_c[
                    (ads_c["_norm"] != "")
                    & (~ads_c["_norm"].isin(["total", "ringkasan", "keseluruhan", "jumlah", "-", "nan"]))
                    & ((ads_c["_biaya"] > 0) | (ads_c["_acos_col"] > 0))
                ]

                ads_grp = ads_c.groupby("_norm", as_index=False).agg(
                    Nama=("_nama", "first"),
                    Biaya=("_biaya", "sum"),
                    Jual=("_jual", "sum"),
                    AcosCol=("_acos_col", "mean"),
                )
                ads_info = {
                    row["_norm"]: (row["Biaya"], row["Jual"], row["AcosCol"])
                    for _, row in ads_grp.iterrows()
                }

                df_base["_pnorm"] = df_base["Nama Produk"].map(norm_text)
                if ada_omzet_file:
                    omz_per_prod = df_base.groupby("_pnorm")["_omzet_ref"].transform("sum")
                else:
                    omz_per_prod = pd.Series([0.0] * len(df_base))

                matched_prod = {}
                used_ad_keys = set()
                for pnorm in df_base["_pnorm"].unique():
                    if pnorm in ads_info:
                        matched_prod[pnorm] = ads_info[pnorm]
                        used_ad_keys.add(pnorm)
                    else:
                        b_sum, j_sum, a_list = 0.0, 0.0, []
                        for akey, (ab, aj, aa) in ads_info.items():
                            if akey not in used_ad_keys and len(akey) >= 15 and len(pnorm) >= 15:
                                if akey.startswith(pnorm[:25]) or pnorm.startswith(akey[:25]):
                                    b_sum += ab
                                    j_sum += aj
                                    if aa > 0:
                                        a_list.append(aa)
                                    used_ad_keys.add(akey)
                        if b_sum > 0 or a_list:
                            matched_prod[pnorm] = (
                                b_sum,
                                j_sum,
                                (sum(a_list) / len(a_list)) if a_list else 0.0,
                            )

                iklan_auto_pct = []
                iklan_boncos_note = []
                pakai_rasio_real = mode_sumber_iklan.startswith("Rasio Iklan Real")

                for i in range(len(df_base)):
                    pnorm = df_base.loc[i, "_pnorm"]
                    if pnorm not in matched_prod:
                        iklan_auto_pct.append(0.0)  # Produk tidak diiklan -> 0%!
                    else:
                        ab, aj, aa = matched_prod[pnorm]
                        if pakai_rasio_real and omz_per_prod.iloc[i] > 0 and ab > 0:
                            iklan_auto_pct.append(round((ab / omz_per_prod.iloc[i]) * 100.0, 2))
                        elif aj > 0 and ab > 0:
                            iklan_auto_pct.append(round((ab / aj) * 100.0, 2))
                        elif aa > 0:
                            iklan_auto_pct.append(round(aa, 2))
                        else:
                            iklan_auto_pct.append(0.0)
                            iklan_boncos_note.append(df_base.loc[i, "Nama Produk"])

                df_base["Iklan (%)"] = iklan_auto_pct
                df_base.drop(columns=["_pnorm"], inplace=True)

                jml_kena = sum(1 for x in iklan_auto_pct if x > 0)
                jml_organik = len(iklan_auto_pct) - jml_kena
                st.success(
                    f"Laporan Iklan Shopee terbaca! **{jml_kena} baris** dapat % iklan asli dari Shopee, "
                    f"dan **{jml_organik} baris organik** otomatis diset **0%**."
                )
                if iklan_boncos_note:
                    st.warning(
                        f"Ada {len(set(iklan_boncos_note))} produk beriklan tapi penjualannya masih 0 di file iklan "
                        "(diset 0% dulu agar rumus harga tidak error, silakan isi estimasi ACOS manual di tabel jika perlu)."
                    )
        except Exception as e:
            st.error(f"Gagal membaca file Iklan Shopee: {e}")

    label_target_col = (
        "Target Untung (Rp)"
        if mode_target_massal == "Nominal Rupiah (Rp)"
        else "Target Margin (%)"
    )

    kolom_tampil_editor = [
        "Nama Produk",
        "Variasi",
        "HPP / Pcs (Rp)",
        "Iklan (%)",
        "Affiliate (%)",
        "Target Untung",
    ]
    df_edit_in = df_base[kolom_tampil_editor].rename(
        columns={"Target Untung": label_target_col}
    )

    massal_key = (
        f"massal_{file_massal.name if file_massal else 'sample'}"
        f"_{file_ads_massal.name if file_ads_massal else 'noads'}"
        f"_{mode_sumber_iklan}_{mode_target_massal}_{default_target_massal}_{persen_affiliate}"
    )
    edited_massal = st.data_editor(
        df_edit_in,
        key=massal_key,
        num_rows="dynamic",
        column_config={
            "HPP / Pcs (Rp)": st.column_config.NumberColumn(min_value=0, step=500, format="Rp %d"),
            "Iklan (%)": st.column_config.NumberColumn(
                min_value=0.0, max_value=95.0, step=0.5, format="%.2f%%"
            ),
            "Affiliate (%)": st.column_config.NumberColumn(
                min_value=0.0, max_value=50.0, step=0.5, format="%.2f%%"
            ),
            label_target_col: st.column_config.NumberColumn(
                min_value=0.0,
                step=500 if mode_target_massal == "Nominal Rupiah (Rp)" else 1.0,
                format="Rp %d" if mode_target_massal == "Nominal Rupiah (Rp)" else "%.1f%%",
            ),
        },
        use_container_width=True,
        hide_index=True,
    )

    harga_sekarang_list = (
        df_base["_harga_sekarang"].tolist()
        if ada_harga_sekarang
        else [0.0] * len(edited_massal)
    )

    hasil_list = []
    for idx_r, row in edited_massal.iterrows():
        hpp_r = float(row["HPP / Pcs (Rp)"]) if pd.notna(row["HPP / Pcs (Rp)"]) else 0.0
        ikl_r = float(row["Iklan (%)"]) if pd.notna(row["Iklan (%)"]) else 0.0
        aff_r = float(row["Affiliate (%)"]) if pd.notna(row["Affiliate (%)"]) else 0.0
        tgt_r = float(row[label_target_col]) if pd.notna(row[label_target_col]) else 0.0
        hrg_now = harga_sekarang_list[idx_r] if idx_r < len(harga_sekarang_list) else 0.0

        r_calc = hitung_rincian_harga(
            hpp=hpp_r,
            biaya_packing=biaya_packing,
            biaya_proses_pcs=biaya_proses_pcs,
            cadangan_retur_pcs=cadangan_retur_pcs,
            p_admin=persen_admin,
            p_gox=persen_gox,
            p_pajak=persen_pajak,
            p_aff=aff_r,
            p_iklan=ikl_r,
            p_voucher=persen_voucher,
            mode_target=mode_target_massal,
            nilai_target=tgt_r,
            mode_bulat=mode_bulat,
            persen_diskon_coret=diskon_coret_massal,
        )

        item_out = {
            "Nama Produk": row["Nama Produk"],
            "Variasi": row["Variasi"],
            "HPP (Rp)": hpp_r,
            "Iklan (%)": ikl_r,
            "Affiliate (%)": aff_r,
        }
        if ada_harga_sekarang:
            item_out["Harga Sekarang"] = hrg_now

        if r_calc["error"]:
            item_out.update(
                {
                    "Harga BEP (Anti Rugi)": 0.0,
                    "Rekomendasi Harga Jual": 0.0,
                    "Harga Coret": 0.0,
                    "Profit Bersih (Rp)": -1.0,
                    "Margin (%)": 0.0,
                    "Max ACOS (%)": 0.0,
                    "Status": "Iklan+Biaya+Margin >= 100%",
                }
            )
            if ada_harga_sekarang:
                item_out["Selisih Harga"] = 0.0
        else:
            item_out.update(
                {
                    "Harga BEP (Anti Rugi)": r_calc["harga_bep"],
                    "Rekomendasi Harga Jual": r_calc["harga_jual"],
                    "Harga Coret": r_calc["harga_coret"],
                    "Profit Bersih (Rp)": r_calc["profit_bersih"],
                    "Margin (%)": r_calc["margin_persen"],
                    "Max ACOS (%)": r_calc["max_acos"],
                }
            )
            if ada_harga_sekarang:
                selisih = r_calc["harga_jual"] - hrg_now if hrg_now > 0 else 0.0
                item_out["Selisih Harga"] = selisih
                if hrg_now > 0 and hrg_now < r_calc["harga_bep"]:
                    item_out["Status"] = "BAHAYA (DI BAWAH BEP)"
                elif selisih > 0:
                    item_out["Status"] = f"NAIKKAN Rp {selisih:,.0f}"
                else:
                    item_out["Status"] = "HARGA SUDAH AMAN"
            else:
                item_out["Status"] = "AMAN"

        hasil_list.append(item_out)

    df_hasil_massal = pd.DataFrame(hasil_list)

    st.markdown(
        '<div class="section-title">Hasil Rekomendasi Harga Jual Massal</div>',
        unsafe_allow_html=True,
    )
    fmt_dict = {
        "HPP (Rp)": "Rp {:,.0f}",
        "Iklan (%)": "{:.2f}%",
        "Affiliate (%)": "{:.2f}%",
        "Harga Sekarang": "Rp {:,.0f}",
        "Harga BEP (Anti Rugi)": "Rp {:,.0f}",
        "Rekomendasi Harga Jual": "Rp {:,.0f}",
        "Selisih Harga": "Rp {:+,.0f}",
        "Harga Coret": "Rp {:,.0f}",
        "Profit Bersih (Rp)": "Rp {:,.0f}",
        "Margin (%)": "{:.1f}%",
        "Max ACOS (%)": "{:.1f}%",
    }
    fmt_aktif = {k: v for k, v in fmt_dict.items() if k in df_hasil_massal.columns}

    st.dataframe(
        df_hasil_massal.style.format(fmt_aktif).apply(
            warna_profit, subset=["Profit Bersih (Rp)", "Margin (%)"]
        ),
        use_container_width=True,
        hide_index=True,
    )

    buf_out = io.BytesIO()
    with pd.ExcelWriter(buf_out, engine="openpyxl") as writer:
        df_hasil_massal.to_excel(writer, index=False, sheet_name="Rekomendasi_Harga_Jual")
    st.download_button(
        "Download Hasil Rekomendasi Harga Jual (.xlsx)",
        data=buf_out.getvalue(),
        file_name="rekomendasi_harga_jual_shopee.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
