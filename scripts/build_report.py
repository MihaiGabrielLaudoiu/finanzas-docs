#!/usr/bin/env python3
"""
Build monthly financial aggregates from categorized transactions.
"""
import pandas as pd
from pathlib import Path

def build_monthly_report(csv_path: str, output_dir: str = 'data') -> dict:
    """Generate monthly spending/income aggregates."""
    df = pd.read_csv(csv_path)
    df['date'] = pd.to_datetime(df['date'])
    df['month'] = df['date'].dt.to_period('M')
    
    # Monthly aggregates
    monthly = df.groupby('month').agg(
        income=('amount', lambda x: x[x > 0].sum()),
        expenses=('amount', lambda x: x[x < 0].sum()),
        tx_count=('amount', 'count')
    ).reset_index()
    
    monthly['balance'] = monthly['income'] + monthly['expenses']
    monthly['month_str'] = monthly['month'].astype(str)
    
    # Category breakdown for latest month
    latest_month = df['month'].max()
    latest_df = df[df['month'] == latest_month]
    
    by_category = latest_df[latest_df['amount'] < 0].groupby('category').agg(
        total=('amount', lambda x: abs(x.sum())),
        count=('amount', 'count')
    ).sort_values('total', ascending=False).reset_index()
    
    # Save
    Path(output_dir).mkdir(exist_ok=True)
    monthly.to_csv(f'{output_dir}/monthly_report.csv', index=False)
    by_category.to_csv(f'{output_dir}/category_breakdown.csv', index=False)
    
    return {
        'monthly': monthly.to_dict('records'),
        'by_category': by_category.to_dict('records'),
        'latest_month': str(latest_month)
    }

if __name__ == '__main__':
    result = build_report('data/movimientos_categorized.csv')
    print(f"Report built for {result['latest_month']}")
    print(f"Categories: {len(result['by_category'])}")
