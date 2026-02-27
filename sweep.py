import re
import json
import pandas as pd
import numpy as np


# ===================================================================
# Load FD keywords from external JSON
# ===================================================================
def load_fd_keywords(keyword_file):
    with open(keyword_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    # ✅ Directly load from top-level JSON
    FD_OUT = [k.lower().strip() for k in data.get("FD_OUT_KEYWORDS", [])]
    FD_IN  = [k.lower().strip() for k in data.get("FD_IN_KEYWORDS", [])]

    print("FD_OUT_KEYWORDS:", FD_OUT)
    print("FD_IN_KEYWORDS:", FD_IN)

    return FD_OUT, FD_IN

# ===================================================================
# Helper
# ===================================================================
def clean_text(text):
    return re.sub(r'[^a-z0-9]', '', str(text).lower())


# ===================================================================
# MAIN FUNCTION
# ===================================================================
def autosweep_transaction(df, keyword_file):

    FD_OUT_KEYWORDS, FD_IN_KEYWORDS = load_fd_keywords(keyword_file)

    df_sweep = df.copy()
    df_sweep.columns = [c.strip().lower() for c in df_sweep.columns]

    # ✅ FIX: Fill only string columns (NOT numeric)
    str_cols = df_sweep.select_dtypes(include=["object", "string"]).columns
    df_sweep[str_cols] = df_sweep[str_cols].fillna("")

    # Ensure narration column exists
    if "narration" not in df_sweep.columns:
        alt_cols = ["description", "details", "txn narration", "transaction narration"]
        found = False
        for col in df_sweep.columns:
            if col.lower() in alt_cols:
                df_sweep.rename(columns={col: "narration"}, inplace=True)
                found = True
                break
        if not found:
            df_sweep["narration"] = ""

    narration_raw = df_sweep["narration"].astype(str)

    # Safe numeric handling
    debits = pd.to_numeric(
        df_sweep.get("debits", pd.Series([0]*len(df_sweep))),
        errors="coerce"
    ).fillna(0)

    credits = pd.to_numeric(
        df_sweep.get("credits", pd.Series([0]*len(df_sweep))),
        errors="coerce"
    ).fillna(0)

    auto_sweep = []
    reverse_sweep = []

    for idx in range(len(df_sweep)):

        raw = narration_raw.iloc[idx]
        debit = debits.iloc[idx]
        credit = credits.iloc[idx]

        cleaned = clean_text(raw)

        # FD OUT (Auto Sweep)
        if credit > 0 and any(k in cleaned for k in FD_OUT_KEYWORDS):
            auto_sweep.append("AUTO SWEEP")
        else:
            auto_sweep.append("")

        # FD IN (Reverse Sweep)
        if debit > 0 and any(k in cleaned for k in FD_IN_KEYWORDS):
            reverse_sweep.append("REVERSE SWEEP")
        else:
            reverse_sweep.append("")

    # Final Column
    sweep_col = []

    for a, rs in zip(auto_sweep, reverse_sweep):
        if a:
            sweep_col.append("SWEEP OUT")
        elif rs:
            sweep_col.append("SWEEP IN")
        else:
            sweep_col.append("")

    df_sweep["autosweep_main"] = sweep_col
    
    # Save output
    output_path = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Output\sweep.xlsx"
    df_sweep.to_excel(output_path, index=False)

    print("✅ Saved output →", output_path)

    return df_sweep


# ===================================================================
# RUN SCRIPT
# ===================================================================
if __name__ == "__main__":

    input_file = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Input\icici04.xlsx"
    keyword_file = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Input\keywords.json"

    df = pd.read_excel(input_file)
    result = autosweep_transaction(df, keyword_file)