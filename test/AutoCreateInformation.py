import csv
import random
import unicodedata
import re
from pathlib import Path

# ------------------ HÀM XỬ LÝ CHUỖI ------------------
def remove_accents(s: str) -> str:
    s = unicodedata.normalize('NFD', s)
    s = ''.join(ch for ch in s if unicodedata.category(ch) != 'Mn')
    return s

def sanitize_name(name: str) -> str:
    name = name.strip().lower()
    name = remove_accents(name)
    name = re.sub(r'[^a-z0-9\s\._-]+', '', name)
    name = re.sub(r'[\s_-]+', '.', name)
    name = re.sub(r'\.{2,}', '.', name).strip('.')
    name = re.sub(r'[^a-z0-9._]', '', name)
    if len(name) > 60:
        name = name[:60].rstrip('.')
    return name

def last_first_from_name(raw_name: str):
    parts = raw_name.strip().split()
    if not parts:
        return '', ''
    first = parts[0].lower()
    last = parts[-1].lower()
    first = remove_accents(first)
    last = remove_accents(last)
    first = re.sub(r'[^a-z0-9]', '', first)
    last = re.sub(r'[^a-z0-9]', '', last)
    return first, last

def initials_from_name(name: str):
    parts = [p for p in name.split('.') if p]
    if not parts:
        return ''
    initials = ''.join(p[0] for p in parts if p)
    return initials

# ------------------ SINH EMAIL ------------------
def make_variants(base: str, raw_name: str, year: str, count=20):
    variants = []
    first, last = last_first_from_name(raw_name)
    initials = initials_from_name(base)
    base_clean = base

    patterns = []
    if first and last:
        patterns += [
            f"{first}.{last}",
            f"{last}.{first}",
            f"{first[0]}{last}",
            f"{first}{last[0]}",
            f"{first}_{last}",
            f"{first}-{last}"
        ]
    elif first:
        patterns.append(first)
    else:
        patterns.append(base_clean)

    suffix_pool = [year, year[-2:], str(random.randint(10,99)), str(random.randint(100,999)),
                   ''.join(random.choices('abcdefghijklmnopqrstuvwxyz', k=2)),
                   ''.join(random.choices('0123456789abcdefghijklmnopqrstuvwxyz', k=3))]

    while len(variants) < count:
        base_pattern = random.choice(patterns)
        suffix = ""
        if random.random() < 0.7:
            suffix = random.choice(suffix_pool)
        sep = random.choice(["", ".", "_"]) if suffix else ""
        candidate = f"{base_pattern}{sep}{suffix}"

        candidate = re.sub(r'\.{2,}', '.', candidate).strip('.').lower()
        candidate = re.sub(r'[^a-z0-9._-]', '', candidate)
        if random.random() < 0.2:
            candidate = random.choice("xyz") + candidate
        if random.random() < 0.2:
            candidate += random.choice("abc")
        candidate = candidate[:64].rstrip('.')

        if candidate not in variants:
            variants.append(candidate)
    return variants

# ------------------ SINH NGÀY THÁNG ------------------
def random_day_month(year: str):
    month = random.randint(1, 12)
    if month == 2:
        day = random.randint(1, 28)
    elif month in [4, 6, 9, 11]:
        day = random.randint(1, 30)
    else:
        day = random.randint(1, 31)
    return f"{str(day).zfill(2)}/{str(month).zfill(2)}/{year}"

# ------------------ ĐỌC & GHI FILE ------------------
def read_names_with_years(filepath):
    if not Path(filepath).exists():
        print(f"⚠️ File '{filepath}' không tồn tại.")
        return []

    result = []
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = [p.strip() for p in line.split(',')]
            if len(parts) == 2:
                name, year = parts
            else:
                name, year = parts[0], "2000"
            result.append((name, year))
    return result

def save_to_csv(rows, filename):
    with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=['email', 'password', 'birthday', 'name'])
        writer.writeheader()
        for r in rows:
            writer.writerow(r)
# ------------------ CHƯƠNG TRÌNH CHÍNH ------------------
def generate_from_file():
    # 🧩 CẤU HÌNH Ở ĐÂY
    input_file = "../Data/input.txt"           # File chứa danh sách họ tên
    count = 20                         # Số email mỗi người
    default_password = "Password0000"  # Mật khẩu mặc định
    filename = "../Data/emails.csv"            # File CSV đầu ra

    data = read_names_with_years(input_file)
    if not data:
        print("Không có tên nào trong file — dừng chương trình.")
        return

    all_rows = []

    for raw_name, year in data:
        parts = raw_name.strip().split()
        if len(parts) >= 2:
            short_name = f"{parts[0]} {parts[-1]}"  # chỉ lấy Họ + Tên
        else:
            short_name = raw_name.strip()

        base = sanitize_name(short_name)
        emails = make_variants(base, short_name, year, count=count)
        for e in emails:
            birthday = random_day_month(year)
            all_rows.append({
                'email': e,
                'password': default_password,
                'birthday': birthday,
                'name': short_name
            })


    save_to_csv(all_rows, filename)
    print(f"\n✅ Đã sinh {len(all_rows)} email cho {len(data)} người. Lưu tại: {filename}")

# ------------------ MAIN ------------------
if __name__ == "__main__":
    generate_from_file()