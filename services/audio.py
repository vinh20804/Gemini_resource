import time
import os
import shutil
import glob
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

def safe_click(driver, xpath_primary, xpath_alt=None):
    """Hàm click an toàn: Thử click thường, nếu lỗi dùng JS Click để xuyên overlay"""
    wait = WebDriverWait(driver, 10)
    elem = None
    try:
        try:
            elem = wait.until(EC.presence_of_element_located((By.XPATH, xpath_primary)))
        except:
            if xpath_alt:
                try: elem = wait.until(EC.presence_of_element_located((By.XPATH, xpath_alt)))
                except: pass
        
        if elem:
            # Cuộn tới phần tử để đảm bảo nó nằm trong tầm nhìn
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", elem)
            time.sleep(0.5)
            try:
                elem.click()
            except:
                # Force click bằng JS nếu bị phần tử khác (overlay/tooltip) che khuất
                driver.execute_script("arguments[0].click();", elem)
            return True
        return False
    except:
        return False

def generate_and_download_audio(driver, project_path, log_callback):
    """
    Quy trình tạo Audio Overview hỗ trợ đa luồng và song ngữ (Anh/Việt).
    """
    log_callback("🎧 Bắt đầu quy trình tạo Audio Overview...")

    # 1. Xác định thư mục download cô lập của luồng này
    thread_download_dir = os.path.join(project_path, "temp_downloads")
    os.makedirs(thread_download_dir, exist_ok=True)

    # ==================================================================================
    # 1. BẤM NÚT CREATE & CHỌN AUDIO (Tối ưu Selector song ngữ)
    # ==================================================================================
    log_callback("👉 Đang tìm nút 'Create'...")
    # Xpath mở rộng để bắt được cả icon và text trong mọi trường hợp
    btn_create_xpath = "//button[@data-test-id='canvas-create-task-menu'] | //button[.//span[contains(text(), 'Create') or contains(text(), 'Tạo')]]"
    
    if not safe_click(driver, btn_create_xpath):
        return "❌ Không tìm thấy nút 'Create' (Tạo)."
    
    time.sleep(2)

    log_callback("👉 Đang chọn 'Audio Overview'...")
    # Ưu tiên data-test-id hoặc icon podcast đặc trưng của Gemini
    btn_audio_xpath = "//button[@role='menuitem'][.//mat-icon[@fonticon='podcasts']] | //button[.//span[contains(text(), 'Audio') or contains(text(), 'âm thanh')]]"
    
    if not safe_click(driver, btn_audio_xpath):
        return "❌ Không tìm thấy dòng 'Audio Overview' trong menu."

    # ==================================================================================
    # 2. CHỜ AUDIO GENERATION (Xử lý thông minh trạng thái xử lý)
    # ==================================================================================
    log_callback("⏳ Đang đợi Audio Overview khởi tạo...")
    # Selector cho nút "Stop" hoặc biểu tượng đang load
    stop_button_xpath = "//button[contains(@class, 'stop') or @aria-label='Stop response' or @aria-label='Dừng phản hồi']"
    
    try:
        # Chờ tối đa 60s để Gemini thực sự bắt đầu quá trình generate
        WebDriverWait(driver, 60).until(EC.presence_of_element_located((By.XPATH, stop_button_xpath)))
        log_callback("✅ Gemini đang tạo Audio...")
    except:
        log_callback("⚠️ Cảnh báo: Không bắt được trạng thái Stop, có thể Gemini đã xử lý xong hoặc mạng chậm.")

    # Chờ tiến trình kết thúc (Nút Stop biến mất)
    max_wait = 3600 # 1 tiếng
    start_time = time.time()
    finished = False
    
    while (time.time() - start_time) < max_wait:
        if not driver.find_elements(By.XPATH, stop_button_xpath):
            # Kiểm tra thêm sự tồn tại của trình phát audio để chắc chắn đã xong
            if driver.find_elements(By.XPATH, "//button[@data-test-id='more-options-audio-button']"):
                finished = True
                log_callback("✅ Audio Xong! Đã xuất hiện trình phát.")
                break
        
        elapsed = int(time.time() - start_time)
        if elapsed % 20 == 0: 
            log_callback(f"🎵 Đang xử lý Audio... ({elapsed}s)")
        time.sleep(5)

    if not finished: return "❌ Timeout (60p) mà Audio chưa xong."
    
    time.sleep(5) 

    # ==================================================================================
    # 3. TẢI FILE VỀ (Cô lập đa luồng)
    # ==================================================================================
    log_callback("⬇️ Đang bấm nút Tải xuống...")
    
    more_btn_xpath = "//button[@data-test-id='more-options-audio-button'] | //button[.//mat-icon[contains(text(), 'more_vert')]]"
    for _ in range(3):
        if safe_click(driver, more_btn_xpath): break
        time.sleep(3)
    
    time.sleep(2) 
    download_btn_xpath = "//button[@data-test-id='more-menu-download-audio-button'] | //button[@role='menuitem'][.//span[contains(text(), 'Download') or contains(text(), 'Tải xuống')]]"

    if safe_click(driver, download_btn_xpath):
        log_callback("✅ Đã bấm Tải xuống. Bot đang đợi file ghi vào ổ đĩa...")
        
        # Đợi file xuất hiện và KHÔNG ĐƯỢC THOÁT khi chưa thấy file
        target_folder = os.path.join(project_path, "2_audio_from_original_doc")
        os.makedirs(target_folder, exist_ok=True)
        
        file_captured = False
        # Chờ tối đa 2 phút để trình duyệt tải xong file về temp_downloads
        for i in range(120):
            list_files = glob.glob(os.path.join(thread_download_dir, "*.wav")) + \
                         glob.glob(os.path.join(thread_download_dir, "*.mp3"))
            
            if list_files:
                latest = max(list_files, key=os.path.getctime)
                # Kiểm tra xem file đã tải xong chưa (không còn đuôi .crdownload)
                if not latest.endswith('.crdownload'):
                    task_name = os.path.basename(project_path)
                    new_filename = f"Audio_{task_name}{os.path.splitext(latest)[1]}"
                    dest = os.path.join(target_folder, new_filename)
                    
                    try:
                        shutil.move(latest, dest)
                        log_callback(f"📂 ĐÃ LẤY ĐỦ TÀI NGUYÊN: {new_filename}")
                        file_captured = True
                        break
                    except Exception as e:
                        log_callback(f"⚠️ Đang đợi file giải phóng để move... {e}")
            time.sleep(2)
        
        if file_captured:
            # Xóa sạch thư mục tạm trước khi thoát để giải phóng RAM
            try: shutil.rmtree(thread_download_dir)
            except: pass
            return "✅ Audio OK" # Trả về đúng dấu ✅ để main.py không Restart
    
    return "❌ Thất bại: Không tải được Audio"

    # # ==================================================================================
    # # 4. MOVE FILE & DỌN DẸP
    # # ==================================================================================
    # target_folder = os.path.join(project_path, "2_audio_from_original_doc")
    # os.makedirs(target_folder, exist_ok=True)

    # # Lấy lại danh sách file sau khi chờ tải
    # list_files = glob.glob(os.path.join(thread_download_dir, "*.wav")) + \
    #              glob.glob(os.path.join(thread_download_dir, "*.mp3"))
                 
    # if list_files:
    #     latest = max(list_files, key=os.path.getctime)
    #     # Đặt tên file theo Task ID để chuẩn chỉ hơn
    #     task_name = os.path.basename(project_path)
    #     ext = os.path.splitext(latest)[1]
    #     new_filename = f"Audio_{task_name}{ext}"
        
    #     dest = os.path.join(target_folder, new_filename)
        
    #     try:
    #         if os.path.exists(dest): os.remove(dest)
    #         shutil.move(latest, dest)
            
    #         # --- XÓA THƯ MỤC TẠM SAU KHI XONG ---
    #         try:
    #             shutil.rmtree(thread_download_dir)
    #         except: pass
            
    #         log_callback(f"📂 Đã lưu Audio: {new_filename}")
    #         return "✅ Audio OK"
    #     except Exception as e: 
    #         return f"❌ Lỗi di chuyển file Audio: {e}"
    # else:
    #     return "⚠️ Không thấy file audio tải về (Lỗi tải hoặc Timeout mạng)."