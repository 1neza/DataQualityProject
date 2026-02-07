import pandas as pd
import re
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from typing import Dict, Optional

class DataProcessor:
    @staticmethod
    def load_data(filepath: str) -> Optional[pd.DataFrame]:
        try:
            df = pd.read_csv(filepath)
            if 'timestamp' not in df.columns:
                df['timestamp'] = datetime.now()
            return df
        except Exception:
            return None
    
    @staticmethod
    def calculate_metrics(df: pd.DataFrame) -> Dict:
        total_rejections = len(df)
        error_column = 'issue_detected' if 'issue_detected' in df.columns else 'reason'
        df['display_error'] = df[error_column].apply(DataProcessor.simplify_error_message)
        error_counts = df['display_error'].value_counts()
        
        high_severity_count = 0
        if 'severity' in df.columns:
            high_severity_count = len(df[df['severity'].astype(str).str.lower().isin(['high', 'critical', 'error'])])
        
        return {
            'total_rejections': total_rejections,
            'unique_errors': len(error_counts),
            'error_counts': error_counts,
            'high_severity': high_severity_count
        }

    @staticmethod
    def simplify_error_message(message: Optional[str]) -> str:
        if not message or not isinstance(message, str): return "Unknown"
        column_match = re.search(r"Column '([^']+)'", message)
        rule_match = re.search(r"validator number \d+:\s*([^:]+?)(?:\s+failure cases:|$)", message)
        if column_match and rule_match:
            return f"{column_match.group(1)}: {rule_match.group(1).strip()}"
        return message.split(" failure cases:")[0].strip()[:40]

    @staticmethod
    def filter_data(df: pd.DataFrame, reason_filter=None) -> pd.DataFrame:
        filtered_df = df.copy()
        if reason_filter:
            filtered_df = filtered_df[filtered_df['display_error'].isin(reason_filter)]
        return filtered_df

    @staticmethod
    def get_timeline_data(df: pd.DataFrame) -> Optional[pd.DataFrame]:
        try:
            df_copy = df.copy()
            df_copy['timestamp'] = pd.to_datetime(df_copy['timestamp'])
            df_copy['time_bucket'] = pd.DatetimeIndex(df_copy['timestamp']).floor('h')
            return df_copy.groupby('time_bucket').size().reset_index(name='count')
        except Exception:
            return None

class ChartGenerator:
    @staticmethod
    def create_distribution_chart(data: pd.Series, chart_type: str) -> go.Figure:
        if chart_type == "Bar Chart":
            fig = px.bar(x=data.index, y=data.values, color=data.values, color_continuous_scale='Blues')
            fig.update_layout(xaxis={'showticklabels': False, 'title': 'Errors (Hover for details)'})
        elif chart_type == "Pie Chart":
            fig = px.pie(values=data.values, names=data.index, hole=0.4)
            fig.update_traces(textinfo='none')
        else:
            fig = px.treemap(names=data.index, parents=[""]*len(data), values=data.values)
        
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        return fig