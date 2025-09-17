import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from model import fetch_data, train_svm_model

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
            if 'id_tahun' in df.columns:
                df['id_tahun'] = df['id_tahun'].astype(int)
            else:
                if 'tahun' in df.columns:
                    df['id_tahun'] = df['tahun'].astype(int)
                else:
                    df['id_tahun'] = range(2020, 2020 + len(df))
            
            return df.sort_values('id_tahun')
        else:
            st.warning("Data kosong atau tidak ditemukan!")
            return pd.DataFrame()
    except Exception as e:
        st.error(f"Gagal mengambil data: {str(e)}")
        return pd.DataFrame()

# Fungsi untuk caching model dan prediksi
@st.cache_resource(show_spinner="Melatih model prediksi...")
def train_and_predict_models(_df, age_groups, last_year):
    """
    Fungsi untuk melatih model dan membuat prediksi dengan caching
    """
    models = {}
    metrics = {}
    pred_data = []
    
    # Inisialisasi pred_df dengan DataFrame kosong
    pred_df = pd.DataFrame()
    sorted_groups = []
    
    try:
        next_years = np.array([last_year + 1, last_year + 2, last_year + 3]).reshape(-1, 1)
        
        for group in age_groups:
            group_data = _df[_df['kategori_usia'] == group]
            
            if len(group_data) < 2:
                st.warning(f"Data untuk kelompok {group} kurang dari 2 tahun, tidak dapat membuat prediksi")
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
                'MAPE Laki': mape_laki,  # Diperbaiki dari mae_laki ke mape_laki
                'R² Laki': r2_laki,
                'MAPE Perempuan': mape_perempuan,  # Diperbaiki dari mae_perempuan ke mape_perempuan
                'R² Perempuan': r2_perempuan
            }
            
            # Dapatkan prediksi
            pred_total = model_total.predict(next_years)
            pred_laki = model_laki.predict(next_years)
            pred_perempuan = model_perempuan.predict(next_years)
            
            # Dapatkan nilai historis terakhir
            filtered_df = _df[(_df['id_tahun'] == last_year) & (_df['kategori_usia'] == group)]
            if not filtered_df.empty:
                last_values = filtered_df.iloc[0]
                
                # Hitung perubahan persentase dengan penanganan division by zero
                changes_total = []
                changes_laki = []
                changes_perempuan = []
                
                for i in range(len(pred_total)):
                    if last_values['total'] != 0:
                        change_total = (pred_total[i] - last_values['total']) / last_values['total'] * 100
                    else:
                        change_total = 0
                    changes_total.append(change_total)
                    
                    if last_values['laki_laki'] != 0:
                        change_laki = (pred_laki[i] - last_values['laki_laki']) / last_values['laki_laki'] * 100
                    else:
                        change_laki = 0
                    changes_laki.append(change_laki)
                    
                    if last_values['perempuan'] != 0:
                        change_perempuan = (pred_perempuan[i] - last_values['perempuan']) / last_values['perempuan'] * 100
                    else:
                        change_perempuan = 0
                    changes_perempuan.append(change_perempuan)
                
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
        
        pred_df = pd.DataFrame(pred_data) if pred_data else pd.DataFrame()
        
        # Hitung kelompok dengan pertumbuhan tercepat dan terendah
        if not pred_df.empty:
            avg_growth = pred_df.groupby('Kelompok Umur')['% Δ Total'].mean()
            sorted_groups = avg_growth.sort_values(ascending=False).reset_index().values.tolist()
            
    except Exception as e:
        st.error(f"Error dalam train_and_predict_models: {str(e)}")
    
    return models, metrics, pred_df, sorted_groups

def app():
    st.title("Prediksi dan Analisis Penduduk per Kelompok Umur Kecamatan Sidareja")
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
    
    last_year = df['id_tahun'].max()
    
    # ======= PREDIKSI MASA DEPAN =======
    st.header("Prediksi Jumlah Penduduk per Kelompok Umur")
    
    # Gunakan fungsi caching untuk model dan prediksi
    models, metrics, pred_df, sorted_groups = train_and_predict_models(df, age_groups, last_year)
    
    if pred_df.empty:
        st.error("Tidak dapat membuat prediksi karena data tidak cukup")
        
        # Tampilkan data yang ada untuk debugging
        st.subheader("Data yang Tersedia")
        st.dataframe(df)
        
        # Tampilkan informasi tentang kelompok umur
        st.subheader("Kelompok Umur yang Terdeteksi")
        for group in age_groups:
            group_data = df[df['kategori_usia'] == group]
            st.write(f"- {group}: {len(group_data)} tahun data")
            
        st.stop()
    
    # Pastikan pred_df memiliki kolom yang diperlukan
    if 'Kelompok Umur' not in pred_df.columns:
        st.error("Data prediksi tidak memiliki kolom 'Kelompok Umur'")
        st.stop()
    
    if sorted_groups:
        fastest_growing = sorted_groups[0][0]
        slowest_growing = sorted_groups[-1][0]
    else:
        fastest_growing = "Tidak ada"
        slowest_growing = "Tidak ada"
    
    # Tampilkan analisis tren pertumbuhan
    st.info(f"**Analisis Tren Pertumbuhan:**")
    st.write(f"- Kelompok umur **{fastest_growing}** diprediksi tumbuh paling cepat")
    st.write(f"- Kelompok umur **{slowest_growing}** diprediksi tumbuh paling lambat atau menyusut")
    
    # ======= DETAIL PREDIKSI PER KELOMPOK UMUR =======
    st.subheader("Detail Prediksi per Kelompok Umur")
    
    # Age group selector
    selected_group = st.selectbox(
        "Pilih Kelompok Umur untuk Detail:",
        age_groups
    )
    
    # Show metrics for selected group
    group_pred = pred_df[pred_df['Kelompok Umur'] == selected_group]
    
    # Dapatkan nilai historis terakhir untuk kelompok terpilih
    last_values_hist = df[(df['id_tahun'] == last_year) & (df['kategori_usia'] == selected_group)]
    if not last_values_hist.empty:
        last_values = last_values_hist.iloc[0]
    else:
        last_values = None
        st.warning(f"Tidak ada data historis untuk kelompok {selected_group} pada tahun {last_year}")
    
    # Tampilkan metrik prediksi
    cols = st.columns(3)
    with cols[0]:
        st.markdown("**Total Penduduk**")
        for year in [last_year + 1, last_year + 2, last_year + 3]:
            pred_row = group_pred[group_pred['Tahun'] == year]
            if not pred_row.empty:
                total_val = pred_row['Total'].values[0]
                delta_total = pred_row['% Δ Total'].values[0]
                st.metric(
                    f"Prediksi {year}", 
                    f"{total_val:,.0f}",
                    delta=f"{delta_total:+.1f}%"
                )
            else:
                st.metric(f"Prediksi {year}", "N/A", delta="N/A")
    
    with cols[1]:
        st.markdown("**Laki-laki**")
        for year in [last_year + 1, last_year + 2, last_year + 3]:
            pred_row = group_pred[group_pred['Tahun'] == year]
            if not pred_row.empty:
                laki_val = pred_row['Laki-laki'].values[0]
                delta_laki = pred_row['% Δ Laki'].values[0]
                st.metric(
                    f"Prediksi {year}", 
                    f"{laki_val:,.0f}",
                    delta=f"{delta_laki:+.1f}%"
                )
            else:
                st.metric(f"Prediksi {year}", "N/A", delta="N/A")
    
    with cols[2]:
        st.markdown("**Perempuan**")
        for year in [last_year + 1, last_year + 2, last_year + 3]:
            pred_row = group_pred[group_pred['Tahun'] == year]
            if not pred_row.empty:
                perempuan_val = pred_row['Perempuan'].values[0]
                delta_perempuan = pred_row['% Δ Perempuan'].values[0]
                st.metric(
                    f"Prediksi {year}", 
                    f"{perempuan_val:,.0f}",
                    delta=f"{delta_perempuan:+.1f}%"
                )
            else:
                st.metric(f"Prediksi {year}", "N/A", delta="N/A")
    
    # ======= TREN HISTORIS DAN PREDIKSI UNTUK KELOMPOK TERPILIH =======
    st.subheader(f"Tren Historis dan Prediksi untuk Kelompok {selected_group}")
    
    # Siapkan data
    hist_data = df[df['kategori_usia'] == selected_group]
    
    if hist_data.empty:
        st.warning(f"Tidak ada data historis untuk kelompok {selected_group}")
    else:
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
        if not group_pred.empty:
            fig_trend.add_trace(go.Scatter(
                x=group_pred['Tahun'],
                y=group_pred['Total'],
                mode='lines+markers',
                name='Total (Predicted)',
                line=dict(color='#2ecc71', width=3, dash='dash')
            ))
            fig_trend.add_trace(go.Scatter(
                x=group_pred['Tahun'],
                y=group_pred['Laki-laki'],
                mode='lines+markers',
                name='Laki-laki (Predicted)',
                line=dict(color='#3498db', width=2, dash='dash')
            ))
            fig_trend.add_trace(go.Scatter(
                x=group_pred['Tahun'],
                y=group_pred['Perempuan'],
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
    
    # ======= ANALISIS HISTORIS =======
    st.header("Analisis Komposisi Penduduk")
    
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
    
    # Hitung rasio gender dengan penanganan division by zero
    df['Rasio Gender'] = np.where(
        df['perempuan'] != 0, 
        df['laki_laki'] / df['perempuan'], 
        0  # Nilai default jika perempuan = 0
    )
    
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

    st.markdown("---")
    st.caption("© 2025 - Yudith Nico Priambodo")

if __name__ == "__main__":
    app()