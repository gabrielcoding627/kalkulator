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
            min-height: 126px;
        }
        .kpi-label {
            font-size: 0.84rem;
            font-weight: 600;
            color: #1E40AF;
            margin-bottom: 6px;
        }
        .kpi-value {
            font-size: 1.38rem;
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
            font-size: 0.76rem;
            font-weight: 700;
        }
        .badge-blue { background-color: #2563EB; color: #FFFFFF; }
        .badge-green { background-color: #16A34A; color: #FFFFFF; }
        .badge-red { background-color: #DC2626; color: #FFFFFF; }
        .badge-amber { background-color: #D97706; color: #FFFFFF; }
    </style>
    <div class="blue-banner">
        <h1>Kalkulator Harga Jual Shopee Pro (Kompetitor + Min. Beli Pcs)</h1>
        <p>Tentukan harga jual masuk akal dibanding kompetitor, titik impas (BEP), dan Min. Beli agar biaya Rp 1.250 tidak memakan profit.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


def norm_text(s):
    return re.sub(r"\s+", " ", str(s).strip().lower())


def clean_single_number(v):
    s = str(v).strip()
    if not s or s.lower() in ("nan", "none", "-"):
        return 0.0
    # Jika format rentang harga Shopee misal "Rp15.000 - Rp20.000", ambil harga terendah dulu
    if re.search(r"\d\s*[-–]\s*[^\s]", s):
        bagian = re.split(r"\s*[-–]\s*", s)
        angka_valid = [clean_single_number(b) for b in bagian if clean_single_number(b) > 0]
        if angka_valid:
            return min(angka_valid)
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


def parse_rupiah(series):
    return series.apply(clean_single_number)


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
    biaya_proses_order,
    cadangan_retur_paket,
    min_beli,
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
):
    min_beli = max(1, int(min_beli))
    biaya_proses_pcs = biaya_proses_order / min_beli
    cadangan_retur_pcs = cadangan_retur_paket / min_beli
    biaya_tetap = hpp + biaya_packing + biaya_proses_pcs + cadangan_retur_pcs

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
    rp_iklan = harga_jual * (p_iklan / 100.0)
    rp_voucher = harga_jual * (p_voucher / 100.0)
    total_potongan_persen = rp_admin + rp_gox + rp_pajak + rp_aff + rp_iklan + rp_voucher
    profit_bersih = harga_jual - biaya_tetap - total_potongan_persen
    profit_per_order = profit_bersih * min_beli
    total_belanja_min = harga_jual * min_beli
    margin_persen = (profit_bersih / harga_jual * 100.0) if harga_jual > 0 else 0.0

    max_acos = (
        ((harga_jual * (1.0 - r_non_iklan) - biaya_tetap) / harga_jual * 100.0)
        if harga_jual > 0
        else 0.0
    )

    if 0 < persen_diskon_coret < 99:
        harga_coret = bulatkan_harga(
            harga_jual / (1.0 - persen_diskon_coret / 100.0), mode_bulat
        )
    else:
        harga_coret = harga_jual

    return {
        "error": None,
        "min_beli": min_beli,
        "biaya_proses_pcs": biaya_proses_pcs,
        "cadangan_retur_pcs": cadangan_retur_pcs,
        "biaya_tetap": biaya_tetap,
        "total_persen_biaya": total_persen_biaya,
        "harga_bep": math.ceil(harga_bep),
        "harga_bep_bulat": bulatkan_harga(harga_bep, mode_bulat),
        "harga_mentah": harga_mentah,
        "harga_jual": harga_jual,
        "harga_coret": harga_coret,
        "total_belanja_min": total_belanja_min,
        "rp_admin": rp_admin,
        "rp_gox": rp_gox,
        "rp_pajak": rp_pajak,
        "rp_aff": rp_aff,
        "rp_iklan": rp_iklan,
        "rp_voucher": rp_voucher,
        "total_potongan_persen": total_potongan_persen,
        "profit_bersih": profit_bersih,
        "profit_per_order": profit_per_order,
        "margin_persen": margin_persen,
        "max_acos": max_acos,
    }


def simulasi_harga_manual(
    harga_uji,
    hpp,
    biaya_packing,
    biaya_proses_order,
    cadangan_retur_paket,
    min_beli,
    p_admin,
    p_gox,
    p_pajak,
    p_aff,
    p_iklan,
    p_voucher,
):
    min_beli = max(1, int(min_beli))
    biaya_proses_pcs = biaya_proses_order / min_beli
    cadangan_retur_pcs = cadangan_retur_paket / min_beli
    biaya_tetap = hpp + biaya_packing + biaya_proses_pcs + cadangan_retur_pcs

    r = (p_admin + p_gox + p_pajak + p_aff + p_iklan + p_voucher) / 100.0
    r_non_iklan = (p_admin + p_gox + p_pajak + p_aff + p_voucher) / 100.0
    potongan_rp = harga_uji * r
    profit = harga_uji - biaya_tetap - potongan_rp
    margin = (profit / harga_uji * 100.0) if harga_uji > 0 else 0.0
    max_acos = (
        ((harga_uji * (1.0 - r_non_iklan) - biaya_tetap) / harga_uji * 100.0)
        if harga_uji > 0
        else 0.0
    )

    biaya_paket_tetap = biaya_proses_order + cadangan_retur_paket
    kontribusi_per_pcs = harga_uji * (1.0 - r) - hpp - biaya_packing
    if kontribusi_per_pcs <= 0:
        min_beli_bep = None
    else:
        min_beli_bep = max(1, math.ceil(biaya_paket_tetap / kontribusi_per_pcs))

    return profit, margin, max_acos, potongan_rp, min_beli_bep, kontribusi_per_pcs


def hitung_harga_masuk_akal(
    harga_komp,
    res_target,
    hpp,
    biaya_packing,
    biaya_proses_order,
    cadangan_retur_paket,
    min_beli,
    p_admin,
    p_gox,
    p_pajak,
    p_aff,
    p_iklan,
    p_voucher,
    mode_bulat,
):
    """Menentukan harga jual yang paling masuk akal berdasarkan Harga Kompetitor, BEP, dan Target Profit."""
    if res_target["error"]:
        return {
            "harga_masuk_akal": 0.0,
            "profit_ma": -1.0,
            "margin_ma": 0.0,
            "status_singkat": "ERROR BIAYA",
            "saran": res_target["error"],
            "warna": "loss",
        }

    h_target = res_target["harga_jual"]
    h_bep = res_target["harga_bep"]
    h_bep_bulat = res_target["harga_bep_bulat"]

    if harga_komp <= 0:
        return {
            "harga_masuk_akal": h_target,
            "profit_ma": res_target["profit_bersih"],
            "margin_ma": res_target["margin_persen"],
            "status_singkat": "SESUAI TARGET (Belum ada kompetitor)",
            "saran": "Isi Harga Kompetitor untuk cek apakah harga ini masuk akal di pasaran.",
            "warna": "primary",
        }

    # Kasus 1: Harga Target sudah <= Harga Kompetitor (Ideal!)
    if h_target <= harga_komp:
        selisih = harga_komp - h_target
        if selisih >= 2000:
            saran = (
                f"Sangat kompetitif! Lebih murah Rp {selisih:,.0f} dari kompetitor. "
                f"Bisa tetap di Rp {h_target:,.0f} biar cepat laku, atau naikkan sampai Rp {harga_komp - 500:,.0f} biar margin makin tebal."
            )
            status_s = "SANGAT KOMPETITIF (Bisa naik tipis)"
        elif selisih > 0:
            saran = f"Harga target sudah lebih murah Rp {selisih:,.0f} dari kompetitor & tetap capai target untung."
            status_s = "MASUK AKAL (Unggul dari pasar)"
        else:
            saran = "Harga target pas sama dengan kompetitor dan sudah sesuai target untung."
            status_s = "MASUK AKAL (Setara pasar)"
        return {
            "harga_masuk_akal": h_target,
            "profit_ma": res_target["profit_bersih"],
            "margin_ma": res_target["margin_persen"],
            "status_singkat": status_s,
            "saran": saran,
            "warna": "profit",
        }

    # Kasus 2: BEP <= Harga Kompetitor < Harga Target (Masih untung di harga kompetitor, tapi di bawah target)
    if harga_komp >= h_bep:
        p_k, m_k, _, _, _, _ = simulasi_harga_manual(
            harga_uji=harga_komp,
            hpp=hpp,
            biaya_packing=biaya_packing,
            biaya_proses_order=biaya_proses_order,
            cadangan_retur_paket=cadangan_retur_paket,
            min_beli=min_beli,
            p_admin=p_admin,
            p_gox=p_gox,
            p_pajak=p_pajak,
            p_aff=p_aff,
            p_iklan=p_iklan,
            p_voucher=p_voucher,
        )
        return {
            "harga_masuk_akal": harga_komp,
            "profit_ma": p_k,
            "margin_ma": m_k,
            "status_singkat": "KOMPROMI IKUT PASAR (Untung tipis)",
            "saran": (
                f"Harga target Rp {h_target:,.0f} lebih mahal dari pasar. "
                f"Paling masuk akal ikut pasar di Rp {harga_komp:,.0f} (masih untung Rp {p_k:,.0f}/pcs, margin {m_k:.1f}%)."
            ),
            "warna": "warn",
        }

    # Kasus 3: Harga Kompetitor < BEP (Kalau ikut kompetitor di Min. Beli sekarang bakal RUGI)
    _, _, _, _, min_beli_bep_komp, _ = simulasi_harga_manual(
        harga_uji=harga_komp,
        hpp=hpp,
        biaya_packing=biaya_packing,
        biaya_proses_order=biaya_proses_order,
        cadangan_retur_paket=cadangan_retur_paket,
        min_beli=min_beli,
        p_admin=p_admin,
        p_gox=p_gox,
        p_pajak=p_pajak,
        p_aff=p_aff,
        p_iklan=p_iklan,
        p_voucher=p_voucher,
    )

    if min_beli_bep_komp is not None and min_beli_bep_komp <= 20:
        # Bisa masuk di harga kompetitor asalkan Min. Beli dinaikkan!
        p_naik, m_naik, _, _, _, _ = simulasi_harga_manual(
            harga_uji=harga_komp,
            hpp=hpp,
            biaya_packing=biaya_packing,
            biaya_proses_order=biaya_proses_order,
            cadangan_retur_paket=cadangan_retur_paket,
            min_beli=min_beli_bep_komp,
            p_admin=p_admin,
            p_gox=p_gox,
            p_pajak=p_pajak,
            p_aff=p_aff,
            p_iklan=p_iklan,
            p_voucher=p_voucher,
        )
        return {
            "harga_masuk_akal": harga_komp,
            "profit_ma": p_naik,
            "margin_ma": m_naik,
            "status_singkat": f"NAIKKAN MIN. BELI -> {min_beli_bep_komp} PCS",
            "saran": (
                f"Di Min. Beli {min_beli} pcs, ikut kompetitor Rp {harga_komp:,.0f} bakal RUGI. "
                f"Solusi masuk akal: jual di Rp {harga_komp:,.0f} tapi wajib pasang Min. Beli {min_beli_bep_komp} pcs "
                f"(profit Rp {p_naik:,.0f}/pcs) atau tetap Min. Beli {min_beli} pcs di harga aman Rp {h_bep_bulat:,.0f}."
            ),
            "warna": "warn",
        }

    # Benar-benar banting harga di bawah modal + potongan %
    p_bep, m_bep, _, _, _, _ = simulasi_harga_manual(
        harga_uji=h_bep_bulat,
        hpp=hpp,
        biaya_packing=biaya_packing,
        biaya_proses_order=biaya_proses_order,
        cadangan_retur_paket=cadangan_retur_paket,
        min_beli=min_beli,
        p_admin=p_admin,
        p_gox=p_gox,
        p_pajak=p_pajak,
        p_aff=p_aff,
        p_iklan=p_iklan,
        p_voucher=p_voucher,
    )
    return {
        "harga_masuk_akal": h_bep_bulat,
        "profit_ma": p_bep,
        "margin_ma": m_bep,
        "status_singkat": "PERANG HARGA (Jangan ikut pasar!)",
        "saran": (
            f"Kompetitor jual Rp {harga_komp:,.0f} (di bawah BEP Rp {h_bep:,.0f} — rugi walau Min. Beli dinaikkan). "
            f"Batas bawah masuk akal tetap di Rp {h_bep_bulat:,.0f}, atau tekan HPP/kurangi iklan/bundling produk."
        ),
        "warna": "loss",
    }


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
        "Komisi Affiliate (%)",
        min_value=0.0,
        max_value=50.0,
        value=0.0,
        step=0.5,
        help="Isi 0 jika tidak pakai affiliate, atau isi rata-rata komisi affiliate produk ini.",
    )
    persen_iklan = st.number_input(
        "Budget Iklan / Target ACOS (%)",
        min_value=0.0,
        max_value=80.0,
        value=10.0,
        step=0.5,
        help="Alokasi biaya iklan dari harga jual. Jika organik (tanpa iklan), ubah ke 0.",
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
        "Biaya Proses per Pesanan (Rp)",
        min_value=0,
        value=1250,
        step=50,
        help="Otomatis dibagi dengan angka Min. Beli (Pcs) di setiap produk.",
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
    cadangan_retur_paket = biaya_per_paket_retur * (persen_retur / 100.0)

    st.caption(
        f"Beban tetap per checkout: **Rp {biaya_proses_order:,.0f}** (proses) + "
        f"**Rp {cadangan_retur_paket:,.0f}** (cadangan retur). "
        "Keduanya otomatis dibagi **Min. Beli (Pcs)**."
    )

    st.divider()
    st.markdown(
        "<h3 style='color:#1D4ED8; margin-top:0;'>Pembulatan Harga Jual</h3>",
        unsafe_allow_html=True,
    )
    mode_bulat = st.selectbox(
        "Format Pembulatan (Selalu dibulatkan ke atas agar tidak kurang untung):",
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
    ["1. Kalkulator Satuan, Kompetitor & Min. Beli", "2. Hitung Massal + Upload File Kompetitor"]
)

# =========================================================
# TAB 1: KALKULATOR SATUAN, KOMPETITOR & MIN. BELI
# =========================================================
with tab1:
    st.markdown(
        '<div class="section-title">1. Input Modal (HPP), Harga Kompetitor, Min. Beli & Target Untung</div>',
        unsafe_allow_html=True,
    )

    in1, in2, in3 = st.columns([1.1, 1.1, 0.9])
    with in1:
        hpp_satuan = st.number_input(
            "HPP / Modal per Pcs (Rp)",
            min_value=0,
            value=5000,
            step=500,
        )
    with in2:
        harga_komp_satuan = st.number_input(
            "Harga Kompetitor di Shopee (Rp)",
            min_value=0,
            value=10500,
            step=500,
            help="Isi harga jual rata-rata / terlaris kompetitor untuk barang yang sama. Isi 0 jika belum cek pasar.",
        )
    with in3:
        min_beli_satuan = st.number_input(
            "Min. Beli (Pcs)",
            min_value=1,
            max_value=100,
            value=2,
            step=1,
            help="Minimal qty checkout pembeli. Biaya proses Rp 1.250 otomatis dibagi angka ini.",
        )

    in4, in5, in6 = st.columns([1.1, 1.1, 0.9])
    with in4:
        mode_target = st.radio(
            "Target untung pakai:",
            ["Nominal Rupiah (Rp)", "Margin Bersih (%)"],
            horizontal=True,
        )
    with in5:
        if mode_target == "Nominal Rupiah (Rp)":
            nilai_target = st.number_input(
                "Target Untung / Pcs (Rp)",
                min_value=0,
                value=2000,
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
    with in6:
        diskon_coret = st.number_input(
            "Diskon Coret (%)",
            min_value=0.0,
            max_value=90.0,
            value=0.0,
            step=5.0,
            help="Isi misal 30 jika ingin pasang diskon 30% di etalase Shopee.",
        )

    res = hitung_rincian_harga(
        hpp=hpp_satuan,
        biaya_packing=biaya_packing,
        biaya_proses_order=biaya_proses_order,
        cadangan_retur_paket=cadangan_retur_paket,
        min_beli=min_beli_satuan,
        p_admin=persen_admin,
        p_gox=persen_gox,
        p_pajak=persen_pajak,
        p_aff=persen_affiliate,
        p_iklan=persen_iklan,
        p_voucher=persen_voucher,
        mode_target=mode_target,
        nilai_target=nilai_target,
        mode_bulat=mode_bulat,
        persen_diskon_coret=diskon_coret,
    )

    ma = hitung_harga_masuk_akal(
        harga_komp=harga_komp_satuan,
        res_target=res,
        hpp=hpp_satuan,
        biaya_packing=biaya_packing,
        biaya_proses_order=biaya_proses_order,
        cadangan_retur_paket=cadangan_retur_paket,
        min_beli=min_beli_satuan,
        p_admin=persen_admin,
        p_gox=persen_gox,
        p_pajak=persen_pajak,
        p_aff=persen_affiliate,
        p_iklan=persen_iklan,
        p_voucher=persen_voucher,
        mode_bulat=mode_bulat,
    )

    if res["error"]:
        st.error(res["error"])
    else:
        st.markdown(
            f'<div class="section-title">2. Hasil Rekomendasi Harga & Analisa Kompetitor (Min. Beli {min_beli_satuan} Pcs)</div>',
            unsafe_allow_html=True,
        )

        warna_map = {
            "profit": ("kpi-profit", "badge-green"),
            "primary": ("kpi-primary", "badge-blue"),
            "warn": ("kpi-warn", "badge-amber"),
            "loss": ("kpi-loss", "badge-red"),
        }
        ma_card_cls, ma_badge_cls = warna_map[ma["warna"]]

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            st.markdown(
                f"""
                <div class="kpi-card kpi-warn">
                    <div class="kpi-label">Harga BEP / Pcs (Anti Rugi)</div>
                    <div class="kpi-value">Rp {res['harga_bep']:,.0f}</div>
                    <div class="kpi-sub">Beban proses: Rp {biaya_proses_order:,.0f} ÷ {min_beli_satuan} = <b>Rp {res['biaya_proses_pcs']:,.0f}/pcs</b></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k2:
            sub_coret = (
                f"Coret Rp {res['harga_coret']:,.0f} (diskon {diskon_coret:.0f}%)"
                if diskon_coret > 0
                else f"Profit target: Rp {res['profit_bersih']:,.0f}/pcs ({res['margin_persen']:.1f}%)"
            )
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">Harga Sesuai Target Untung</div>
                    <div class="kpi-value">Rp {res['harga_jual']:,.0f}</div>
                    <div class="kpi-sub">{sub_coret}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k3:
            st.markdown(
                f"""
                <div class="kpi-card {ma_card_cls}">
                    <div class="kpi-label">Harga Jual Masuk Akal (vs Kompetitor)</div>
                    <div class="kpi-value">Rp {ma['harga_masuk_akal']:,.0f}</div>
                    <span class="kpi-badge {ma_badge_cls}">{ma['status_singkat']}</span>
                    <div class="kpi-sub">Profit: <b>Rp {ma['profit_ma']:,.0f}/pcs</b> (Margin {ma['margin_ma']:.1f}%)</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k4:
            komp_txt = f"Rp {harga_komp_satuan:,.0f}" if harga_komp_satuan > 0 else "Belum diisi"
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">Batas Max Iklan (Break-Even ACOS)</div>
                    <div class="kpi-value">{res['max_acos']:.1f}%</div>
                    <div class="kpi-sub">Kompetitor: <b>{komp_txt}</b> • Lewat Max ACOS = rugi.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Box saran strategis langsung terbaca
        if ma["warna"] == "profit":
            st.success(f"**Strategi Harga:** {ma['saran']}")
        elif ma["warna"] == "warn":
            st.warning(f"**Strategi Harga:** {ma['saran']}")
        elif ma["warna"] == "loss":
            st.error(f"**Peringatan Perang Harga:** {ma['saran']}")
        else:
            st.info(ma["saran"])

        # --- BEDAH BIAYA & SIMULASI PERBANDINGAN MIN. BELI ---
        col_bedah, col_min = st.columns([1.05, 1.15])
        with col_bedah:
            st.markdown(
                '<div class="section-title">3. Bedah Biaya per 1 Pcs (di Harga Target)</div>',
                unsafe_allow_html=True,
            )
            hj = res["harga_jual"] if res["harga_jual"] > 0 else 1.0
            rincian_rows = [
                ("Harga Jual ke Pembeli", 100.0, res["harga_jual"]),
                ("(-) HPP / Modal Produk", hpp_satuan / hj * 100, -hpp_satuan),
                ("(-) Biaya Packing", biaya_packing / hj * 100, -biaya_packing),
                (
                    f"(-) Biaya Proses (Rp {biaya_proses_order:,.0f} ÷ {min_beli_satuan} pcs)",
                    res["biaya_proses_pcs"] / hj * 100,
                    -res["biaya_proses_pcs"],
                ),
                (
                    f"(-) Cadangan Retur (÷ {min_beli_satuan} pcs)",
                    res["cadangan_retur_pcs"] / hj * 100,
                    -res["cadangan_retur_pcs"],
                ),
                ("(-) Biaya Admin Shopee", persen_admin, -res["rp_admin"]),
                ("(-) Biaya GOX / Gratis Ongkir Xtra", persen_gox, -res["rp_gox"]),
                ("(-) Pajak Shopee / PPh 22", persen_pajak, -res["rp_pajak"]),
                ("(-) Komisi Affiliate", persen_affiliate, -res["rp_aff"]),
                ("(-) Budget Iklan / ACOS", persen_iklan, -res["rp_iklan"]),
                ("(-) Voucher Toko", persen_voucher, -res["rp_voucher"]),
                ("(=) SISA PROFIT BERSIH / PCS", res["margin_persen"], res["profit_bersih"]),
            ]
            df_rincian = pd.DataFrame(
                rincian_rows, columns=["Komponen", "% Harga", "Nominal (Rp)"]
            )
            st.dataframe(
                df_rincian.style.format(
                    {"% Harga": "{:.2f}%", "Nominal (Rp)": "Rp {:,.0f}"}
                ),
                use_container_width=True,
                hide_index=True,
            )

        with col_min:
            st.markdown(
                '<div class="section-title">Simulasi Beda Min. Beli (Biar Gak Berat di Rp 1.250)</div>',
                unsafe_allow_html=True,
            )
            sim_min_rows = []
            for q_min in [1, 2, 3, 4, 5, 6, 10]:
                s_m = hitung_rincian_harga(
                    hpp=hpp_satuan,
                    biaya_packing=biaya_packing,
                    biaya_proses_order=biaya_proses_order,
                    cadangan_retur_paket=cadangan_retur_paket,
                    min_beli=q_min,
                    p_admin=persen_admin,
                    p_gox=persen_gox,
                    p_pajak=persen_pajak,
                    p_aff=persen_affiliate,
                    p_iklan=persen_iklan,
                    p_voucher=persen_voucher,
                    mode_target=mode_target,
                    nilai_target=nilai_target,
                    mode_bulat=mode_bulat,
                )
                if not s_m["error"]:
                    ket_komp = "-"
                    if harga_komp_satuan > 0:
                        if s_m["harga_jual"] <= harga_komp_satuan:
                            ket_komp = "Menang dr Kompetitor"
                        elif s_m["harga_bep"] <= harga_komp_satuan:
                            ket_komp = "Masuk (Kompromi)"
                        else:
                            ket_komp = "Masih di atas pasar"
                    sim_min_rows.append(
                        {
                            "Min. Beli": f"{q_min} pcs",
                            "Beban 1.250/pcs": s_m["biaya_proses_pcs"],
                            "BEP / pcs": s_m["harga_bep"],
                            "Harga Jual / pcs": s_m["harga_jual"],
                            "vs Kompetitor": ket_komp,
                        }
                    )
            st.dataframe(
                pd.DataFrame(sim_min_rows).style.format(
                    {
                        "Beban 1.250/pcs": "Rp {:,.0f}",
                        "BEP / pcs": "Rp {:,.0f}",
                        "Harga Jual / pcs": "Rp {:,.0f}",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

    # --- SIMULASI CEK HARGA JUAL SENDIRI + AUTO REKOMENDASI MIN. BELI ---
    st.divider()
    st.markdown(
        '<div class="section-title">4. Cek Harga Sendiri: "Kalau gw jual Rp X, wajib Min. Beli berapa pcs biar gak rugi?"</div>',
        unsafe_allow_html=True,
    )
    default_uji = (
        int(harga_komp_satuan)
        if harga_komp_satuan > 0
        else (int(res["harga_jual"]) if not res["error"] else int(hpp_satuan * 1.5))
    )
    s1, s2, s3 = st.columns([1.1, 1.45, 1.45])
    with s1:
        harga_uji = st.number_input(
            "Harga Jual yang Mau Dicek (Rp / pcs):",
            min_value=0,
            value=default_uji,
            step=500,
        )

    prof_uji, marg_uji, acos_uji, pot_uji, min_beli_bep, kontrib_pcs = simulasi_harga_manual(
        harga_uji=harga_uji,
        hpp=hpp_satuan,
        biaya_packing=biaya_packing,
        biaya_proses_order=biaya_proses_order,
        cadangan_retur_paket=cadangan_retur_paket,
        min_beli=min_beli_satuan,
        p_admin=persen_admin,
        p_gox=persen_gox,
        p_pajak=persen_pajak,
        p_aff=persen_affiliate,
        p_iklan=persen_iklan,
        p_voucher=persen_voucher,
    )

    min_beli_target = None
    if mode_target == "Nominal Rupiah (Rp)" and nilai_target > 0:
        sisa_setelah_target = kontrib_pcs - nilai_target
        if sisa_setelah_target > 0:
            min_beli_target = max(
                1,
                math.ceil((biaya_proses_order + cadangan_retur_paket) / sisa_setelah_target),
            )

    with s2:
        uji_cls = "kpi-profit" if prof_uji >= 0 else "kpi-loss"
        uji_badge = "badge-green" if prof_uji >= 0 else "badge-red"
        uji_lbl = "UNTUNG" if prof_uji >= 0 else "RUGI / BONCOS"
        st.markdown(
            f"""
            <div class="kpi-card {uji_cls}">
                <div class="kpi-label">Hasil di Harga Rp {harga_uji:,.0f} (Min. Beli {min_beli_satuan} pcs) — {uji_lbl}</div>
                <div class="kpi-value">Rp {prof_uji:,.0f} / pcs</div>
                <span class="kpi-badge {uji_badge}">Margin {marg_uji:.1f}% • Rp {(prof_uji * min_beli_satuan):,.0f}/order</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with s3:
        if min_beli_bep is None:
            st.markdown(
                f"""
                <div class="kpi-card kpi-loss">
                    <div class="kpi-label">Rekomendasi Min. Beli di Harga Rp {harga_uji:,.0f}</div>
                    <div class="kpi-value">TIDAK BISA UNTUNG</div>
                    <div class="kpi-sub">Harga jual sudah di bawah modal + potongan %. Naikkan harga dulu!</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            info_tgt = (
                f" • Biar untung Rp {nilai_target:,.0f}/pcs: Min. **{min_beli_target} pcs**"
                if min_beli_target is not None
                else ""
            )
            st.markdown(
                f"""
                <div class="kpi-card kpi-primary">
                    <div class="kpi-label">Wajib Pasang Min. Beli (Anti Rugi di Rp {harga_uji:,.0f})</div>
                    <div class="kpi-value">Minimal {min_beli_bep} Pcs</div>
                    <div class="kpi-sub">Max ACOS: {acos_uji:.1f}%{info_tgt}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    cek_qty_rows = []
    for q_uji in [1, 2, 3, 4, 5, 6, 10]:
        p_u, m_u, _, _, _, _ = simulasi_harga_manual(
            harga_uji=harga_uji,
            hpp=hpp_satuan,
            biaya_packing=biaya_packing,
            biaya_proses_order=biaya_proses_order,
            cadangan_retur_paket=cadangan_retur_paket,
            min_beli=q_uji,
            p_admin=persen_admin,
            p_gox=persen_gox,
            p_pajak=persen_pajak,
            p_aff=persen_affiliate,
            p_iklan=persen_iklan,
            p_voucher=persen_voucher,
        )
        cek_qty_rows.append(
            {
                "Jika Pembeli Beli": f"{q_uji} pcs",
                "Total Belanja": harga_uji * q_uji,
                "Beban 1.250 / pcs": biaya_proses_order / q_uji,
                "Profit / Pcs (Rp)": p_u,
                "Total Profit / Order (Rp)": p_u * q_uji,
                "Margin (%)": m_u,
                "Status": "AMAN (UNTUNG)" if p_u >= 0 else "RUGI",
            }
        )
    st.dataframe(
        pd.DataFrame(cek_qty_rows)
        .style.format(
            {
                "Total Belanja": "Rp {:,.0f}",
                "Beban 1.250 / pcs": "Rp {:,.0f}",
                "Profit / Pcs (Rp)": "Rp {:,.0f}",
                "Total Profit / Order (Rp)": "Rp {:,.0f}",
                "Margin (%)": "{:.1f}%",
            }
        )
        .apply(warna_profit, subset=["Profit / Pcs (Rp)", "Total Profit / Order (Rp)", "Margin (%)"]),
        use_container_width=True,
        hide_index=True,
    )

# =========================================================
# TAB 2: HITUNG MASSAL + UPLOAD FILE HARGA KOMPETITOR
# =========================================================
with tab2:
    st.markdown(
        '<div class="section-title">Hitung Harga Jual Massal + Bandingkan Harga Kompetitor</div>',
        unsafe_allow_html=True,
    )
    st.info(
        "Upload **Master HPP** di kotak #1, lalu upload **File Harga Kompetitor** di kotak #2 "
        "(atau langsung isi/edit kolom **Harga Kompetitor** di tabel bawah). "
        "Kalau bingung format file kompetitor, klik tombol **Download Template Harga Kompetitor (.xlsx)** di bawah."
    )

    u_m1, u_m2 = st.columns(2)
    with u_m1:
        file_massal = st.file_uploader(
            "1. Upload Master HPP (.xlsx / .csv) — Opsional",
            type=["xlsx", "csv"],
            help="File berisi minimal kolom Nama Produk dan HPP / Pcs (Rp). Boleh sekalian punya kolom Harga Kompetitor.",
        )
    with u_m2:
        file_komp = st.file_uploader(
            "2. Upload File Harga Kompetitor (.xlsx / .csv) — Opsional",
            type=["xlsx", "csv"],
            help="File berisi kolom Nama Produk (+ Variasi opsional) dan Harga Kompetitor. Boleh isi beberapa toko kompetitor untuk produk yang sama.",
        )

    b1, b2, b3, b4 = st.columns([0.9, 1.15, 0.95, 0.95])
    with b1:
        default_min_beli_massal = st.number_input(
            "Default Min. Beli (Pcs):",
            min_value=1,
            max_value=100,
            value=1,
            step=1,
            key="min_beli_massal",
        )
    with b2:
        mode_target_massal = st.radio(
            "Target Untung Massal:",
            ["Nominal Rupiah (Rp)", "Margin Bersih (%)"],
            horizontal=True,
            key="mode_massal",
        )
    with b3:
        if mode_target_massal == "Nominal Rupiah (Rp)":
            default_target_massal = st.number_input(
                "Default Untung / Pcs (Rp):",
                min_value=0,
                value=3000,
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
    with b4:
        diskon_coret_massal = st.number_input(
            "Diskon Coret Massal (%):",
            min_value=0.0,
            max_value=90.0,
            value=0.0,
            step=5.0,
            key="coret_massal",
        )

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
            col_m = cari_kolom(df_in.columns, ["Min. Beli (Pcs)", "Min. Beli", "Min Beli", "Minimal Beli"])
            col_k = cari_kolom(
                df_in.columns,
                ["Harga Kompetitor (Rp)", "Harga Kompetitor", "Kompetitor", "Harga Pasar"],
            )

            if not col_p or not col_h:
                st.error("File #1 harus punya minimal kolom 'Nama Produk' dan 'HPP / Pcs (Rp)'.")
                st.stop()

            pakai_iklan_file = False
            if col_i:
                pakai_iklan_file = st.checkbox(
                    "Gunakan kolom 'Iklan (%)' dari file (jika tidak dicentang, pakai setting sidebar)",
                    value=False,
                )
            pakai_aff_file = False
            if col_a:
                pakai_aff_file = st.checkbox(
                    "Gunakan kolom 'Affiliate (%)' dari file (jika tidak dicentang, pakai setting sidebar)",
                    value=False,
                )

            min_beli_col = (
                parse_rupiah(df_in[col_m]).clip(lower=1).astype(int)
                if col_m
                else int(default_min_beli_massal)
            )
            komp_awal = parse_rupiah(df_in[col_k]) if col_k else 0.0

            df_base = pd.DataFrame(
                {
                    "Nama Produk": df_in[col_p].fillna("").astype(str).str.strip(),
                    "Variasi": (
                        df_in[col_v].fillna("-").astype(str).str.strip() if col_v else "-"
                    ),
                    "HPP / Pcs (Rp)": parse_rupiah(df_in[col_h]),
                    "Harga Kompetitor (Rp)": komp_awal,
                    "Min. Beli (Pcs)": min_beli_col,
                    "Iklan (%)": (
                        parse_rupiah(df_in[col_i]) if (col_i and pakai_iklan_file) else float(persen_iklan)
                    ),
                    "Affiliate (%)": (
                        parse_rupiah(df_in[col_a]) if (col_a and pakai_aff_file) else float(persen_affiliate)
                    ),
                    "Target Untung": float(default_target_massal),
                }
            )
        except Exception as e:
            st.error(f"Gagal membaca file #1: {e}")
            st.stop()
    else:
        df_base = pd.DataFrame(
            [
                {
                    "Nama Produk": "Sendok Takar / Barang Murah",
                    "Variasi": "Satuan",
                    "HPP / Pcs (Rp)": 2500.0,
                    "Harga Kompetitor (Rp)": 4500.0,
                    "Min. Beli (Pcs)": 3,
                    "Iklan (%)": float(persen_iklan),
                    "Affiliate (%)": float(persen_affiliate),
                    "Target Untung": float(default_target_massal),
                },
                {
                    "Nama Produk": "Legging Anak",
                    "Variasi": "S - M",
                    "HPP / Pcs (Rp)": 7000.0,
                    "Harga Kompetitor (Rp)": 13500.0,
                    "Min. Beli (Pcs)": 2,
                    "Iklan (%)": float(persen_iklan),
                    "Affiliate (%)": float(persen_affiliate),
                    "Target Untung": float(default_target_massal),
                },
                {
                    "Nama Produk": "Legging Dewasa Rayon",
                    "Variasi": "Jumbo",
                    "HPP / Pcs (Rp)": 15000.0,
                    "Harga Kompetitor (Rp)": 29000.0,
                    "Min. Beli (Pcs)": 1,
                    "Iklan (%)": float(persen_iklan),
                    "Affiliate (%)": float(persen_affiliate),
                    "Target Untung": float(default_target_massal),
                },
            ]
        )

    # --- BACA & COCOKKAN FILE HARGA KOMPETITOR (JIKA DI-UPLOAD DI KOTAK #2) ---
    mode_agregasi_komp = "Rata-rata Kompetitor"
    if file_komp is not None:
        try:
            df_k = (
                pd.read_csv(file_komp, dtype=str)
                if file_komp.name.lower().endswith(".csv")
                else pd.read_excel(file_komp, dtype=str)
            )
            df_k.columns = [str(c).strip() for c in df_k.columns]
            k_cols = list(df_k.columns)

            def_kp = cari_kolom(k_cols, ["Nama Produk", "Produk", "Product Name", "Title", "Judul"])
            def_kv = cari_kolom(k_cols, ["Variasi", "Nama Variasi", "Variation"])
            def_kh = cari_kolom(
                k_cols,
                [
                    "Harga Kompetitor (Rp)",
                    "Harga Kompetitor",
                    "Harga Pasar",
                    "Harga Jual",
                    "Harga",
                    "Price",
                ],
            )

            if not def_kp or not def_kh:
                st.error(
                    "File Harga Kompetitor harus punya kolom 'Nama Produk' dan 'Harga Kompetitor' (atau 'Harga')."
                )
                st.write("Kolom yang terbaca di file kompetitor:", k_cols)
            else:
                mode_agregasi_komp = st.radio(
                    "Jika 1 produk punya beberapa baris harga kompetitor di file, pakai:",
                    ["Rata-rata Kompetitor", "Harga Termurah Kompetitor", "Harga Tertinggi Kompetitor"],
                    horizontal=True,
                )
                with st.expander("Sesuaikan Kolom File Harga Kompetitor (Opsional)"):
                    kc1, kc2, kc3 = st.columns(3)
                    kol_kp = kc1.selectbox("Kolom Nama Produk:", k_cols, index=k_cols.index(def_kp))
                    kol_kv = (
                        kc2.selectbox("Kolom Variasi:", k_cols, index=k_cols.index(def_kv))
                        if def_kv
                        else None
                    )
                    kol_kh = kc3.selectbox("Kolom Harga Kompetitor:", k_cols, index=k_cols.index(def_kh))

                df_k["_p"] = df_k[kol_kp].fillna("").astype(str).map(norm_text)
                df_k["_h"] = parse_rupiah(df_k[kol_kh])
                df_k = df_k[(df_k["_p"] != "") & (df_k["_h"] > 0)].copy()

                agg_func = (
                    "min"
                    if "Termurah" in mode_agregasi_komp
                    else ("max" if "Tertinggi" in mode_agregasi_komp else "mean")
                )

                map_k_p = df_k.groupby("_p")["_h"].agg(agg_func).to_dict()
                map_k_pv = {}
                if kol_kv:
                    df_k["_v"] = (
                        df_k[kol_kv]
                        .fillna("-")
                        .astype(str)
                        .map(norm_text)
                        .replace({"": "-", "nan": "-", "none": "-"})
                    )
                    map_k_pv = df_k.groupby(["_p", "_v"])["_h"].agg(agg_func).to_dict()

                komp_matched = []
                jml_cocok = 0
                for i in range(len(df_base)):
                    p_key = norm_text(df_base.loc[i, "Nama Produk"])
                    v_key = norm_text(df_base.loc[i, "Variasi"])
                    val = None
                    if (p_key, v_key) in map_k_pv:
                        val = map_k_pv[(p_key, v_key)]
                    elif p_key in map_k_p:
                        val = map_k_p[p_key]
                    else:
                        # Cek awalan nama produk jika sedikit beda di akhir
                        for kp_exist, kh_exist in map_k_p.items():
                            if len(kp_exist) >= 12 and len(p_key) >= 12:
                                if kp_exist.startswith(p_key[:20]) or p_key.startswith(kp_exist[:20]):
                                    val = kh_exist
                                    break
                    if val is not None and val > 0:
                        komp_matched.append(round(val, 0))
                        jml_cocok += 1
                    else:
                        komp_matched.append(float(df_base.loc[i, "Harga Kompetitor (Rp)"]))

                df_base["Harga Kompetitor (Rp)"] = komp_matched
                st.success(
                    f"File Harga Kompetitor terbaca ({mode_agregasi_komp})! "
                    f"**{jml_cocok} dari {len(df_base)} baris produk** otomatis terisi."
                )
        except Exception as e:
            st.error(f"Gagal membaca file Harga Kompetitor: {e}")

    # Tombol download Template Harga Kompetitor langsung dari daftar produk yang ada
    buf_tpl_komp = io.BytesIO()
    df_tpl_komp = df_base[["Nama Produk", "Variasi", "Harga Kompetitor (Rp)"]].copy()
    with pd.ExcelWriter(buf_tpl_komp, engine="openpyxl") as writer:
        df_tpl_komp.to_excel(writer, index=False, sheet_name="Harga_Kompetitor")
    st.download_button(
        "Download Template Harga Kompetitor (.xlsx) — Tinggal isi harga pasar di Excel lalu upload ke kotak #2",
        data=buf_tpl_komp.getvalue(),
        file_name="template_harga_kompetitor.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

    label_target_col = (
        "Target Untung (Rp)"
        if mode_target_massal == "Nominal Rupiah (Rp)"
        else "Target Margin (%)"
    )
    df_base = df_base.rename(columns={"Target Untung": label_target_col})

    massal_key = (
        f"massal_{file_massal.name if file_massal else 'sample'}"
        f"_{file_komp.name if file_komp else 'nokomp'}_{mode_agregasi_komp}"
        f"_{default_min_beli_massal}_{mode_target_massal}_{default_target_massal}"
        f"_{persen_iklan}_{persen_affiliate}"
    )
    edited_massal = st.data_editor(
        df_base,
        key=massal_key,
        num_rows="dynamic",
        column_config={
            "HPP / Pcs (Rp)": st.column_config.NumberColumn(min_value=0, step=500, format="Rp %d"),
            "Harga Kompetitor (Rp)": st.column_config.NumberColumn(min_value=0, step=500, format="Rp %d"),
            "Min. Beli (Pcs)": st.column_config.NumberColumn(min_value=1, max_value=100, step=1, format="%d pcs"),
            "Iklan (%)": st.column_config.NumberColumn(min_value=0.0, max_value=80.0, step=0.5, format="%.1f%%"),
            "Affiliate (%)": st.column_config.NumberColumn(min_value=0.0, max_value=50.0, step=0.5, format="%.1f%%"),
            label_target_col: st.column_config.NumberColumn(
                min_value=0.0,
                step=500 if mode_target_massal == "Nominal Rupiah (Rp)" else 1.0,
                format="Rp %d" if mode_target_massal == "Nominal Rupiah (Rp)" else "%.1f%%",
            ),
        },
        use_container_width=True,
        hide_index=True,
    )

    hasil_list = []
    for _, row in edited_massal.iterrows():
        hpp_r = float(row["HPP / Pcs (Rp)"]) if pd.notna(row["HPP / Pcs (Rp)"]) else 0.0
        komp_r = float(row["Harga Kompetitor (Rp)"]) if pd.notna(row["Harga Kompetitor (Rp)"]) else 0.0
        min_r = max(1, int(row["Min. Beli (Pcs)"])) if pd.notna(row["Min. Beli (Pcs)"]) else 1
        ikl_r = float(row["Iklan (%)"]) if pd.notna(row["Iklan (%)"]) else 0.0
        aff_r = float(row["Affiliate (%)"]) if pd.notna(row["Affiliate (%)"]) else 0.0
        tgt_r = float(row[label_target_col]) if pd.notna(row[label_target_col]) else 0.0

        r_calc = hitung_rincian_harga(
            hpp=hpp_r,
            biaya_packing=biaya_packing,
            biaya_proses_order=biaya_proses_order,
            cadangan_retur_paket=cadangan_retur_paket,
            min_beli=min_r,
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
        ma_r = hitung_harga_masuk_akal(
            harga_komp=komp_r,
            res_target=r_calc,
            hpp=hpp_r,
            biaya_packing=biaya_packing,
            biaya_proses_order=biaya_proses_order,
            cadangan_retur_paket=cadangan_retur_paket,
            min_beli=min_r,
            p_admin=persen_admin,
            p_gox=persen_gox,
            p_pajak=persen_pajak,
            p_aff=aff_r,
            p_iklan=ikl_r,
            p_voucher=persen_voucher,
            mode_bulat=mode_bulat,
        )

        if r_calc["error"]:
            hasil_list.append(
                {
                    "Nama Produk": row["Nama Produk"],
                    "Variasi": row["Variasi"],
                    "HPP (Rp)": hpp_r,
                    "Min. Beli": min_r,
                    "Harga Kompetitor": komp_r,
                    "Harga BEP / Pcs": 0.0,
                    "Harga Target": 0.0,
                    "Harga Masuk Akal": 0.0,
                    "Profit (Masuk Akal)": -1.0,
                    "Margin (%)": 0.0,
                    "Harga Coret": 0.0,
                    "Analisa Pasar": "Persen biaya+margin >= 100%",
                }
            )
        else:
            h_coret_ma = (
                bulatkan_harga(
                    ma_r["harga_masuk_akal"] / (1.0 - diskon_coret_massal / 100.0),
                    mode_bulat,
                )
                if 0 < diskon_coret_massal < 99
                else ma_r["harga_masuk_akal"]
            )
            hasil_list.append(
                {
                    "Nama Produk": row["Nama Produk"],
                    "Variasi": row["Variasi"],
                    "HPP (Rp)": hpp_r,
                    "Min. Beli": min_r,
                    "Harga Kompetitor": komp_r,
                    "Harga BEP / Pcs": r_calc["harga_bep"],
                    "Harga Target": r_calc["harga_jual"],
                    "Harga Masuk Akal": ma_r["harga_masuk_akal"],
                    "Profit (Masuk Akal)": ma_r["profit_ma"],
                    "Margin (%)": ma_r["margin_ma"],
                    "Harga Coret": h_coret_ma,
                    "Analisa Pasar": ma_r["status_singkat"],
                }
            )

    df_hasil_massal = pd.DataFrame(hasil_list)

    st.markdown(
        '<div class="section-title">Hasil Rekomendasi Harga Jual Masuk Akal (Massal)</div>',
        unsafe_allow_html=True,
    )
    st.dataframe(
        df_hasil_massal.style.format(
            {
                "HPP (Rp)": "Rp {:,.0f}",
                "Min. Beli": "{:d} pcs",
                "Harga Kompetitor": "Rp {:,.0f}",
                "Harga BEP / Pcs": "Rp {:,.0f}",
                "Harga Target": "Rp {:,.0f}",
                "Harga Masuk Akal": "Rp {:,.0f}",
                "Profit (Masuk Akal)": "Rp {:,.0f}",
                "Margin (%)": "{:.1f}%",
                "Harga Coret": "Rp {:,.0f}",
            }
        ).apply(warna_profit, subset=["Profit (Masuk Akal)", "Margin (%)"]),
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
