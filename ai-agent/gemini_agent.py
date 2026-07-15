"""
Copyright (c) 2026 Gandikota Lalitha Subramanyam.
All rights reserved.
This software is the intellectual property of the author.
"""

#!/usr/bin/env python3
import os
import sys
import re
import argparse
import subprocess
from dotenv import load_dotenv
print("Copyright (c) 2026 Gandikota Lalitha Subramanyam. All rights reserved.")

# Resolve project root and set up environment loading
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
DOTENV_PATH = os.path.join(PROJECT_ROOT, ".env")
load_dotenv(DOTENV_PATH)

def run_predictor(input_file, horizon):
    """
    Runs the predictor.py script as a subprocess and captures its output and exit code.
    """
    predictor_path = os.path.join(PROJECT_ROOT, "core-engine", "predictor.py")
    if not os.path.exists(predictor_path):
        print(f"Error: Could not find predictor.py at {predictor_path}", file=sys.stderr)
        sys.exit(3)
        
    cmd = [sys.executable, predictor_path, "--horizon", str(horizon)]
    if input_file:
        cmd.extend(["--input", input_file])
        
    try:
        # Run subprocess and capture output
        # predictor.py exits with 1 on crunch, 0 on stable. We don't raise on check=True because we want the exit code.
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.returncode, result.stdout, result.stderr
    except Exception as e:
        print(f"Error executing predictor.py: {e}", file=sys.stderr)
        sys.exit(4)

def check_for_crunch(report_text):
    """
    Parses the report text to check if a cash crunch was warned about.
    """
    # Look for the warning header
    has_warning_header = "CRITICAL WARNING: CASH CRUNCH DETECTED" in report_text
    
    # Try parsing crunch day and balance
    crunch_day = None
    crunch_shortfall = None
    
    day_match = re.search(r"Predicted Balance will DIP BELOW ZERO on:\s*([\d-]+)", report_text)
    shortfall_match = re.search(r"Estimated Shortfall:\s*\$([\d,]+\.\d{2})", report_text)
    
    if day_match:
        crunch_day = day_match.group(1)
    if shortfall_match:
        crunch_shortfall = shortfall_match.group(1)
        
    return has_warning_header or (crunch_day is not None), crunch_day, crunch_shortfall

def generate_mock_loan_request(crunch_day, crunch_shortfall):
    """
    Generates a professional mock loan request for local offline verification.
    """
    shortfall_val = float(crunch_shortfall.replace(",", "")) if crunch_shortfall else 2000.0
    # Suggest a rounded-up amount for the loan (minimum $500 step)
    rounded_loan = int(((shortfall_val + 500) // 500) * 500)
    if rounded_loan < 1000:
        rounded_loan = 1000

    return f"""Subject: Short-Term Micro-Loan Request for Working Capital Support - [Company Name]

Dear [Bank Name] Loans Committee,

On behalf of [Company Name], I am writing to request a short-term micro-loan of ${rounded_loan:,.2f} to cover a temporary working capital gap.

Our financial forecasting tool, QuantumCash, has analyzed our ledger and predicted a temporary cash flow crunch. We have attached our 7-day cash flow forecast as proof of fiscal responsibility. Specifically:
- Shortfall Date: {crunch_day or "[Shortfall Date]"}
- Forecasted Shortfall: ${crunch_shortfall or "[Shortfall Amount]"}

This shortage is a temporary timing mismatch between our periodic payroll/supplier outflows and daily sales inflows, rather than an operational deficit. Based on our historical ledger:
1. Outflow Timing: The liquidity gap is triggered by upcoming critical outflows (such as payroll and/or supplier restocking invoices) which temporarily exceed our immediate reserves.
2. Inflow Recovery: Our business generates reliable recurring sales. Immediately following this mismatch, our daily customer inflows are projected to restore our cash balance to a healthy positive range.

We request a micro-loan of ${rounded_loan:,.2f} to maintain operational liquidity during this timing gap. We anticipate repaying the balance within 30 days as sales revenue clears.

Thank you for your consideration.

Sincerely,

[Authorized Representative Name]
[Title]
[Company Name]
[Contact Information]"""

def generate_loan_request(report_text, crunch_day, crunch_shortfall):
    """
    Uses the Gemini API to generate a professional micro-loan request.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("=" * 80, file=sys.stderr)
        print("ERROR: GEMINI_API_KEY is not set.", file=sys.stderr)
        print("To run this agent, please configure your API key. You can save it by running:", file=sys.stderr)
        print(f"echo GEMINI_API_KEY=your_key_here >> {DOTENV_PATH}", file=sys.stderr)
        print("=" * 80, file=sys.stderr)
        sys.exit(2)
        
    # Import google-genai package
    try:
        from google import genai
    except ImportError:
        print("Error: google-genai is not installed in the current environment.", file=sys.stderr)
        sys.exit(5)
        
    client = genai.Client()
    
    prompt = f"""
You are a Virtual Treasurer, an expert AI financial assistant representing a small business.
Our cash flow forecast tool has detected a temporary cash shortfall (cash crunch) where our balance will dip below zero.

Here is the complete cash flow forecast report from our core engine:
--------------------------------------------------------------------------------
{report_text}
--------------------------------------------------------------------------------

Your task:
Draft a professional, persuasive, data-driven, and clear micro-loan request letter/email to cover this short-term gap.

Guidelines for the draft:
1. Bank Placeholder: Use '[Bank Name]' as a placeholder for the lending institution throughout the letter. Do NOT hardcode 'DBS Bank' or any other specific bank.
2. Contact/Details Placeholders: Use exactly '[Authorized Representative Name]', '[Title]', '[Company Name]', and '[Contact Information]' as placeholders for the user's details.
3. Contextualize the Request & Fiscal Responsibility: Highlight the attached 7-day cash flow forecast as proof of fiscal responsibility. Identify the exact date ({crunch_day if crunch_day else 'the forecast date'}) the balance dips below zero and the estimated shortfall amount (${crunch_shortfall if crunch_shortfall else 'the shortfall amount'}) from the report.
4. Explaining the Gap: Clearly explain the temporary liquidity gap caused by the timing mismatch between payroll/supplier outflows and daily sales inflows.
5. Loan Details: Request a reasonable round-up loan amount to provide a safe buffer (e.g., if the shortfall is around ${crunch_shortfall if crunch_shortfall else '1,897.56'}, request a loan of $2,000 or $2,500 to maintain liquidity).
6. Tone: Data-driven, highly professional, transparent, corporate, and creditworthy.
7. Structure:
   - Clearly state the subject line at the top.
   - Include standard placeholders at the top/bottom (e.g., [Date], [Bank Name], [Authorized Representative Name], [Title], [Company Name], [Contact Information]) so it is ready for sending.
   
Output ONLY the drafted email/letter. Do not include conversational intros or outros, just print the draft.
"""

    try:
        response = client.models.generate_content(
            model='gemini-3.5-flash',
            contents=prompt
        )
        return response.text
    except Exception as e:
        print(f"Error communicating with Gemini API: {e}", file=sys.stderr)
        sys.exit(6)

def main():
    parser = argparse.ArgumentParser(description="Virtual Treasurer AI Agent: Detects cash crunches and drafts loan requests.")
    parser.add_argument("--input", type=str, default=None,
                        help="Input CSV ledger file path. If omitted, reads from stdin.")
    parser.add_argument("--horizon", type=int, default=7,
                        help="Number of days ahead to project (default: 7)")
    parser.add_argument("--mock", action="store_true",
                        help="Generate a mock response offline without calling the Gemini API.")
    
    args = parser.parse_args()
    
    report_text = ""
    is_crunch = False
    crunch_day = None
    crunch_shortfall = None
    
    if args.input:
        # Subprocess mode: Run predictor.py and capture output
        print(f"Running cash flow forecast on {args.input}...")
        exit_code, stdout, stderr = run_predictor(args.input, args.horizon)
        report_text = stdout
        if stderr:
            print(f"Predictor warnings/errors:\n{stderr}", file=sys.stderr)
        
        # Determine if crunch was detected (predictor exits with 1 on crunch)
        is_crunch, crunch_day, crunch_shortfall = check_for_crunch(report_text)
    else:
        # Piped mode: Read from stdin
        if sys.stdin.isatty():
            parser.print_help()
            print("\nError: Please provide a CSV file via --input or pipe the predictor report into stdin.")
            sys.exit(2)
            
        report_text = sys.stdin.read()
        is_crunch, crunch_day, crunch_shortfall = check_for_crunch(report_text)
        
    # Print the original report for visibility
    print(report_text)
    
    if is_crunch:
        print("\n" + "=" * 80)
        print("          VIRTUAL TREASURER: INITIATING MICRO-LOAN REQUEST DRAFT             ")
        print("=" * 80)
        print(f"Crunch detected on: {crunch_day or 'N/A'}")
        print(f"Shortfall amount:  ${crunch_shortfall or 'N/A'}")
        print("Drafting Micro-Loan Request...")
        print("-" * 80)
        
        if args.mock:
            draft = generate_mock_loan_request(crunch_day, crunch_shortfall)
        else:
            draft = generate_loan_request(report_text, crunch_day, crunch_shortfall)
            
        print(draft)
        print("=" * 80)
    else:
        print("\n" + "*" * 80)
        print("            VIRTUAL TREASURER: CASH FLOW OUTLOOK STABLE                      ")
        print("*" * 80)
        print("No cash crunch detected in forecast. No loan request is needed.")
        print("*" * 80)

if __name__ == "__main__":
    main()
