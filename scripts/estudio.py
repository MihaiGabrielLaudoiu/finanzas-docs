#!/usr/bin/env python3
"""
Investment tracking and compound interest calculations.
"""
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict

def compound_interest(principal: float, rate: float, years: int, monthly_contribution: float = 0) -> float:
    """Calculate compound interest with optional monthly contributions."""
    # Monthly compounding
    monthly_rate = rate / 12
    months = years * 12
    future_value = principal * (1 + monthly_rate) ** months
    if monthly_contribution > 0:
        future_value += monthly_contribution * (((1 + monthly_rate) ** months - 1) / monthly_rate)
    return future_value

def investment_projection(investments: List[Dict], years: int = 10) -> pd.DataFrame:
    """Project investment growth over time."""
    results = []
    for inv in investments:
        name = inv['name']
        principal = inv['principal']
        rate = inv['expected_return']
        monthly = inv.get('monthly_contribution', 0)
        
        for year in range(1, years + 1):
            value = compound_interest(principal, rate, year, monthly)
            results.append({
                'investment': name,
                'year': year,
                'projected_value': round(value, 2),
                'total_contributed': round(principal + monthly * 12 * year, 2),
                'gains': round(value - principal - monthly * 12 * year, 2)
            })
    
    return pd.DataFrame(results)

def main():
    # Example investments (synthetic)
    investments = [
        {'name': 'S&P 500 ETF', 'principal': 10000, 'expected_return': 0.08, 'monthly_contribution': 300},
        {'name': 'Crypto (BTC/ETH)', 'principal': 5000, 'expected_return': 0.15, 'monthly_contribution': 100},
        {'name': 'Real Estate REIT', 'principal': 3000, 'expected_return': 0.06, 'monthly_contribution': 0},
    ]
    
    df = investment_projection(investments, years=10)
    df.to_csv('data/investment_projection.csv', index=False)
    print("Investment projection saved to data/investment_projection.csv")
    print(df.head(15).to_string())

if __name__ == '__main__':
    main()
