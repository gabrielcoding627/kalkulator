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
        .badge-amber { background-color: #D97706; color: #FFFFFF; }
    </style>
    <div class="blue-banner">
        <h1>Kalkulator Harga Jual Shopee Pro (Anti Rugi & Presisi)</h1>
        <p>Tentukan harga jual ideal, titik impas (BEP), batas maksimal iklan (Max ACOS), dan simulasi harga coret secara akurat.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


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
):
    biaya_tetap = hpp + biaya_packing + biaya_proses_pcs + cadangan_retur_pcs
    total_persen_biaya = p_admin + p_gox + p_pajak + p_aff + p_iklan + p_voucher
    r = total_persen_biaya / 100.0
    r_non_iklan = (p_admin + p_gox + p_pajak + p_aff + p_voucher) / 100.0

    if r >= 1.0:
        return {"error": f"Total potongan ({total_persen_biaya:.1f}%) mencapai 100% atau lebih. Tidak mungkin untung."}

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

    # Hitung rincian akurat pada harga jual final (setelah pembulatan)
    rp_admin = harga_jual * (p_admin / 100.0)
    rp_gox = harga_jual * (p_gox / 100.0)
    rp_pajak = harga_jual * (p_pajak / 100.0)
    rp_aff = harga_jual * (p_aff / 100.0)
    rp_iklan = harga_jual * (p_iklan / 100.0)
    rp_voucher = harga_jual * (p_voucher / 100.0)
    total_potongan_persen = rp_admin + rp_gox + rp_pajak + rp_aff + rp_iklan + rp_voucher
    profit_bersih = harga_jual - biaya_tetap - total_potongan_persen
    margin_persen = (profit_bersih / harga_jual * 100.0) if harga_jual > 0 else 0.0

    # Batas maksimal ACOS (biaya iklan %) sebelum profit menyentuh Rp 0
    max_acos = (
        ((harga_jual * (1.0 - r_non_iklan) - biaya_tetap) / harga_jual * 100.0)
        if harga_jual > 0
        else 0.0
    )

    # Harga coret (harga sebelum diskon etalase)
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
        "rp_voucher": rp_voucher,
        "total_potongan_persen": total_potongan_persen,
        "profit_bersih": profit_bersih,
        "margin_persen": margin_persen,
        "max_acos": max_acos,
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
):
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
    return profit, margin, max_acos, potongan_rp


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
        help="Alokasi biaya iklan dari harga jual. Jika organik (tanpa iklan), isi 0.",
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
        help="Jika 1 pembeli biasanya beli 1 pcs biarkan 1. Jika rata-rata beli 2 pcs per checkout, isi 2 agar biaya proses Rp 1.250 dibagi 2.",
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
    ["1. Kalkulator Satuan & Cek Harga", "2. Hitung Massal (Banyak Produk / Excel)"]
)

# =========================================================
# TAB 1: KALKULATOR SATUAN & SIMULASI
# =========================================================
with tab1:
    st.markdown(
        '<div class="section-title">1. Input Modal (HPP) & Target Untung</div>',
        unsafe_allow_html=True,
    )

    in1, in2, in3, in4 = st.columns([1.3, 1.2, 1.1, 1.0])
    with in1:
        hpp_satuan = st.number_input(
            "HPP / Modal Produk per Pcs (Rp)",
            min_value=0,
            value=10000,
            step=500,
        )
    with in2:
        mode_target = st.radio(
            "Mau tentukan untung pakai:",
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
    with in4:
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
        p_iklan=persen_iklan,
        p_voucher=persen_voucher,
        mode_target=mode_target,
        nilai_target=nilai_target,
        mode_bulat=mode_bulat,
        persen_diskon_coret=diskon_coret,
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
                f"Pasang harga awal Rp {res['harga_coret']:,.0f} (diskon {diskon_coret:.0f}%)"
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
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">Batas Max Iklan (Break-Even ACOS)</div>
                    <div class="kpi-value">{res['max_acos']:.1f}%</div>
                    <div class="kpi-sub">Kalau ACOS iklan lewat angka ini, langsung rugi.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # --- TABEL RINCIAN POTONGAN PER PCS ---
        st.markdown(
            '<div class="section-title">3. Rincian Bedah Biaya per 1 Pcs Terjual</div>',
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
            ("(-) Budget Iklan / ACOS", persen_iklan, -res["rp_iklan"]),
            ("(-) Voucher Toko", persen_voucher, -res["rp_voucher"]),
            ("(=) SISA PROFIT BERSIH / PCS", res["margin_persen"], res["profit_bersih"]),
        ]
        df_rincian = pd.DataFrame(
            rincian_rows, columns=["Komponen", "% dari Harga Jual", "Nominal per Pcs (Rp)"]
        )
        st.dataframe(
            df_rincian.style.format(
                {"% dari Harga Jual": "{:.2f}%", "Nominal per Pcs (Rp)": "Rp {:,.0f}"}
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

    prof_uji, marg_uji, acos_uji, pot_uji = simulasi_harga_manual(
        harga_uji=harga_uji,
        hpp=hpp_satuan,
        biaya_packing=biaya_packing,
        biaya_proses_pcs=biaya_proses_pcs,
        cadangan_retur_pcs=cadangan_retur_pcs,
        p_admin=persen_admin,
        p_gox=persen_gox,
        p_pajak=persen_pajak,
        p_aff=persen_affiliate,
        p_iklan=persen_iklan,
        p_voucher=persen_voucher,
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
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Total Potongan % + Batas Max ACOS</div>
                <div class="kpi-value">Max ACOS {acos_uji:.1f}%</div>
                <div class="kpi-sub">Total potongan persen di harga ini: Rp {pot_uji:,.0f} / pcs</div>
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
# TAB 2: HITUNG MASSAL (BANYAK PRODUK / EXCEL)
# =========================================================
with tab2:
    st.markdown(
        '<div class="section-title">Hitung Harga Jual Banyak Produk / Variasi Sekaligus</div>',
        unsafe_allow_html=True,
    )
    st.info(
        "Kamu bisa langsung upload file **Master HPP (`master_hpp_shopee.xlsx`)** dari aplikasi laporan profit, "
        "atau edit langsung daftar produk di tabel bawah ini."
    )

    b1, b2, b3 = st.columns([1.4, 1.2, 1.0])
    with b1:
        file_massal = st.file_uploader(
            "Upload Daftar HPP (.xlsx / .csv) — Opsional", type=["xlsx", "csv"]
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

    diskon_coret_massal = st.number_input(
        "Simulasi Diskon Coret Massal (%) — isi 0 jika tidak pakai:",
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

            if not col_p or not col_h:
                st.error("File harus punya minimal kolom 'Nama Produk' dan 'HPP / Pcs (Rp)'.")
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

            df_base = pd.DataFrame(
                {
                    "Nama Produk": df_in[col_p].fillna("").astype(str).str.strip(),
                    "Variasi": (
                        df_in[col_v].fillna("-").astype(str).str.strip() if col_v else "-"
                    ),
                    "HPP / Pcs (Rp)": parse_rupiah(df_in[col_h]),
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
            st.error(f"Gagal membaca file: {e}")
            st.stop()
    else:
        df_base = pd.DataFrame(
            [
                {
                    "Nama Produk": "Legging Anak",
                    "Variasi": "S - M",
                    "HPP / Pcs (Rp)": 7000.0,
                    "Iklan (%)": float(persen_iklan),
                    "Affiliate (%)": float(persen_affiliate),
                    "Target Untung": float(default_target_massal),
                },
                {
                    "Nama Produk": "Legging Dewasa Rayon",
                    "Variasi": "Standar",
                    "HPP / Pcs (Rp)": 12000.0,
                    "Iklan (%)": float(persen_iklan),
                    "Affiliate (%)": float(persen_affiliate),
                    "Target Untung": float(default_target_massal),
                },
                {
                    "Nama Produk": "Legging Dewasa Rayon",
                    "Variasi": "Jumbo",
                    "HPP / Pcs (Rp)": 15000.0,
                    "Iklan (%)": float(persen_iklan),
                    "Affiliate (%)": float(persen_affiliate),
                    "Target Untung": float(default_target_massal),
                },
            ]
        )

    label_target_col = (
        "Target Untung (Rp)"
        if mode_target_massal == "Nominal Rupiah (Rp)"
        else "Target Margin (%)"
    )
    df_base = df_base.rename(columns={"Target Untung": label_target_col})

    massal_key = (
        f"massal_{file_massal.name if file_massal else 'sample'}"
        f"_{mode_target_massal}_{default_target_massal}_{persen_iklan}_{persen_affiliate}"
    )
    edited_massal = st.data_editor(
        df_base,
        key=massal_key,
        num_rows="dynamic",
        column_config={
            "HPP / Pcs (Rp)": st.column_config.NumberColumn(min_value=0, step=500, format="Rp %d"),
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
        ikl_r = float(row["Iklan (%)"]) if pd.notna(row["Iklan (%)"]) else 0.0
        aff_r = float(row["Affiliate (%)"]) if pd.notna(row["Affiliate (%)"]) else 0.0
        tgt_r = float(row[label_target_col]) if pd.notna(row[label_target_col]) else 0.0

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

        if r_calc["error"]:
            hasil_list.append(
                {
                    "Nama Produk": row["Nama Produk"],
                    "Variasi": row["Variasi"],
                    "HPP (Rp)": hpp_r,
                    "Harga BEP (Anti Rugi)": 0.0,
                    "Rekomendasi Harga Jual": 0.0,
                    "Harga Coret": 0.0,
                    "Total Potongan (Rp)": 0.0,
                    "Profit Bersih (Rp)": -1.0,
                    "Margin (%)": 0.0,
                    "Max ACOS (%)": 0.0,
                    "Status": "Persen biaya+margin >= 100%",
                }
            )
        else:
            tot_pot = r_calc["total_potongan_persen"] + biaya_packing + biaya_proses_pcs + cadangan_retur_pcs
            hasil_list.append(
                {
                    "Nama Produk": row["Nama Produk"],
                    "Variasi": row["Variasi"],
                    "HPP (Rp)": hpp_r,
                    "Harga BEP (Anti Rugi)": r_calc["harga_bep"],
                    "Rekomendasi Harga Jual": r_calc["harga_jual"],
                    "Harga Coret": r_calc["harga_coret"],
                    "Total Potongan (Rp)": tot_pot,
                    "Profit Bersih (Rp)": r_calc["profit_bersih"],
                    "Margin (%)": r_calc["margin_persen"],
                    "Max ACOS (%)": r_calc["max_acos"],
                    "Status": "AMAN",
                }
            )

    df_hasil_massal = pd.DataFrame(hasil_list)

    st.markdown(
        '<div class="section-title">Hasil Rekomendasi Harga Jual Massal</div>',
        unsafe_allow_html=True,
    )
    st.dataframe(
        df_hasil_massal.style.format(
            {
                "HPP (Rp)": "Rp {:,.0f}",
                "Harga BEP (Anti Rugi)": "Rp {:,.0f}",
                "Rekomendasi Harga Jual": "Rp {:,.0f}",
                "Harga Coret": "Rp {:,.0f}",
                "Total Potongan (Rp)": "Rp {:,.0f}",
                "Profit Bersih (Rp)": "Rp {:,.0f}",
                "Margin (%)": "{:.1f}%",
                "Max ACOS (%)": "{:.1f}%",
            }
        ).apply(warna_profit, subset=["Profit Bersih (Rp)", "Margin (%)"]),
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
