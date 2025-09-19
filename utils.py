import json
import os
import shutil
from datetime import datetime
from tkinter import messagebox
import tkinter as tk
from PIL import Image, ImageTk

def load_data(file_name):
    try:
        file_path = os.path.join('data', file_name)
        if not os.path.exists(file_path):
            return {}
        with open(file_path, 'r', encoding='utf-8') as f:  # Thêm encoding
            return json.load(f)
    except Exception as e:
        print(f"Lỗi khi tải file {file_name}: {str(e)}")
        return {}

def save_data(data, file_name):
    try:
        file_path = os.path.join('data', file_name)
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        temp_file = file_path + '.tmp'
        with open(temp_file, 'w', encoding='utf-8') as f:  # Thêm encoding
            json.dump(data, f, ensure_ascii=False, indent=2)
        if os.path.exists(file_path):
            os.remove(file_path)
        os.rename(temp_file, file_path)
    except Exception as e:
        print(f"Lỗi khi lưu file {file_name}: {str(e)}")
        if os.path.exists(temp_file):
            os.remove(temp_file)
        raise
     
def move_to_trash(item, item_type):
    """Di chuyển item vào thùng rác"""
    trash_file = os.path.join('data', 'trash', f'{item_type}.json')
    os.makedirs(os.path.dirname(trash_file), exist_ok=True)
    
    trash_data = load_data(os.path.join('trash', f'{item_type}.json')) or {}
    item['deleted_at'] = str(datetime.now())
    item['deleted_by'] = 'system'  # Có thể thay bằng user hiện tại nếu cần
    trash_data[item['id']] = item
    save_data(trash_data, os.path.join('trash', f'{item_type}.json'))
    return True
    
def restore_from_trash(item_id, item_type):
    """Khôi phục item từ thùng rác"""
    trash_data = load_data(os.path.join('trash', f'{item_type}.json')) or {}
    if item_id in trash_data:
        item = trash_data[item_id]
        main_data = load_data(f'{item_type}.json') or {}
        main_data[item_id] = item
        save_data(main_data, f'{item_type}.json')
        
        # Xóa khỏi thùng rác
        del trash_data[item_id]
        save_data(trash_data, os.path.join('trash', f'{item_type}.json'))
        return True
    return False

def resize_image(image_path, size):
    """Thay đổi kích thước ảnh"""
    try:
        img = Image.open(image_path)
        img = img.resize(size, Image.LANCZOS)
        return ImageTk.PhotoImage(img)
    except Exception as e:
        messagebox.showerror("Lỗi", f"Không thể tải ảnh: {str(e)}")
        return None

def validate_number(input_str):
    """Kiểm tra chuỗi có phải là số"""
    try:
        float(input_str)
        return True
    except ValueError:
        return False
    
def generate_simple_id(item_type):
    """Tạo ID đơn giản dạng P001, C001, O001..."""
    data = load_data(f'{item_type}.json') or {}
    prefix = item_type[0].upper()  # P cho product, C cho customer, O cho order
    max_id = 0
    
    # Tìm ID lớn nhất hiện có
    for item_id in data.keys():
        if item_id.startswith(prefix):
            try:
                num = int(item_id[1:])
                if num > max_id:
                    max_id = num
            except ValueError:
                continue
    
    # Nếu không tìm thấy ID nào, bắt đầu từ 1
    if max_id == 0 and any(k.startswith(prefix) for k in data.keys()):
        # Nếu có key bắt đầu bằng prefix nhưng không parse được số
        max_id = len([k for k in data.keys() if k.startswith(prefix)])
    
    return f"{prefix}{max_id + 1:03d}"