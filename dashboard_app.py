import streamlit as st
import time
import os
from datetime import datetime
from backend import DataProcessor, ChartGenerator
import pandas as pd

# Page Config
st.set_page_config(page_title="Data Quality Monitor", layout="wide")

# Function to load external CSS
def load_css(file_name):
    with open(file_name) as f:
        st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

# Load the CSS file
if os.path.exists("styles.css"):
    load_css("styles.css")

dp = DataProcessor()
cg = ChartGenerator()

# Sidebar
st.sidebar.title("💎 DQ Control Center")
chart_choice = st.sidebar.selectbox("Visualization Style", ["Bar Chart", "Pie Chart", "Treemap"])
refresh_rate = st.sidebar.slider("Refresh Interval (s)", 1, 10, 3)
st.sidebar.markdown("---")

# Header
st.title("🛡️ Data Quality Monitor")
st.caption(f"Real-time Stream Monitoring | Sync: {datetime.now().strftime('%H:%M:%S')}")

if os.path.exists("audit_exceptions_report.csv"):
    df = dp.load_data("audit_exceptions_report.csv")
    if df is not None:
        metrics = dp.calculate_metrics(df)
        
        # Download Button in Sidebar
        csv_data = df.to_csv(index=False).encode('utf-8')
        st.sidebar.download_button(
            label="📥 Download CSV Report",
            data=csv_data,
            file_name=f"DQ_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
            mime="text/csv",
            use_container_width=True
        )

        # KPI Metrics
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Rejections", f"{metrics['total_rejections']:,}")
        c2.metric("Unique Errors", metrics['unique_errors'])
        c3.metric("High Severity", metrics['high_severity'], delta_color="inverse")
        c4.metric("Quality Index", f"{100 - (metrics['total_rejections']/10):.1f}%")

        # Tabs
        tab1, tab2, tab3 = st.tabs(["📊 Analytics", "📋 Explorer", "🔬 Raw Logs"])

        with tab1:
            col_l, col_r = st.columns([1.2, 0.8])
            with col_l:
                st.plotly_chart(cg.create_distribution_chart(metrics['error_counts'], chart_choice), use_container_width=True)
            with col_r:
                timeline = dp.get_timeline_data(df)
                if timeline is not None:
                    st.line_chart(timeline.set_index('time_bucket'), color="#4f46e5")
        
        with tab2:
            selected_errs = st.multiselect("Filter by Error Signature", options=metrics['error_counts'].index.tolist())
            filtered_df = dp.filter_data(df, selected_errs)
            st.dataframe(filtered_df, use_container_width=True, height=450)
            
        with tab3:
            st.dataframe(df.tail(20), use_container_width=True)

else:
    st.markdown('<div class="warning-card"><strong>System Idle:</strong> Waiting for <code>audit_exceptions_report.csv</code>...</div>', unsafe_allow_html=True)

# Refresh Logic
time.sleep(refresh_rate)
st.rerun()