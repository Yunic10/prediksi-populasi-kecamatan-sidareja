import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from model import fetch_data, train_svm_model, predict_population

def app():
    st.title("📊 Prediksi Migrasi Penduduk")
    st.markdown("---")
    
    # ======= DATA PREPARATION ======= 
    df = fetch_data(
        table_name="migrasi",
        feature_columns=["id_tahun"],
        target_columns=["migrasi_masuk", "migrasi_keluar"]
    ).sort_values("id_tahun")
    
    # Hitung migrasi bersih dan perubahan
    df['migrasi_bersih'] = df['migrasi_masuk'] - df['migrasi_keluar']
    df["%_perubahan_masuk"] = df["migrasi_masuk"].pct_change() * 100
    df["%_perubahan_keluar"] = df["migrasi_keluar"].pct_change() * 100
    df["%_perubahan_bersih"] = df['migrasi_bersih'].pct_change() * 100
    
    # ======= MODEL TRAINING =======
    st.header("Prediksi Tahun Berikutnya")
    
    # Train model hanya untuk kolom yang ada di database
    models = {}
    metrics = {}
    targets = ['migrasi_masuk', 'migrasi_keluar']
    for target in targets:
        model, mae, mape, r2 = train_svm_model(
            table_name="migrasi",
            feature_columns=["id_tahun"],
            target_column=target
        )
        models[target] = model
        metrics[target] = {'MAPE': mape, 'R²': r2}
    
    # ======= PREDICTION LOGIC =======
    last_year = df['id_tahun'].max()
    next_years = np.array([last_year + 1, last_year + 2, last_year + 3]).reshape(-1, 1)

    # Mendapatkan prediksi untuk 3 tahun
    predictions = {
        'migrasi_masuk': models['migrasi_masuk'].predict(next_years),
        'migrasi_keluar': models['migrasi_keluar'].predict(next_years)
    }
    
    # Hitung migrasi bersih dari prediksi
    predictions['migrasi_bersih'] = predictions['migrasi_masuk'] - predictions['migrasi_keluar']
    
    # Menghitung perubahan persentase
    last_values = df[df['id_tahun'] == last_year].iloc[0]
    changes = {
        'migrasi_masuk': (predictions['migrasi_masuk'] - last_values['migrasi_masuk']) / last_values['migrasi_masuk'] * 100,
        'migrasi_keluar': (predictions['migrasi_keluar'] - last_values['migrasi_keluar']) / last_values['migrasi_keluar'] * 100,
        'migrasi_bersih': (predictions['migrasi_bersih'] - last_values['migrasi_bersih']) / abs(last_values['migrasi_bersih']) * 100
    }

    # Menghitung rasio prediksi (FIXED: added this section)
    pred_ratios = [
        f"{masuk/keluar:.1f}:1" 
        for masuk, keluar in zip(predictions['migrasi_masuk'], predictions['migrasi_keluar'])
    ]

    # ======= PREDICTION DISPLAY =======
    cols = st.columns(3)
    with cols[0]:
        st.subheader("Migrasi Masuk")
        st.metric(
            f"Prediksi {last_year+1}", 
            f"{predictions['migrasi_masuk'][0]:,.0f}",
            delta=f"{changes['migrasi_masuk'][0]:+.1f}%"
        )
        st.metric(
            f"Prediksi {last_year+2}", 
            f"{predictions['migrasi_masuk'][1]:,.0f}",
            delta=f"{changes['migrasi_masuk'][1]:+.1f}%"
        )
        st.metric(
            f"Prediksi {last_year+3}", 
            f"{predictions['migrasi_masuk'][2]:,.0f}",
            delta=f"{changes['migrasi_masuk'][2]:+.1f}%"
        )

    with cols[1]:
        st.subheader("Migrasi Keluar")
        st.metric(
            f"Prediksi {last_year+1}",
            f"{predictions['migrasi_keluar'][0]:,.0f}",
            delta=f"{changes['migrasi_keluar'][0]:+.1f}%"
        )
        st.metric(
            f"Prediksi {last_year+2}",
            f"{predictions['migrasi_keluar'][1]:,.0f}",
            delta=f"{changes['migrasi_keluar'][1]:+.1f}%"
        )
        st.metric(
            f"Prediksi {last_year+3}",
            f"{predictions['migrasi_keluar'][2]:,.0f}",
            delta=f"{changes['migrasi_keluar'][2]:+.1f}%"
        )
        
    with cols[2]:
        st.subheader("Migrasi Bersih")
        st.metric(
            f"Prediksi {last_year+1}",
            f"{predictions['migrasi_bersih'][0]:,.0f}",
            delta=f"{changes['migrasi_bersih'][0]:+.1f}%"
        )
        st.metric(
            f"Prediksi {last_year+2}",
            f"{predictions['migrasi_bersih'][1]:,.0f}",
            delta=f"{changes['migrasi_bersih'][1]:+.1f}%"
        )
        st.metric(
            f"Prediksi {last_year+3}",
            f"{predictions['migrasi_bersih'][2]:,.0f}",
            delta=f"{changes['migrasi_bersih'][2]:+.1f}%"
        )
        st.markdown("---")
        st.metric(
            "Rasio Masuk/Keluar", 
            f"{pred_ratios[0]}",
            delta=f"{pred_ratios[1]} → {pred_ratios[2]}" if len(pred_ratios) > 2 else ""
        )
    
    # ======= VISUALIZATION =======
    st.header("Trend Historis & Prediksi")
    
    # Siapkan data untuk visualisasi
    viz_df = df.tail(5).copy()
    viz_df['Type'] = 'Historical'
    
    # Tambahkan data prediksi
    pred_df = pd.DataFrame({
        'id_tahun': np.tile(next_years.flatten(), 3),
        'Kategori': np.repeat(['migrasi_masuk', 'migrasi_keluar', 'migrasi_bersih'], 3),
        'Jumlah': np.concatenate([
            predictions['migrasi_masuk'], 
            predictions['migrasi_keluar'],
            predictions['migrasi_bersih']
        ]),
        'Type': ['Predicted'] * 9
    })
    
    # Konversi data historis ke format long
    historical_long = viz_df.melt(
        id_vars=['id_tahun', 'Type'],
        value_vars=['migrasi_masuk', 'migrasi_keluar', 'migrasi_bersih'],
        var_name='Kategori',
        value_name='Jumlah'
    )
    
    # Gabungkan data
    combined_df = pd.concat([historical_long, pred_df])
    
    # Buat visualisasi line chart
    fig = px.line(
        combined_df,
        x="id_tahun",
        y="Jumlah",
        color="Kategori",
        line_dash="Type",
        markers=True,
        title=f"Trend Migrasi Penduduk ({last_year-4}-{next_years[-1][0]})",
        labels={"id_tahun": "Tahun", "Jumlah": "Jumlah Migrasi"},
        color_discrete_map={
            'migrasi_masuk': '#2ecc71',  # Hijau untuk migrasi masuk
            'migrasi_keluar': '#e74c3c',   # Merah untuk migrasi keluar
            'migrasi_bersih': '#3498db'    # Biru untuk migrasi bersih
        },
        line_dash_map={
            'Historical': 'solid',
            'Predicted': 'dot'
        }
    )
    
    # Tambahkan garis horizontal di y=0 untuk migrasi bersih
    fig.add_hline(y=0, line_dash="dash", line_color="grey", opacity=0.5)
    
    # Tambahkan anotasi untuk prediksi
    for year_idx, year in enumerate(next_years.flatten()):
        for kat in ['migrasi_masuk', 'migrasi_keluar', 'migrasi_bersih']:
            val = predictions[kat][year_idx]
            fig.add_annotation(
                x=year,
                y=val,
                text=f"{val:,.0f}",
                showarrow=True,
                arrowhead=1,
                ax=0,
                ay=-40 if kat == 'migrasi_masuk' else (40 if kat == 'migrasi_keluar' else 0),
                font=dict(
                    color='#2ecc71' if kat == 'migrasi_masuk' else ('#e74c3c' if kat == 'migrasi_keluar' else '#3498db')
                )
            )
    
    fig.update_layout(
        legend_title="Kategori Migrasi",
        xaxis_title="Tahun",
        yaxis_title="Jumlah Migrasi",
        hovermode="x unified"
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # ======= ANALISIS MIGRASI =======
    st.header("Analisis Migrasi")

    # Hitung kolom rasio yang diperlukan untuk data historis
    df['rasio_float'] = df.apply(
        lambda row: row['migrasi_masuk']/row['migrasi_keluar'] if row['migrasi_keluar'] > 0 else np.nan, 
        axis=1
    )
    df['rasio_masuk_keluar'] = df.apply(
        lambda row: f"{row['migrasi_masuk']/row['migrasi_keluar']:.2f}:1" if row['migrasi_keluar'] > 0 else "Tidak Terdefinisi", 
        axis=1
    )

    # Untuk prediksi - hitung rasio dan format teks
    pred_ratio_vals = [
        masuk/keluar if keluar > 0 else np.nan
        for masuk, keluar in zip(predictions['migrasi_masuk'], predictions['migrasi_keluar'])
    ]
    pred_ratios = [
        f"{masuk/keluar:.2f}:1" if keluar > 0 else "Tidak Terdefinisi"
        for masuk, keluar in zip(predictions['migrasi_masuk'], predictions['migrasi_keluar'])
    ]

    # Gabungkan data
    ratio_df = pd.DataFrame({
        'id_tahun': np.concatenate([df['id_tahun'].tail(5).values, next_years.flatten()]),
        'Rasio': np.concatenate([df['rasio_float'].tail(5).values, pred_ratio_vals]),
        'Type': ['Historical'] * 5 + ['Predicted'] * 3,
        'Label': list(df['rasio_masuk_keluar'].tail(5).values) + pred_ratios
    })

    # Visualisasi tren rasio
    fig_ratio = px.line(
        ratio_df,
        x='id_tahun',
        y='Rasio',
        color='Type',
        markers=True,
        text='Label',
        title='Rasio Migrasi Masuk vs Keluar',
        labels={'Rasio': 'Rasio (Masuk:Keluar)', 'id_tahun': 'Tahun'}
    )

    fig_ratio.update_traces(
        textposition='top center',
        textfont=dict(color='#2c3e50', size=12),
        line=dict(width=3),
        marker=dict(size=10)
    )

    # Tambahkan garis di rasio 1:1
    fig_ratio.add_hline(y=1.0, line_dash="dash", line_color="grey", opacity=0.7)

    fig_ratio.update_layout(
        hovermode="x unified",
        yaxis_title="Rasio (Masuk:Keluar)",
        legend_title="Tipe Data",
        yaxis_tickformat=".1f"
    )

    st.plotly_chart(fig_ratio, use_container_width=True)
    
    # 2. Tren Migrasi Bersih
    st.subheader("Tren Migrasi Bersih")
    
    fig_net = go.Figure()
    
    # Data historis
    fig_net.add_trace(go.Bar(
        x=df['id_tahun'],
        y=df['migrasi_bersih'],
        name='Migrasi Bersih (Historical)',
        marker_color=np.where(df['migrasi_bersih'] > 0, '#2ecc71', '#e74c3c'),
        text=df['migrasi_bersih'].apply(lambda x: f"{x:+,.0f}"),
        textposition='auto'
    ))
    
    # Data prediksi
    fig_net.add_trace(go.Bar(
        x=next_years.flatten(),
        y=predictions['migrasi_bersih'],
        name='Migrasi Bersih (Predicted)',
        marker_color=np.where(predictions['migrasi_bersih'] > 0, '#27ae60', '#c0392b'),
        text=[f"{x:+,.0f}" for x in predictions['migrasi_bersih']],
        textposition='auto'
    ))
    
    fig_net.update_layout(
        title='Migrasi Bersih (Masuk - Keluar)',
        xaxis_title='Tahun',
        yaxis_title='Jumlah Migrasi Bersih',
        barmode='group'
    )
    
    st.plotly_chart(fig_net, use_container_width=True)
    
    # 3. Interpretasi Tren
    st.subheader("Interpretasi Tren Migrasi")
    
    # Analisis historis
    last_net = df['migrasi_bersih'].iloc[-1]
    avg_net = df['migrasi_bersih'].mean()
    trend_text = ""
    
    if last_net > avg_net * 1.2:
        trend_text = "📈 Tren migrasi bersih menunjukkan peningkatan signifikan"
    elif last_net < avg_net * 0.8:
        trend_text = "📉 Tren migrasi bersih menunjukkan penurunan signifikan"
    else:
        trend_text = "↔️ Tren migrasi bersih relatif stabil"
    
    # Analisis prediksi
    pred_trend = np.diff(predictions['migrasi_bersih'])
    pred_text = ""
    
    if all(trend > 0 for trend in pred_trend):
        pred_text = "📈 Diprediksi akan terus meningkat"
    elif all(trend < 0 for trend in pred_trend):
        pred_text = "📉 Diprediksi akan terus menurun"
    else:
        pred_text = "↕️ Diprediksi akan berfluktuasi"
    
    col1, col2 = st.columns(2)
    col1.metric("Status Migrasi Saat Ini", 
                f"{'Surplus' if last_net > 0 else 'Defisit'}", 
                f"{last_net:+,.0f}")
    col2.metric("Rata-rata Historis", f"{avg_net:+,.0f}")
    
    st.info(f"**Analisis Historis**: {trend_text}")
    st.info(f"**Proyeksi Masa Depan**: {pred_text}")
    
    # ======= MODEL PERFORMANCE =======
    st.header("Kinerja Model Prediksi")
    
    # Tambahkan metrik untuk migrasi bersih (dihitung dari prediksi)
    metrics['migrasi_bersih'] = {
        'MAPE': np.mean([metrics['migrasi_masuk']['MAPE'], metrics['migrasi_keluar']['MAPE']]),
        'R²': np.mean([metrics['migrasi_masuk']['R²'], metrics['migrasi_keluar']['R²']])
    }
    
    perf_df = pd.DataFrame(metrics).T.reset_index()
    perf_df.columns = ['Kategori', 'MAPE (%)', 'R²']
    
    # Format sebagai string
    perf_df['MAPE (%)'] = perf_df['MAPE (%)'].apply(lambda x: f"{x:.1f}%")
    perf_df['R²'] = perf_df['R²'].apply(lambda x: f"{x:.3f}")
    
    # Urutkan berdasarkan kategori
    perf_df = perf_df.sort_values('Kategori', key=lambda x: x.map({
        'migrasi_masuk': 0,
        'migrasi_keluar': 1,
        'migrasi_bersih': 2
    }))
    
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

    st.markdown("---")
    st.caption("© 2025 - Yudith Nico Priambodo")