import re
import json
import pandas as pd
import numpy as np
from rapidfuzz import fuzz, process
from datetime import timedelta


def loan_main(df: pd.DataFrame, keyword_file: str, nbfc_file: str) -> pd.DataFrame:

    df_loan = df.copy()
    df_disb = df.copy()

    # ---------------- Load Keywords ----------------
    try:
        with open(keyword_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            emi_keywords = [k.lower() for k in data.get("emi_keywords", [])]
            emi_exclude = [k.lower() for k in data.get("emi_exclude_keywords", [])]
            disb_prefilter = [k.lower() for k in data.get("pre_filter_keywords", [])]
            disb_exclude = [k.lower() for k in data.get("loan_disbursement_exclude_keywords", [])]
            recovery_keywords = [k.lower() for k in data.get("recovery_keywords", [])]
            recovery_exclude = [k.lower() for k in data.get("recovery_exclude_keywords", [])]
    except:
        emi_keywords = emi_exclude = []
        disb_prefilter = disb_exclude = []
        recovery_keywords = recovery_exclude = []

    # ---------------- Load NBFC ----------------
    try:
        with open(nbfc_file, encoding='utf-8') as f:
            nbfc_list = list({
                x.strip().lower()
                for line in f if line.strip()
                for x in line.split(',')
            })
    except:
        nbfc_list = []

    # ---------------- Clean DF ----------------
    df_loan.columns = [c.strip().lower() for c in df_loan.columns]
    df_disb.columns = df_loan.columns

    # df_loan.fillna("", inplace=True)

    narration_raw = df_loan.get("narration", "").astype(str)
    debits = pd.to_numeric(df_loan.get("debits", 0), errors="coerce").fillna(0)
    credits = pd.to_numeric(df_loan.get("credits", 0), errors="coerce").fillna(0)

    if "xns date" in df_loan.columns:
        xndate = pd.to_datetime(df_loan["xns date"], format='%d/%m/%Y', errors="coerce")
    else:
        xndate = pd.Series([pd.NaT] * len(df_loan))

    def clean_text(t):
        return re.sub(r'[^a-z]', '', str(t).lower())

    narr_clean = narration_raw.map(clean_text)

    cleaned_emi_keywords = {clean_text(k) for k in emi_keywords if clean_text(k)}
    cleaned_emi_exclude = {clean_text(k) for k in emi_exclude if clean_text(k)}
    cleaned_disb_prefilter = {clean_text(k) for k in disb_prefilter if clean_text(k)}
    cleaned_disb_exclude = {clean_text(k) for k in disb_exclude if clean_text(k)}
    cleaned_recovery_keywords = {clean_text(k) for k in recovery_keywords if clean_text(k)}
    cleaned_recovery_exclude = {clean_text(k) for k in recovery_exclude if clean_text(k)}
    cleaned_nbfc_list = [clean_text(x) for x in nbfc_list if clean_text(x)]

    # ---------------- Helper Functions ----------------
    def fuzzy_nbfc(n, cutoff=90):
        if not n:
            return False
        match = process.extractOne(
            n,
            cleaned_nbfc_list,
            scorer=fuzz.token_set_ratio,
            score_cutoff=cutoff
        )
        return match is not None

    def amount_similar(prev, curr):
        if prev <= 0 or curr <= 0:
            return False
        return abs(prev - curr) / prev <= 0.15

    def date_monthly(prev_date, curr_date):
        if pd.isna(prev_date) or pd.isna(curr_date):
            return False
        diff = abs((curr_date - prev_date).days)
        return 25 <= diff <= 35

    # ---------------- EMI Detection ----------------
    emi_result = []

    for idx, narr in narr_clean.items():
        raw = narration_raw.iloc[idx]
        debit = debits.iloc[idx]

        if debit <= 1000:
            emi_result.append("")
            continue

        if any(ex in narr for ex in cleaned_emi_exclude):
            emi_result.append("")
            continue

        emi_kw_match = any(k in narr for k in cleaned_emi_keywords) or \
                       re.search(r'(?<![A-Za-z])emi(?![A-Za-z])', raw, re.IGNORECASE)

        ach_raw = str(raw).lower()
        ach_match = re.search(
            r"(?<![A-Za-z0-9])(ach\d*|nach|achd|ecs)(?![A-Za-z0-9])",
            ach_raw,
            re.IGNORECASE
        )

        nbfc_match = fuzzy_nbfc(narr, 85)

        if emi_kw_match or ach_match or nbfc_match:
            emi_result.append("EMI")
            continue

        if "upi" in ach_raw:
            if not fuzzy_nbfc(narr, 99):
                emi_result.append("")
                continue
            emi_result.append("EMI")
            continue

        if idx > 0:
            prev_amt = debits.iloc[idx - 1]
            prev_narr = narr_clean.iloc[idx - 1]
            prev_date = xndate.iloc[idx - 1]
            curr_date = xndate.iloc[idx]

            narr_similar = fuzz.token_set_ratio(narr, prev_narr) >= 80
            nbfc_similar = fuzzy_nbfc(narr, 85)

            if (nbfc_similar or narr_similar) and \
               amount_similar(prev_amt, debit) and \
               date_monthly(prev_date, curr_date):
                emi_result.append("EMI")
                continue

        emi_result.append("")

    # ---------------- Loan Disbursement ----------------
    disb_result = []

    for idx, raw in df_disb["narration"].astype(str).items():
        narration_clean = str(raw).lower()
        narration_clean = re.sub(r'[^a-z0-9\s]', '', narration_clean)

        credit_val = credits.iloc[idx]

        if credit_val > 1000:

            if any(bad_kw in narration_clean for bad_kw in cleaned_disb_exclude):
                disb_result.append("")
                continue

            prefilter_hit = any(kw in narration_clean for kw in cleaned_disb_prefilter)

            if prefilter_hit:
                nbfc_hit = False
                for nbfc in nbfc_list:
                    if fuzz.token_set_ratio(narration_clean, nbfc.lower()) >= 80:
                        nbfc_hit = True
                        break

                if nbfc_hit:
                    disb_result.append("DISBURSEMENT")
                    continue

        disb_result.append("")

    # ---------------- Recovery ----------------
    rec_result = []

    for idx, raw in narration_raw.items():
        narr_merge = clean_text(raw)
        debit = debits.iloc[idx]

        if emi_result[idx] == "EMI":
            rec_result.append("")
            continue

        if debit <= 1000:
            rec_result.append("")
            continue

        if any(ex in narr_merge for ex in cleaned_recovery_exclude):
            rec_result.append("")
            continue

        if any(k in narr_merge for k in cleaned_recovery_keywords):
            rec_result.append("RECOVERY")
            continue

        rec_result.append("")

    # ---------------- Final Columns ----------------
    df_loan["EMI"] = emi_result
    df_loan["Loan_Disbursement"] = disb_result
    df_loan["Recovery"] = rec_result

    final_col = []
    for e, d, r in zip(df_loan["EMI"],
                       df_loan["Loan_Disbursement"],
                       df_loan["Recovery"]):
        if d:
            final_col.append("LOAN DISBURSEMENT")
        elif e:
            final_col.append("LOAN REPAYMENT")
        elif r:
            final_col.append("LOAN RECOVERY")
        else:
            final_col.append("")

    df_loan["loan_main"] = final_col

    df_loan.to_excel(
        r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Output\1234.xlsx",
        index=False
    )

    return df_loan


# ---------------- Run ----------------
input_file = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Input\778_IDBI_1 (1).xlsx"
keyword_file = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Input\keywords.json"
nbfc_file = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Input\nbfc.txt"

df = pd.read_excel(input_file)
loan_main(df, keyword_file, nbfc_file)

print("------------------------------THANK YOU----------------------------------")
print(input_file)