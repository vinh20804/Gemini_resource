import time
import datetime
import os
import shutil
import glob
import ctypes
import win32clipboard
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException, ElementClickInterceptedException

from config.selectors import GEMINI_CONFIG
from utils.browser_setup import init_driver_from_profile
from config.settings import PROFILES_DIR
from utils.helpers import read_json_content, CLIPBOARD_LOCK # Nhập LOCK để an toàn đa luồng

# --- HÀM HỖ TRỢ CLIPBOARD (WINDOWS API - DÙNG CHO CẢ FILE VÀ TEXT) ---
def copy_files_to_clipboard_windows(file_paths):
    class DROPFILES(ctypes.Structure):
        _fields_ = [("pFiles", ctypes.c_uint), ("pt", ctypes.c_long * 2), ("fNC", ctypes.c_int), ("fWide", ctypes.c_bool)]
    files = "\0".join(file_paths) + "\0\0"
    files_data = files.encode("utf-16le")
    pDropFiles = DROPFILES()
    pDropFiles.pFiles = ctypes.sizeof(DROPFILES)
    pDropFiles.fWide = True
    stg = ctypes.create_string_buffer(ctypes.sizeof(DROPFILES) + len(files_data))
    ctypes.memmove(stg, ctypes.byref(pDropFiles), ctypes.sizeof(DROPFILES))
    ctypes.memmove(ctypes.byref(stg, ctypes.sizeof(DROPFILES)), files_data, len(files_data))
    try:
        win32clipboard.OpenClipboard()
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32clipboard.CF_HDROP, stg.raw)
    finally:
        try: win32clipboard.CloseClipboard()
        except: pass

# --- HÀM CLICK AN TOÀN (CẬP NHẬT JS CLICK XUYÊN OVERLAY) ---
def safe_click(driver, xpath_primary, xpath_alt=None, xpath_alt2=None):
    wait = WebDriverWait(driver, 10)
    elem = None
    
    # Gom tất cả XPath vào một danh sách để thử lần lượt
    selectors = [xpath_primary, xpath_alt, xpath_alt2]
    
    for xpath in selectors:
        if not xpath: continue # Bỏ qua nếu tham số là None
        try:
            # Chờ phần tử xuất hiện trong DOM
            elem = wait.until(EC.presence_of_element_located((By.XPATH, xpath)))
            if elem:
                # Cuộn tới giữa màn hình để tránh bị các thanh công cụ che
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", elem)
                time.sleep(0.5)
                try:
                    elem.click()
                except:
                    # Nếu bị chặn bởi Overlay (cdk-overlay), dùng JS Click để ép bấm
                    driver.execute_script("arguments[0].click();", elem)
                return True # Click thành công thì thoát hàm
        except:
            continue # Thử XPath tiếp theo nếu cái này lỗi
            
    return False # Đã thử hết các XPath mà không thành công

def click_input_box(driver, wait):
    try:
        input_box = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, GEMINI_CONFIG["INPUT_BOX"])))
        try: input_box.click()
        except: driver.execute_script("arguments[0].click();", input_box)
        return input_box
    except: raise Exception("Không tìm thấy ô nhập liệu")

# --- HÀM CHÍNH: RUN STEP 1 ---
def run_step1_automation(profile_name, project_path, selected_sources, prompt_file_path, attachment_files, log_callback):
    log_callback(f"🤖 Bot {profile_name}: Đang khởi tạo...")
    
    # 1. Tạo thư mục download riêng biệt cho luồng này (Task Isolation)
    thread_download_dir = os.path.join(project_path, "temp_downloads")
    os.makedirs(thread_download_dir, exist_ok=True)

    # 2. Khởi tạo driver với folder download cô lập
    driver = init_driver_from_profile(profile_name, log_callback, download_dir=thread_download_dir)
    if not driver: return "❌ Lỗi Driver", None

    try:
        driver.get(GEMINI_CONFIG["URL"])
        wait = WebDriverWait(driver, 30)
        
        log_callback(f"🤖 Bot {profile_name}: Chờ trang Gemini load...")
        click_input_box(driver, wait)
        time.sleep(3)

        # --- BƯỚC 1: TOOL & DEEP RESEARCH (SONG NGỮ) ---
        try:
            # Ưu tiên tìm nút theo nhãn Anh/Việt
            tool_btn_alt = "/html/body/chat-app/main/side-navigation-v2/bard-sidenav-container/bard-sidenav-content/div[2]/div/div[2]/chat-window/div/input-container/div/input-area-v2/div/div/div[2]/toolbox-drawer/div/div/button"
            tool_btn_alt2= "/html/body/chat-app/main/side-navigation-v2/bard-sidenav-container/bard-sidenav-content/div[2]/div/div[2]/chat-window/div/input-container/div/input-area-v2/div/div/div[3]/toolbox-drawer/div/div/button"
            if not safe_click(driver, GEMINI_CONFIG["TOOL_BUTTON"], tool_btn_alt,tool_btn_alt2):
                log_callback(f"⚠️ Bot {profile_name}: Không tìm thấy menu Tool.")
            
            time.sleep(1)
            deep_opt_alt = "/html/body/div[8]/div/div/mat-card/mat-action-list/toolbox-drawer-item[1]/button"
            safe_click(driver, GEMINI_CONFIG["DEEP_RESEARCH_OPTION"], deep_opt_alt)
            time.sleep(2)
        except: pass

        # --- BƯỚC 2: CHỌN NGUỒN ---
        if selected_sources:
            log_callback(f"🤖 Bot {profile_name}: Đang cấu hình nguồn dữ liệu...")
            try:
                src_btn_alt = "//button[.//span[contains(text(), 'Sources') or contains(text(), 'Nguồn')]]"
                safe_click(driver, GEMINI_CONFIG["SOURCE_BUTTON"], src_btn_alt)
                time.sleep(2)
                src_map = {
                    "Google Search": GEMINI_CONFIG["SOURCE_CHECKBOX_SEARCH"],
                    "Google Drive":  GEMINI_CONFIG["SOURCE_CHECKBOX_DRIVE"],
                    "Gmail":         GEMINI_CONFIG["SOURCE_CHECKBOX_GMAIL"],
                    "Trò chuyện":    GEMINI_CONFIG["SOURCE_CHECKBOX_CHAT"]
                }
                for name, xpath in src_map.items():
                    if name in selected_sources:
                        try:
                            chk_box = driver.find_element(By.XPATH, xpath)
                            if chk_box.get_attribute("aria-checked") == "false":
                                driver.execute_script("arguments[0].click();", chk_box); time.sleep(0.5)
                        except: pass
                driver.find_element(By.TAG_NAME, "body").click()
            except: pass

        # --- BƯỚC 3: UPLOAD TÀI LIỆU ---
        if attachment_files:
            log_callback(f"🤖 Bot {profile_name}: Đang upload file...")
            abs_paths = [os.path.abspath(f) for f in attachment_files]
            with CLIPBOARD_LOCK:
                copy_files_to_clipboard_windows(abs_paths)
                input_box = click_input_box(driver, wait)
                
                # Sử dụng ActionChains để dán và NHẢ phím Control ngay lập tức
                from selenium.webdriver.common.action_chains import ActionChains
                actions = ActionChains(driver)
                actions.click(input_box).key_down(Keys.CONTROL).send_keys('v').key_up(Keys.CONTROL).perform()
                time.sleep(2)

            # Chờ nút Gửi sáng lên (Xác nhận Gemini đã nhận diện xong file)
            send_ready_xpath = "//button[.//mat-icon[@data-mat-icon-name='send'] and not(@disabled) and @aria-disabled='false']"
            WebDriverWait(driver, 600).until(EC.presence_of_element_located((By.XPATH, send_ready_xpath)))

        # --- BƯỚC 4: NHẬP PROMPT (FIX LỖI PASTE CHỮ TRONG ĐA LUỒNG) ---
        log_callback(f"🤖 Bot {profile_name}: Đang nhập nội dung Prompt JSON...")
        prompt_text = read_json_content(prompt_file_path)
        if prompt_text:
            with CLIPBOARD_LOCK:
                # Dùng Win32 API dán text trực tiếp để ổn định hơn pyperclip
                win32clipboard.OpenClipboard()
                win32clipboard.EmptyClipboard()
                win32clipboard.SetClipboardText(prompt_text, win32clipboard.CF_UNICODETEXT)
                win32clipboard.CloseClipboard()
                
                input_box = click_input_box(driver, wait)
                input_box.click()
                time.sleep(0.5)
                from selenium.webdriver.common.action_chains import ActionChains
                actions = ActionChains(driver)
                actions.click(input_box).key_down(Keys.CONTROL).send_keys('v').key_up(Keys.CONTROL).perform()
                time.sleep(2)

        # --- BƯỚC 5: GỬI & START RESEARCH (SONG NGỮ & DATA-TEST-ID) ---
# --- BƯỚC 5: GỬI & START RESEARCH (TỔ HỢP FULL XPATH & JS FORCE) ---
        log_callback(f"🚀 Bot {profile_name}: Bấm Gửi & săn nút Start...")
        
        # 1. Bấm nút Gửi (Sử dụng Full XPath nếu cần, hoặc XPath tương đối mạnh)
        send_btn_xpath = "/html/body/chat-app/main/side-navigation-v2/bard-sidenav-container/bard-sidenav-content/div[2]/div/div[2]/chat-window/div/input-container/div/input-area-v2/div/div/div[3]/div[2]/div[2]/button"
        stop_xpath= "/html/body/chat-app/main/side-navigation-v2/mat-sidenav-container/mat-sidenav-content/div/div[2]/chat-window/div/input-container/div/input-area-v2/div/div/div[3]/div[2]/div[2]/button"
        safe_click(driver, GEMINI_CONFIG["SEND_BUTTON"], send_btn_xpath)
        
        # 2. Săn nút 'Bắt đầu nghiên cứu' / 'Start research'
        # Tổ hợp các XPath từ tuyệt đối đến tương đối mạnh nhất
        start_research_selectors = [
            "//button[@data-test-id='confirm-button']", # Ưu tiên ID chuẩn
            "/html/body/div[contains(@class,'cdk-overlay-container') or .//button]//button[@data-test-id='confirm-button']", # Full path overlay
            "//span[contains(text(), 'Start research') or contains(text(), 'Bắt đầu nghiên cứu')]/ancestor::button", # Text base
            "//button[contains(@class, 'confirm-button')]" # Class base
        ]
        
        log_callback(f"⏳ Bot {profile_name}: Đang săn nút Start bằng đa phương thức...")
        
        start_clicked = False
        start_timeout = time.time() + 100000000  # Chờ tối đa 60s
        
        while time.time() < start_timeout:
            for selector in start_research_selectors:
                try:
                    # Tìm tất cả các button khớp, lấy cái hiển thị (visible)
                    elements = driver.find_elements(By.XPATH, selector)
                    for btn in elements:
                        if btn.is_displayed() and btn.is_enabled():
                            # Cuộn tới và dùng JS Click mạnh nhất
                            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
                            time.sleep(0.5)
                            driver.execute_script("arguments[0].click();", btn)
                            start_clicked = True
                            break
                    if start_clicked: break
                except: continue
            
            if start_clicked:
                log_callback(f"✅ Bot {profile_name}: Đã kích hoạt Start Research thành công.")
                break
            time.sleep(2) # Quét lại sau mỗi 2s
            
        if not start_clicked:
            log_callback(f"⚠️ Bot {profile_name}: Không tìm thấy nút Start. Kiểm tra xem Gemini có tự chạy không?")

        # --- BƯỚC 6: THEO DÕI TIẾN TRÌNH ---
        stop_xpath = "//button[contains(@class, 'stop') or @aria-label='Stop response' or @aria-label='Dừng phản hồi']"
        
        log_callback(f"⏳ Bot {profile_name}: Đang chờ Deep Research khởi động...")
        # Chờ tối đa 30s để nút Stop xuất hiện (Xác nhận bài đã thực sự chạy)
        try:
            WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.XPATH, stop_xpath)))
            log_callback(f"✅ Bot {profile_name}: Gemini đã bắt đầu xử lý...")
        except:
            log_callback(f"⚠️ Bot {profile_name}: Không thấy nút Stop, có thể xong nhanh hoặc lỗi.")

        # Theo dõi cho đến khi nút Stop biến mất
        max_wait = 3600; start_time = time.time(); finished = False
        while (time.time() - start_time) < max_wait:
            # Nếu KHÔNG thấy nút Stop nữa, nghĩa là đã làm xong
            if not driver.find_elements(By.XPATH, stop_xpath):
                # Kiểm tra thêm 1 lần nữa cho chắc chắn
                time.sleep(5)
                if not driver.find_elements(By.XPATH, stop_xpath):
                    finished = True
                    log_callback(f"✅ Bot {profile_name}: Nghiên cứu hoàn tất!")
                    break
            time.sleep(15)
        # --- BƯỚC 7 & 8: XUẤT FILE & TẢI ---
        log_callback(f"🤖 Bot {profile_name}: Nghiên cứu xong. Đang tìm nút Share...")
        
        # Nghỉ 5 giây để giao diện ổn định và Toolbar hiện ra hoàn toàn
        time.sleep(5) 

        # Full XPath nút Share bạn cung cấp
        xpath_share_full = "/html/body/chat-app/main/side-navigation-v2/bard-sidenav-container/bard-sidenav-content/div[2]/div/div[2]/chat-window/immersive-panel/deep-research-immersive-panel/toolbar/div/div[2]/button[1]"
        
        # Sử dụng safe_click để ép bấm bằng Javascript nếu bị che khuất
        if not safe_click(driver, xpath_share_full, GEMINI_CONFIG["EXPORT_MENU_BUTTON"]):
            return "❌ Lỗi: Không tìm thấy nút Share bằng Full XPath", driver

        log_callback(f"🤖 Bot {profile_name}: Đang chờ Menu Docs hiện ra...")
        time.sleep(5) # Đợi menu xổ xuống hoàn tất

        # Nút Export to Docs (Dùng Full XPath của bạn và thêm phương án dự phòng cho Overlay)
        xpath_docs_full = "/html/body/div[8]/div[2]/div/div/div/export-to-docs-button/button"
        xpath_docs_overlay = "//div[contains(@class,'cdk-overlay-container')]//export-to-docs-button/button"
        
        if not safe_click(driver, xpath_docs_full, xpath_docs_overlay, GEMINI_CONFIG["EXPORT_TO_DOCS_BUTTON"]):
            return "❌ Lỗi: Không bấm được nút Export to Docs", driver

        log_callback(f"✅ Bot {profile_name}: Đã lệnh xuất Docs thành công.")

        # Chờ Tab Docs mở
        WebDriverWait(driver, 40).until(lambda d: len(d.window_handles) > 1)
        driver.switch_to.window(driver.window_handles[-1])
        WebDriverWait(driver, 45).until(EC.url_contains("/d/"))
        
        doc_id = driver.current_url.split("/d/")[1].split("/")[0]
        download_url = f"https://docs.google.com/document/d/{doc_id}/export?format=docx"
        
        log_callback(f"🤖 Bot {profile_name}: Đang tải file kết quả về máy...")
        driver.get(download_url); time.sleep(15) 

        # Di chuyển file từ temp_downloads về folder bài làm
        list_of_files = glob.glob(os.path.join(thread_download_dir, "*.docx"))
        if list_of_files:
            latest_file = max(list_of_files, key=os.path.getctime)
            dest_folder = os.path.join(project_path, "1_original_document")
            os.makedirs(dest_folder, exist_ok=True)
            
            new_filename = f"DeepResearch_{profile_name}_{int(time.time())}.docx"
            shutil.move(latest_file, os.path.join(dest_folder, new_filename))
            
            driver.close(); driver.switch_to.window(driver.window_handles[0])
            return f"✅ Thành công: {new_filename}", driver
        
        return "⚠️ Lỗi: Không thấy file tải về", driver

    except Exception as e:
        log_callback(f"❌ Bot {profile_name} Lỗi hệ thống: {str(e)}")
        return f"❌ Lỗi: {str(e)}", driver