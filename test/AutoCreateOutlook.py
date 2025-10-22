# create_outlook_account.py
import csv
import os
import random
import time
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

CSV_FILE = os.path.join("Low-code", "emails.csv")
FILE_NAME = r"C:\Users\OS\Downloads\Workspace\Low-code\emails.csv"
SIGNUP_URL = "https://outlook.live.com/mail/0/?prompt=create_account"

def random_day_month_for_year(year: int):
    month = random.randint(1, 12)
    if month == 2:
        day = random.randint(1, 28)
    elif month in (4, 6, 9, 11):
        day = random.randint(1, 30)
    else:
        day = random.randint(1, 31)
    return day, month, year

def read_csv_rows(filename=CSV_FILE):
    """Đọc CSV và trả về list dict với username, password, birthdate"""
    if not Path(filename).exists():
        raise FileNotFoundError(f"Không tìm thấy file: {filename}")
    
    rows_list = []
    with open(filename, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            username = row.get("email", "").split("@")[0].strip()
            password = row.get("password", "").strip()
            birthdate = row.get("birthday", "").strip()
            rows_list.append({
                "username": username,
                "password": password,
                "birthdate": birthdate
            })
    return rows_list

info_arr = read_csv_rows(FILE_NAME)
print(len(info_arr))

def create_account(array):
    for item in info_arr:
        user_n = item['username']
        passw = item['password']
        date = item['birthdate']
        print (item['username'])
        print (date)
        day, month, y = date.split('/' or '-')
        print (day, month, y)

create_account(info_arr)

# def main():
    
#     day, month, y = random_day_month_for_year(year)
#     birthday_str = f"{str(day).zfill(2)}/{str(month).zfill(2)}/{str(y)}"

#     print("\nChuẩn bị mở trình duyệt và điền form đăng ký Outlook...")
#     print(f"Email sẽ tạo: {full_email}")
#     print(f"Birthday (auto): {birthday_str}")
#     print(f"Họ tên: {fullname}")
#     print("LƯU Ý: Nếu trang hiện CAPTCHA hoặc yêu cầu xác minh, bạn cần can thiệp thủ công trong cửa sổ trình duyệt.\n")

#     with sync_playwright() as pw:
#         browser = pw.chromium.launch(headless=False)  # headful để bạn có thể can thiệp
#         context = browser.new_context()
#         page = context.new_page()
#         try:
#             page.goto(SIGNUP_URL, timeout=60000)
#             page.wait_for_timeout(1200)

#             ok = fill_signup_form(page, header, password, day, month, year, fullname)
#             if not ok:
#                 print("Quá trình tự động điền gặp trục trặc. Vui lòng kiểm tra trình duyệt hiển thị.")
#                 # vẫn tiếp tục để user can thiệp
#             else:
#                 # chờ thêm nếu cần (ví dụ xác minh)
#                 print("Đã gửi dữ liệu. Nếu xuất hiện CAPTCHA / xác minh, hoàn tất bằng tay. Đợi 30s...")
#                 try:
#                     # chờ một chút để server xử lý; nếu cần, người dùng can thiệp
#                     page.wait_for_timeout(30000)
#                 except Exception:
#                     pass

#             # Sau khi hoàn tất (hoặc user can thiệp), lưu lại vào CSV
#             row = {
#                 "header_email": header,
#                 "full_email": full_email,
#                 "birthday": birthday_str,
#                 "full_name": fullname,
#                 "created_at": datetime.utcnow().isoformat() + "Z"
#             }
#             read_csv_rows(row)
#             print(row)
#             print("\nNếu muốn tiếp tục tạo thêm tài khoản, chạy lại script hoặc tích hợp vòng lặp.")

#         except PWTimeout as e:
#             print("Timeout khi load trang:", e)
#         except Exception as e:
#             print("Lỗi khi tự động hóa:", e)
#         finally:
#             # Giữ browser mở  — đóng sau khi bạn xác nhận
#             print("\nLưu ý: Trình duyệt vẫn mở để bạn kiểm tra. Đóng thủ công khi xong.")
#             # browser.close()  # để người dùng kiểm tra, ta không tự động đóng

# print(read_csv_rows(FILE_NAME))
