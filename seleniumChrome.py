import csv
import argparse
import time
import re
from pathlib import Path
from typing import Dict, List, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    WebDriverException,
    ElementClickInterceptedException,
)
import pandas as pd
import sys
import logging
from selenium_stealth import stealth

month_map = {
    "01": "January", "1": "January",
    "02": "February", "2": "February",
    "03": "March", "3": "March",
    "04": "April", "4": "April",
    "05": "May", "5": "May",
    "06": "June", "6": "June",
    "07": "July", "7": "July",
    "08": "August", "8": "August",
    "09": "September", "9": "September",
    "10": "October",
    "11": "November",
    "12": "December"
}

# --- Cấu hình selector giống style bạn muốn ---
SELECTORS = {
    "email": {"by": By.CSS_SELECTOR, "value": "input[type='email']"},
    "password": {"by": By.CSS_SELECTOR, "value": "input[type='password']"},
    "birthdate": {
        "month": {"by": By.ID, "value": "BirthMonthDropdown"},
        "day": {"by": By.ID, "value": "BirthDayDropdown"},
        "year": {"by": By.ID, "value": "floatingLabelInput21"}
    },
    "firstname": {"by": By.CSS_SELECTOR, "value": "input[name='firstNameInput']"},
    "lastname": {"by": By.CSS_SELECTOR, "value": "input[name='lastNameInput']"}
}

def open_google_and_visit (target_url: str, headless: bool =False):
    options = webdriver.ChromeOptions()
    if headless:
        # options.add_argument("--headless=new") # chạy không hiển thị
        options.add_argument("--window-size = 1920,1080")
        
        # khởi tạo driver (webdriver-manager sẽ tự tải chromedriver phù hợp)
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    
    try:
        driver.get("https://www.google.com")
        
        time.sleep(1)
        
        driver.get(target_url)
        
        # time.sleep(3)
        
    finally:
        driver.quit()
        
def read_csv(filename: str) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    
    with open(filename, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        print(reader.fieldnames)
        for r in reader:
            # Lấy trực tiếp các cột, bỏ khoảng trắng dư thừa
            rows.append({
                "email": r["email"].strip(),
                "password": r["password"].strip(),
                "birthday": r["birthday"].strip(),  # giữ lại nếu cần dùng sau
                "name" : r["name"].strip(),
            })
            # return

    return rows

def _safe_find(driver: webdriver, by, value: str, wait_seconds: float) -> Optional[WebElement]:
    """
    Thử tìm element và trả về element nếu tìm được trong timeout, ngược lại trả None.
    Không raise exception ra bên ngoài (trừ trường hợp driver đã bị quit...).
    """
    try:
        return WebDriverWait(driver, wait_seconds).until(
            EC.presence_of_element_located((by, value))
        )
    except TimeoutException:
        return None
        
def find_and_fill(driver: webdriver.Chrome, 
                  selectors: Dict[str, Dict[str, object]], 
                  username: Optional[str], 
                  password: Optional[str], 
                  wait_seconds: int = 5) -> Dict[str, bool]:
    wait = WebDriverWait(driver, wait_seconds)
    
    results = {"email_filled": False, "password_filled": False}
    # Điền email
    if "email" in selectors and username is not None:
        sel = selectors["email"]
        try:
            el_email = WebDriverWait(driver, wait_seconds).until(
                EC.visibility_of_element_located((sel["by"], sel["value"]))
            )
            el_email.clear()
            el_email.send_keys(username)
            results["email_filled"] = True
        except Exception as e:
            logging.exception(f"Lỗi khi điền email: {e}")

    # Điền password
    if "password" in selectors and password is not None:
        sel = selectors["password"]
        try:
            el_pwd = WebDriverWait(driver, wait_seconds).until(
                EC.visibility_of_element_located((sel["by"], sel["value"]))
            )
            el_pwd.clear()
            el_pwd.send_keys(password)
            results["password_filled"] = True
        except Exception as e:
            logging.exception(f"Lỗi khi điền password: {e}")   
    return results

def fill_birthdate(driver, birthdate, birth_selector: dict, wait_seconds: int = 3):
    day, month_num, year = re.split(r"[-/]", birthdate)
    month_text = month_map[str(int(month_num))]  # Ví dụ: "7" → "July"

    def click_dropdown_and_choose(btn_selector, value_text):
        wait = WebDriverWait(driver, wait_seconds)

        # 1️⃣ Tìm và mở dropdown
        btn = _safe_find(driver, btn_selector["by"], btn_selector["value"], wait_seconds)
        if not btn:
            raise Exception(f"Không tìm thấy dropdown button: {btn_selector}")
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
        time.sleep(0.3)

        try:
            wait.until(EC.element_to_be_clickable((btn_selector["by"], btn_selector["value"])))
            btn.click()
        except Exception:
            # fallback JS nếu click bị intercept
            driver.execute_script("arguments[0].click();", btn)
        time.sleep(0.5)

        # 2️⃣ Tìm các option chứa text
        xpath_variants = [
            f"//li[normalize-space(text())='{value_text}']",
            f"//div[normalize-space(text())='{value_text}']",
            f"//span[normalize-space(text())='{value_text}']",
            f"//*[contains(text(), '{value_text}')]"
        ]

        option = None
        for xp in xpath_variants:
            try:
                option = wait.until(EC.element_to_be_clickable((By.XPATH, xp)))
                if option:
                    break
            except:
                continue

        if not option:
            raise Exception(f"Không tìm thấy option '{value_text}' trong dropdown")

        # 3️⃣ Cuộn đến option và click
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", option)
        time.sleep(0.2)
        try:
            option.click()
        except Exception:
            driver.execute_script("arguments[0].click();", option)
        time.sleep(0.3)
        logging.info(f"✅ Đã chọn '{value_text}' trong dropdown.")

    # --- Month ---
    if "month" in birth_selector:
        click_dropdown_and_choose(birth_selector["month"], month_text)

    # --- Day ---
    if "day" in birth_selector:
        click_dropdown_and_choose(birth_selector["day"], str(int(day)))  # "01" -> "1"

    # --- Year ---
    if "year" in birth_selector:
        year_input = _safe_find(driver, birth_selector["year"]["by"], birth_selector["year"]["value"], wait_seconds)
        if year_input:
            try:
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", year_input)
                time.sleep(0.3)
                year_input.clear()
            except Exception:
                pass
            year_input.send_keys(year)
            time.sleep(0.2)
            # logging.info(f"✅ Đã nhập năm: {year}")
            
def fill_name(driver, name_selectors: dict, name: str, wait_seconds: int = 5):
    firstname, lastname = re.split(" ", name)
    
    wait = WebDriverWait(driver, wait_seconds)
    # --- Điền firstname ---
    if "firstname" in name_selectors:
        sel = name_selectors["firstname"]
        el_first = _safe_find(driver, sel["by"], sel["value"], wait_seconds)
        if el_first:
            try:
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el_first)
                el_first.clear()
            except Exception:
                pass
            el_first.send_keys(firstname)
            # logging.info(f"✅ Đã nhập Firstname: {firstname}")
        else:
            # logging.warning("⚠️ Không tìm thấy ô Firstname!")
            print("Error: Không tìm thấy ô Firstname")

    # --- Điền lastname ---
    if "lastname" in name_selectors:
        sel = name_selectors["lastname"]
        el_last = _safe_find(driver, sel["by"], sel["value"], wait_seconds)
        if el_last:
            try:
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el_last)
                el_last.clear()
            except Exception:
                pass
            el_last.send_keys(lastname)
            # logging.info(f"✅ Đã nhập Lastname: {lastname}")
        else:
            # logging.warning("⚠️ Không tìm thấy ô Lastname!")
            print("Error: Không tìm thấy ô Lastname")
            
def click_submit_button(driver, wait_seconds: int = 10):
    try:
        wait = WebDriverWait(driver, wait_seconds)
        submit_btn = wait.until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "button[data-testid='primaryButton']"))
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", submit_btn)
        time.sleep(0.3)
        try:
            submit_btn.click()
        except Exception:
            driver.execute_script("arguments[0].click();", submit_btn)
        logging.info("🚀 Đã nhấn Submit.")
        time.sleep(1)
    except Exception as e:
        logging.error(f"❌ Không tìm thấy hoặc click được nút Submit: {e}")
    

def process_account(accounts: List[Dict[str, str]], url: str, headless: bool):
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--start-maximized")

    # --- Ẩn dòng cảnh báo “Chrome is being controlled…” ---
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)

    # --- Ẩn navigator.webdriver ---
      
    options.add_argument("--disable-blink-features")
    options.add_argument("--disable-blink-features=AutomationControlled")

    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    
    stealth(driver,
        languages=["en-US", "en"],
        vendor="Google Inc.",
        platform="Win32",
        webgl_vendor="Intel Inc.",
        renderer="Intel Iris OpenGL Engine",
        fix_hairline=True,
    )
    
    try: 
        driver.get("https://www.google.com")
        
        # driver.get("about:blank")
        # driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        #     "source": """
        #         Object.defineProperty(navigator, 'webdriver', {
        #         get: () => undefined
        #         });
        #         window.chrome = { runtime: {} };
        #         Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
        #         Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
        #     """
        # })
        time.sleep(1)
        
        driver.get(url)
        
        time.sleep(3)
        result = []
        
        for i, acc in enumerate(accounts, start = 1):
            try:
                print(f"{i}: {acc['email']} - {acc['password']} - {acc['birthday']}")
                username_selector = SELECTORS.get('email')
                if username_selector:
                    find_and_fill(driver, SELECTORS, acc["email"], None, wait_seconds=3)
                    click_submit_button(driver)

                password_selector = SELECTORS.get("password")
                if password_selector:
                    find_and_fill(driver, SELECTORS, None, acc["password"], wait_seconds=3)
                    click_submit_button(driver)
                    print(f"Đã điền password cho {acc['email']}")

                    
                # --- Bước 3: điền birthdate ---
                birth_selector = SELECTORS.get("birthdate")
                if birth_selector and acc["birthday"]:
                    
                    fill_birthdate(driver, acc["birthday"], birth_selector)
                    click_submit_button(driver)

                # --- Bước 4: Điền họ tên ---
                fill_name(driver, SELECTORS, acc["name"])
                click_submit_button(driver)   

                time.sleep(1)
                
                # time.sleep(100)
            except Exception as e:
                logging.exception(f"Lỗi khi điền form cho {acc['email']}")
                continue
    finally:
        driver.quit()
            

if __name__ == "__main__":
    # file_account = "./Data/emails.csv"
    file_account = "emails.csv"
    
    url = "https://outlook.live.com/mail/0/?prompt=create_account"
    headless_flag = "--headless" in sys.argv
    accounts = read_csv(file_account)

    process_account(accounts, url, headless=headless_flag)
    