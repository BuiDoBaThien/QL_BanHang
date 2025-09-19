import json
import os
import hashlib
import logging
from datetime import datetime
from tkinter import messagebox
from utils import load_data, save_data,generate_simple_id,move_to_trash


class AuthManager:
    def __init__(self):
        # Đảm bảo thư mục data tồn tại
        os.makedirs('data', exist_ok=True)
        
        # Tải dữ liệu người dùng
        self.users = load_data('users.json')
        self.current_user = None
        
        # Tự động tạo tài khoản root nếu chưa có
        if 'root' not in self.users:
            hashed_password = hashlib.sha256('root123'.encode()).hexdigest()
            self.users['root'] = {
                'password': hashed_password,
                'role': 'root',
                'created_at': str(datetime.now())
            }
            save_data(self.users, 'users.json')
            print("Tài khoản root đã được tạo tự động!")
        else:
            print("Tài khoản root đã tồn tại trong hệ thống.")

    def register(self, username, password, role='customer', customer_data=None):
        """Đăng ký tài khoản mới"""
        if username in self.users:
            messagebox.showerror("Lỗi", "Tài khoản đã tồn tại")
            return False
        
        # Mã hóa mật khẩu
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        self.users[username] = {
            'password': hashed_password,
            'role': role,
            'created_at': str(datetime.now())
        }
        save_data(self.users, 'users.json')

        # Nếu là khách hàng, tạo thông tin khách hàng tương ứng
        if role == 'customer' and customer_data:
            customers = load_data('customers.json')
            customer_id = generate_simple_id('customers')
            customers[customer_id] = {
                'name': customer_data.get('name', username),
                'phone': customer_data.get('phone', ''),
                'email': customer_data.get('email', ''),
                'address': customer_data.get('address', ''),
                'account_username': username,  # Liên kết tài khoản với khách hàng
                'created_at': str(datetime.now()),
                'created_by': 'system' if not self.current_user else self.current_user['username']
            }
            save_data(customers, 'customers.json')
            return True  # Trả về True khi đăng ký thành công

        messagebox.showinfo("Thành công", "Đăng ký tài khoản thành công")
        return True

    def login(self, username, password):
        try:
            user = self.users.get(username)
            if not user:
                messagebox.showerror("Lỗi", "Tài khoản không tồn tại")
                return False
            
            hashed_password = hashlib.sha256(password.encode()).hexdigest()
            if user['password'] == hashed_password:
                self.current_user = {
                    'username': username, 
                    'role': user['role'],
                    'customer_id': None  # Khởi tạo mặc định
                }
                
                if user['role'] == 'customer':
                    customers = load_data('customers.json')
                    for customer_id, customer in customers.items():
                        if customer.get('account_username') == username:
                            self.current_user['customer_id'] = customer_id
                            break
                    else:
                        messagebox.showerror("Lỗi", "Không tìm thấy thông tin khách hàng liên kết")
                        return False
                
                messagebox.showinfo("Thành công", f"Chào mừng, {username}!")
                return True
            else:
                messagebox.showerror("Lỗi", "Sai mật khẩu")
                return False
        except Exception as e:
            logging.error(f"Lỗi đăng nhập ({username}): {str(e)}", exc_info=True)
            messagebox.showerror("Lỗi hệ thống", f"Có lỗi xảy ra khi đăng nhập: {str(e)}")
            return False

    def logout(self, root_window=None):
        """Đăng xuất tài khoản"""
        self.current_user = None
        if root_window:
            messagebox.showinfo("Thông báo", "Đã đăng xuất", parent=root_window)
        else:
            messagebox.showinfo("Thông báo", "Đã đăng xuất")

    def has_permission(self, required_role):
        """Kiểm tra quyền của người dùng hiện tại"""
        if not self.current_user:
            return False
        
        user_role = self.current_user['role']
        
        if required_role == 'customer':
            return True # Mọi người dùng đều có thể truy cập các tính năng cơ bản của customer
        elif required_role == 'staff':
            return user_role in ['staff', 'admin', 'root']
        elif required_role == 'admin':
            return user_role in ['admin', 'root']
        elif required_role == 'root':
            return user_role == 'root'
        return False

    def get_current_user(self):
        """Trả về thông tin người dùng hiện tại"""
        return self.current_user

    def get_all_users(self):
        """Trả về tất cả người dùng (chỉ admin/root)"""
        if self.current_user and self.current_user['role'] in ['admin', 'root']:
            return self.users
        return {}

    def update_user(self, username, new_data):
        """Cập nhật thông tin user"""
        if username not in self.users:
            return False
        
        # Chỉ root hoặc admin mới có thể cập nhật thông tin user
        if not self.current_user or self.current_user['role'] not in ['admin', 'root']:
            messagebox.showerror("Lỗi", "Bạn không có quyền sửa user.")
            return False

        # Admin chỉ có thể sửa staff hoặc customer
        if self.current_user['role'] == 'admin':
            if self.users[username]['role'] in ['admin', 'root'] and username != self.current_user['username']:
                messagebox.showerror("Lỗi", "Admin không thể sửa tài khoản admin khác hoặc root.")
                return False
        
        # Nếu có mật khẩu mới, mã hóa nó
        if 'password' in new_data and new_data['password']:
            new_data['password'] = hashlib.sha256(new_data['password'].encode()).hexdigest()
        elif 'password' not in new_data:
            new_data['password'] = self.users[username]['password']
        else:
            # Mã hóa mật khẩu mới nếu có
            new_data['password'] = hashlib.sha256(new_data['password'].encode()).hexdigest()
        
        self.users[username] = {**self.users[username], **new_data}
        save_data(self.users, 'users.json')
        return True
    
    def reload_users(self):
        """Tải lại dữ liệu người dùng từ file"""
        self.users = load_data('users.json')
        # Thêm thông báo để các UI cập nhật
        if hasattr(self, 'user_manager'):
            self.user_manager.refresh_list()
        
    def delete_user(self, username):
        """Xóa user"""
        if username not in self.users:
            return False

        # Không cho phép xóa chính mình
        if self.current_user and self.current_user['username'] == username:
            messagebox.showerror("Lỗi", "Bạn không thể xóa tài khoản đang đăng nhập")
            return False

        # Root có thể xóa bất kỳ ai trừ chính nó
        if self.current_user and self.current_user['role'] == 'root':
            if username == 'root':
                messagebox.showerror("Lỗi", "Không thể xóa tài khoản root")
                return False

        # Admin chỉ có thể xóa staff hoặc customer
        elif self.current_user and self.current_user['role'] == 'admin':
            target_role = self.users[username]['role']
            if target_role in ['admin', 'root']:
                messagebox.showerror("Lỗi", "Admin không thể xóa tài khoản admin khác hoặc root")
                return False

        # Xác nhận trước khi xóa
        if not messagebox.askyesno("Xác nhận", f"Bạn có chắc chắn muốn xóa tài khoản {username}?"):
            return False

        # Di chuyển vào thùng rác trước khi xóa
        user_data = self.users[username].copy()
        user_data['id'] = username  # Đảm bảo có trường 'id'
        
        if move_to_trash(user_data, 'users'):
            # Kiểm tra và xóa khách hàng liên quan nếu có
            customers = load_data('customers.json')
            for customer_id, customer in customers.items():
                if customer.get('account_username') == username:
                    # Di chuyển khách hàng vào thùng rác
                    customer_copy = customer.copy()
                    customer_copy['id'] = customer_id
                    if move_to_trash(customer_copy, 'customers'):
                        del customers[customer_id]
                        save_data(customers, 'customers.json')
                    break
            
            del self.users[username]
            save_data(self.users, 'users.json')
            return True
        return False