#!/usr/bin/env python3
"""
Send email alerts for financial anomalies (duplicate charges, budget breaches, etc.).
"""
import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict

def send_alert(subject: str, body: str, to_email: str = None):
    """Send alert email via SMTP."""
    smtp_host = os.getenv('SMTP_HOST', 'smtp.example.com')
    smtp_port = int(os.getenv('SMTP_PORT', '587'))
    smtp_user = os.getenv('SMTP_USER')
    smtp_pass = os.getenv('SMTP_PASS')
    from_email = os.getenv('SMTP_FROM', smtp_user)
    
    if not all([smtp_user, smtp_pass, to_email]):
        print("SMTP config incomplete, skipping email")
        return False
    
    msg = MIMEMultipart()
    msg['From'] = from_email
    msg['To'] = to_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))
    
    try:
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
        print(f"Alert sent to {to_email}: {subject}")
        return True
    except Exception as e:
        print(f"Failed to send email: {e}")
        return False

def check_duplicate_charges(transactions_csv: str = 'data/movimientos_categorized.csv', 
                           window_days: int = 3, amount_tolerance: float = 0.01) -> List[Dict]:
    """Detect potential duplicate charges within a time window."""
    import pandas as pd
    df = pd.read_csv(transactions_csv)
    df['date'] = pd.to_datetime(df['date'])
    df = df[df['amount'] < 0].copy()  # Only expenses
    df['amount_abs'] = df['amount'].abs()
    
    duplicates = []
    for i, row in df.iterrows():
        mask = (
            (df['description'] == row['description']) &
            (df['amount_abs'] == row['amount_abs']) &
            (df.index != i) &
            ((df['date'] - row['date']).abs().dt.days <= window_days)
        )
        if mask.any():
            duplicates.append({
                'date': row['date'],
                'description': row['description'],
                'amount': row['amount_abs'],
                'matches': df[mask][['date', 'description', 'amount_abs']].to_dict('records')
            })
    
    return duplicates

def check_budget_breach(transactions_csv: str = 'data/movimientos_categorized.csv',
                       budgets_yaml: str = 'data/budgets.yaml') -> List[Dict]:
    """Check for budget overruns."""
    import yaml
    import pandas as pd
    
    with open(budgets_yaml) as f:
        budgets = yaml.safe_load(f) or {}
    
    if not budgets:
        return []
    
    df = pd.read_csv(transactions_csv)
    df['date'] = pd.to_datetime(df['date'])
    current_month = df[df['date'].dt.to_period('M') == pd.Timestamp.now().to_period('M')]
    spending = current_month[current_month['amount'] < 0].groupby('category')['amount'].sum().abs()
    
    breaches = []
    for cat, budget in budgets.items():
        spent = spending.get(cat, 0)
        if spent > budget:
            breaches.append({
                'category': cat,
                'budget': budget,
                'spent': spent,
                'overage': spent - budget,
                'pct': (spent / budget * 100) if budget > 0 else 0
            })
    
    return breaches

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--check-duplicates', action='store_true')
    parser.add_argument('--check-budgets', action='store_true')
    parser.add_argument('--email', help='Recipient email')
    args = parser.parse_args()
    
    alerts = []
    
    if args.check_duplicates:
        dups = check_duplicate_charges()
        if dups:
            alerts.append(f"DUPLICATE CHARGES DETECTED ({len(dups)}):\n" + 
                         "\n".join([f"  {d['date']} - {d['description']} - {d['amount']} EUR" for d in dups]))
    
    if args.check_budgets:
        breaches = check_budget_breach()
        if breaches:
            alerts.append(f"BUDGET BREACHES ({len(breaches)}):\n" +
                         "\n".join([f"  {b['category']}: {b['spent']:.2f}/{b['budget']:.2f} EUR ({b['pct']:.1f}%)" for b in breaches]))
    
    if alerts and args.email:
        body = "\n\n".join(alerts)
        send_alert("🚨 Financial Alerts", body, args.email)
    elif alerts:
        for alert in alerts:
            print(alert)

if __name__ == '__main__':
    main()
