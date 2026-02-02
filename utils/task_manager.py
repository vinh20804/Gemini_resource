import os
import shutil

def prepare_tasks(input_dir):
    """
    Quét thư mục gốc, nhóm các file cùng ID (ví dụ: 2, 2.pdf, 2_2.pdf) vào folder riêng.
    """
    tasks = []
    
    if not os.path.exists(input_dir):
        print(f"Không tìm thấy thư mục: {input_dir}")
        return []

    # 1. Lọc danh sách file (chỉ lấy file, bỏ qua folder)
    all_files = [f for f in os.listdir(input_dir) if os.path.isfile(os.path.join(input_dir, f))]
    json_files = [f for f in all_files if f.lower().endswith('.json')]

    # 2. Duyệt qua từng file json làm chuẩn (Master)
    for j_file in json_files:
        base_name = os.path.splitext(j_file)[0] # Ví dụ: "2"
        
        # Tạo folder nhiệm vụ: /input/2/
        task_folder = os.path.join(input_dir, base_name)
        os.makedirs(task_folder, exist_ok=True)

        attachments = []
        
        # 3. Tìm các file "anh em" để di chuyển
        for f in all_files:
            f_stem = os.path.splitext(f)[0] # Lấy tên không đuôi: "2_2"
            
            # --- LOGIC QUAN TRỌNG ĐỂ SỬA LỖI ---
            # Điều kiện 1: Trùng hệt tên (ví dụ: 2.pdf == 2)
            # Điều kiện 2: Bắt đầu bằng "2_" (ví dụ: 2_2.pdf, 2_part1.jpg)
            # Dấu "_" giúp phân biệt folder "2" với file "20..."
            is_sibling = (f_stem == base_name) or (f_stem.startswith(f"{base_name}_"))
            
            if is_sibling:
                src = os.path.join(input_dir, f)
                dst = os.path.join(task_folder, f)
                
                # Chỉ move nếu file còn nằm ở ngoài (chưa move)
                if os.path.exists(src):
                    try:
                        shutil.move(src, dst)
                        
                        # Nếu không phải file master json thì thêm vào list đính kèm
                        if f != j_file:
                            attachments.append(dst)
                    except Exception as e:
                        print(f"⚠️ Lỗi move {f}: {e}")

        # Tạo đường dẫn mới cho file json master
        new_json_path = os.path.join(task_folder, j_file)
        
        if os.path.exists(new_json_path):
            tasks.append({
                "id": base_name,
                "folder": task_folder,
                "prompt": new_json_path,
                "attachments": attachments
            })

    return tasks