#!/usr/bin/env python3
"""
Import bank statements from PDF/CSV → normalized DataFrame.
Usage: python importar_extracto.py --input ./extractos/ --output ./data/movimientos.csv
"""
import argparse
import pandas as pd
from pathlib import Path
from revolut_pdf import extract_revolut_transactions

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure standard columns: date, amount, currency, description, category_hint"""
    column_map = {
        'Fecha': 'date',
        'Importe': 'amount',
        'Divisa': 'currency',
        'Descripción': 'description',
        'Categoría': 'category_hint',
    }
    return df.rename(columns=column_map)[['date', 'amount', 'currency', 'description', 'category_hint']]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', required=True, help='Directory with PDF/CSV files')
    parser.add_argument('--output', required=True, help='Output CSV path')
    args = parser.parse_args()

    all_dfs = []
    for file in Path(args.input).glob('*'):
        if file.suffix.lower() == '.pdf':
            df = extract_revolut_transactions(file)
        elif file.suffix.lower() == '.csv':
            df = pd.read_csv(file)
        else:
            continue
        all_dfs.append(normalize_columns(df))

    if all_dfs:
        combined = pd.concat(all_dfs, ignore_index=True)
        combined.to_csv(args.output, index=False)
        print(f"Imported {len(combined)} transactions → {args.output}")

if __name__ == '__main__':
    main()
