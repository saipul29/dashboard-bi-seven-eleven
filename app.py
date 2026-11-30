import streamlit as st
import pandas as pd
import plotly.express as px

# 1. Pengaturan Halaman
st.set_page_config(
    page_title="Dashboard Penjualan Seven Eleven",
    page_icon="🍬",
    layout="wide"
)

# 2. Gaya Lucu & Cerah (Pastel)
st.markdown("""
<style>
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 2px solid #FFD6E5;
        border-radius: 18px;
        padding: 16px 20px;
        box-shadow: 0 4px 10px rgba(255, 122, 162, 0.12);
    }
    div[data-testid="stMetricLabel"] {
        font-weight: 600;
        color: #7A5C6E;
    }
    div[data-testid="stMetricValue"] {
        color: #E05780;
        font-weight: 700;
    }
    .kotak-ringkasan {
        background-color: #FFF0F6;
        border: 2px dashed #FF9EBB;
        border-radius: 18px;
        padding: 18px 22px;
        color: #4A3B47;
        margin-top: 10px;
    }
</style>
""", unsafe_allow_html=True)

# Format angka biar gampang dibaca
def format_angka(nilai):
    if pd.isna(nilai):
        return "-"
    if abs(nilai) >= 1_000_000_000:
        return f"${nilai / 1_000_000_000:,.2f} Miliar"
    elif abs(nilai) >= 1_000_000:
        return f"${nilai / 1_000_000:,.2f} Juta"
    elif abs(nilai) >= 1_000:
        return f"${nilai / 1_000:,.1f} Ribu"
    return f"${nilai:,.0f}"

# 3. Load & Gabungkan Data (Star Schema)
@st.cache_data
def load_data():
    df_sales = pd.read_csv('seven_eleven_sales.csv')
    df_gerai = pd.read_excel('master_gerai.xlsx')
    df_sales['Date'] = pd.to_datetime(df_sales['Date'], format='%d-%m-%Y')
    
    # Tambah kolom bulan untuk grafik musiman
    nama_bulan = {
        1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'Mei', 6: 'Jun',
        7: 'Jul', 8: 'Agt', 9: 'Sep', 10: 'Okt', 11: 'Nov', 12: 'Des'
    }
    df_sales['Bulan_Angka'] = df_sales['Date'].dt.month
    df_sales['Bulan'] = df_sales['Bulan_Angka'].map(nama_bulan)
    
    df = pd.merge(df_sales, df_gerai, left_on='Store', right_on='store_id', how='left')
    return df

df = load_data()

# 4. Sidebar Filter
st.sidebar.title("Atur Tampilan")
st.sidebar.caption("Saring data sesuai kebutuhan analisis:")

pilihan_toko = st.sidebar.multiselect(
    "Jenis Toko:",
    options=sorted(df['store_type'].unique()),
    default=sorted(df['store_type'].unique())
)

daftar_kota = ["Semua Kota"] + sorted(df['city'].unique().tolist())
pilihan_kota = st.sidebar.selectbox("Pilih Kota:", options=daftar_kota)

tgl_awal = df['Date'].min().to_pydatetime()
tgl_akhir = df['Date'].max().to_pydatetime()

rentang_tgl = st.sidebar.date_input(
    "Rentang Tanggal:",
    value=[tgl_awal, tgl_akhir],
    min_value=tgl_awal,
    max_value=tgl_akhir
)

# Terapkan filter
data = df[df['store_type'].isin(pilihan_toko)]
if pilihan_kota != "Semua Kota":
    data = data[data['city'] == pilihan_kota]
if len(rentang_tgl) == 2:
    mulai, selesai = pd.to_datetime(rentang_tgl[0]), pd.to_datetime(rentang_tgl[1])
    data = data[(data['Date'] >= mulai) & (data['Date'] <= selesai)]

if data.empty:
    st.warning("Datanya kosong nih! Coba ubah pilihan filter di menu sebelah kiri ya 🎀")
    st.stop()

# 5. Judul & KPI Utama
st.title("Dashboard Penjualan Seven Eleven")
st.markdown("Pantau penjualan tiap cabang, bulan paling ramai, efek hari libur, sampai pengaruh kondisi luar.")

total_jualan = data['Weekly_Sales'].sum()
rata_mingguan = data['Weekly_Sales'].mean()
jumlah_toko = data['store_id'].nunique()

rata_libur = data[data['Holiday_Flag'] == 1]['Weekly_Sales'].mean()
rata_biasa = data[data['Holiday_Flag'] == 0]['Weekly_Sales'].mean()
if pd.notna(rata_libur) and pd.notna(rata_biasa):
    beda_libur = rata_libur - rata_biasa
    teks_libur = f"+{format_angka(beda_libur)}" if beda_libur >= 0 else format_angka(beda_libur)
else:
    teks_libur = "-"

k1, k2, k3, k4 = st.columns(4)
k1.metric("💰 Total Penjualan", format_angka(total_jualan))
k2.metric("🛍️ Rata-rata / Minggu", format_angka(rata_mingguan))
k3.metric("🏪 Jumlah Toko", f"{jumlah_toko} Toko")
k4.metric("🎉 Tambahan Saat Libur", teks_libur)

st.markdown("<br>", unsafe_allow_html=True)

warna_pastel = ["#FF8FAB", "#A0E7E5", "#FBE7C6", "#CDB4DB", "#B4F8C8"]

# 6. Baris 1: Tren Mingguan & Donut Jenis Toko
kol1, kol2 = st.columns([2, 1])

with kol1:
    st.subheader("📈 Naik-Turun Penjualan Mingguan")
    st.caption("Puncak grafik menunjukkan minggu saat penjualan sedang paling ramai.")
    tren = data.groupby('Date')['Weekly_Sales'].sum().reset_index()
    fig_tren = px.area(
        tren, x='Date', y='Weekly_Sales',
        labels={'Date': 'Waktu', 'Weekly_Sales': 'Total Penjualan ($)'},
        template="plotly_white"
    )
    fig_tren.update_traces(line_color="#FF7AA2", fillcolor="rgba(255, 122, 162, 0.2)")
    fig_tren.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#FFFFFF", font=dict(color="#4A3B47"))
    st.plotly_chart(fig_tren, use_container_width=True)

with kol2:
    st.subheader("Jenis Toko Paling Laris")
    st.caption("Persentase sumbangan omzet dari tiap tipe toko.")
    per_tipe = data.groupby('store_type')['Weekly_Sales'].sum().reset_index()
    fig_tipe = px.pie(
        per_tipe, names='store_type', values='Weekly_Sales',
        hole=0.5, color_discrete_sequence=warna_pastel
    )
    fig_tipe.update_layout(paper_bgcolor="rgba(0,0,0,0)", font=dict(color="#4A3B47"), legend_title="Jenis Toko")
    st.plotly_chart(fig_tipe, use_container_width=True)

# 7. Baris 2: Pola Bulanan (BARU) & Perbandingan Libur vs Biasa
kol3, kol4 = st.columns([2, 1])

with kol3:
    st.subheader("📅 Bulan Mana yang Paling Ramai?")
    st.caption("Rata-rata penjualan mingguan di tiap bulan (cocok untuk melihat pola musiman).")
    per_bulan = (
        data.groupby(['Bulan_Angka', 'Bulan'])['Weekly_Sales']
        .mean()
        .reset_index()
        .sort_values('Bulan_Angka')
    )
    fig_bulan = px.bar(
        per_bulan, x='Bulan', y='Weekly_Sales',
        text_auto='.2s',
        labels={'Bulan': 'Bulan', 'Weekly_Sales': 'Rata-rata Penjualan ($)'},
        template="plotly_white"
    )
    fig_bulan.update_traces(marker_color="#CDB4DB", marker_line_color="#A984C4", marker_line_width=1)
    fig_bulan.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#FFFFFF", font=dict(color="#4A3B47"))
    st.plotly_chart(fig_bulan, use_container_width=True)

with kol4:
    st.subheader("Efek Hari Libur")
    st.caption("Rata-rata penjualan hari biasa dibanding minggu libur.")
    cek_libur = data.groupby('Holiday_Flag')['Weekly_Sales'].mean().reset_index()
    cek_libur['Keterangan'] = cek_libur['Holiday_Flag'].map({0: 'Hari Biasa', 1: 'Minggu Libur'})
    fig_libur = px.bar(
        cek_libur, x='Keterangan', y='Weekly_Sales',
        color='Keterangan', text_auto='.2s',
        labels={'Weekly_Sales': 'Rata-rata ($)', 'Keterangan': ''},
        color_discrete_map={'Hari Biasa': '#BDE0FE', 'Minggu Libur': '#FFAFCC'},
        template="plotly_white"
    )
    fig_libur.update_layout(showlegend=False, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#FFFFFF", font=dict(color="#4A3B47"))
    st.plotly_chart(fig_libur, use_container_width=True)

# 8. Baris 3: Peringkat Toko (Top vs Bottom) & Scatter Plot Interaktif (BARU)
kol5, kol6 = st.columns(2)

with kol5:
    st.subheader("🏆 Peringkat Penjualan Toko")
    mode_rank = st.radio(
        "Tampilkan:",
        ["🌟 10 Toko Paling Laris", "🔎 10 Toko Paling Sepi"],
        horizontal=True,
        label_visibility="collapsed"
    )
    urutan_naik = (mode_rank == "🔎 10 Toko Paling Sepi")
    rank_toko = (
        data.groupby('store_name')['Weekly_Sales']
        .sum()
        .reset_index()
        .sort_values(by='Weekly_Sales', ascending=urutan_naik)
        .head(10)
    )
    warna_bar = "#FFD166" if urutan_naik else "#FF9EBB"
    fig_rank = px.bar(
        rank_toko, x='Weekly_Sales', y='store_name',
        orientation='h',
        labels={'Weekly_Sales': 'Total Penjualan ($)', 'store_name': 'Nama Toko'},
        template="plotly_white"
    )
    fig_rank.update_traces(marker_color=warna_bar)
    fig_rank.update_layout(
        yaxis={'categoryorder': 'total descending' if urutan_naik else 'total ascending'},
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#FFFFFF", font=dict(color="#4A3B47")
    )
    st.plotly_chart(fig_rank, use_container_width=True)

with kol6:
    st.subheader("Pengaruh Kondisi Luar (Scatter Plot)")
    opsi_faktor = {
        "Tingkat Pengangguran (%)": "Unemployment",
        "Harga Barang / Inflasi (CPI)": "CPI",
        "Suhu / Cuaca (°F)": "Temperature",
        "Harga BBM ($/galon)": "Fuel_Price"
    }
    label_dipilih = st.selectbox(
        "Pilih faktor yang mau dicek hubungannya dengan penjualan:",
        options=list(opsi_faktor.keys())
    )
    kolom_x = opsi_faktor[label_dipilih]

    # Hitung korelasi otomatis biar mudah dipahami
    korelasi = data[kolom_x].corr(data['Weekly_Sales'])
    if pd.isna(korelasi):
        info_korelasi = "Data tidak cukup untuk melihat pola."
    elif abs(korelasi) < 0.05:
        info_korelasi = f"Hubungannya sangat lemah (korelasi {korelasi:.2f}) — hampir tidak berpengaruh ke penjualan."
    elif korelasi < 0:
        info_korelasi = f"Hubungannya negatif ringan (korelasi {korelasi:.2f}) — saat {label_dipilih.split(' (')[0].lower()} naik, penjualan cenderung sedikit turun."
    else:
        info_korelasi = f"Hubungannya positif ringan (korelasi {korelasi:.2f}) — saat {label_dipilih.split(' (')[0].lower()} naik, penjualan cenderung sedikit naik."

    fig_scatter = px.scatter(
        data, x=kolom_x, y='Weekly_Sales',
        color='store_type',
        opacity=0.65,
        trendline="ols" if len(data) > 2 else None,
        hover_data=['store_name', 'city'],
        labels={kolom_x: label_dipilih, 'Weekly_Sales': 'Penjualan Mingguan ($)', 'store_type': 'Jenis Toko'},
        color_discrete_sequence=warna_pastel,
        template="plotly_white"
    )
    fig_scatter.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#FFFFFF", font=dict(color="#4A3B47"))
    st.plotly_chart(fig_scatter, use_container_width=True)
    st.caption(f"🔎 **Cara baca:** {info_korelasi}")

# 9. Ringkasan Singkat Otomatis
toko_juara = data.groupby('store_name')['Weekly_Sales'].sum().idxmax()
toko_sepi = data.groupby('store_name')['Weekly_Sales'].sum().idxmin()
bulan_ramai = per_bulan.loc[per_bulan['Weekly_Sales'].idxmax(), 'Bulan']
bulan_sepi = per_bulan.loc[per_bulan['Weekly_Sales'].idxmin(), 'Bulan']
tipe_juara = per_tipe.sort_values(by='Weekly_Sales', ascending=False).iloc[0]['store_type']

st.markdown(f"""
<div class="kotak-ringkasan">
    <h4>💡 Kesimpulan Singkat (Siap Masuk Makalah)</h4>
    <ul>
        <li><b>Toko Paling Laris & Paling Sepi:</b> <b>{toko_juara}</b> memimpin penjualan tertinggi, sedangkan <b>{toko_sepi}</b> berada di posisi terendah dan perlu evaluasi/promo khusus.</li>
        <li><b>Jenis Toko Unggulan:</b> Tipe toko <b>{tipe_juara}</b> menjadi penyumbang pendapatan paling besar.</li>
        <li><b>Pola Musiman:</b> Penjualan paling ramai terjadi di bulan <b>{bulan_ramai}</b> dan paling sepi di bulan <b>{bulan_sepi}</b>.</li>
        <li><b>Efek Hari Libur:</b> Rata-rata penjualan minggu libur berubah sebesar <b>{teks_libur}</b> dibanding hari biasa.</li>
    </ul>
</div>
""", unsafe_allow_html=True)

# 10. Tabel Detail Gerai & Manajer (Biar semua kolom master_gerai terpakai)
st.markdown("<br>", unsafe_allow_html=True)
with st.expander("📋 Lihat Daftar Lengkap Toko, Kota, Tahun Buka & Manajer"):
    rekap_toko = (
        data.groupby(['store_name', 'city', 'store_type', 'manager_name', 'opening_year'])['Weekly_Sales']
        .agg(['sum', 'mean'])
        .reset_index()
        .sort_values(by='sum', ascending=False)
    )
    rekap_toko.columns = ['Nama Toko', 'Kota', 'Jenis Toko', 'Manajer', 'Tahun Buka', 'Total Penjualan ($)', 'Rata-rata / Minggu ($)']
    st.dataframe(
        rekap_toko.style.format({'Total Penjualan ($)': '${:,.0f}', 'Rata-rata / Minggu ($)': '${:,.0f}'}),
        use_container_width=True,
        hide_index=True
    )