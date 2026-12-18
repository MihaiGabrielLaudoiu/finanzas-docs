# Finanzas Personales — Documentación y Scripts (Datos Sintéticos)

[English](README.md) | [Español](README.es.md)

[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://python.org)
[![pandas](https://img.shields.io/badge/pandas-2.0%2B-150458.svg)](https://pandas.pydata.org)
[![Firefly III](https://img.shields.io/badge/Firefly%20III-integration-FF6B35.svg)](https://firefly-iii.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg)](https://docker.com)

**Documentation only with synthetic data** — this repository contains sanitized scripts, architecture diagrams, and documentation for the personal finance automation system running on the home lab server. **All real financial data (CSV, Excel, PDFs, bank statements) has been removed and replaced with synthetic examples.**

---

## 🎯 What is this?

A **personal finance automation pipeline** that:
1. **Imports** bank statements (Revolut, OpenBank, etc.) from PDF/CSV
2. **Categorizes** transactions using Firefly III rules + custom ML heuristics
3. **Generates** monthly PDF reports with charts, budgets, and investment tracking
4. **Syncs** with Firefly III (self-hosted) for double-entry accounting
5. **Alerts** on anomalies (duplicate charges, subscription price changes, budget overruns)

> ⚠️ **No real financial data in this repo.** The production system processes real bank statements (2024-2026), but this documentation uses **synthetic examples** only.

---

## 🏗 Architecture

```mermaid
flowchart LR
    subgraph Input["📥 Input Sources"]
        REVOLUT["Revolut PDF\nmonthly statements"]
        OPENBANK["OpenBank CSV\nexport"]
        MANUAL["Manual entry\ncash / other"]
    end

    subgraph Import["🔄 Import & Normalize"]
        IMPORT_PY["importar_extracto.py\nPDF → DataFrame\n+ revolut_pdf.py"]
        NORMALIZE["Normalize columns:\ndate, amount, currency,\ndescription, category_hint"]
    end

    subgraph Categorize["🏷 Categorize"]
        FIREFLY["Firefly III rules\n(via API)"]
        CUSTOM["categorizar_firefly.py\nML heuristics:\nmerchant patterns\nkeywords\namount ranges"]
        RULES["rules.yaml\nuser-defined\nmappings"]
    end

    subgraph Store["💾 Store & Sync"]
        FIREFLY_DB[("Firefly III\nMariaDB")]
        LOCAL_CSV["movimientos_synthetic.csv\nlocal backup"]
        LOCAL_XLSX["gastos_synthetic.xlsx\npivot tables"]
    end

    subgraph Report["📊 Report & Analyze"]
        BUILD["build_report.py\nmonthly aggregates"]
        PDF["informe_pdf.py\nReportLab → PDF\ncharts + tables"]
        INVEST["estudio.py\ninvestment tracking\ncompound interest"]
        BUDGET["add_budget.py\nbudget vs actual"]
    end

    subgraph Alert["🚨 Alerts"]
        EMAIL["email_facturas.py\nSMTP → alerts"]
        ANOMALY["Duplicate detection\nSubscription changes\nBudget breach"]
    end

    INPUT --> IMPORT_PY
    IMPORT_PY --> NORMALIZE
    NORMALIZE --> FIREFLY
    NORMALIZE --> CUSTOM
    FIREFLY --> RULES
    CUSTOM --> RULES
    FIREFLY --> FIREFLY_DB
    CUSTOM --> LOCAL_CSV
    NORMALIZE --> LOCAL_XLSX
    LOCAL_CSV --> BUILD
    LOCAL_XLSX --> BUILD
    BUILD --> PDF
    BUILD --> INVEST
    BUILD --> BUDGET
    PDF --> EMAIL
    ANOMALY --> EMAIL
```

**Data flow:**
1. **Import** — PDF statements parsed (`revolut_pdf.py` uses `pdfplumber`), CSV loaded → unified DataFrame schema
2. **Categorize** — Firefly III rules (via API) + custom heuristics (`categorizar_firefly.py`: merchant regex, keyword mapping, amount buckets) → each transaction gets category
3. **Store** — Synced to Firefly III (MariaDB) + local CSV/XLSX backups
4. **Report** — Monthly PDF with: spending by category, budget vs actual, investment performance, net worth trend
5. **Alert** — Email on anomalies (duplicate charges, subscription price hikes, budget exceeded)

---

## 📦 Tech Stack (real, from code)

| Layer | Technology | Purpose |
|-------|------------|---------|
| **Core** | Python 3.11+ | Scripts |
| **Data** | pandas 2.0+, openpyxl | DataFrame, Excel I/O |
| **PDF** | pdfplumber, ReportLab | Parse bank PDFs, generate report PDFs |
| **Accounting** | Firefly III (self-hosted) | Double-entry, REST API |
| **DB** | MariaDB (Firefly) | Persistent accounting |
| **Charts** | matplotlib | Charts in PDF reports |
| **Email** | smtplib + email.mime | Alert notifications |
| **Config** | PyYAML | rules.yaml, budgets.yaml |
| **Scheduler** | systemd timers / cron | Monthly automation |
| **Container** | Docker Compose | Firefly III + MariaDB + importer |
| **License** | **AGPL-3.0** | Copyleft for network use |

---

## 🚀 Scripts (sanitized examples)

### `importar_extracto.py` — Import bank statements

```python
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
```

### `categorizar_firefly.py` — Categorize transactions

```python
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
```

### `rules.yaml` (example)

```yaml
merchants:
  - pattern: "MERCADONA|CARREFOUR|LIDL|ALDI"
    category: "Supermercado"
  - pattern: "REPSOL|CEPSA|SHELL|BP"
    category: "Transporte: Combustible"
  - pattern: "NETFLIX|SPOTIFY|DISNEY|HBO"
    category: "Suscripciones: Streaming"
  - pattern: "GITHUB|GITLAB|JETBRAINS|ATLASSIAN"
    category: "Herramientas: Desarrollo"

keywords:
  "Alimentación: Restaurantes": ["restaurante", "café", "bar", "pizza", "burger"]
  "Transporte: Público": ["metro", "bus", "renfe", "ave", "taxi", "uber"]
  "Salud: Farmacia": ["farmacia", "farmacia"]
  "Ocio: Videojuegos": ["steam", "epic games", "gog.com", "playstation", "xbox"]
  "Inversión: Crypto": ["binance", "kraken", "coinbase", "bitstamp"]
```

### `informe_pdf.py` — Generate monthly PDF report

```python
#!/usr/bin/env python3
"""
Generate monthly PDF financial report with charts.
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import tempfile
import os

def create_spending_chart(df: pd.DataFrame, output_path: str):
    """Pie chart: spending by category."""
    spending = df[df['amount'] < 0].groupby('category')['amount'].sum().abs().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.pie(spending.values, labels=spending.index, autopct='%1.1f%%', startangle=90)
    ax.set_title('Gastos por Categoría')
    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close()

def main():
    df = pd.read_csv('data/movimientos_categorized.csv')
    df['date'] = pd.to_datetime(df['date'])

    # Filter current month
    current_month = df[df['date'].dt.to_period('M') == pd.Timestamp.now().to_period('M')]

    # Create charts
    with tempfile.TemporaryDirectory() as tmpdir:
        chart_path = os.path.join(tmpdir, 'spending_pie.png')
        create_spending_chart(current_month, chart_path)

        # Build PDF
        doc = SimpleDocTemplate('informe_mensual.pdf', pagesize=A4)
        styles = getSampleStyleSheet()
        story = []

        story.append(Paragraph('Informe Financiero Mensual', styles['Title']))
        story.append(Spacer(1, 12))

        # Summary table
        income = current_month[current_month['amount'] > 0]['amount'].sum()
        expenses = current_month[current_month['amount'] < 0]['amount'].sum()
        balance = income + expenses

        data = [
            ['Concepto', 'Importe (EUR)'],
            ['Ingresos', f'{income:,.2f}'],
            ['Gastos', f'{expenses:,.2f}'],
            ['Balance', f'{balance:,.2f}'],
        ]
        table = Table(data, colWidths=[10*cm, 6*cm])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#06B6D4')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ]))
        story.append(table)
        story.append(Spacer(1, 12))

        story.append(Image(chart_path, width=16*cm, height=12*cm))
        doc.build(story)
        print("PDF generated: informe_mensual.pdf")

if __name__ == '__main__':
    main()
```

---

## 🐳 Docker Compose (Firefly III stack)

```yaml
# docker-compose.yml (sanitized)
services:
  firefly:
    image: fireflyiii/core:latest
    container_name: firefly
    environment:
      APP_KEY: ${FIREFLY_APP_KEY}
      DB_HOST: firefly-db
      DB_PORT: 3306
      DB_DATABASE: firefly
      DB_USERNAME: firefly
      DB_PASSWORD: ${FIREFLY_DB_PASSWORD}
      TRUSTED_PROXIES: "**"
    volumes:
      - firefly_upload:/var/www/html/storage/upload
    networks:
      - finance-net
    depends_on:
      - firefly-db
    restart: unless-stopped

  firefly-db:
    image: mariadb:10.11
    container_name: firefly-db
    environment:
      MARIADB_ROOT_PASSWORD: ${MARIADB_ROOT_PASSWORD}
      MARIADB_DATABASE: firefly
      MARIADB_USER: firefly
      MARIADB_PASSWORD: ${FIREFLY_DB_PASSWORD}
    volumes:
      - firefly_db:/var/lib/mysql
    networks:
      - finance-net
    restart: unless-stopped

  firefly-importer:
    image: fireflyiii/data-importer:latest
    container_name: firefly-importer
    environment:
      FIREFLY_III_URL: http://firefly:80
      FIREFLY_III_TOKEN: ${FIREFLY_API_TOKEN}
    networks:
      - finance-net
    restart: unless-stopped

volumes:
  firefly_db:
  firefly_upload:

networks:
  finance-net:
    driver: bridge
```

---

## 🖼 Screenshots (synthetic data)

| Monthly PDF Report — Page 1 | Monthly PDF Report — Page 2 |
|:---------------------------:|:---------------------------:|
| ![Report Page 1](docs/screenshots/informe_page1.png) | ![Report Page 2](docs/screenshots/informe_page2.png) |

| Spending by Category (Chart) | Budget vs Actual |
|:----------------------------:|:------------------:|
| ![Spending Chart](docs/screenshots/gastos_categoria.png) | ![Budget](docs/screenshots/presupuesto.png) |

> All screenshots use **synthetic data** generated for documentation. No real transactions, amounts, merchants, or account numbers.

---

## 🔒 Security & Privacy

- **ZERO real financial data in this repo** — all CSVs, Excel files, PDFs are synthetic examples
- **Production data stays on server** — `/home/<user>/finanzas/*.csv`, `*.xlsx`, `*.pdf` are gitignored
- **Secrets in `.env` only** — `FIREFLY_APP_KEY`, `FIREFLY_DB_PASSWORD`, `FIREFLY_API_TOKEN`, SMTP credentials
- **Firefly III on isolated network** — `finance-net` bridge, no direct external access
- **Email alerts via SMTP** — credentials only in `.env`, never in code
- **AGPL-3.0** — if you host the report generator publicly, you must offer source

---

## 📁 Repository Structure

```
finanzas-docs/
├── scripts/
│   ├── importar_extracto.py       # PDF/CSV → normalized CSV
│   ├── revolut_pdf.py             # pdfplumber extraction
│   ├── categorizar_firefly.py     # ML + rules categorization
│   ├── rules.yaml.example         # Sanitized rules template
│   ├── build_report.py            # Monthly aggregates
│   ├── informe_pdf.py             # ReportLab PDF generation
│   ├── estudio.py                 # Investment tracking
│   ├── add_budget.py              # Budget management
│   └── email_facturas.py          # SMTP alerts
├── data/
│   ├── movimientos_synthetic.csv  # Synthetic transactions
│   ├── gastos_synthetic.xlsx      # Synthetic pivot tables
│   └── budgets_synthetic.yaml     # Example budgets
├── docker-compose.example.yml     # Firefly III stack (use with .env)
├── .env.example                   # Placeholders only
├── docs/
│   └── screenshots/               # Synthetic data screenshots
├── LICENSE                        # AGPL-3.0
├── README.md                      # This file (EN)
└── README.es.md                   # Spanish version
```

---

## 📄 License

**GNU Affero General Public License v3.0 (AGPL-3.0)**

See [LICENSE](LICENSE) for full text. This license requires that if you run a modified version over a network, you must offer the corresponding source code to users.

---

## 👤 Contact

Mihai Gabriel Laudoiu — github.com/MihaiGabrielLaudoiu

---

## 📅 Origin

- **Started:** October 2024
- **Server:** 192.0.2.10 (home lab)
- **Status:** Running in production (monthly automation via systemd timers)
- **Data:** 2024-2026 real statements (NOT in this repo)

---

## Selector

[English](README.md) | [Español](README.es.md)
