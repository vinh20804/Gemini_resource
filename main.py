import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import queue
import os
import time
import shutil

# Import các công cụ quản lý và dịch vụ
from utils.task_manager import prepare_tasks
from utils.profiles_setup import get_available_profiles
from services.origindoc import run_step1_automation

class MultiBotApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Gemini Resource Automation - Multi-Thread (Doc Only)")
        self.geometry("1100x800") # Tăng chiều cao một chút cho UI mới
        
        # Quản lý hàng đợi và luồng
        self.task_queue = queue.Queue()
        self.log_queue = queue.Queue()
        self.stop_event = threading.Event()
        self.active_threads = []
        
        self.setup_ui()
        self.refresh_logs()

    def setup_ui(self):
        # --- 1. CHỌN THƯ MỤC INPUT (MỚI THÊM) ---
        frame_input = ttk.LabelFrame(self, text=" 📥 Thư mục chứa File Inputs ")
        frame_input.pack(fill="x", padx=10, pady=5)

        self.input_dir_var = tk.StringVar(value=os.path.join(os.getcwd(), "inputs"))
        ttk.Entry(frame_input, textvariable=self.input_dir_var).pack(side="left", fill="x", expand=True, padx=5, pady=5)
        ttk.Button(frame_input, text="Browse", command=self.browse_input).pack(side="right", padx=5)

        # --- 2. CHỌN THƯ MỤC LƯU KẾT QUẢ ---
        frame_path = ttk.LabelFrame(self, text=" 📂 Thư mục lưu kết quả (Output) ")
        frame_path.pack(fill="x", padx=10, pady=5)
        
        self.save_dir_var = tk.StringVar(value=os.getcwd())
        ttk.Entry(frame_path, textvariable=self.save_dir_var).pack(side="left", fill="x", expand=True, padx=5, pady=5)
        ttk.Button(frame_path, text="Browse", command=self.browse_output).pack(side="right", padx=5)

        # --- 3. QUẢN LÝ PROFILE & LOG ---
        frame_main = ttk.Frame(self)
        frame_main.pack(fill="both", expand=True, padx=10, pady=5)

        frame_profiles = ttk.LabelFrame(frame_main, text=" 👤 Chọn Profiles Browser ")
        frame_profiles.pack(side="left", fill="both", expand=False, padx=5)
        
        self.profile_listbox = tk.Listbox(frame_profiles, selectmode="multiple", font=("Segoe UI", 10), width=40)
        self.profile_listbox.pack(fill="both", expand=True, padx=5, pady=5)
        
        profiles = get_available_profiles()
        for p in profiles:
            self.profile_listbox.insert("end", p)

        frame_status = ttk.LabelFrame(frame_main, text=" 📜 Trạng thái Bot & Log ")
        frame_status.pack(side="right", fill="both", expand=True, padx=5)
        
        self.log_display = tk.Text(frame_status, state="disabled", bg="#1e1e1e", fg="#d4d4d4", font=("Consolas", 10), undo=False)
        self.log_display.pack(fill="both", expand=True, padx=5, pady=5)

        # --- 4. ĐIỀU KHIỂN ---
        frame_ctrl = ttk.Frame(self)
        frame_ctrl.pack(fill="x", padx=10, pady=10)
        
        self.btn_import = ttk.Button(frame_ctrl, text="📥 1. GOM TẤT CẢ NHIỆM VỤ (IMPORT)", command=self.import_tasks)
        self.btn_import.pack(side="left", padx=5)
        
        self.btn_run = ttk.Button(frame_ctrl, text="🚀 2. BẮT ĐẦU ĐẨY CUỐN CHIẾU (START)", command=self.start_automation)
        self.btn_run.pack(side="right", padx=5, ipadx=20)

    def browse_input(self):
        path = filedialog.askdirectory()
        if path: self.input_dir_var.set(path)

    def browse_output(self):
        path = filedialog.askdirectory()
        if path: self.save_dir_var.set(path)

    def add_log(self, message):
        self.log_queue.put(message)

    def refresh_logs(self):
        while not self.log_queue.empty():
            msg = self.log_queue.get()
            self.log_display.config(state="normal")
            self.log_display.insert("end", f"[{time.strftime('%H:%M:%S')}] {msg}\n")
            self.log_display.see("end")
            self.log_display.config(state="disabled")
        self.after(200, self.refresh_logs)

    def import_tasks(self):
        """Sử dụng đường dẫn từ ô chọn thư mục Input"""
        input_dir = self.input_dir_var.get() # Lấy từ UI thay vì os.path.join cố định
        
        if not os.path.exists(input_dir):
            messagebox.showerror("Lỗi", f"Thư mục không tồn tại:\n{input_dir}")
            return

        tasks = prepare_tasks(input_dir)
        if not tasks:
            messagebox.showwarning("⚠️", "Không tìm thấy file hợp lệ trong thư mục này!")
            return

        tasks.sort(key=lambda x: x['id']) 

        while not self.task_queue.empty(): self.task_queue.get()
        for t in tasks: self.task_queue.put(t)
        
        self.add_log(f"📥 ĐÃ GOM XONG: {len(tasks)} bài từ thư mục {os.path.basename(input_dir)}")

    def bot_worker(self, profile_id, base_save_path):
        while not self.task_queue.empty() and not self.stop_event.is_set():
            try:
                task = self.task_queue.get_nowait()
            except queue.Empty: break

            task_id = task['id']
            task_result_path = os.path.join(base_save_path, task_id)
            os.makedirs(task_result_path, exist_ok=True)

            success = False
            for attempt in range(1, 4):
                driver = None
                try:
                    self.add_log(f"🤖 Bot {profile_id}: Bắt đầu nhiệm vụ {task_id} (Lần {attempt})")
                    res1, driver = run_step1_automation(
                        profile_id, task_result_path, ["Google Search"], 
                        task['prompt'], task['attachments'], self.add_log
                    )

                    if res1 and "✅" in res1:
                        success = True
                        self.add_log(f"✨ Bot {profile_id}: ĐÃ THU ĐỦ TÀI NGUYÊN WORD cho {task_id}")
                        temp_dir = os.path.join(task_result_path, "temp_downloads")
                        if os.path.exists(temp_dir): 
                            shutil.rmtree(temp_dir)
                        break 
                    
                    self.add_log(f"⚠️ Bot {profile_id}: {task_id} chưa lấy được Doc, chuẩn bị thử lại...")
                except Exception as e:
                    self.add_log(f"❌ Bot {profile_id} lỗi hệ thống tại {task_id}: {e}")
                    time.sleep(5) 
                finally:
                    if driver:
                        try: 
                            driver.quit()
                        except: pass

            if success:
                self.add_log(f"🏁 Bot {profile_id}: HOÀN THÀNH {task_id}")
            else:
                self.add_log(f"💔 Bot {profile_id}: THẤT BẠI sau 3 lần thử {task_id}")
            
            self.task_queue.task_done()
            if not self.task_queue.empty():
                time.sleep(3) 

    def start_automation(self):
        selected_indices = self.profile_listbox.curselection()
        if not selected_indices:
            messagebox.showwarning("!", "Hãy chọn Profile để làm việc.")
            return
        
        if self.task_queue.empty():
            messagebox.showwarning("!", "Hàng đợi trống. Hãy bấm 'IMPORT' trước.")
            return

        base_path = self.save_dir_var.get()
        self.btn_run.config(state="disabled")
        self.btn_import.config(state="disabled")
        self.stop_event.clear()
        
        for i in selected_indices:
            p_id = self.profile_listbox.get(i)
            t = threading.Thread(target=self.bot_worker, args=(p_id, base_path), daemon=True)
            t.start()
            self.active_threads.append(t)
        
        self.add_log(f"🚀 Khởi chạy {len(selected_indices)} luồng lấy tài nguyên Doc.")

if __name__ == "__main__":
    app = MultiBotApp()
    app.mainloop()