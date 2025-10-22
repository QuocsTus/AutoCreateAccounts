import csv
import time
import re
import random
import logging
from pathlib import Path
from typing import Dict, List, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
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

def make_chrome_driver(headless: bool = False, user_agent: Optional[str] = None):
    options = webdriver.ChromeOptions()

    # Avoid headless if possible for account flows; allow caller to force it
    if headless:
        options.add_argument("--headless=new")
        options.add_argument("--window-size=1920,1080")
    else:
        # start maximized (works for visible window)
        options.add_argument("--start-maximized")

    # Basic evasion options
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--disable-blink-features=AutomationControlled")

    # Language + UA
    if user_agent is None:
        user_agent = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/122.0.0.0 Safari/537.36")
    options.add_argument(f"user-agent={user_agent}")
    options.add_argument("--lang=en-US,en")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)

    # 1) CDP script: override navigator.webdriver + plugins + languages early
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {
            "source": """
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            Object.defineProperty(navigator, 'plugins', { get: () => [1,2,3,4,5] });
            Object.defineProperty(navigator, 'languages', { get: () => ['en-US','en'] });
            window.chrome = window.chrome || { runtime: {} };
            """
        }
    )

    # 2) selenium-stealth (additional tweaks)
    try:
        stealth(driver,
                languages=["en-US", "en"],
                vendor="Google Inc.",
                platform="Win32",
                webgl_vendor="Intel Inc.",
                renderer="Intel Iris OpenGL Engine",
                fix_hairline=True)
    except Exception:
        logging.exception("selenium-stealth failed (optional)")

    return driver

def human_wait_small():
    """Ngủ 0.6-1.4s để giả lập hành vi người dùng giữa các action nhỏ."""
    time.sleep(random.uniform(0.6, 1.4))

def human_wait_long():
    """Ngủ 1.8-3.5s để giả lập hành vi người dùng giữa các action lớn."""
    time.sleep(random.uniform(1.8, 3.5))
        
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
    try:
        return WebDriverWait(driver, wait_seconds).until(
            EC.presence_of_element_located((by, value))
        )
    except TimeoutException:
        return None
        
def find_and_fill(driver: webdriver.Chrome, selectors: Dict[str, Dict[str, object]],
                  username: Optional[str], password: Optional[str],
                  wait_seconds: int = 8) -> Dict[str, bool]:
    results = {"email_filled": False, "password_filled": False}
    if "email" in selectors and username:
        sel = selectors["email"]
        try:
            el_email = WebDriverWait(driver, wait_seconds).until(
                EC.visibility_of_element_located((sel["by"], sel["value"]))
            )
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el_email)
            human_wait_small()
            el_email.clear()
            human_wait_small()
            el_email.send_keys(username)
            results["email_filled"] = True
        except Exception:
            logging.exception("Lỗi khi điền email")

    if "password" in selectors and password:
        sel = selectors["password"]
        try:
            el_pwd = WebDriverWait(driver, wait_seconds).until(
                EC.visibility_of_element_located((sel["by"], sel["value"]))
            )
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el_pwd)
            human_wait_small()
            el_pwd.clear()
            human_wait_small()
            el_pwd.send_keys(password)
            results["password_filled"] = True
        except Exception:
            logging.exception("Lỗi khi điền password")
    return results

def fill_birthdate(driver, birthdate, birth_selector: dict, wait_seconds: int = 6):
    # Hỗ trợ nhiều định dạng: dd-mm-yyyy, dd/mm/yyyy, yyyy-mm-dd
    parts = re.split(r"[-/]", birthdate)
    if len(parts) == 3:
        # detect order: nếu year có 4 chữ số ở đầu -> yyyy-mm-dd
        if len(parts[0]) == 4:
            year, month_num, day = parts
        else:
            day, month_num, year = parts
    else:
        raise ValueError("birthdate format not recognized")

    month_text = month_map.get(str(int(month_num)), None)
    if month_text is None:
        raise ValueError("month not recognized")

    def click_dropdown_and_choose(btn_selector, value_text):
        btn = _safe_find(driver, btn_selector["by"], btn_selector["value"], wait_seconds)
        if not btn:
            raise Exception(f"Không tìm thấy dropdown button: {btn_selector}")
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
        human_wait_small()
        try:
            btn.click()
        except Exception:
            driver.execute_script("arguments[0].click();", btn)
        human_wait_small()

        xpath_variants = [
            f"//li[normalize-space(text())='{value_text}']",
            f"//div[normalize-space(text())='{value_text}']",
            f"//span[normalize-space(text())='{value_text}']",
            f"//*[contains(text(), '{value_text}')]"
        ]
        option = None
        for xp in xpath_variants:
            try:
                option = WebDriverWait(driver, wait_seconds).until(
                    EC.element_to_be_clickable((By.XPATH, xp))
                )
                if option:
                    break
            except Exception:
                continue

        if not option:
            raise Exception(f"Không tìm thấy option '{value_text}' trong dropdown")

        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", option)
        human_wait_small()
        try:
            option.click()
        except Exception:
            driver.execute_script("arguments[0].click();", option)
        human_wait_small()

    if "month" in birth_selector:
        click_dropdown_and_choose(birth_selector["month"], month_text)
    if "day" in birth_selector:
        click_dropdown_and_choose(birth_selector["day"], str(int(day)))
    if "year" in birth_selector:
        sel = birth_selector["year"]
        el = _safe_find(driver, sel["by"], sel["value"], wait_seconds)
        if el:
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
            human_wait_small()
            try:
                el.clear()
            except Exception:
                pass
            el.send_keys(year)
            human_wait_small()
            
def fill_name(driver, name_selectors: dict, name: str, wait_seconds: int = 6):
    # an toàn: firstname = first token; lastname = last token; middle ignored
    tokens = [t for t in re.split(r"\s+", name.strip()) if t]
    if not tokens:
        logging.warning("Tên rỗng")
        return
    firstname = tokens[0]
    lastname = tokens[-1] if len(tokens) > 1 else ""

    if "firstname" in name_selectors:
        sel = name_selectors["firstname"]
        el_first = _safe_find(driver, sel["by"], sel["value"], wait_seconds)
        if el_first:
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el_first)
            human_wait_small()
            try:
                el_first.clear()
            except Exception:
                pass
            el_first.send_keys(firstname)
            human_wait_small()

    if "lastname" in name_selectors and lastname:
        sel = name_selectors["lastname"]
        el_last = _safe_find(driver, sel["by"], sel["value"], wait_seconds)
        if el_last:
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el_last)
            human_wait_small()
            try:
                el_last.clear()
            except Exception:
                pass
            el_last.send_keys(lastname)
            human_wait_small()
            
def click_submit_button(driver, css_selector="button[data-testid='primaryButton']", wait_seconds: int = 8):
    try:
        wait = WebDriverWait(driver, wait_seconds)
        submit_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, css_selector)))
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", submit_btn)
        human_wait_small()
        try:
            submit_btn.click()
        except Exception:
            driver.execute_script("arguments[0].click();", submit_btn)
        human_wait_long()
        return True
    except Exception:
        logging.exception("Không tìm thấy hoặc click được nút Submit")
        return False

def process_account(accounts: List[Dict[str, str]], url: str, headless: bool):
    driver = make_chrome_driver(headless=headless)
    try:
        # start from about:blank to avoid immediate external referrers
        driver.get("about:blank")
        human_wait_small()
        driver.get(url)
        human_wait_long()

        for i, acc in enumerate(accounts, start=1):
            try:
                logging.info(f"Processing {i}: {acc['email']}")
                # Fill email and submit
                find_and_fill(driver, SELECTORS, acc["email"], None, wait_seconds=8)
                click_submit_button(driver)
                # wait a bit and look for password field
                human_wait_long()

                # Fill password and submit
                find_and_fill(driver, SELECTORS, None, acc["password"], wait_seconds=8)
                click_submit_button(driver)

                # Fill birthdate if needed
                if acc.get("birthday"):
                    fill_birthdate(driver, acc["birthday"], SELECTORS.get("birthdate", {}))
                    click_submit_button(driver)

                # Fill name (if required)
                if acc.get("name"):
                    fill_name(driver, SELECTORS, acc["name"])
                    click_submit_button(driver)

                # after completing, wait a human-like time before next account
                time.sleep(random.uniform(2.5, 5.5))

            except Exception:
                logging.exception(f"Lỗi khi xử lý account {acc.get('email')}")
                # Attempt to recover: go back to registration url instead of quitting
                try:
                    driver.get(url)
                    human_wait_long()
                except Exception:
                    pass
                continue
    finally:
        driver.quit()
        driver.quit()
            

if __name__ == "__main__":
    # file_account = "./Data/emails.csv"
    file_account = "emails.csv"
    
    url = "https://outlook.live.com/mail/0/?prompt=create_account"
    accounts = read_csv(file_account)

    process_account(accounts, url)
    