# import re
# import os
# import json
# import pandas as pd
# import numpy as np
# import time
# # from memory_profiler import profile
# # @profile
# def load_keywords(json_file):
#     try:
#         with open(json_file, 'r', encoding='utf-8') as f:
#             data = json.load(f)
#             recovery = [kw.lower() for kw in data.get("recovery_keywords", [])]
#             exclude = [kw.lower() for kw in data.get("recovery_exclude_keywords", [])]
#             return recovery, exclude
#     except FileNotFoundError:
#         print(f"Keywords JSON file not found: {json_file}")
#         return [], []
# # @profile
# def clean_narration(narration):
#     narration = str(narration).lower()
#     narration = re.sub(r'[^a-zA-Z0-9\s]', ' ', narration)
#     return re.sub(r'\s+', ' ', narration).strip()
# # @profile
# def extract_credit_debit(row):
#     amount = row.get('amount', "")
#     crdr = str(row.get('cr/dr', "") or row.get('type', "")).strip().upper()
#     credit = row.get('credits', "") or row.get('credit', "")
#     debit = row.get('debits', "") or row.get('debit', "")
#     if credit or debit:
#         return pd.to_numeric(debit, errors='coerce'), pd.to_numeric(credit, errors='coerce')
#     # amt = pd.to_numeric(amount, errors='coerce')
#     # if pd.isna(amt):
#     #     return np.nan, np.nan
#     # if crdr == 'CR':
#     #     return np.nan, amt
#     # elif crdr == 'DR':
#     #     return amt, np.nan
#     # return np.nan, np.nan
# # @profile
# # def classify_transaction(row, recovery_keywords, recovery_exclude_keywords):
# #     narration = clean_narration(row.get("narration", ""))
# #     narration_clean = narration.replace(" ", "")
# #     debit, _ = extract_credit_debit(row)
# #     debit = debit or 0

# #     for kw in recovery_exclude_keywords:
# #         pattern = r'\b' + re.escape(kw.lower()) + r'\b'
# #         if re.search(pattern, narration):
# #             return np.nan

# #     recovery_keywords_clean = [kw.lower().replace(" ", "") for kw in recovery_keywords]
# #     for kw in recovery_keywords_clean:
# #         if kw in narration_clean and debit > 0:
# #             return "Recovery"

# #     return np.nan



# def classify_transaction(row, recovery_keywords, recovery_exclude_keywords):
#     narration = clean_narration(row.get("narration", ""))
#     narration_clean = narration.replace(" ", "")

#     debit, _ = extract_credit_debit(row)

#     # SAFE conversion
#     debit = pd.to_numeric(debit, errors='coerce')
#     if pd.isna(debit):
#         debit = 0

#     # Exclude logic
#     for kw in recovery_exclude_keywords:
#         if not kw:
#             continue

#         try:
#             if re.search(r'\b' + re.escape(kw) + r'\b', narration):
#                 return np.nan
#         except re.error:
#             if kw in narration:
#                 return np.nan

#         if kw.replace(" ", "") in narration_clean:
#             return np.nan

#     # Recovery logic
#     for kw in recovery_keywords:
#         clean_kw = kw.replace(" ", "")
#         if clean_kw and clean_kw in narration_clean and debit > 1000:
#             if not any(e_kw.replace(" ", "") in narration_clean for e_kw in recovery_exclude_keywords):
#                 return "Recovery"

#     return np.nan

# # @profile
# def process_file(df, recovery_keywords, recovery_exclude_keywords):
#     df_input = df.copy()
#     df_input.columns = [col.lower().strip() for col in df_input.columns]
#     df_input = df_input.loc[:, ~df_input.columns.duplicated()]

#     str_cols = df_input.select_dtypes(include=['object']).columns
#     df_input[str_cols] = df_input[str_cols].fillna("")
#     num_cols = df_input.select_dtypes(include=['number']).columns
#     df_input[num_cols] = df_input[num_cols].fillna(0)

#     df["Ranjit_categ"] = df_input.apply(
#         lambda row: classify_transaction(row, recovery_keywords, recovery_exclude_keywords),
#         axis=1
#     )

#     return df
# # @profile
# def recovery_main(df, keywords_file):
#     recovery_keywords, recovery_exclude_keywords = load_keywords(keywords_file)
#     df_processed = process_file(df, recovery_keywords, recovery_exclude_keywords)
#     return df_processed





# if __name__ == "__main__":
#     st = time.time()

#     # 🔹 Give exact file path here
#     input_file = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Input\01.04.2017 TO 30.06.2017.xlsx"
    
#     # 🔹 Output file path
#     output_file = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Output\sample_output.xlsx"
    
#     # 🔹 Keywords file path
#     keywords_file = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Input\keywords.json"

#     if not os.path.exists(input_file):
#         print(f"Input file not found: {input_file}")

#     elif not os.path.exists(keywords_file):
#         print(f"Keywords file not found: {keywords_file}")

#     else:
#         try:
#             # 👇 Use read_excel if your file is .xlsx
#             df = pd.read_excel(input_file)

#             df_result = recovery_main(df, keywords_file)

#             # 👇 Save as Excel
#             df_result.to_excel(output_file, index=False)

#             print("File processed successfully!")
#             print(f"Output saved at: {output_file}")

#         except Exception as e:
#             print(f"Error processing file: {e}")

#     et = time.time()
#     print(f"Time taken: {et - st:.2f} seconds")

















import re
import os
import json
import pandas as pd
import numpy as np
import time


# -----------------------------
# Load Keywords
# -----------------------------
def load_keywords(json_file):
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        recovery = [kw.lower().strip() for kw in data.get("recovery_keywords", []) if kw]
        exclude = [kw.lower().strip() for kw in data.get("recovery_exclude_keywords", []) if kw]

        return recovery, exclude

    except Exception as e:
        print(f"Error loading keywords file: {e}")
        return [], []


# -----------------------------
# Clean Narration
# -----------------------------
def clean_narration(narration):
    narration = str(narration).lower()
    narration = re.sub(r'[^a-zA-Z0-9\s]', ' ', narration)
    return re.sub(r'\s+', ' ', narration).strip()


# -----------------------------
# Extract Debit / Credit Safely
# -----------------------------
def extract_credit_debit(row):
    credit = row.get('credits') or row.get('credit')
    debit = row.get('debits') or row.get('debit')

    if credit is not None or debit is not None:
        debit_val = pd.to_numeric(debit, errors='coerce')
        credit_val = pd.to_numeric(credit, errors='coerce')
        return debit_val, credit_val

    # Always return something (prevents NoneType error)
    return np.nan, np.nan


# -----------------------------
# Classification Logic
# -----------------------------
def classify_transaction(row, recovery_keywords, recovery_exclude_keywords):

    narration = clean_narration(row.get("narration", ""))
    narration_clean = narration.replace(" ", "")

    debit, _ = extract_credit_debit(row)

    debit = pd.to_numeric(debit, errors='coerce')
    if pd.isna(debit):
        debit = 0

    # Exclude logic
    for kw in recovery_exclude_keywords:
        if not kw:
            continue

        clean_kw = kw.replace(" ", "")

        if re.search(r'\b' + re.escape(kw) + r'\b', narration):
            return np.nan

        if clean_kw in narration_clean:
            return np.nan

    # Recovery logic
    for kw in recovery_keywords:
        clean_kw = kw.replace(" ", "")

        if clean_kw and clean_kw in narration_clean and debit > 1000:
            return "Recovery"

    return np.nan


# -----------------------------
# Process File
# -----------------------------
def process_file(df, recovery_keywords, recovery_exclude_keywords):

    df_input = df.copy()

    # Normalize column names
    df_input.columns = [col.lower().strip() for col in df_input.columns]
    df_input = df_input.loc[:, ~df_input.columns.duplicated()]

    # Fill missing values safely
    str_cols = df_input.select_dtypes(include=['object', 'string']).columns
    df_input[str_cols] = df_input[str_cols].fillna("")

    num_cols = df_input.select_dtypes(include=['number']).columns
    df_input[num_cols] = df_input[num_cols].fillna(0)

    # Apply classification
    df["Ranjit_categ"] = df_input.apply(
        lambda row: classify_transaction(row, recovery_keywords, recovery_exclude_keywords),
        axis=1
    )

    return df


# -----------------------------
# Main Recovery Function
# -----------------------------
def recovery_main(df, keywords_file):
    recovery_keywords, recovery_exclude_keywords = load_keywords(keywords_file)
    return process_file(df, recovery_keywords, recovery_exclude_keywords)


# ======================================================
#                MAIN EXECUTION
# ======================================================
if __name__ == "__main__":

    start_time = time.time()

    # 🔹 INPUT FILE (Change this only)
    input_file = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Input\01.04.2017 TO 30.06.2017.xlsx"

    # 🔹 OUTPUT FILE
    output_file = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Output\sample_output.xlsx"

    # 🔹 KEYWORDS FILE
    keywords_file = r"C:\Users\Dell\Desktop\INTERNSHIP\Categorization\Input\keywords.json"

    # -----------------------------
    # Validations
    # -----------------------------
    if not os.path.exists(input_file):
        print(f"Input file not found: {input_file}")

    elif not os.path.exists(keywords_file):
        print(f"Keywords file not found: {keywords_file}")

    else:
        try:
            os.makedirs(os.path.dirname(output_file), exist_ok=True)

            # Auto detect file type
            if input_file.lower().endswith(".csv"):
                df = pd.read_csv(input_file)
            elif input_file.lower().endswith((".xlsx", ".xls")):
                df = pd.read_excel(input_file)
            else:
                raise ValueError("Unsupported file format. Use CSV or Excel.")

            df_result = recovery_main(df, keywords_file)

            # Save in same format as input
            if output_file.lower().endswith(".csv"):
                df_result.to_csv(output_file, index=False)
            else:
                df_result.to_excel(output_file, index=False)

            print("✅ File processed successfully!")
            print(f"📁 Output saved at: {output_file}")

        except Exception as e:
            print(f"❌ Error processing file: {e}")

    end_time = time.time()
    print(f"⏱ Time taken: {end_time - start_time:.2f} seconds")