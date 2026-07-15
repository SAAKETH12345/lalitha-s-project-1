#!/usr/bin/env python3
import csv
import sys
import argparse
from datetime import datetime, timedelta
from collections import defaultdict
import statistics

def parse_ledger(stream_or_file):
    """
    Parses the CSV transaction stream or file and returns a list of transactions.
    """
    reader = csv.DictReader(stream_or_file)
    transactions = []
    
    for row in reader:
        # Parse fields
        row['amount'] = float(row['amount'])
        row['date_obj'] = datetime.strptime(row['date'], "%Y-%m-%d")
        transactions.append(row)
        
    # Sort transactions chronologically
    transactions.sort(key=lambda x: x['date_obj'])
    return transactions

def analyze_patterns(transactions):
    """
    Analyzes historical transactions to detect recurring patterns and cash flows.
    Returns:
      daily_flows: dict of category -> average daily amount (positive for inflow, negative for outflow)
      recurring_events: list of dicts describing non-daily recurring events:
        {category, type, avg_amount, interval_days, last_date}
    """
    if not transactions:
        return {}, []

    start_date = transactions[0]['date_obj']
    end_date = transactions[-1]['date_obj']
    total_days = max(1, (end_date - start_date).days + 1)
    
    # Group transactions by category and extract dates and amounts
    cat_data = defaultdict(list)
    for t in transactions:
        # Ignore initial balance for pattern analysis
        if t['category'] == 'Initial_Balance':
            continue
        cat_data[t['category']].append(t)
        
    daily_flows = {}
    recurring_events = []
    
    for category, txns in cat_data.items():
        # Get amounts (outflows signed negative for aggregation ease)
        amounts = [t['amount'] if t['type'] == 'INFLOW' else -t['amount'] for t in txns]
        avg_amount = statistics.mean(amounts)
        
        # Sort dates for this category
        dates = sorted([t['date_obj'] for t in txns])
        
        # If it occurs on most days, treat it as a daily flow
        occurrence_ratio = len(dates) / total_days
        if occurrence_ratio >= 0.7:
            # Daily average amount (aggregated over total days)
            daily_flows[category] = sum(amounts) / total_days
            continue
            
        # Check intervals for recurrence
        if len(dates) >= 2:
            deltas = [(dates[i] - dates[i-1]).days for i in range(1, len(dates))]
            median_delta = statistics.median(deltas)
            
            # Detect frequency
            interval = None
            if 6 <= median_delta <= 8:
                interval = 7  # Weekly
            elif 13 <= median_delta <= 15:
                interval = 14 # Bi-weekly
            elif 27 <= median_delta <= 32:
                interval = 30 # Monthly
                
            if interval:
                recurring_events.append({
                    "category": category,
                    "type": txns[0]['type'],
                    "avg_amount": abs(avg_amount),
                    "interval_days": interval,
                    "last_date": dates[-1]
                })
                
    return daily_flows, recurring_events

def project_cash_flow(current_balance, last_date, daily_flows, recurring_events, horizon_days=7):
    """
    Projects cash flow for the next N days.
    Returns a list of daily projection records.
    """
    projections = []
    balance = current_balance
    
    # Identify daily net flow
    daily_net = sum(daily_flows.values())
    
    for day in range(1, horizon_days + 1):
        projected_date = last_date + timedelta(days=day)
        date_str = projected_date.strftime("%Y-%m-%d")
        
        inflows = 0.0
        outflows = 0.0
        
        # Add daily baseline flows
        for cat, flow in daily_flows.items():
            if flow > 0:
                inflows += flow
            else:
                outflows += abs(flow)
                
        # Check for recurring events scheduled for this day
        triggered_events = []
        for event in recurring_events:
            last_date_event = event['last_date']
            days_since_last = (projected_date - last_date_event).days
            
            # If the days since last occurrence is a multiple of the recurrence interval
            if days_since_last > 0 and days_since_last % event['interval_days'] == 0:
                triggered_events.append(event['category'])
                amt = event['avg_amount']
                if event['type'] == 'INFLOW':
                    inflows += amt
                else:
                    outflows += amt
                    
        net_change = inflows - outflows
        balance += net_change
        
        projections.append({
            "day": day,
            "date": date_str,
            "starting_balance": balance - net_change,
            "inflows": inflows,
            "outflows": outflows,
            "net_change": net_change,
            "ending_balance": balance,
            "events": ", ".join(triggered_events) if triggered_events else "None"
        })
        
    return projections

def print_report(current_balance, last_date, daily_flows, recurring_events, projections):
    """
    Prints a beautiful summary report of the cash flow analysis and predictions.
    """
    print("=" * 80)
    print("                      QUANTUMCASH CORE ENGINE - FORECAST                     ")
    print("=" * 80)
    print(f"Analysis Date (Latest Ledger Entry): {last_date.strftime('%Y-%m-%d')}")
    print(f"Current Balance:                      ${current_balance:,.2f}")
    print("-" * 80)
    
    print("Detected Recurring Cash Flow Patterns:")
    # Daily flows
    for cat, flow in daily_flows.items():
        flow_type = "Inflow" if flow > 0 else "Outflow"
        print(f"  - [Daily] {cat:<12} | Avg {flow_type}: ${abs(flow):,.2f}/day")
        
    # Periodic flows
    for event in recurring_events:
        freq = "Weekly" if event['interval_days'] == 7 else "Bi-weekly" if event['interval_days'] == 14 else "Monthly"
        print(f"  - [{freq}] {event['category']:<11} | Avg {event['type']}: ${event['avg_amount']:,.2f} (Every {event['interval_days']} days)")
    
    if not daily_flows and not recurring_events:
        print("  - No clear recurring patterns detected in historical ledger.")
        
    print("-" * 80)
    print(f"{'Day':<4} | {'Date':<10} | {'Starting Bal':<13} | {'Inflows':<9} | {'Outflows':<9} | {'Ending Bal':<13} | {'Scheduled Events'}")
    print("-" * 80)
    
    crunch_detected = False
    crunch_day = None
    crunch_balance = 0.0
    
    for p in projections:
        # Format strings
        day_str = f"T+{p['day']}"
        date_str = p['date']
        start_bal = f"${p['starting_balance']:,.2f}"
        inflow_str = f"${p['inflows']:,.2f}"
        outflow_str = f"${p['outflows']:,.2f}"
        end_bal = f"${p['ending_balance']:,.2f}"
        events_str = p['events']
        
        # Color coding or alerting on balance dip
        if p['ending_balance'] < 0:
            end_bal = f"\033[91m{end_bal}\033[0m" # Red text in terminal if supported
            if not crunch_detected:
                crunch_detected = True
                crunch_day = p['date']
                crunch_balance = p['ending_balance']
                
        print(f"{day_str:<4} | {date_str:<10} | {start_bal:>13} | {inflow_str:>9} | {outflow_str:>9} | {end_bal:>13} | {events_str}")
        
    print("=" * 80)
    
    if crunch_detected:
        print("\033[91m")
        print("!" * 80)
        print("                      CRITICAL WARNING: CASH CRUNCH DETECTED                 ")
        print("!" * 80)
        print(f" Predicted Balance will DIP BELOW ZERO on: {crunch_day}")
        print(f" Estimated Shortfall: ${abs(crunch_balance):,.2f}")
        print(" Please arrange for line of credit or delay outgoing payments immediately.")
        print("!" * 80)
        print("\033[0m")
        sys.exit(1)
    else:
        print("\033[92m")
        print("*" * 80)
        print("                         CASH FLOW OUTLOOK: STABLE                           ")
        print("*" * 80)
        print(" No cash crunch detected within the 7-day forecast horizon.")
        print(" Balance is expected to remain positive.")
        print("*" * 80)
        print("\033[0m")
        sys.exit(0)

def main():
    parser = argparse.ArgumentParser(description="Forecast cash flows and detect upcoming cash crunches.")
    parser.add_argument("--input", type=str, default=None, 
                        help="Input CSV ledger file path (reads from stdin if omitted)")
    parser.add_argument("--horizon", type=int, default=7, 
                        help="Number of days ahead to project (default: 7)")
    
    args = parser.parse_args()
    
    # Read from file or stdin
    if args.input:
        with open(args.input, 'r') as f:
            transactions = parse_ledger(f)
    else:
        if sys.stdin.isatty():
            parser.print_help()
            print("\nError: Please provide a CSV ledger file via --input or pipe a CSV stream into stdin.")
            sys.exit(2)
        transactions = parse_ledger(sys.stdin)
        
    if not transactions:
        print("Error: No transaction history found in the input stream.")
        sys.exit(1)
        
    # Calculate current balance from ledger history
    balance = 0.0
    for t in transactions:
        if t['type'] == 'INFLOW':
            balance += t['amount']
        elif t['type'] == 'OUTFLOW':
            balance -= t['amount']
            
    last_date = transactions[-1]['date_obj']
    
    # Analyze history and run projections
    daily_flows, recurring_events = analyze_patterns(transactions)
    projections = project_cash_flow(balance, last_date, daily_flows, recurring_events, horizon_days=args.horizon)
    
    # Print the report
    print_report(balance, last_date, daily_flows, recurring_events, projections)

if __name__ == "__main__":
    main()
