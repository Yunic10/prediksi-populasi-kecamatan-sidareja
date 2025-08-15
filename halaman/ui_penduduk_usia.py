import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import matplotlib.pyplot as plt
from model import fetch_data, train_svm_model, predict_population

@st.cache_data
def fetch_population_data():
    """Fetch population data dari Supabase dengan caching"""
    try:
        df = fetch_data(
            table_name="penduduk_usia",
            feature_columns=["id_tahun"],
            target_columns=["kategori_usia", "laki_laki", "perempuan", "total"]
        )
        if not df.empty:
            # Pastikan kolom id_tahun ada dan bertipe int
            if 'id_tahun' in df.columns:
                df['id_tahun'] = df['id_tahun'].astype(int)
            else:
                # Jika tidak ada kolom id_tahun, buat dari index atau kolom tahun
                if 'tahun' in df.columns:
                    df['id_tahun'] = df['tahun'].astype(int)
                else:
                    # Buat tahun dummy berdasarkan index
                    df['id_tahun'] = range(2020, 2020 + len(df))
            
            return df.sort_values('id_tahun')
        else:
            st.warning("Data kosong atau tidak ditemukan!")
            return pd.DataFrame()
    except Exception as e:
        st.error(f"Gagal mengambil data: {str(e)}")
        return pd.DataFrame()

def app():
    st.title("Prediksi dan Analisis Penduduk per Kelompok Umur")
    st.markdown("---")
    
    # Load data dengan caching
    df = fetch_population_data()
    if df.empty:
        st.warning("Tidak ada data yang ditemukan!")
        st.stop()
    
    # Get unique age groups
    age_groups = df['kategori_usia'].unique() if 'kategori_usia' in df.columns else []
    
    if len(age_groups) == 0:
        st.error("Kolom 'kategori_usia' tidak ditemukan dalam data!")
        st.write("Kolom yang tersedia:", df.columns.tolist())
        st.stop()
    
    # 3. Tampilkan Prediksi Detail per Kelompok Umur
    st.subheader("Detail Prediksi per Kelompok Umur")
    
    # Age group selector
    selected_group = st.selectbox(
        "Pilih Kelompok Umur untuk Detail:",
        age_groups
    )
    
    # Show metrics for selected group
    group_pred = pred_df[pred_df['Kelompok Umur'] == selected_group]
    last_values = df[(df['id_tahun'] == last_year) & (df['kategori_usia'] == selected_group)].iloc[0]
    
    cols = st.columns(3)
    with cols[0]:
        st.markdown("**Total Penduduk**")
        for i, year in enumerate(years):
            st.metric(
                f"Prediksi {year}", 
                f"{group_pred[group_pred['Tahun'] == year]['Total'].values[0]:,.0f}",
                delta=f"{group_pred[group_pred['Tahun'] == year]['% Δ Total'].values[0]:+.1f}%"
            )
    
    with cols[1]:
        st.markdown("**Laki-laki**")
        for i, year in enumerate(years):
            st.metric(
                f"Prediksi {year}", 
                f"{group_pred[group_pred['Tahun'] == year]['Laki-laki'].values[0]:,.0f}",
                delta=f"{group_pred[group_pred['Tahun'] == year]['% Δ Laki'].values[0]:+.1f}%"
            )
    
    with cols[2]:
        st.markdown("**Perempuan**")
        for i, year in enumerate(years):
            st.metric(
                f"Prediksi {year}", 
                f"{group_pred[group_pred['Tahun'] == year]['Perempuan'].values[0]:,.0f}",
                delta=f"{group_pred[group_pred['Tahun'] == year]['% Δ Perempuan'].values[0]:+.1f}%"
            )
    # ======= ANALISIS HISTORIS =======
    st.header("Analisis Komposisi Penduduk")
    
    # 1. Distribusi Penduduk Tahun Terakhir
    st.subheader("Distribusi Penduduk Berdasarkan Kelompok Umur")
    
    last_year = df['id_tahun'].max()
    last_data = df[df['id_tahun'] == last_year]
    
    # Hitung total penduduk
    total_population = last_data['total'].sum()
    
    # Pie chart untuk distribusi kelompok umur
    fig_pie = px.pie(
        last_data,
        names='kategori_usia',
        values='total',
        title=f'Distribusi Penduduk Tahun {last_year}',
        hole=0.3,
        color_discrete_sequence=px.colors.sequential.RdBu
    )
    fig_pie.update_traces(
        textposition='inside', 
        textinfo='percent+label',
        hovertemplate="<b>%{label}</b><br>%{value:,.0f} orang (%{percent})"
    )
    
    # Bar chart untuk perbandingan gender
    fig_bar = go.Figure()
    
    fig_bar.add_trace(go.Bar(
        x=last_data['kategori_usia'],
        y=last_data['laki_laki'],
        name='Laki-laki',
        marker_color='#3498db'
    ))
    
    fig_bar.add_trace(go.Bar(
        x=last_data['kategori_usia'],
        y=last_data['perempuan'],
        name='Perempuan',
        marker_color='#e74c3c'
    ))
    
    fig_bar.update_layout(
        title=f'Komposisi Gender per Kelompok Umur ({last_year})',
        xaxis_title='Kelompok Umur',
        yaxis_title='Jumlah Penduduk',
        barmode='group'
    )
    
    # Tampilkan visualisasi
    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(fig_pie, use_container_width=True)
    with col2:
        st.plotly_chart(fig_bar, use_container_width=True)
    
    # 2. Tren Pertumbuhan per Kelompok Umur
    st.subheader("Tren Pertumbuhan Penduduk per Kelompok Umur")
    
    # Hitung perubahan persentase untuk setiap kelompok
    df_grouped = df.groupby('kategori_usia')
    for col in ['laki_laki', 'perempuan', 'total']:
        if col in df.columns:
            df[f'% Perubahan {col}'] = df_grouped[col].pct_change() * 100
    
    # Visualisasi tren pertumbuhan
    fig_growth = px.line(
        df,
        x='id_tahun',
        y='% Perubahan total',
        color='kategori_usia',
        markers=True,
        title='Tren Pertumbuhan Penduduk per Kelompok Umur',
        labels={'% Perubahan total': 'Pertumbuhan Tahunan (%)', 'id_tahun': 'Tahun'}
    )
    
    fig_growth.update_layout(
        hovermode='x unified',
        legend_title='Kelompok Umur',
        yaxis_title='Pertumbuhan (%)'
    )
    
    st.plotly_chart(fig_growth, use_container_width=True)
    
    # 3. Rasio Gender per Kelompok Umur
    st.subheader("Rasio Gender per Kelompok Umur")
    
    # Hitung rasio gender
    df['Rasio Gender'] = df['laki_laki'] / df['perempuan']
    
    # Visualisasi rasio gender
    fig_ratio = px.line(
        df,
        x='id_tahun',
        y='Rasio Gender',
        color='kategori_usia',
        markers=True,
        title='Rasio Gender (Laki-laki : Perempuan)',
        labels={'Rasio Gender': 'Rasio (Laki-laki/Perempuan)', 'id_tahun': 'Tahun'}
    )
    
    fig_ratio.update_layout(
        hovermode='x unified',
        legend_title='Kelompok Umur',
        yaxis_title='Rasio Gender'
    )
    fig_ratio.add_hline(y=1.0, line_dash="dash", line_color="grey", opacity=0.7)
    
    st.plotly_chart(fig_ratio, use_container_width=True)
    
    # Interpretasi rasio
    last_ratios = df[df['id_tahun'] == last_year][['kategori_usia', 'Rasio Gender']]
    st.write("**Interpretasi Rasio Gender Tahun Terakhir:**")
    for _, row in last_ratios.iterrows():
        ratio = row['Rasio Gender']
        interpretation = ""
        if ratio > 1.05:
            interpretation = f"Lebih banyak laki-laki (rasio {ratio:.2f}:1)"
        elif ratio < 0.95:
            interpretation = f"Lebih banyak perempuan (rasio {ratio:.2f}:1)"
        else:
            interpretation = f"Seimbang (rasio {ratio:.2f}:1)"
        st.info(f"- **{row['kategori_usia']}**: {interpretation}")
    
    # ======= PREDIKSI MASA DEPAN =======
    st.header("Prediksi Jumlah Penduduk per Kelompok Umur")
    
    # Train models untuk setiap kelompok umur
    models = {}
    metrics = {}
    
    for group in age_groups:
        # Filter data untuk kelompok umur saat ini
        group_data = df[df['kategori_usia'] == group]
        
        if len(group_data) < 2:
            st.warning(f"Data tidak cukup untuk kelompok {group}")
            continue
        
        # Train models
        model_total, mae_total, mape_total, r2_total = train_svm_model(
            feature_columns=['id_tahun'],
            target_column='total',
            data=group_data
        )
        
        model_laki, mae_laki, mape_laki, r2_laki = train_svm_model(
            feature_columns=['id_tahun'],
            target_column='laki_laki',
            data=group_data
        )
        
        model_perempuan, mae_perempuan, mape_perempuan, r2_perempuan = train_svm_model(
            feature_columns=['id_tahun'],
            target_column='perempuan',
            data=group_data
        )
        
        models[group] = {
            'total': model_total,
            'laki_laki': model_laki,
            'perempuan': model_perempuan
        }
        
        metrics[group] = {
            'MAPE Total': mape_total,
            'R² Total': r2_total,
            'MAPE Laki': mae_laki,
            'R² Laki': r2_laki,
            'MAPE Perempuan': mae_perempuan,
            'R² Perempuan': r2_perempuan
        }
    
    # Buat prediksi untuk 2024-2026
    next_years = np.array([last_year + 1, last_year + 2, last_year + 3]).reshape(-1, 1)
    
    pred_data = []
    for group in age_groups:
        if group not in models:
            continue
            
        # Dapatkan prediksi
        pred_total = models[group]['total'].predict(next_years)
        pred_laki = models[group]['laki_laki'].predict(next_years)
        pred_perempuan = models[group]['perempuan'].predict(next_years)
        
        # Dapatkan nilai historis terakhir
        filtered_df = df[(df['id_tahun'] == last_year) & (df['kategori_usia'] == group)]
        if not filtered_df.empty:
            last_values = filtered_df.iloc[0]
            
            # Hitung perubahan persentase
            changes_total = (pred_total - last_values['total']) / last_values['total'] * 100
            changes_laki = (pred_laki - last_values['laki_laki']) / last_values['laki_laki'] * 100
            changes_perempuan = (pred_perempuan - last_values['perempuan']) / last_values['perempuan'] * 100
            
            for i, year in enumerate(next_years.flatten()):
                pred_data.append({
                    'Tahun': year,
                    'Kelompok Umur': group,
                    'Total': pred_total[i],
                    'Laki-laki': pred_laki[i],
                    'Perempuan': pred_perempuan[i],
                    '% Δ Total': changes_total[i],
                    '% Δ Laki': changes_laki[i],
                    '% Δ Perempuan': changes_perempuan[i]
                })
        else:
            st.warning(f"No data found for year {last_year} and age group {group}")
    
    if not pred_data:
        st.error("Tidak dapat membuat prediksi karena data tidak cukup")
        st.stop()
        
    pred_df = pd.DataFrame(pred_data)
    
    
    
    st.info(f"**Analisis Tren Pertumbuhan:**")
    st.write(f"- Kelompok umur **{fastest_growing}** diprediksi tumbuh paling cepat")
    st.write(f"- Kelompok umur **{slowest_growing}** diprediksi tumbuh paling lambat atau menyusut")
    
    
    
    # 4. Tren Historis dan Prediksi untuk Kelompok Terpilih
    st.subheader(f"Tren Historis dan Prediksi untuk Kelompok {selected_group}")
    
    # Siapkan data
    hist_data = df[df['kategori_usia'] == selected_group]
    pred_data = group_pred.copy()
    
    fig_trend = go.Figure()
    
    # Data historis
    fig_trend.add_trace(go.Scatter(
        x=hist_data['id_tahun'],
        y=hist_data['total'],
        mode='lines+markers',
        name='Total (Historical)',
        line=dict(color='#2ecc71', width=3)
    ))
    
    fig_trend.add_trace(go.Scatter(
        x=hist_data['id_tahun'],
        y=hist_data['laki_laki'],
        mode='lines+markers',
        name='Laki-laki (Historical)',
        line=dict(color='#3498db', width=2)
    ))
    
    fig_trend.add_trace(go.Scatter(
        x=hist_data['id_tahun'],
        y=hist_data['perempuan'],
        mode='lines+markers',
        name='Perempuan (Historical)',
        line=dict(color='#e74c3c', width=2)
    ))
    
    # Data prediksi
    fig_trend.add_trace(go.Scatter(
        x=pred_data['Tahun'],
        y=pred_data['Total'],
        mode='lines+markers',
        name='Total (Predicted)',
        line=dict(color='#2ecc71', width=3, dash='dash')
    ))
    
    fig_trend.add_trace(go.Scatter(
        x=pred_data['Tahun'],
        y=pred_data['Laki-laki'],
        mode='lines+markers',
        name='Laki-laki (Predicted)',
        line=dict(color='#3498db', width=2, dash='dash')
    ))
    
    fig_trend.add_trace(go.Scatter(
        x=pred_data['Tahun'],
        y=pred_data['Perempuan'],
        mode='lines+markers',
        name='Perempuan (Predicted)',
        line=dict(color='#e74c3c', width=2, dash='dash')
    ))
    
    fig_trend.update_layout(
        title=f'Tren Penduduk Kelompok {selected_group}',
        xaxis_title='Tahun',
        yaxis_title='Jumlah Penduduk',
        hovermode='x unified',
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    
    st.plotly_chart(fig_trend, use_container_width=True)
    
    # ======= TABEL PREDIKSI DAN KINERJA MODEL =======
    st.header("Detail Data Prediksi")
    
    # Tabel prediksi
    def format_value(x, is_pct=False):
        if pd.isna(x):
            return "-"
        if is_pct:
            return f"{x:.1f}%"
        return f"{x:,.0f}"
    
    def style_negative_positive(val):
        if pd.isna(val):
            return ''
        if isinstance(val, str) and '%' in val:
            val = float(val.replace('%', ''))
        if val < 0:
            return 'color: #e74c3c'
        elif val > 0:
            return 'color: #2ecc71'
        return ''

    # Style the prediction table
    styled_pred_df = pred_df.copy()
    for col in ['Total', 'Laki-laki', 'Perempuan']:
        styled_pred_df[col] = styled_pred_df[col].apply(lambda x: format_value(x))
    for col in ['% Δ Total', '% Δ Laki', '% Δ Perempuan']:
        styled_pred_df[col] = styled_pred_df[col].apply(lambda x: format_value(x, is_pct=True))

    st.dataframe(
        styled_pred_df.style.applymap(style_negative_positive, subset=['% Δ Total', '% Δ Laki', '% Δ Perempuan']),
        use_container_width=True
    )
    
    # Tabel kinerja model
    st.subheader("Kinerja Model Prediksi")
    
    perf_df = pd.DataFrame([
        {
            'Kelompok Umur': group,
            'MAPE Total': f"{metrics[group]['MAPE Total']:,.1f}%",
            'R² Total': f"{metrics[group]['R² Total']:.3f}",
            'MAPE Laki': f"{metrics[group]['MAPE Laki']:,.1f}%",
            'R² Laki': f"{metrics[group]['R² Laki']:.3f}",
            'MAPE Perempuan': f"{metrics[group]['MAPE Perempuan']:,.1f}%",
            'R² Perempuan': f"{metrics[group]['R² Perempuan']:.3f}"
        }
        for group in age_groups
    ]).reset_index(drop=True)

    st.dataframe(
        perf_df,
        use_container_width=True,
        hide_index=True
    )
    
    st.info("""
    **Interpretasi Kinerja Model**:
    - **MAPE (Mean Absolute Percentage Error)**: Semakin kecil semakin baik (akurasi prediksi)
    - **R² (Koefisien Determinasi)**: Semakin mendekati 1 semakin baik (kemampuan menjelaskan variasi data)
    """)
    
    # ======= IMPLIKASI KEBIJAKAN =======
    st.header("Implikasi Kebijakan")
    
    # Identifikasi kelompok umur dengan pertumbuhan tercepat dan terendah
    fastest_group = sorted_groups[0][0]
    slowest_group = sorted_groups[-1][0]
    
    # Analisis implikasi
    implications = {
        "0-14": "Pertumbuhan tinggi di kelompok usia muda memerlukan investasi di pendidikan dan fasilitas anak",
        "15-60": "Kelompok usia produktif memerlukan lapangan kerja dan program pengembangan keterampilan",
        "60+": "Pertumbuhan kelompok lansia memerlukan pengembangan sistem kesehatan dan pensiun"
    }
    
    st.write(f"**Analisis Prediksi:**")
    st.write(f"- Kelompok usia **{fastest_group}** diprediksi tumbuh paling cepat, memerlukan perhatian khusus di bidang: {implications.get(fastest_group, 'kebutuhan spesifik')}")
    st.write(f"- Kelompok usia **{slowest_group}** diprediksi tumbuh paling lambat, memerlukan evaluasi terhadap kebijakan terkait")
    
    st.write("**Rekomendasi Umum:**")
    st.write("- Pengembangan fasilitas pendidikan untuk kelompok usia muda")
    st.write("- Program pelatihan kerja untuk meningkatkan produktivitas usia kerja")
    st.write("- Penguatan sistem kesehatan dan jaminan sosial untuk lansia")
    st.write("- Kebijakan kependudukan yang memperhatikan dinamika perubahan struktur umur")

    st.markdown("---")
    st.caption("© 2025 - Yudith Nico Priambodo")