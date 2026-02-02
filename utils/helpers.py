import os
import json
import time
import threading
import ctypes
import win32clipboard

# ==========================================
# 1. CƠ CHẾ KHÓA (LOCKING MECHANISM)
# ==========================================
# Khóa tổng để đảm bảo tại 1 thời điểm chỉ 1 bot được thao tác Clipboard
CLIPBOARD_LOCK = threading.Lock()

# ==========================================
# 2. XỬ LÝ HỆ THỐNG FILE
# ==========================================

def read_json_content(file_path):
    """Đọc nội dung JSON"""
    if not os.path.exists(file_path): return ""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return json.dumps(data, ensure_ascii=False, indent=2)
    except: return ""

def delete_file_handler(file_path):
    """Xóa file an toàn (hỗ trợ retry nếu file đang bị lock)"""
    for i in range(3):
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                return True
        except:
            time.sleep(0.5)
    return False

# ==========================================
# 3. WINDOWS CLIPBOARD (CHO ĐA LUỒNG)
# ==========================================

def copy_files_to_clipboard_windows(file_paths):
    """
    Giả lập Ctrl+C cho danh sách đường dẫn file trên Windows.
    Sử dụng cấu trúc CF_HDROP để Gemini nhận diện là tệp đính kèm.
    """
    class DROPFILES(ctypes.Structure):
        _fields_ = [
            ("pFiles", ctypes.c_uint),
            ("pt", ctypes.c_long * 2),
            ("fNC", ctypes.c_int),
            ("fWide", ctypes.c_bool)
        ]

    # Chuẩn bị dữ liệu chuỗi các đường dẫn file, kết thúc bằng \0\0
    files = "\0".join(file_paths) + "\0\0"
    files_data = files.encode("utf-16le")
    
    pDropFiles = DROPFILES()
    pDropFiles.pFiles = ctypes.sizeof(DROPFILES)
    pDropFiles.fWide = True
    
    # Tạo buffer dữ liệu cho Clipboard
    stg = ctypes.create_string_buffer(ctypes.sizeof(DROPFILES) + len(files_data))
    ctypes.memmove(stg, ctypes.byref(pDropFiles), ctypes.sizeof(DROPFILES))
    ctypes.memmove(ctypes.byref(stg, ctypes.sizeof(DROPFILES)), files_data, len(files_data))
    
    try:
        win32clipboard.OpenClipboard()
        win32clipboard.EmptyClipboard()
        # CF_HDROP (15) là format để paste file trong Windows Explorer
        win32clipboard.SetClipboardData(win32clipboard.CF_HDROP, stg.raw)
    except Exception as e:
        print(f"❌ Lỗi nạp Clipboard: {e}")
    finally:
        try:
            win32clipboard.CloseClipboard()
        except:
            pass