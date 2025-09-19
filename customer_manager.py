import os
import uuid
import shutil
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox
from utils import load_data, save_data, move_to_trash, resize_image,generate_simple_id
from PIL import Image, ImageTk

class CustomerManager:
    def __init__(self, root, auth_manager):
        self.root = root
        self.auth = auth_manager
        self.customers = load_data('customers.json')
        self.setup_ui()

    def setup_ui(self):
        """Thiết lập giao diện quản lý khách hàng"""
        self.frame = ttk.Frame(self.root)
        
        # Treeview để hiển thị khách hàng
        self.tree = ttk.Treeview(self.frame, columns=('ID', 'Tên', 'Điện thoại', 'Email', 'Địa chỉ'), show='headings')
        self.tree.heading('ID', text='ID')
        self.tree.heading('Tên', text='Tên')
        self.tree.heading('Điện thoại', text='Điện thoại')
        self.tree.heading('Email', text='Email')
        self.tree.heading('Địa chỉ', text='Địa chỉ')
        self.tree.pack(fill='both', expand=True)
        
        # Nút chức năng
        btn_frame = ttk.Frame(self.frame)
        btn_frame.pack(fill='x', pady=5)
        
        ttk.Button(btn_frame, text="Thêm", command=self.add_customer).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Sửa", command=self.edit_customer).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Xóa", command=self.delete_customer).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Xem chi tiết", command=self.view_customer_detail).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Làm mới", command=self.refresh_list).pack(side='right', padx=5)

        self.refresh_list()

    def view_customer_detail(self):
        """Xem chi tiết thông tin khách hàng"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn khách hàng cần xem")
            return
        
        customer_id = self.tree.item(selected[0])['values'][0]
        customer = self.customers.get(customer_id)
        
        if not customer:
            messagebox.showerror("Lỗi", "Không tìm thấy khách hàng")
            return
        
        # Tạo cửa sổ chi tiết
        detail_window = tk.Toplevel(self.root)
        detail_window.title(f"Chi tiết khách hàng: {customer['name']}")
        detail_window.grab_set()
        
        # Hiển thị thông tin chi tiết
        ttk.Label(detail_window, text=f"ID: {customer_id}", font=('Arial', 10)).pack(anchor='w', padx=10, pady=2)
        ttk.Label(detail_window, text=f"Tên khách hàng: {customer['name']}", font=('Arial', 12, 'bold')).pack(anchor='w', padx=10, pady=5)
        
        # Hiển thị ảnh nếu có
        if customer.get('image') and os.path.exists(customer['image']):
            try:
                img = resize_image(customer['image'], (200, 200))
                img_label = ttk.Label(detail_window, image=img)
                img_label.image = img  # Giữ reference
                img_label.pack(pady=10)
            except Exception as e:
                print(f"Lỗi khi tải ảnh: {str(e)}")
        
        # Frame thông tin cơ bản
        info_frame = ttk.Frame(detail_window)
        info_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(info_frame, text=f"Số điện thoại: {customer.get('phone', 'N/A')}").pack(anchor='w', pady=2)
        ttk.Label(info_frame, text=f"Email: {customer.get('email', 'N/A')}").pack(anchor='w', pady=2)
        ttk.Label(info_frame, text=f"Địa chỉ: {customer.get('address', 'N/A')}").pack(anchor='w', pady=2)
        ttk.Label(info_frame, text=f"Ngày tạo: {customer.get('created_at', 'N/A')}").pack(anchor='w', pady=2)
        ttk.Label(info_frame, text=f"Người tạo: {customer.get('created_by', 'N/A')}").pack(anchor='w', pady=2)
        
        if 'updated_at' in customer:
            ttk.Label(info_frame, text=f"Cập nhật lần cuối: {customer['updated_at']}").pack(anchor='w', pady=2)
            ttk.Label(info_frame, text=f"Người cập nhật: {customer['updated_by']}").pack(anchor='w', pady=2)
        
        # Thông tin tài khoản nếu có
        if 'account_username' in customer:
            users = load_data('users.json')
            username = customer['account_username']
            user = users.get(username)
            
            if user:
                account_frame = ttk.LabelFrame(detail_window, text="Thông tin tài khoản", padding=10)
                account_frame.pack(fill='x', padx=10, pady=5)
                
                ttk.Label(account_frame, text=f"Tên đăng nhập: {username}").pack(anchor='w')
                ttk.Label(account_frame, text=f"Vai trò: {user.get('role', 'N/A')}").pack(anchor='w')
                ttk.Label(account_frame, text=f"Ngày tạo tài khoản: {user.get('created_at', 'N/A')}").pack(anchor='w')
        
        # Nút đóng
        ttk.Button(detail_window, text="Đóng", command=detail_window.destroy).pack(pady=10)

    def refresh_list(self):
        """Làm mới danh sách khách hàng trong treeview"""
        self.customers = load_data('customers.json')  # Đảm bảo load dữ liệu mới nhất
        for item in self.tree.get_children():
            self.tree.delete(item)
        for customer_id, customer in self.customers.items():
            self.tree.insert('', 'end', values=(
                customer_id, 
                customer['name'], 
                customer['phone'], 
                customer['email'], 
                customer['address']
            ))

    def add_customer(self):
        """Mở form thêm khách hàng mới"""
        if not self.auth.current_user or self.auth.current_user['role'] not in ['admin', 'root']:
            messagebox.showerror("Lỗi", "Bạn không có quyền thêm khách hàng.")
            return
        
        self.form_window = tk.Toplevel(self.root)
        self.form_window.title("Thêm Khách hàng")
        self.form_window.grab_set()

        self.customer_image_path = None
        
        ttk.Label(self.form_window, text="Tên khách hàng:").pack(padx=10, pady=5)
        self.name_entry = ttk.Entry(self.form_window, width=40)
        self.name_entry.pack(padx=10, pady=5)

        ttk.Label(self.form_window, text="Điện thoại:").pack(padx=10, pady=5)
        self.phone_entry = ttk.Entry(self.form_window, width=40)
        self.phone_entry.pack(padx=10, pady=5)

        ttk.Label(self.form_window, text="Email:").pack(padx=10, pady=5)
        self.email_entry = ttk.Entry(self.form_window, width=40)
        self.email_entry.pack(padx=10, pady=5)

        ttk.Label(self.form_window, text="Địa chỉ:").pack(padx=10, pady=5)
        self.address_entry = ttk.Entry(self.form_window, width=40)
        self.address_entry.pack(padx=10, pady=5)

        ttk.Button(self.form_window, text="Chọn ảnh", command=self.select_image).pack(pady=5)
        
        ttk.Button(self.form_window, text="Lưu", command=self.save_new_customer).pack(pady=10)

    def select_image(self):
        from tkinter import filedialog
        file_path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png *.jpg *.jpeg *.gif")])
        if file_path:
            self.customer_image_path = file_path
            messagebox.showinfo("Thông báo", "Đã chọn ảnh thành công.")

    def save_new_customer(self):
        """Lưu khách hàng mới vào dữ liệu"""
        name = self.name_entry.get().strip()
        phone = self.phone_entry.get().strip()
        email = self.email_entry.get().strip()
        address = self.address_entry.get().strip()

        if not name or not phone:
            messagebox.showerror("Lỗi", "Tên và số điện thoại không được để trống")
            return

        customer_id = generate_simple_id('customers')
        image_path = None
        if self.customer_image_path:
            os.makedirs('images/customers', exist_ok=True)
            ext = os.path.splitext(self.customer_image_path)[1]
            image_path = f'images/customers/{customer_id}{ext}'
            shutil.copy(self.customer_image_path, image_path)

        # Thêm trường account_username nếu có tài khoản liên kết
        account_username = None
        if hasattr(self, 'account_username_entry') and self.account_username_entry.get():
            account_username = self.account_username_entry.get().strip()
            users = load_data('users.json')
            if account_username not in users:
                messagebox.showerror("Lỗi", "Tài khoản không tồn tại")
                return

        self.customers[customer_id] = {
            'name': name,
            'phone': phone,
            'email': email,
            'address': address,
            'image': image_path,
            'created_at': str(datetime.now()),
            'created_by': self.auth.current_user['username'] if self.auth.current_user else 'system',
            'account_username': account_username 
        }
        
        save_data(self.customers, 'customers.json')
        self.form_window.destroy()
        self.refresh_list()
        messagebox.showinfo("Thành công", "Đã thêm khách hàng mới")

    def setup_customer_trash_ui(self, parent):
        self.customer_trash_tree = ttk.Treeview(parent, columns=('ID', 'Tên', 'Điện thoại', 'Email'), show='headings')
        self.customer_trash_tree.heading('ID', text='ID')
        self.customer_trash_tree.heading('Tên', text='Tên')
        self.customer_trash_tree.heading('Điện thoại', text='Điện thoại')
        self.customer_trash_tree.heading('Email', text='Email')
        self.customer_trash_tree.pack(fill='both', expand=True, padx=5, pady=5)
        
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill='x', pady=5)
        
        # Chỉ hiển thị nút khôi phục cho admin/root
        if self.auth.current_user and self.auth.current_user['role'] in ['admin', 'root']:
            ttk.Button(btn_frame, text="Khôi phục", command=self.restore_customer_from_trash).pack(side='left', padx=5)
        
        ttk.Button(btn_frame, text="Xóa vĩnh viễn", command=lambda: self.delete_permanently(self.customer_trash_tree, 'customers')).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Làm mới", command=lambda: self.refresh_trash(self.customer_trash_tree, 'customers')).pack(side='right', padx=5)

        self.refresh_trash(self.customer_trash_tree, 'customers')

    def delete_permanently(self, tree, item_type):
        """Xóa vĩnh viễn các mục đã chọn"""
        selected_items = tree.selection()
        if not selected_items:
            messagebox.showerror("Lỗi", "Vui lòng chọn ít nhất một mục cần xóa")
            return
        
        if not messagebox.askyesno("Xác nhận", f"Bạn có chắc chắn muốn xóa vĩnh viễn {len(selected_items)} mục đã chọn?"):
            return
        
        trash_data = load_data(f'trash/{item_type}.json') or {}
        deleted_count = 0
        
        for item in selected_items:
            item_id = tree.item(item)['values'][0]
            if item_id in trash_data:
                # Xóa ảnh nếu có
                if item_type == 'customers' and trash_data[item_id].get('image'):
                    if os.path.exists(trash_data[item_id]['image']):
                        os.remove(trash_data[item_id]['image'])
                
                del trash_data[item_id]
                deleted_count += 1
        
        if deleted_count > 0:
            save_data(trash_data, f'trash/{item_type}.json')
            self.refresh_trash(tree, item_type)
            messagebox.showinfo("Thành công", f"Đã xóa vĩnh viễn {deleted_count} mục")
        else:
            messagebox.showinfo("Thông báo", "Không có mục nào được xóa")



    def edit_customer(self):
        """Mở form chỉnh sửa thông tin khách hàng"""
        if not self.auth.current_user or self.auth.current_user['role'] not in ['admin', 'root']:
            messagebox.showerror("Lỗi", "Bạn không có quyền sửa khách hàng.")
            return

        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showerror("Lỗi", "Vui lòng chọn khách hàng cần sửa")
            return

        customer_id = self.tree.item(selected_item[0])['values'][0]
        customer = self.customers.get(customer_id)

        if not customer:
            messagebox.showerror("Lỗi", "Không tìm thấy khách hàng")
            return

        self.form_window = tk.Toplevel(self.root)
        self.form_window.title(f"Sửa Khách hàng: {customer['name']}")
        self.form_window.grab_set()

        self.customer_image_path = customer.get('image') # Giữ ảnh cũ nếu không đổi

        ttk.Label(self.form_window, text="Tên khách hàng:").pack(padx=10, pady=5)
        self.name_entry = ttk.Entry(self.form_window, width=40)
        self.name_entry.insert(0, customer['name'])
        self.name_entry.pack(padx=10, pady=5)

        ttk.Label(self.form_window, text="Điện thoại:").pack(padx=10, pady=5)
        self.phone_entry = ttk.Entry(self.form_window, width=40)
        self.phone_entry.insert(0, customer['phone'])
        self.phone_entry.pack(padx=10, pady=5)

        ttk.Label(self.form_window, text="Email:").pack(padx=10, pady=5)
        self.email_entry = ttk.Entry(self.form_window, width=40)
        self.email_entry.insert(0, customer['email'])
        self.email_entry.pack(padx=10, pady=5)

        ttk.Label(self.form_window, text="Địa chỉ:").pack(padx=10, pady=5)
        self.address_entry = ttk.Entry(self.form_window, width=40)
        self.address_entry.insert(0, customer['address'])
        self.address_entry.pack(padx=10, pady=5)

        ttk.Button(self.form_window, text="Chọn ảnh mới", command=self.select_image).pack(pady=5)

        ttk.Button(self.form_window, text="Lưu", command=lambda: self.save_edited_customer(customer_id)).pack(pady=10)

    def save_edited_customer(self, customer_id):
        """Lưu thông tin khách hàng đã chỉnh sửa"""
        name = self.name_entry.get().strip()
        phone = self.phone_entry.get().strip()
        email = self.email_entry.get().strip()
        address = self.address_entry.get().strip()

        if not name or not phone:
            messagebox.showerror("Lỗi", "Tên và số điện thoại không được để trống")
            return
        
        customer = self.customers.get(customer_id)
        if not customer:
            messagebox.showerror("Lỗi", "Không tìm thấy khách hàng")
            return
        
        # Cập nhật thông tin
        customer['name'] = name
        customer['phone'] = phone
        customer['email'] = email
        customer['address'] = address.strip()
        customer['updated_at'] = str(datetime.now())
        customer['updated_by'] = self.auth.current_user['username'] if self.auth.current_user else 'system'
        
        # Cập nhật ảnh nếu có
        if self.customer_image_path and self.customer_image_path != customer.get('image'):
            # Xóa ảnh cũ nếu tồn tại
            if customer.get('image') and os.path.exists(customer['image']):
                os.remove(customer['image'])
            
            # Lưu ảnh mới
            os.makedirs('images/customers', exist_ok=True)
            ext = os.path.splitext(self.customer_image_path)[1]
            image_path = f'images/customers/{customer_id}{ext}'
            shutil.copy(self.customer_image_path, image_path)
            customer['image'] = image_path
        
        save_data(self.customers, 'customers.json')
        self.form_window.destroy()
        self.refresh_list()
        messagebox.showinfo("Thành công", "Đã cập nhật khách hàng")

    def get_customer_by_account(self, username):
        """Tìm thông tin khách hàng theo tên tài khoản (username)"""
        for customer_id, customer in self.customers.items():
            if customer.get('account_username') == username:
                return customer_id, customer
        return None, None

    def delete_customer(self):
        """Xóa khách hàng"""
        if not self.auth.current_user or self.auth.current_user['role'] not in ['admin', 'root']:
            messagebox.showerror("Lỗi", "Bạn không có quyền xóa khách hàng.")
            return

        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn khách hàng cần xóa")
            return

        customer_id = self.tree.item(selected[0])['values'][0]
        customer = self.customers.get(customer_id)

        if not customer:
            messagebox.showerror("Lỗi", "Không tìm thấy khách hàng")
            return

        if not messagebox.askyesno("Xác nhận xóa", f"Bạn có chắc chắn muốn xóa khách hàng '{customer['name']}'?"):
            return

        # Kiểm tra và xóa tài khoản liên quan nếu có
        if 'account_username' in customer:
            username = customer['account_username']
            users = load_data('users.json')

            if username in users:
                user_role = users[username]['role']
                current_user_role = self.auth.current_user['role']

                # Kiểm tra quyền xóa tài khoản
                if user_role == 'root':
                    messagebox.showerror("Lỗi", "Không thể xóa tài khoản root")
                    return
                elif user_role == 'admin' and current_user_role != 'root':
                    messagebox.showerror("Lỗi", "Chỉ root mới có thể xóa tài khoản admin")
                    return

                # Xác nhận xóa tài khoản liên kết
                if messagebox.askyesno("Xác nhận", f"Khách hàng này có tài khoản liên kết {username}. Bạn có muốn xóa luôn tài khoản này?"):
                    # Di chuyển tài khoản vào thùng rác
                    user_data = users[username].copy()
                    user_data['id'] = username
                    if move_to_trash(user_data, 'users'):
                        del users[username]
                        save_data(users, 'users.json')
                        
                        # Thông báo cho AuthManager cập nhật dữ liệu
                        if hasattr(self.auth, 'users'):
                            self.auth.users = users

        # Di chuyển khách hàng vào thùng rác
        customer_copy = customer.copy()
        customer_copy['id'] = customer_id
        if move_to_trash(customer_copy, 'customers'):
            del self.customers[customer_id]
            save_data(self.customers, 'customers.json')
            self.refresh_list()
            messagebox.showinfo("Thành công", "Đã xóa khách hàng")
        else:
            messagebox.showerror("Lỗi", "Không thể xóa khách hàng")