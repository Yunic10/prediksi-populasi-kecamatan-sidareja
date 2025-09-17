import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from model import fetch_data, train_svm_model, predict_population

def app():
    st.title("Analisis & Prediksi Status Perkawinan")
    st.markdown("---")
    
    # ======= DATA PREPARATION ======= 
    df = fetch_data(
        table_name="status_perkawinan",
        feature_columns=["id_tahun"],
        target_columns=["status_kawin", "cerai_hidup"]
    ).sort_values("id_tahun")
    
    # Hitung perubahan dan rasio
    df["% Perubahan Kawin"] = df["status_kawin"].pct_change() * 100
    df["% Perubahan Cerai"] = df["cerai_hidup"].pct_change() * 100
    df["Perubahan Absolut Kawin"] = df["status_kawin"].diff()
    df["Perubahan Absolut Cerai"] = df["cerai_hidup"].diff()
    df["Rasio Perceraian"] = df["cerai_hidup"] / df["status_kawin"] * 100

    # ======= PREDIKSI MASA DEPAN =======
    st.header("Prediksi 3 Tahun ke Depan")
    
    # Train model untuk kedua kategori
    models = {}
    metrics = {}
    for target in ['status_kawin', 'cerai_hidup']:
        model, mae, mape, r2 = train_svm_model(
            table_name="status_perkawinan",
            feature_columns=["id_tahun"],
            target_column=target
        )
        models[target] = model
        metrics[target] = {'MAPE': mape, 'R²': r2}
    
    # ======= PREDICTION LOGIC =======
    last_year = df['id_tahun'].max()
    next_years = np.array([last_year + 1, last_year + 2, last_year + 3]).reshape(-1, 1)  # 3 tahun prediksi

    # Mendapatkan prediksi untuk 3 tahun
    predictions = {
        'status_kawin': models['status_kawin'].predict(next_years),
        'cerai_hidup': models['cerai_hidup'].predict(next_years)
    }

    # Menghitung perubahan persentase
    last_values = df[df['id_tahun'] == last_year].iloc[0]
    changes = {
        'status_kawin': (predictions['status_kawin'] - last_values['status_kawin']) / last_values['status_kawin'] * 100,
        'cerai_hidup': (predictions['cerai_hidup'] - last_values['cerai_hidup']) / last_values['cerai_hidup'] * 100
    }
    abs_changes = {
        'status_kawin': predictions['status_kawin'] - last_values['status_kawin'],
        'cerai_hidup': predictions['cerai_hidup'] - last_values['cerai_hidup']
    }

    # ======= PREDICTION DISPLAY =======
    cols = st.columns(2)
    with cols[0]:
        st.subheader("Status Kawin")
        for i, year in enumerate([last_year+1, last_year+2, last_year+3]):
            st.metric(
                f"Prediksi {year}", 
                f"{predictions['status_kawin'][i]:,.0f}",
                delta=f"{abs_changes['status_kawin'][i]:+,.0f} ({changes['status_kawin'][i]:+.1f}%)"
            )
    
    with cols[1]:
        st.subheader("Cerai Hidup")
        for i, year in enumerate([last_year+1, last_year+2, last_year+3]):
            st.metric(
                f"Prediksi {year}", 
                f"{predictions['cerai_hidup'][i]:,.0f}",
                delta=f"{abs_changes['cerai_hidup'][i]:+,.0f} ({changes['cerai_hidup'][i]:+.1f}%)"
            )
    
    # Hitung prediksi rasio perceraian
    pred_ratio = [cerai/kawin*100 for kawin, cerai in zip(predictions['status_kawin'], predictions['cerai_hidup'])]
    
    
    # ======= ANALISIS TREND HISTORIS =======
    st.header("Analisis Tren Historis")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Statistik untuk status kawin
        max_kawin = df["status_kawin"].max()
        min_kawin = df["status_kawin"].min()
        avg_kawin = df["status_kawin"].mean()
        last_kawin = df.iloc[-1]["status_kawin"]
        
        st.metric("Status Kawin Tertinggi", f"{max_kawin:,.0f}", 
                  delta=f"{df.loc[df['status_kawin'].idxmax(), 'id_tahun']}")
        st.metric("Rata-rata Historis Kawin", f"{avg_kawin:,.0f}")
    
    with col2:
        # Statistik untuk cerai hidup
        max_cerai = df["cerai_hidup"].max()
        min_cerai = df["cerai_hidup"].min()
        avg_cerai = df["cerai_hidup"].mean()
        last_cerai = df.iloc[-1]["cerai_hidup"]
        
        st.metric("Cerai Hidup Tertinggi", f"{max_cerai:,.0f}", 
                  delta=f"{df.loc[df['cerai_hidup'].idxmax(), 'id_tahun']}")
        st.metric("Rata-rata Historis Cerai", f"{avg_cerai:,.0f}")
    
    # ======= VISUALISASI TREND =======
    fig_trend = go.Figure()
    
    # Garis trend status kawin (PERBAIKAN: TAMBAHKAN KOMA SETELAH marker)
    fig_trend.add_trace(go.Scatter(
        x=df['id_tahun'],
        y=df['status_kawin'],
        mode='lines+markers',
        name='Status Kawin',
        line=dict(color='#2ecc71', width=3),
        marker=dict(size=8)  # PERBAIKAN: TAMBAHKAN KOMA DI SINI
    ))  # PERBAIKAN: TUTUP DENGAN BENAR
    
    # Garis trend cerai hidup (PERBAIKAN: TAMBAHKAN KOMA SETELAH marker)
    fig_trend.add_trace(go.Scatter(
        x=df['id_tahun'],
        y=df['cerai_hidup'],
        mode='lines+markers',
        name='Cerai Hidup',
        line=dict(color='#e74c3c', width=3),
        marker=dict(size=8)  # PERBAIKAN: TAMBAHKAN KOMA DI SINI
    ))  # PERBAIKAN: TUTUP DENGAN BENAR
    
    fig_trend.update_layout(
        title='Tren Status Perkawinan',
        xaxis_title='Tahun',
        yaxis_title='Jumlah Penduduk',
        hovermode='x unified',
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    
    st.plotly_chart(fig_trend, use_container_width=True)
    
    # ======= ANALISIS RASIO PERCERAIAN =======
    st.subheader("Analisis Rasio Perceraian")
    
    # Visualisasi rasio perceraian
    fig_ratio = go.Figure()
    
    fig_ratio.add_trace(go.Scatter(
        x=df['id_tahun'],
        y=df['Rasio Perceraian'],
        mode='lines+markers',
        name='Rasio Perceraian',
        line=dict(color='#9b59b6', width=3)
    ))  # PERBAIKAN: TUTUP DENGAN BENAR
    
    fig_ratio.add_trace(go.Bar(
        x=df['id_tahun'],
        y=df['cerai_hidup'],
        name='Cerai Hidup',
        marker_color='#e74c3c',
        opacity=0.3,
        yaxis='y2'
    ))  # PERBAIKAN: TUTUP DENGAN BENAR
    
    fig_ratio.update_layout(
        title='Rasio Perceraian (Cerai Hidup / Status Kawin)',
        xaxis_title='Tahun',
        yaxis_title='Rasio Perceraian (%)',
        yaxis2=dict(
            title='Jumlah Cerai Hidup',
            overlaying='y',
            side='right'
        ),
        hovermode='x unified'
    )
    
    st.plotly_chart(fig_ratio, use_container_width=True)
    
    # Interpretasi rasio
    last_ratio = df.iloc[-1]['Rasio Perceraian']
    avg_ratio = df['Rasio Perceraian'].mean()
    
    if last_ratio > avg_ratio * 1.2:
        st.error(f"⚠️ **Tingkat Perceraian Tinggi**: Rasio perceraian tahun terakhir ({last_ratio:.1f}%) "
                 f"signifikan di atas rata-rata historis ({avg_ratio:.1f}%)")
    elif last_ratio < avg_ratio * 0.8:
        st.success(f"✅ **Tingkat Perceraian Rendah**: Rasio perceraian tahun terakhir ({last_ratio:.1f}%) "
                  f"signifikan di bawah rata-rata historis ({avg_ratio:.1f}%)")
    else:
        st.info(f"ℹ️ **Tingkat Perceraian Stabil**: Rasio perceraian tahun terakhir ({last_ratio:.1f}%) "
               f"mendekati rata-rata historis ({avg_ratio:.1f}%)")
    
    # # ======= ANALISIS DAMPAK SOSIAL =======
    # st.header("Analisis Dampak Sosial")
    
    # # Hitung perubahan rasio perceraian
    # last_ratio_value = df.iloc[-1]['Rasio Perceraian']
    # pred_ratio_change = [(ratio - last_ratio_value) for ratio in pred_ratio]
    
    # # Buat rekomendasi berdasarkan tren
    # if any(change > 1.0 for change in pred_ratio_change):
    #     recommendation = """
    #     **⚠️ Peringatan: Diprediksi Peningkatan Tingkat Perceraian**
    #     - Perlu program konseling keluarga dan pernikahan
    #     - Tingkatkan edukasi tentang kesehatan hubungan
    #     - Sediakan layanan dukungan untuk keluarga bermasalah
    #     """
    #     icon = "⚠️"
    #     color = "#e74c3c"
    # elif all(change < 0 for change in pred_ratio_change):
    #     recommendation = """
    #     **✅ Tren Positif: Diprediksi Penurunan Tingkat Perceraian**
    #     - Pertahankan program pencegahan perceraian
    #     - Tingkatkan kualitas program bimbingan perkawinan
    #     - Berikan apresiasi kepada lembaga yang berhasil menekan perceraian
    #     """
    #     icon = "✅"
    #     color = "#2ecc71"
    # else:
    #     recommendation = """
    #     **↔️ Tren Stabil: Tingkat Perceraian Diprediksi Relatif Konstan**
    #     - Monitor tren perceraian di berbagai wilayah
    #     - Tingkatkan akses terhadap layanan konseling
    #     - Lakukan penelitian mendalam tentang faktor penyebab perceraian
    #     """
    #     icon = "ℹ️"
    #     color = "#3498db"
    
    # st.markdown(f"""
    # <div style="background-color:{color}20; padding:15px; border-radius:10px; border-left:4px solid {color};">
    #     <h4>{icon} Rekomendasi Kebijakan Berdasarkan Prediksi</h4>
    #     {recommendation}
    # </div>
    # """, unsafe_allow_html=True)
    
    
    # ======= MODEL PERFORMANCE =======
    st.header("Evaluasi Model Prediksi")
    
    # Tampilkan metrik dalam bentuk kartu
    col1, col2 = st.columns(2)
    
    with col1:
        st.metric("MAPE Status Kawin", f"{metrics['status_kawin']['MAPE']:.1f}%")
        st.metric("R² Status Kawin", f"{metrics['status_kawin']['R²']:.3f}")
    
    with col2:
        st.metric("MAPE Cerai Hidup", f"{metrics['cerai_hidup']['MAPE']:.1f}%")
        st.metric("R² Cerai Hidup", f"{metrics['cerai_hidup']['R²']:.3f}")
    
    # Interpretasi metrik
    st.markdown("""
    **Interpretasi Kinerja Model:**
    - **MAPE < 5%**: Akurasi sangat tinggi
    - **MAPE 5-10%**: Akurasi baik
    - **MAPE 10-20%**: Akurasi wajar
    - **MAPE > 20%**: Akurasi rendah
    
    - **R² > 0.8**: Model sangat baik menjelaskan variasi data
    - **R² 0.5-0.8**: Model cukup baik
    - **R² < 0.5**: Model kurang menjelaskan variasi data
    """)
    
    # Visualisasi akurasi model
    # Prediksi untuk tahun-tahun historis
    historical_years = np.array(df['id_tahun']).reshape(-1, 1)
    historical_preds_kawin = models['status_kawin'].predict(historical_years)
    historical_preds_cerai = models['cerai_hidup'].predict(historical_years)
    
    fig_accuracy = go.Figure()
    
    # Status kawin aktual vs prediksi
    fig_accuracy.add_trace(go.Scatter(
        x=df['id_tahun'],
        y=df['status_kawin'],
        mode='lines+markers',
        name='Status Kawin Aktual',
        line=dict(color='#2ecc71', width=2))
    )  # PERBAIKAN: TUTUP DENGAN BENAR
    
    fig_accuracy.add_trace(go.Scatter(
        x=df['id_tahun'],
        y=historical_preds_kawin,
        mode='lines',
        name='Status Kawin Prediksi',
        line=dict(color='#27ae60', width=2, dash='dash'))
    )  # PERBAIKAN: TUTUP DENGAN BENAR
    
    # Cerai hidup aktual vs prediksi
    fig_accuracy.add_trace(go.Scatter(
        x=df['id_tahun'],
        y=df['cerai_hidup'],
        mode='lines+markers',
        name='Cerai Hidup Aktual',
        line=dict(color='#e74c3c', width=2))
    )  # PERBAIKAN: TUTUP DENGAN BENAR
    
    fig_accuracy.add_trace(go.Scatter(
        x=df['id_tahun'],
        y=historical_preds_cerai,
        mode='lines',
        name='Cerai Hidup Prediksi',
        line=dict(color='#c0392b', width=2, dash='dash'))
    )  # PERBAIKAN: TUTUP DENGAN BENAR
    
    fig_accuracy.update_layout(
        title='Akurasi Model pada Data Historis',
        xaxis_title='Tahun',
        yaxis_title='Jumlah Penduduk',
        hovermode='x unified',
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    
    st.plotly_chart(fig_accuracy, use_container_width=True)

    st.markdown("---")
    st.caption("© 2025 - Yudith Nico Priambodo")