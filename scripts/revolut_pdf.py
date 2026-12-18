#!/usr/bin/env python3
"""
Extract transactions from Revolut PDF statements using pdfplumber.
"""
import pdfplumber
import pandas as pd
import re
from pathlib import Path
from typing import List, Dict, Any

def extract_revolut_transactions(pdf_path: Path) -> pd.DataFrame:
    """
    Extract transactions from a Revolut PDF statement.
    Returns DataFrame with columns: Fecha, Importe, Divisa, Descripción, Categoría
    """
    transactions = []
    
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue
            
            # Revolut PDF format: tables with transaction rows
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    if row and len(row) >= 5:
                        # Skip header rows
                        if row[0] and 'Fecha' in str(row[0]):
                            continue
                        try:
                            fecha = row[0]
                            descripcion = row[1] if len(row) > 1 else ''
                            importe_str = row[2] if len(row) > 2 else '0'
                            divisa = row[3] if len(row) > 3 else 'EUR'
                            categoria = row[4] if len(row) > 4 else ''
                            
                            # Clean amount
                            importe = float(importe_str.replace(',', '').replace('€', '').replace(' ', ''))
                            
                            transactions.append({
                                'Fecha': fecha,
                                'Descripción': descripcion,
                                'Importe': importe,
                                'Divisa': divisa,
                                'Categoría': categoria
                            })
                        except (ValueError, IndexError):
                            continue
    
    return pd.DataFrame(transactions)

if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        df = extract_revolut_transactions(Path(sys.argv[1]))
        print(df.to_string())
