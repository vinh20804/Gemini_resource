import os
import threading
import undetected_chromedriver as uc
from config.settings import ORBITA_PATH, DRIVER_PATH, PROFILES_DIR

# Khóa khởi tạo để tránh việc mở nhiều trình duyệt cùng một mili giây gây lỗi socket
DRIVER_INIT_LOCK = threading.Lock()

def init_driver_from_profile(profile_id, log_callback=print, download_dir=None):
    profile_path = os.path.abspath(os.path.join(PROFILES_DIR, profile_id))
    
    if not os.path.exists(profile_path):
        log_callback(f"❌ Không tìm thấy folder profile: {profile_id}")
        return None

    options = uc.ChromeOptions()
    options.add_argument(f"--user-data-dir={profile_path}")
    options.add_argument(f"--profile-directory=Default") 
    
    # --- TỐI ƯU ĐA LUỒNG ---
    options.add_argument("--remote-allow-origins=*")
    options.add_argument("--disable-dev-shm-usage") # Quan trọng để chạy đa luồng trên máy ít RAM
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-gpu")
    options.page_load_strategy = 'eager'

    # --- CÔ LẬP DOWNLOAD (QUAN TRỌNG) ---
    if download_dir:
        # download_dir nên là: workspace/ten_du_an/task_id/temp_downloads
        abs_download = os.path.abspath(download_dir)
        if not os.path.exists(abs_download): os.makedirs(abs_download, exist_ok=True)
        options.add_experimental_option("prefs", {
            "download.default_directory": abs_download,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True
        })

    with DRIVER_INIT_LOCK:
        try:
            # log_callback(f"🚀 Luồng đang khởi động Orbita: {profile_id}")
            driver = uc.Chrome(
                options=options,
                browser_executable_path=ORBITA_PATH,
                driver_executable_path=DRIVER_PATH,
                use_subprocess=True,
            )
            return driver
        except Exception as e:
            log_callback(f"❌ Lỗi khởi tạo luồng {profile_id}: {e}")
            return None