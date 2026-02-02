import os
import shutil
import zipfile
import time
from config.settings import PROFILES_DIR

def force_delete_folder(path):
    """Xóa folder mạnh mẽ, hỗ trợ retry cho đa luồng"""
    if not os.path.exists(path): return True
    for i in range(3):
        try:
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
            if not os.path.exists(path): return True
        except:
            time.sleep(0.5) # Chờ luồng khác nhả file
    return False

def get_available_profiles():
    if not os.path.exists(PROFILES_DIR):
        os.makedirs(PROFILES_DIR, exist_ok=True)
        return []
    
    # Lấy danh sách ID thư mục (cô lập với các file rác)
    return [d for d in os.listdir(PROFILES_DIR) 
            if os.path.isdir(os.path.join(PROFILES_DIR, d)) 
            and not d.startswith(('.', 'tmp_', 'services', 'utils'))]

def save_uploaded_profile_generic(file_path, profile_id):
    """
    Hàm giải nén Profile độc lập với GUI (Dùng được cho cả Tkinter/Streamlit)
    file_path: đường dẫn file .zip tạm
    """
    final_path = os.path.join(PROFILES_DIR, profile_id)
    tmp_dir = os.path.join(PROFILES_DIR, f"tmp_{int(time.time())}_{profile_id}")
    
    try:
        os.makedirs(tmp_dir, exist_ok=True)
        with zipfile.ZipFile(file_path, 'r') as z:
            z.extractall(tmp_dir)
        
        # Xử lý folder lồng nhau
        src = tmp_dir
        items = [x for x in os.listdir(tmp_dir) if not x.startswith('.')]
        if len(items) == 1 and os.path.isdir(os.path.join(tmp_dir, items[0])):
            src = os.path.join(tmp_dir, items[0])
            
        force_delete_folder(final_path)
        shutil.move(src, final_path)
        force_delete_folder(tmp_dir)
        return True
    except Exception as e:
        print(f"Lỗi giải nén profile {profile_id}: {e}")
        return False