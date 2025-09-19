import tkinter as tk
from tkinter import ttk, messagebox
from utils import load_data, save_data,move_to_trash,restore_from_trash
from auth import AuthManager

class UserManager:
    def __init__(self, root, auth_manager):
        self.root = root
        self.auth = auth_manager
        self.setup_ui()

    def setup_ui(self):
        """Thiết lập giao diện quản lý user"""
        self.frame = ttk.Frame(self.root)
        
        # Treeview để hiển thị users
        self.tree = ttk.Treeview(self.frame, columns=('Username', 'Role', 'Ngày tạo'), show='headings')
        self.tree.heading('Username', text='Username')
        self.tree.heading('Role', text='Role')
        self.tree.heading('Ngày tạo', text='Ngày tạo')
        self.tree.pack(fill='both', expand=True)
        
        # Nút chức năng
        btn_frame = ttk.Frame(self.frame)
        btn_frame.pack(fill='x', pady=5)
        
        ttk.Button(btn_frame, text='Thêm', command=self.add_user).pack(side='left', padx=5)
        ttk.Button(btn_frame, text='Sửa', command=self.edit_user).pack(side='left', padx=5)
        ttk.Button(btn_frame, text='Xóa', command=self.delete_user).pack(side='left', padx=5)
        ttk.Button(btn_frame, text='Làm mới', command=self.refresh_list).pack(side='right', padx=5)
        
        self.refresh_list()

    def refresh_list(self):
        """Làm mới danh sách user"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        users = self.auth.get_all_users()
        for username, user in users.items():
            self.tree.insert('', 'end', values=(
                username,
                user['role'],
                user.get('created_at', 'N/A')
            ))

    def add_user(self):
        """Thêm user mới"""
        if not self.auth.has_permission('admin'):
            messagebox.showerror("Lỗi", "Chỉ admin mới có quyền thêm user")
            return
        
        self.user_form("Thêm user mới", self.save_new_user)

    def edit_user(self):
        """Sửa user"""
        if not self.auth.has_permission('admin'):
            messagebox.showerror("Lỗi", "Chỉ admin mới có quyền sửa user")
            return
        
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn user cần sửa")
            return

        username = self.tree.item(selected[0])['values'][0]
        user = self.auth.get_all_users().get(username)
        
        if not user:
            messagebox.showerror("Lỗi", "Không tìm thấy user")
            return
        
        self.user_form("Sửa user", self.save_edited_user, user, username)

    def delete_user(self):
        """Xóa user"""
        if not self.auth.has_permission('admin'):
            messagebox.showerror("Lỗi", "Chỉ admin mới có quyền xóa user")
            return

        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn user cần xóa")
            return

        username = self.tree.item(selected[0])['values'][0]
        users = self.auth.get_all_users()
        user = users.get(username)

        if not user:
            messagebox.showerror("Lỗi", "Không tìm thấy user")
            return

        if self.auth.current_user and self.auth.current_user['username'] == username:
            messagebox.showerror("Lỗi", "Bạn không thể xóa tài khoản đang đăng nhập")
            return

        # Root có thể xóa bất kỳ ai trừ chính nó
        if self.auth.current_user and self.auth.current_user['role'] == 'root':
            if username == 'root':
                messagebox.showerror("Lỗi", "Không thể xóa tài khoản root")
                return

        # Admin chỉ có thể xóa staff hoặc customer
        elif self.auth.current_user and self.auth.current_user['role'] == 'admin':
            target_role = user['role']
            if target_role in ['admin', 'root']:
                messagebox.showerror("Lỗi", "Admin không thể xóa tài khoản admin khác hoặc root")
                return

        if messagebox.askyesno("Xác nhận", f"Bạn có chắc chắn muốn xóa user {username}?"):
            if self.auth.delete_user(username):
                self.refresh_list()
                
                # Nếu có CustomerManager đang mở, refresh nó
                if hasattr(self.auth, 'customer_manager'):
                    self.auth.customer_manager.refresh_list()
                    
                messagebox.showinfo("Thành công", "Đã xóa user")
            else:
                messagebox.showerror("Lỗi", "Không thể xóa user")

    def user_form(self, title, save_callback, user=None, username=None):
        """Hiển thị form nhập thông tin user"""
        self.form_window = tk.Toplevel(self.root)
        self.form_window.title(title)
        self.form_window.grab_set()
        
        # Biến lưu thông tin
        self.current_username = username
        
        # Tạo các widget
        ttk.Label(self.form_window, text="Username:").grid(row=0, column=0, padx=5, pady=5, sticky='e')
        username_entry = ttk.Entry(self.form_window, width=30)
        username_entry.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(self.form_window, text="Password:").grid(row=1, column=0, padx=5, pady=5, sticky='e')
        password_entry = ttk.Entry(self.form_window, width=30, show="*")
        password_entry.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(self.form_window, text="Confirm Password:").grid(row=2, column=0, padx=5, pady=5, sticky='e')
        confirm_entry = ttk.Entry(self.form_window, width=30, show="*")
        confirm_entry.grid(row=2, column=1, padx=5, pady=5)
        
        ttk.Label(self.form_window, text="Role:").grid(row=3, column=0, padx=5, pady=5, sticky='e')
        role_var = tk.StringVar(value='staff')
        

        # Giới hạn quyền của admin
        if self.auth.current_user and self.auth.current_user['role'] == 'admin':
            ttk.Radiobutton(self.form_window, text="Staff", value='staff', variable=role_var).grid(row=3, column=1, padx=5, pady=5, sticky='w')
            # Admin không thể tạo user admin khác
            if not user or user['role'] != 'admin':
                role_var.set('staff')

        else:
            # Root có thể tạo cả staff và admin
            ttk.Radiobutton(self.form_window, text="Staff", value='staff', variable=role_var).grid(row=3, column=1, padx=5, pady=5, sticky='w')
            ttk.Radiobutton(self.form_window, text="Admin", value='admin', variable=role_var).grid(row=4, column=1, padx=5, pady=5, sticky='w')
        
        # Nút lưu
        ttk.Button(self.form_window, text="Lưu", command=lambda: save_callback(
            username_entry.get(),
            password_entry.get(),
            confirm_entry.get(),
            role_var.get()
        )).grid(row=5, column=0, columnspan=2, pady=5)
        
        # Điền dữ liệu nếu là sửa
        if user:
            username_entry.insert(0, self.current_username)
            username_entry.config(state='disabled')
            role_var.set(user['role'])

            # Không cho phép thay đổi role của root
            if user['role'] == 'root':
                role_var.set('root')
                ttk.Label(self.form_window, text="Không thể thay đổi role của root").grid(row=4, column=1, padx=5, pady=5, sticky='w')


    def save_new_user(self, username, password, confirm, role):
        """Lưu user mới"""
        if not all([username, password, confirm]):
            messagebox.showerror("Lỗi", "Vui lòng điền đầy đủ thông tin")
            return
        
        if password != confirm:
            messagebox.showerror("Lỗi", "Mật khẩu không khớp")
            return
        
        # Kiểm tra quyền của admin
        if self.auth.current_user and self.auth.current_user['role'] == 'admin' and role == 'admin':
            messagebox.showerror("Lỗi", "Admin không thể tạo user admin khác")
            return
        
        if self.auth.register(username, password, role):
            self.form_window.destroy()
            self.refresh_list()
            messagebox.showinfo("Thành công", "Đã thêm user mới")

    def save_edited_user(self, username, password, confirm, role):
        """Lưu user sau khi chỉnh sửa"""
        if not username:
            messagebox.showerror("Lỗi", "Username không được để trống")
            return
        
        # Lấy thông tin user hiện tại
        users = self.auth.get_all_users()
        target_user = users.get(username)
        current_user = self.auth.current_user
        current_user_role = current_user['role']
        
        # Kiểm tra quyền: 
        # - Admin không thể sửa root
        # - Admin không thể nâng user lên admin
        # - Admin không thể tự hạ role của mình
        if (current_user_role == 'admin' and target_user['role'] == 'root') or \
        (current_user_role == 'admin' and role == 'admin' and target_user['role'] != 'admin') or \
        (current_user_role == 'admin' and username == current_user['username'] and role != 'admin'):
            messagebox.showerror("Lỗi", "Bạn không có quyền thực hiện thao tác này")
            return
        
        # Không cho phép thay đổi role của root
        if target_user['role'] == 'root' and role != 'root':
            messagebox.showerror("Lỗi", "Không thể thay đổi role của root")
            return
        
        # Nếu có nhập password thì kiểm tra
        if password or confirm:
            if password != confirm:
                messagebox.showerror("Lỗi", "Mật khẩu không khớp")
                return
        
        update_data = {'role': role}
        if password:
            update_data['password'] = password
        
        if self.auth.update_user(self.current_username, update_data):
            self.form_window.destroy()
            self.refresh_list()
            messagebox.showinfo("Thành công", "Đã cập nhật user")


    def restore_item(self, tree, item_type):
        """Khôi phục item từ thùng rác"""
        selected = tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn item cần khôi phục.")
            return

        item_id = tree.item(selected[0])['values'][0]

        if messagebox.askyesno("Xác nhận", "Bạn có chắc chắn muốn khôi phục item này?"):
            if item_type == 'users':
                if restore_from_trash(item_id, 'users'):
                    # Reload users data in AuthManager
                    self.auth.reload_users()
                    # Refresh user list
                    self.refresh_list()
                    messagebox.showinfo("Thành công", "Đã khôi phục user.")
                else:
                    messagebox.showerror("Lỗi", "Không thể khôi phục user.")
            else:
                # Phần xử lý cho các loại item khác
                pass