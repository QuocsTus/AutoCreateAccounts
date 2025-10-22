# save as create_ms_account.py
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time, random

# --- Cấu hình thông tin muốn nhập ---
USERNAME = "your_desired_username_here"   # phần trước @ (ví dụ: myname123)
DOMAIN = "@outlook.com"                   # hoặc "@hotmail.com"
PASSWORD = "StrongP@ssw0rd!"
FIRST_NAME = "Nguyen"
LAST_NAME = "Van A"
# Sinh nhật (year, month, day) -> dùng format trang yêu cầu (thường select element)
BIRTH_YEAR = "1995"
BIRTH_MONTH = "1"  # tháng 1-12, có thể cần map tên
BIRTH_DAY = "15"
COUNTRY = "Vietnam"  # nếu cần chọn

SIGNUP_URL = "https://outlook.live.com/mail/0/?prompt=create_account"

# --- Helper: thử nhiều selector ---
def find_one_of(driver, locators, timeout=8):
    """
    locators: list of (By, selector) tuples
    """
    wait = WebDriverWait(driver, timeout)
    for by, sel in locators:
        try:
            el = wait.until(EC.presence_of_element_located((by, sel)))
            return el
        except Exception:
            continue
    return None


# --- Main flow ---
def main():
    # Khởi tạo Chrome (hiện cửa sổ để bạn có thể solve captcha nếu cần)
    options = webdriver.ChromeOptions()
    # Không chạy ở chế độ headless
    # options.add_argument("--start-maximized")
    driver = webdriver.Chrome(ChromeDriverManager().install(), options=options)
    driver.get(SIGNUP_URL)

    wait = WebDriverWait(driver, 15)

    try:
        # --- Bước 1: nhập username/email ---
        # Thử một số selector thông dụng (cập nhật nếu trang thay đổi)
        username_locators = [
            (By.CSS_SELECTOR, "input[name='login']"),
            (By.CSS_SELECTOR, "input[name='username']"),
            (By.CSS_SELECTOR, "input[type='email']"),
            (By.CSS_SELECTOR, "input#MemberName"),
            (By.CSS_SELECTOR, "input[name='MemberName']"),
            (By.XPATH, "//input[contains(@aria-label, 'Email')]"),
        ]
        username_input = find_one_of(driver, username_locators, timeout=12)
        if not username_input:
            print("Không tìm thấy ô username. Hãy kiểm tra selector hoặc tải lại trang.")
            return

        # điền email (username + domain)
        full_email = USERNAME + DOMAIN
        username_input.clear()
        username_input.send_keys(full_email)
        time.sleep(0.3 + random.random()*0.5)

        # Bấm nút Next (thử nhiều cách)
        next_locators = [
            (By.XPATH, "//input[@type='submit']"),
            (By.XPATH, "//button[contains(., 'Next') or contains(., 'Tiếp theo') or contains(., 'Next >')]"),
            (By.CSS_SELECTOR, "button[type='submit']"),
        ]
        next_btn = find_one_of(driver, next_locators, timeout=6)
        if not next_btn:
            print("Không tìm thấy nút Next sau khi nhập username.")
            return
        next_btn.click()
        time.sleep(1.0 + random.random()*0.7)

        # --- Bước 2: nhập password ---
        password_locators = [
            (By.CSS_SELECTOR, "input[name='passwd']"),
            (By.CSS_SELECTOR, "input[type='password']"),
            (By.XPATH, "//input[contains(@aria-label,'Password') or contains(@aria-label,'Mật khẩu')]"),
        ]
        pwd_input = find_one_of(driver, password_locators, timeout=10)
        if not pwd_input:
            print("Không tìm thấy ô password — trang có thể đã thay đổi hoặc cần xử lý xác minh trước.")
            return
        pwd_input.clear()
        pwd_input.send_keys(PASSWORD)
        time.sleep(0.3 + random.random()*0.4)

        # Click Next after password if present (or Create)
        try:
            next_btn = find_one_of(driver, next_locators, timeout=6)
            if next_btn:
                next_btn.click()
        except Exception:
            pass
        time.sleep(1.0 + random.random()*0.7)


        # --- Bước 3: nhập họ tên ---
        # tìm các ô First / Last name
        first_locators = [
            (By.CSS_SELECTOR, "input[name='FirstName']"),
            (By.CSS_SELECTOR, "input[name='firstName']"),
            (By.XPATH, "//input[contains(@aria-label,'First name') or contains(@aria-label,'Họ')]"),
        ]
        last_locators = [
            (By.CSS_SELECTOR, "input[name='LastName']"),
            (By.CSS_SELECTOR, "input[name='lastName']"),
            (By.XPATH, "//input[contains(@aria-label,'Last name') or contains(@aria-label,'Tên')]"),
        ]
        first_input = find_one_of(driver, first_locators, timeout=8)
        last_input = find_one_of(driver, last_locators, timeout=8)
        if first_input and last_input:
            first_input.clear(); first_input.send_keys(FIRST_NAME)
            time.sleep(0.2)
            last_input.clear(); last_input.send_keys(LAST_NAME)
            time.sleep(0.3)
            # next / submit
            submit = find_one_of(driver, next_locators, timeout=6)
            if submit:
                submit.click()
                time.sleep(1 + random.random()*0.6)
        else:
            print("Không tìm thấy ô họ/tên; UI có thể khác — vui lòng kiểm tra thủ công.")
            # continue anyway

        # --- Bước 4: chọn quốc gia & ngày sinh ---
        # Thao tác với select/options có thể cần click and choose value.
        # Dưới đây minh họa cách tìm select bằng name hoặc aria-label.
        def choose_select(locator_list, value_to_select):
            el = find_one_of(driver, locator_list, timeout=6)
            if not el:
                return False
            try:
                # click để mở dropdown
                el.click()
                time.sleep(0.4)
                # chọn option bằng text
                opt = driver.find_element(By.XPATH, f"//option[contains(., '{value_to_select}')]")
                opt.click()
                return True
            except Exception:
                return False

        # Thử chọn năm tháng ngày (selectors có thể khác; cần điều chỉnh theo UI thực tế)
        # Ví dụ:
        choose_select([(By.CSS_SELECTOR, "select[name='BirthMonth']"), (By.XPATH, "//select[contains(@aria-label,'Month')]")], BIRTH_MONTH)
        choose_select([(By.CSS_SELECTOR, "select[name='BirthDay']"), (By.XPATH, "//select[contains(@aria-label,'Day')]")], BIRTH_DAY)
        choose_select([(By.CSS_SELECTOR, "select[name='BirthYear']"), (By.XPATH, "//select[contains(@aria-label,'Year')]")], BIRTH_YEAR)

        time.sleep(0.5)


        # Cuối cùng: tìm nút Create / Next / Submit
        create_locators = [
            (By.XPATH, "//button[contains(., 'Create') or contains(., 'Create account') or contains(., 'Tạo')]"),
            (By.XPATH, "//input[@type='submit']"),
            (By.CSS_SELECTOR, "button[type='submit']"),
        ]
        create_btn = find_one_of(driver, create_locators, timeout=8)
        if create_btn:
            create_btn.click()
            print("Đã bấm Create/Submit. Nếu có captcha/verify, bạn cần xử lý thủ công.")
        else:
            print("Không tìm thấy nút Create — dừng để kiểm tra UI thực tế.")

        # Kết thúc
        print("Script hoàn tất phần tự động (đã dừng ở bước cần tương tác thủ công nếu có).")
        # giữ trình duyệt mở để bạn thao tác
        time.sleep(300)

    finally:
        # driver.quit()  # nếu muốn đóng tự động thì bỏ comment
        pass

if __name__ == "__main__":
    main()
