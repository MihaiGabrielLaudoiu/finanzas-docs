# Finanzas Personales — Documentación y Scripts (Datos Sintéticos)

[English](README.md) | [Español](README.es.md)

[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://python.org)
[![pandas](https://img.shields.io/badge/pandas-2.0%2B-150458.svg)](https://pandas.pydata.org)
[![Firefly III](https://img.shields.io/badge/Firefly%20III-integration-FF6B35.svg)](https://firefly-iii.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg)](https://docker.com)

**Solo documentación con datos sintéticos** — este repositorio contiene scripts sanitizados, diagramas de arquitectura, y documentación para el sistema de automatización de finanzas personales que corre en el servidor home lab. **Todos los datos financieros reales (CSV, Excel, PDFs, extractos bancarios) han sido eliminados y reemplazados con ejemplos sintéticos.**

---

## 🎯 Qué es esto

Un **pipeline de automatización de finanzas personales** que:
1. **Importa** extractos bancarios (Revolut, OpenBank, etc.) desde PDF/CSV
2. **Categoriza** transacciones usando reglas de Firefly III + heurísticas ML personalizadas
3. **Genera** informes mensuales PDF con gráficos, presupuestos, y seguimiento de inversiones
4. **Sincroniza** con Firefly III (auto-hospedado) para contabilidad de doble entrada
5. **Alerta** sobre anomalías (cargos duplicados, cambios de precio en suscripciones, excesos de presupuesto)

> ⚠️ **Sin datos financieros reales en este repo.** El sistema en producción procesa extractos reales (2024-2026), pero esta documentación usa **ejemplos sintéticos** únicamente.

---

## 🏗 Arquitectura

```mermaid
flowchart LR
    subgraph Input["📥 Fuentes de Entrada"]
        REVOLUT["Revolut PDF\nextractos mensuales"]
        OPENBANK["OpenBank CSV\nexportación"]
        MANUAL["Entrada manual\nefectivo / otros"]
    end

    subgraph Import["🔄 Importar y Normalizar"]
        IMPORT_PY["importar_extracto.py\nPDF → DataFrame\n+ revolut_pdf.py"]
        NORMALIZE["Normalizar columnas:\nfecha, importe, divisa,\ndescripción, pista_categoría"]
    end

    subgraph Categorize["🏷 Categorizar"]
        FIREFLY["Reglas Firefly III\n(vía API)"]
        CUSTOM["categorizar_firefly.py\nHeurísticas ML:\npatrones comerciante\npalabras clave\nrangos importe"]
        RULES["rules.yaml\nmapeos\ndefinidos por usuario"]
    end

    subgraph Store["💾 Almacenar y Sincronizar"]
        FIREFLY_DB[("Firefly III\nMariaDB")]
        LOCAL_CSV["movimientos_synthetic.csv\nbackup local"]
        LOCAL_XLSX["gastos_synthetic.xlsx\ntablas pivote"]
    end

    subgraph Report["📊 Informar y Analizar"]
        BUILD["build_report.py\nagregados mensuales"]
        PDF["informe_pdf.py\nReportLab → PDF\ngráficos + tablas"]
        INVEST["estudio.py\nseguimiento inversiones\ninterés compuesto"]
        BUDGET["add_budget.py\npresupuesto vs real"]
    end

    subgraph Alert["🚨 Alertas"]
        EMAIL["email_facturas.py\nSMTP → alertas"]
        ANOMALY["Detección duplicados\nCambios suscripción\nExceso presupuesto"]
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

**Flujo de datos:**
1. **Importar** — PDFs parseados (`revolut_pdf.py` usa `pdfplumber`), CSVs cargados → DataFrame unificado
2. **Categorizar** — Reglas Firefly III (vía API) + heurísticas personalizadas (`categorizar_firefly.py`: regex comerciante, mapeo palabras clave, buckets por importe) → cada transacción obtiene categoría
3. **Almacenar** — Sincronizado a Firefly III (MariaDB) + backups locales CSV/XLSX
4. **Informar** — PDF mensual con: gasto por categoría, presupuesto vs real, rendimiento inversiones, tendencia patrimonio neto
5. **Alertar** — Email en anomalías (cargos duplicados, subidas precio suscripción, presupuesto excedido)

---

## 📦 Stack Tecnológico (real, desde el código)

| Capa | Tecnología | Propósito |
|------|------------|-----------|
| **Core** | Python 3.11+ | Scripts |
| **Datos** | pandas 2.0+, openpyxl | DataFrame, I/O Excel |
| **PDF** | pdfplumber, ReportLab | Parsear PDFs banco, generar PDFs informe |
| **Contabilidad** | Firefly III (auto-hospedado) | Doble entrada, API REST |
| **BD** | MariaDB (Firefly) | Contabilidad persistente |
| **Gráficos** | matplotlib | Gráficos en PDFs informe |
| **Email** | smtplib + email.mime | Notificaciones alerta |
| **Config** | PyYAML | rules.yaml, budgets.yaml |
| **Scheduler** | systemd timers / cron | Automatización mensual |
| **Contenedor** | Docker Compose | Firefly III + MariaDB + importer |
| **Licencia** | **AGPL-3.0** | Copyleft para uso en red |

---

## 🚀 Scripts (ejemplos sanitizados)

### `importar_extracto.py` — Importar extractos bancarios

```python
#!/usr/bin/env python3
"""
Importar extractos bancarios desde PDF/CSV → DataFrame normalizado.
Uso: python importar_extracto.py --input ./extractos/ --output ./data/movimientos.csv
"""
import argparse
import pandas as pd
from pathlib import Path
from revolut_pdf import extract_revolut_transactions

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Asegurar columnas estándar: fecha, importe, divisa, descripción, pista_categoría"""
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
    parser.add_argument('--input', required=True, help='Directorio con archivos PDF/CSV')
    parser.add_argument('--output', required=True, help='CSV de salida')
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
        print(f"Importadas {len(combined)} transacciones → {args.output}")

if __name__ == '__main__':
    main()
```

### `categorizar_firefly.py` — Categorizar transacciones

```python
#!/usr/bin/env python3
"""
Categorizar transacciones usando reglas Firefly III + heurísticas personalizadas.
"""
import pandas as pd
import yaml
import re
from pathlib import Path

# Cargar reglas
with open('rules.yaml') as f:
    RULES = yaml.safe_load(f)

def categorize(row: pd.Series) -> str:
    desc = row['description'].lower()
    amount = abs(row['amount'])

    # 1. Coincidencia regla Firefly (comerciante exacto)
    for rule in RULES.get('merchants', []):
        if re.search(rule['pattern'], desc, re.IGNORECASE):
            return rule['category']

    # 2. Mapeo palabras clave
    for cat, keywords in RULES.get('keywords', {}).items():
        if any(kw.lower() in desc for kw in keywords):
            return cat

    # 3. Heurísticas basadas en importe
    if amount > 500:
        return 'Inversión / Compra grande'
    if amount < 5:
        return 'Gasto menor'

    return 'Sin categorizar'

def main():
    df = pd.read_csv('data/movimientos_synthetic.csv')
    df['category'] = df.apply(categorize, axis=1)
    df.to_csv('data/movimientos_categorized.csv', index=False)
    print(f"Categorizadas {len(df)} transacciones")

if __name__ == '__main__':
    main()
```

### `rules.yaml` (ejemplo)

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

### `informe_pdf.py` — Generar informe mensual PDF

```python
#!/usr/bin/env python3
"""
Generar informe mensual PDF financiero con gráficos.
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
    """Gráfico tarta: gasto por categoría."""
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

    # Filtrar mes actual
    current_month = df[df['date'].dt.to_period('M') == pd.Timestamp.now().to_period('M')]

    # Crear gráficos
    with tempfile.TemporaryDirectory() as tmpdir:
        chart_path = os.path.join(tmpdir, 'spending_pie.png')
        create_spending_chart(current_month, chart_path)

        # Construir PDF
        doc = SimpleDocTemplate('informe_mensual.pdf', pagesize=A4)
        styles = getSampleStyleSheet()
        story = []

        story.append(Paragraph('Informe Financiero Mensual', styles['Title']))
        story.append(Spacer(1, 12))

        # Tabla resumen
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
        print("PDF generado: informe_mensual.pdf")

if __name__ == '__main__':
    main()
```

---

## 🐳 Docker Compose (Stack Firefly III)

```yaml
# docker-compose.yml (sanitizado)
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

## 🖼 Capturas (datos sintéticos)

| Informe PDF Mensual — Página 1 | Informe PDF Mensual — Página 2 |
|:---------------------------:|:---------------------------:|
| ![Informe Página 1](docs/screenshots/informe_page1.png) | ![Informe Página 2](docs/screenshots/informe_page2.png) |

| Gasto por Categoría (Gráfico) | Presupuesto vs Real |
|:----------------------------:|:------------------:|
| ![Gráfico Gastos](docs/screenshots/gastos_categoria.png) | ![Presupuesto](docs/screenshots/presupuesto.png) |

> Todas las capturas usan **datos sintéticos** generados para documentación. Sin transacciones reales, importes, comercios, ni números de cuenta.

---

## 🔒 Seguridad y Privacidad

- **CERO datos financieros reales en este repo** — todos los CSVs, Excel, PDFs son ejemplos sintéticos
- **Datos de producción en servidor** — `/home/<user>/finanzas/*.csv`, `*.xlsx`, `*.pdf` están en gitignore
- **Secretos solo en `.env`** — `FIREFLY_APP_KEY`, `FIREFLY_DB_PASSWORD`, `FIREFLY_API_TOKEN`, credenciales SMTP
- **Firefly III en red aislada** — bridge `finance-net`, sin acceso externo directo
- **Alertas email vía SMTP** — credenciales solo en `.env`, nunca en código
- **AGPL-3.0** — si hosteas el generador de informes públicamente, debes ofrecer el código

---

## 📁 Estructura del Repositorio

```
finanzas-docs/
├── scripts/
│   ├── importar_extracto.py       # PDF/CSV → CSV normalizado
│   ├── revolut_pdf.py             # Extracción pdfplumber
│   ├── categorizar_firefly.py     # Categorización ML + reglas
│   ├── rules.yaml.example         # Plantilla reglas sanitizada
│   ├── build_report.py            # Agregados mensuales
│   ├── informe_pdf.py             # Generación PDF ReportLab
│   ├── estudio.py                 # Seguimiento inversiones
│   ├── add_budget.py              # Gestión presupuestos
│   └── email_facturas.py          # Alertas SMTP
├── data/
│   ├── movimientos_synthetic.csv  # Transacciones sintéticas
│   ├── gastos_synthetic.xlsx      # Tablas pivote sintéticas
│   └── budgets_synthetic.yaml     # Ejemplo presupuestos
├── docker-compose.example.yml     # Stack Firefly III (usar con .env)
├── .env.example                   # Solo placeholders
├── docs/
│   └── screenshots/               # Capturas datos sintéticos
├── LICENSE                        # AGPL-3.0
├── README.md                      # Este archivo (EN)
└── README.es.md                   # Versión en español
```

---

## 📄 Licencia

**GNU Affero General Public License v3.0 (AGPL-3.0)**

Ver [LICENSE](LICENSE) para texto completo. Esta licencia exige que si ejecutas una versión modificada en red, ofrezcas el código fuente correspondiente a los usuarios.

---

## 👤 Contacto

Mihai Gabriel Laudoiu — github.com/MihaiGabrielLaudoiu

---

## 📅 Origen

- **Inicio:** Octubre 2024
- **Servidor:** 192.0.2.10 (home lab)
- **Estado:** Corriendo en producción (automatización mensual via systemd timers)
- **Datos:** Extractos reales 2024-2026 (NO en este repo)

---

## Selector

[English](README.md) | [Español](README.es.md)
