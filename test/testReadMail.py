import csv
import os
from typing import List, Dict, Tuple

INPUT_CSV = "..\Low-code\emails.csv"  # đổi nếu file của bạn tên khác

def split_local_part(email_field: str) -> str:
    """
    Nếu email_field chứa '@' -> trả về phần trước '@'
    Ngược lại trả nguyên chuỗi (giả sử đó đã là header/local-part).
    """
    if not email_field:
        return ""
    email_field = email_field.strip()
    if "@" in email_field:
        return email_field.split("@", 1)[0]
    return email_field

def parse_birthday(bday: str) -> Tuple[str, str, str]:
    """
    Nhận dạng định dạng dd/mm/yyyy hoặc d/m/yyyy (cũng chấp nhận '-').
    Trả về (day, month, year) luôn ở dạng zero-padded cho day/month.
    Nếu không parse được -> trả ('', '', '').
    """
    if not bday:
        return "", "", ""
    b = bday.strip().replace("-", "/")
    parts = b.split("/")
    if len(parts) != 3:
        return "", "", ""
    day, month, year = parts
    # basic validation: phải là số
    if not (day.isdigit() and month.isdigit() and year.isdigit()):
        return "", "", ""
    day = day.zfill(2)
    month = month.zfill(2)
    return day, month, year

def read_email_csv(path: str) -> List[Dict]:
    records = []
    if not os.path.exists(path):
        raise FileNotFoundError(f"Không tìm thấy file: {path}")
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        # kiểm tra header minimal
        expected = {"email", "password", "birthday"}
        headers = set(h.strip().lower() for h in reader.fieldnames or [])
        if not expected.issubset(headers):
            raise ValueError(f"File CSV thiếu cột cần thiết. Cần có: {expected}. Tìm thấy: {headers}")

        for row in reader:
            raw_email_field = row.get("email") or row.get("Email") or ""
            password = row.get("password") or row.get("Password") or ""
            birthday_raw = row.get("birthday") or row.get("Birthday") or ""

            header = split_local_part(raw_email_field)
            day, month, year = parse_birthday(birthday_raw)

            rec = {
                "raw_email_field": raw_email_field.strip(),
                "header": header,
                "password": password.strip(),
                "birthday_raw": birthday_raw.strip(),
                "day": day,
                "month": month,
                "year": year
            }
            records.append(rec)
    return records

if __name__ == "__main__":
    rows = read_email_csv(INPUT_CSV)
    print(f"Đã đọc {len(rows)} dòng từ {INPUT_CSV}\n")
    for i, r in enumerate(rows, 1):
        print(f"{i}. header: {r['header']}\n   password: {r['password']}\n   birthday_raw: {r['birthday_raw']}  -> day={r['day']} month={r['month']} year={r['year']}\n")
