"""
Chuyển đổi CSV lý thuyết → frontend/data.json
Chạy một lần trước khi mở frontend:
    python convert_data.py
"""

import json
import pandas as pd
from pathlib import Path

DATA_DIR = Path("data")
OUT_FILE = Path("frontend/data.json")

REQUIRED = ["book_series", "grade", "chapter", "lesson", "section", "type", "content", "keywords"]

def main():
    dfs = []
    for csv_file in sorted(DATA_DIR.glob("*.csv")):
        df = pd.read_csv(csv_file, encoding="utf-8")
        cols = [c for c in REQUIRED if c in df.columns]
        df = df[cols].copy()
        for col in REQUIRED:
            if col not in df.columns:
                df[col] = ""
        df["grade"]    = pd.to_numeric(df["grade"], errors="coerce").fillna(0).astype(int)
        df["content"]  = df["content"].fillna("").astype(str)
        df["keywords"] = df["keywords"].fillna("").astype(str)
        for col in ["type","chapter","lesson","section","book_series"]:
            df[col] = df[col].fillna("").astype(str)
        dfs.append(df)
        print(f"  Loaded {len(df):>5} rows from {csv_file.name}")

    combined = pd.concat(dfs, ignore_index=True)
    combined = combined[combined["content"].str.strip() != ""]
    combined = combined.drop_duplicates(subset=["content"]).reset_index(drop=True)

    # Tạo full_text để search trong JS
    combined["full_text"] = (
        combined["chapter"] + " " +
        combined["lesson"]  + " " +
        combined["section"] + " " +
        combined["content"] + " " +
        combined["keywords"]
    ).str.lower()

    records = combined.to_dict(orient="records")
    OUT_FILE.parent.mkdir(exist_ok=True)
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, separators=(",", ":"))

    size_kb = OUT_FILE.stat().st_size / 1024
    print(f"\n✅ Xuất {len(records)} mục → {OUT_FILE}  ({size_kb:.0f} KB)")

if __name__ == "__main__":
    print("Đang chuyển đổi dữ liệu CSV → JSON...\n")
    main()
    print("\nXong! Mở frontend/index.html bằng trình duyệt.")
