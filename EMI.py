import re
import json
import pandas as pd
import numpy as np
from rapidfuzz import fuzz, process
# ================= FILE PATHS =================
input_file = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Input\1768989159442-ktRtCr9J6qyGrmg_1768989170549.xlsx"
output_file = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Output\emi.xlsx"
keyword_file = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Input\keywords.json"
nbfc_file = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Input\nbfc.txt"
# ================= SAFE COLUMN ACCESS =================
def get_series(df: pd.DataFrame, col: str, default=""):
    """Always return a Series with proper index."""
    if col in df.columns:
        return df[col]
    return pd.Series([default] * len(df), index=df.index)

# ================= TEXT CLEANER =================
def clean_text(text: str) -> str:
    return re.sub(r"[^a-z]", "", str(text).lower())
# ================= MAIN EMI FUNCTION =================
def loan_main(df: pd.DataFrame, keyword_file: str, nbfc_file: str) -> pd.DataFrame:
    df_loan = df.copy()
    # ---------- Normalize column names ----------
    df_loan.columns = [c.strip().lower() for c in df_loan.columns]

    # Fill ONLY object columns (avoids float dtype error)
    obj_cols = df_loan.select_dtypes(include=["object"]).columns
    df_loan[obj_cols] = df_loan[obj_cols].fillna("")
    # ---------- Load EMI keywords ----------
    try:
        with open(keyword_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            emi_keywords = [clean_text(k) for k in data.get("emi_keywords", [])]
            emi_exclude = [clean_text(k) for k in data.get("emi_exclude_keywords", [])]
    except Exception:
        emi_keywords, emi_exclude = [], []
    # ---------- Load NBFC list ----------
    try:
        with open(nbfc_file, encoding="utf-8") as f:
            nbfc_list = list({
                clean_text(x.strip())
                for line in f if line.strip()
                for x in line.split(",")
            })
    except Exception:
        nbfc_list = []

    # ---------- Safe Columns ----------
    narration_raw = get_series(df_loan, "narration", "").astype(str)
    debits = pd.to_numeric(get_series(df_loan, "debits", 0), errors="coerce").fillna(0)
    credits = pd.to_numeric(get_series(df_loan, "credits", 0), errors="coerce").fillna(0)

    # ---------- Date Column ----------
    if "xns date" in df_loan.columns:
        xndate = pd.to_datetime(df_loan["xns date"], format="%d/%m/%Y", errors="coerce")
    else:
        xndate = pd.Series([pd.NaT] * len(df_loan), index=df_loan.index)

    narr_clean = narration_raw.map(clean_text)

    # Convert keyword lists to sets for fast lookup
    emi_keywords_set = set(emi_keywords)
    emi_exclude_set = set(emi_exclude)

    # ---------- Helper Functions ----------
    def fuzzy_nbfc(text, cutoff=85):
        if not text or not nbfc_list:
            return False
        return process.extractOne(
            text,
            nbfc_list,
            scorer=fuzz.token_set_ratio,
            score_cutoff=cutoff
        ) is not None

    def amount_similar(a, b):
        return a > 0 and b > 0 and abs(a - b) / a <= 0.15

    def date_monthly(d1, d2):
        if pd.isna(d1) or pd.isna(d2):
            return False
        return 25 <= abs((d2 - d1).days) <= 35

    # ---------- EMI Detection ----------
    emi_result = []

    for i in range(len(df_loan)):

        narr = narr_clean.iloc[i]
        raw = narration_raw.iloc[i]
        debit = debits.iloc[i]

        # Ignore small debits
        if debit <= 1000:
            emi_result.append("")
            continue

        # Exclude keywords
        if any(ex in narr for ex in emi_exclude_set):
            emi_result.append("")
            continue

        # Direct keyword match
        kw_match = any(k in narr for k in emi_keywords_set)

        # EMI regex
        regex_emi = re.search(r'(?<![a-z])emi(?![a-z])', raw.lower())

        # ACH / NACH / ECS pattern
        ach_match = re.search(r'(?<![a-z0-9])(ach\d*|nach|ecs|achd)(?![a-z0-9])', raw.lower())

        # NBFC fuzzy match
        nbfc_match = fuzzy_nbfc(narr)

        # Direct EMI detection
        if kw_match or regex_emi or ach_match or nbfc_match:
            emi_result.append("EMI")
            continue

        # Pattern-based detection (monthly repeat)
        if i > 0:
            if (
                amount_similar(debits.iloc[i - 1], debit)
                and date_monthly(xndate.iloc[i - 1], xndate.iloc[i])
                and fuzz.token_set_ratio(narr, narr_clean.iloc[i - 1]) >= 80
            ):
                emi_result.append("EMI")
                continue

        emi_result.append("")

    # ---------- Final Columns ----------
    df_loan["EMI"] = emi_result
    df_loan["loan_main"] = np.where(df_loan["EMI"] == "EMI", "LOAN REPAYMENT", "")

    return df_loan

if __name__ == "__main__":

    try:
        df = pd.read_excel(input_file)
        result = loan_main(df, keyword_file, nbfc_file)
        result.to_excel(output_file, index=False)

        print(" Processing Complete!")
        print(f" Output saved to: {output_file}")

    except Exception as e:
        print(" Error occurred:")
        print(e)
