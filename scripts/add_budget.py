#!/usr/bin/env python3
"""
Budget management: create, update, and check budgets against actual spending.
"""
import yaml
import pandas as pd
from pathlib import Path

BUDGET_FILE = 'data/budgets.yaml'

def load_budgets() -> dict:
    """Load budgets from YAML file."""
    if Path(BUDGET_FILE).exists():
        with open(BUDGET_FILE) as f:
            return yaml.safe_load(f) or {}
    return {}

def save_budgets(budgets: dict):
    """Save budgets to YAML file."""
    with open(BUDGET_FILE, 'w') as f:
        yaml.dump(budgets, f, default_flow_style=False, allow_unicode=True)

def set_budget(category: str, amount: float):
    """Set budget for a category."""
    budgets = load_budgets()
    budgets[category] = amount
    save_budgets(budgets)
    print(f"Budget set: {category} = {amount} EUR")

def check_budgets(transactions_csv: str = 'data/movimientos_categorized.csv'):
    """Check actual spending vs budgets for current month."""
    budgets = load_budgets()
    if not budgets:
        print("No budgets configured.")
        return
    
    df = pd.read_csv(transactions_csv)
    df['date'] = pd.to_datetime(df['date'])
    current_month = df[df['date'].dt.to_period('M') == pd.Timestamp.now().to_period('M')]
    
    spending = current_month[current_month['amount'] < 0].groupby('category')['amount'].sum().abs()
    
    print(f"\n{'Categoría':<30} {'Presupuesto':>12} {'Gastado':>12} {'Restante':>12} {'%':>6}")
    print("-" * 78)
    
    for cat, budget in budgets.items():
        spent = spending.get(cat, 0)
        remaining = budget - spent
        pct = (spent / budget * 100) if budget > 0 else 0
        status = "⚠️" if pct > 100 else "✅" if pct > 80 else "✅"
        print(f"{cat:<30} {budget:>12.2f} {spent:>12.2f} {remaining:>12.2f} {pct:>5.1f}% {status}")

if __name__ == '__main__':
    import sys
    if len(sys.argv) == 3:
        set_budget(sys.argv[1], float(sys.argv[2]))
    else:
        check_budgets()
