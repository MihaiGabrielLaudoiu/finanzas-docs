#!/usr/bin/env python3
"""
Categorize transactions using Firefly III rules + custom heuristics.
"""
import pandas as pd
import yaml
import re
from pathlib import Path

# Load rules
with open('rules.yaml') as f:
    RULES = yaml.safe_load(f)

def categorize(row: pd.Series) -> str:
    desc = row['description'].lower()
    amount = abs(row['amount'])

    # 1. Firefly rule match (exact merchant)
    for rule in RULES.get('merchants', []):
        if re.search(rule['pattern'], desc, re.IGNORECASE):
            return rule['category']

    # 2. Keyword mapping
    for cat, keywords in RULES.get('keywords', {}).items():
        if any(kw.lower() in desc for kw in keywords):
            return cat

    # 3. Amount-based heuristics
    if amount > 500:
        return 'Inversión / Compra grande'
    if amount < 5:
        return 'Gasto menor'

    return 'Sin categorizar'

def main():
    df = pd.read_csv('data/movimientos_synthetic.csv')
    df['category'] = df.apply(categorize, axis=1)
    df.to_csv('data/movimientos_categorized.csv', index=False)
    print(f"Categorized {len(df)} transactions")

if __name__ == '__main__':
    main()
