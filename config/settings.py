import os

# Tên dự án
PROJECT_NAME = "Resource Collection Automation"

# =========================================================
# 1. SỬA LỖI ĐƯỜNG DẪN (QUAN TRỌNG NHẤT)
# =========================================================
# Lấy đường dẫn gốc của file config.py hiện tại
# Giả sử cấu trúc: /MyTool/config/settings.py hoặc /MyTool/config.py
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) 

# Workspace sẽ luôn nằm cố định trong thư mục dự án
WORKSPACE = os.path.join(BASE_DIR, "workspace")



ROOT_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) 


# =========================================================
# 2. CẤU HÌNH WORKSPACE & PROFILES (UPDATE ĐA LUỒNG)
# =========================================================


# [UPDATE ĐA LUỒNG]
# Thay vì trỏ vào 1 profile cụ thể (PROFILE_DIR), ta trỏ vào folder chứa TẤT CẢ profile
# Code logic sẽ tự vào đây quét xem có bao nhiêu profile (json) để chia luồng.
PROFILES_DIR = os.path.join(ROOT_PATH, "profiles")


ORBITA_PATH = os.path.join(BASE_DIR, "orbita-browser-141", "chrome.exe")
DRIVER_PATH = os.path.join(BASE_DIR, "orbita-browser-141", "chromedriver.exe")
# PATHSG:\V
# ORBITA_PATH = r"C:\Users\MIXI_COMPUTER\Documents\multi_threading_test\orbita-browser-141\chrome.exe"
# DRIVER_PATH = r"C:\Users\MIXI_COMPUTER\Documents\multi_threading_test\orbita-browser-141\chromedriver.exe"
# =========================================================
# 3. CẤU TRÚC DỰ ÁN (Project Structure)
# =========================================================
def get_project_structure(project_name):
    """
    Trả về đường dẫn các folder của 1 Dự án
    """
    # Đường dẫn đến thư mục Dự án: workspace/Ten_Du_An
    project_path = os.path.join(WORKSPACE, project_name)
    
    paths = {
        "root": project_path,
        "0_promptJson_&_refdoc": os.path.join(project_path, "0_promptJson_&_refdoc"), 
        "1_original_document":     os.path.join(project_path, "1_original_document"),    
        "2_audio_from_original_doc":   os.path.join(project_path, "2_audio_from_original_doc"),  
        "3_html_from_original_doc":    os.path.join(project_path, "3_html_from_original_doc"),   
        "4_table_&_chart_from_original_doc":     os.path.join(project_path, "4_table_&_chart_from_original_doc")    
    }

    # Tự động tạo folder nếu chưa có
    # (Thêm try-except để an toàn khi nhiều luồng cùng tạo 1 lúc)
    for p in paths.values():
        if not os.path.exists(p):
            try:
                os.makedirs(p, exist_ok=True)
            except OSError:
                pass # Bỏ qua nếu luồng khác đã tạo rồi
        
    return paths