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

def create_budget_chart(df: pd.DataFrame, budgets: dict, output_path: str):
    """Bar chart: budget vs actual by category."""
    spending = df[df['amount'] < 0].groupby('category')['amount'].sum().abs()
    categories = list(budgets.keys())
    budget_vals = [budgets[c] for c in categories]
    actual_vals = [spending.get(c, 0) for c in categories]
    
    fig, ax = plt.subplots(figsize=(10, 6))
    x = range(len(categories))
    width = 0.35
    ax.bar([i - width/2 for i in x], budget_vals, width, label='Presupuesto', color='#06B6D4')
    ax.bar([i + width/2 for i in x], actual_vals, width, label='Real', color='#5DF08A')
    ax.set_xticks(x)
    ax.set_xticklabels(categories, rotation=45, ha='right')
    ax.set_ylabel('EUR')
    ax.set_title('Presupuesto vs Real')
    ax.legend()
    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close()

def main():
    df = pd.read_csv('data/movimientos_categorized.csv')
    df['date'] = pd.to_datetime(df['date'])

    # Filter current month
    latest_period = df['date'].dt.to_period('M').max()
    current_month = df[df['date'].dt.to_period('M') == latest_period]

    # Example budgets
    budgets = {
        'Supermercado': 400,
        'Transporte: Combustible': 150,
        'Suscripciones: Streaming': 50,
        'Alimentación: Restaurantes': 200,
        'Ocio: Videojuegos': 100,
    }

    # Create charts
    with tempfile.TemporaryDirectory() as tmpdir:
        spending_chart = os.path.join(tmpdir, 'spending_pie.png')
        budget_chart = os.path.join(tmpdir, 'budget_vs_actual.png')
        create_spending_chart(current_month, spending_chart)
        create_budget_chart(current_month, budgets, budget_chart)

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

        story.append(Image(spending_chart, width=16*cm, height=12*cm))
        story.append(Spacer(1, 12))
        story.append(Image(budget_chart, width=16*cm, height=12*cm))
        
        doc.build(story)
        print("PDF generated: informe_mensual.pdf")

if __name__ == '__main__':
    main()
