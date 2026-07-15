#!/usr/bin/env python3
import csv
import sys
import argparse
import random
from datetime import datetime, timedelta

def generate_transactions(days_history=30, starting_balance=5000.0, scenario="crunch"):
    """
    Generates a list of simulated transaction logs for a small business.
    """
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days_history)
    
    transactions = []
    current_date = start_date
    balance = starting_balance
    
    # Track the running ledger
    # Pre-populate starting balance as an initial transaction
    transactions.append({
        "date": start_date.strftime("%Y-%m-%d"),
        "transaction_id": "TXN_INIT",
        "type": "INFLOW",
        "amount": starting_balance,
        "category": "Initial_Balance",
        "description": "Starting business balance"
    })
    
    # We will simulate daily, weekly, and monthly transactions
    # Inflow:
    # - Daily Sales: random between $200 and $800 (usually positive cash flow)
    # Outflow:
    # - Daily overhead/other: random between $50 and $150
    # - Weekly utility/software: $150 every Wednesday
    # - Weekly supplier/inventory: $1000 every Monday
    # - Bi-weekly payroll: $2500 every other Friday
    # - Monthly rent: $1500 on the 1st of the month
    
    # If the scenario is 'crunch', we can simulate a decline in sales or a large upcoming payment
    sales_multiplier = 1.0 if scenario == "stable" else 0.45
    
    txn_counter = 1
    while current_date <= end_date:
        date_str = current_date.strftime("%Y-%m-%d")
        
        # 1. Daily Sales (Inflow)
        # Sales are slightly lower on weekends
        is_weekend = current_date.weekday() >= 5
        base_sales = random.uniform(150, 400) if is_weekend else random.uniform(400, 900)
        sales_amount = round(base_sales * sales_multiplier, 2)
        
        transactions.append({
            "date": date_str,
            "transaction_id": f"TXN_{txn_counter:05d}",
            "type": "INFLOW",
            "amount": sales_amount,
            "category": "Sales",
            "description": "Daily customer sales revenue"
        })
        txn_counter += 1
        
        # 2. Daily Overhead (Outflow)
        overhead = round(random.uniform(50, 120), 2)
        transactions.append({
            "date": date_str,
            "transaction_id": f"TXN_{txn_counter:05d}",
            "type": "OUTFLOW",
            "amount": overhead,
            "category": "Overhead",
            "description": "Daily operating expenses"
        })
        txn_counter += 1
        
        # 3. Weekly Supplier (Monday)
        if current_date.weekday() == 0: # Monday
            supplier_cost = 1200.0 if scenario == "crunch" else 800.0
            transactions.append({
                "date": date_str,
                "transaction_id": f"TXN_{txn_counter:05d}",
                "type": "OUTFLOW",
                "amount": supplier_cost,
                "category": "Suppliers",
                "description": "Weekly inventory restocking"
            })
            txn_counter += 1
            
        # 4. Weekly Software/Utilities (Wednesday)
        if current_date.weekday() == 2: # Wednesday
            transactions.append({
                "date": date_str,
                "transaction_id": f"TXN_{txn_counter:05d}",
                "type": "OUTFLOW",
                "amount": 150.00,
                "category": "Utilities",
                "description": "SaaS subscriptions and utilities"
            })
            txn_counter += 1
            
        # 5. Bi-weekly Payroll (Every second Friday)
        # We use current_date.timetuple().tm_yday to determine bi-weekly pattern
        days_since_epoch = (current_date - start_date).days
        if current_date.weekday() == 4 and (days_since_epoch // 7) % 2 == 0:
            transactions.append({
                "date": date_str,
                "transaction_id": f"TXN_{txn_counter:05d}",
                "type": "OUTFLOW",
                "amount": 2500.00,
                "category": "Payroll",
                "description": "Bi-weekly employee payroll"
            })
            txn_counter += 1
            
        # 6. Monthly Rent (1st of the month)
        if current_date.day == 1:
            transactions.append({
                "date": date_str,
                "transaction_id": f"TXN_{txn_counter:05d}",
                "type": "OUTFLOW",
                "amount": 1800.00,
                "category": "Rent",
                "description": "Monthly retail space lease"
            })
            txn_counter += 1
            
        current_date += timedelta(days=1)
        
    return transactions

def main():
    parser = argparse.ArgumentParser(description="Simulate a small business transaction CSV stream.")
    parser.add_argument("--days", type=int, default=30, help="Number of days of history to generate")
    parser.add_argument("--balance", type=float, default=6000.0, help="Starting balance at the beginning of the period")
    parser.add_argument("--scenario", choices=["stable", "crunch"], default="crunch", 
                        help="Scenario to simulate: 'stable' (healthy) or 'crunch' (dwindling cash)")
    parser.add_argument("--output", type=str, default=None, 
                        help="Output file path (default prints to stdout)")
    
    args = parser.parse_args()
    
    txns = generate_transactions(days_history=args.days, starting_balance=args.balance, scenario=args.scenario)
    
    fieldnames = ["date", "transaction_id", "type", "amount", "category", "description"]
    
    if args.output:
        with open(args.output, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(txns)
    else:
        # Stream to stdout
        writer = csv.DictWriter(sys.stdout, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(txns)

if __name__ == "__main__":
    main()
