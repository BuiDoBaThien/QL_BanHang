import tkinter as tk
from tkinter import ttk, messagebox
from auth import AuthManager
from product_manager import ProductManager
from customer_manager import CustomerManager
from order_manager import OrderManager
from stats import StatsManager
from user_manager import UserManager
from customer_ui import CustomerUI 
import os
import json
from utils import load_data, restore_from_trash, save_data
import logging
import sys
import io
from PIL import Image, ImageTk  

for file in ["users.json", "products.json", "customers.json", "orders.json"]:
    if not os.path.exists(f"data/{file}"):
        with open(f"data/{file}", "w", encoding='utf-8') as f:
            json.dump({}, f, ensure_ascii=False, indent=2)

os.makedirs("data/trash", exist_ok=True)
os.makedirs("images/products", exist_ok=True)
os.makedirs("images/customers", exist_ok=True)

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')


class StoreManagementApp:
    def __init__(self, root):
        try:
            self.root = root
            self.root.title("Hệ thống Quản lý Bán hàng")
            self.root.geometry("1000x600")
            
            # Tạo thư mục và file nếu chưa tồn tại
            self.initialize_data_files()
            
            # Tạo style cho Treeview
            self.setup_styles()

            self.auth_manager = AuthManager()
            
            self.login_frame = ttk.Frame(root)
            self.login_frame.pack(fill='both', expand=True)
            self.setup_login_ui()

            self.main_frame = ttk.Frame(root)
            # Không pack main_frame ở đây, chỉ pack sau khi đăng nhập thành công

            self.current_user_role = None # Lưu vai trò của người dùng hiện tại
            self.setup_logging()  # Chỉ gọi setup_logging một lần

        except Exception as e:
            logging.error(f"Lỗi khởi tạo ứng dụng: {e}", exc_info=True)
            messagebox.showerror("Lỗi khởi tạo", f"Đã xảy ra lỗi khi khởi tạo ứng dụng: {e}")
            self.root.destroy()

    def setup_logging(self):  # Thêm self
        """Cấu hình hệ thống logging"""
        logging.basicConfig(
            filename='app.log',
            level=logging.ERROR,
            format='%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            encoding='utf-8'
        )

    def initialize_data_files(self):
        """Đảm bảo các file dữ liệu và thư mục tồn tại."""
        data_dir = 'data'
        trash_dir = os.path.join(data_dir, 'trash')
        product_images_dir = 'images/products'
        customer_images_dir = 'images/customers'

        os.makedirs(data_dir, exist_ok=True)
        os.makedirs(trash_dir, exist_ok=True)
        os.makedirs(product_images_dir, exist_ok=True)
        os.makedirs(customer_images_dir, exist_ok=True)

        for file_name in ["users.json", "products.json", "customers.json", "orders.json"]:
            file_path = os.path.join(data_dir, file_name)
            if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump({}, f, ensure_ascii=False, indent=2)


    def setup_styles(self):
        """Thiết lập các style cho ứng dụng."""
        style = ttk.Style()
        style.theme_use('clam') # Hoặc 'default', 'alt', 'vista', 'xpnative'
        
        style.configure('TFrame', background='#f0f0f0')
        style.configure('TLabel', background='#f0f0f0', font=('Arial', 10))
        style.configure('TButton', font=('Arial', 10, 'bold'), padding=5)
        style.map('TButton', 
                  foreground=[('active', 'blue'), ('disabled', 'grey')], 
                  background=[('active', '#e0e0e0')])
        style.configure('Treeview.Heading', font=('Arial', 10, 'bold'))
        style.configure('Treeview', font=('Arial', 10), rowheight=25)
        style.map('Treeview', background=[('selected', '#a0a0ff')])
        
        # Style cho entry
        style.configure('TEntry', font=('Arial', 10))


    def setup_login_ui(self):
        """Thiết lập giao diện đăng nhập với ảnh nền"""
        self.root.resizable(False, False)

        # ----- Load ảnh nền -----
        bg_image_path = "images/login_bg.jpg"  # Đặt ảnh tại thư mục images/
        if os.path.exists(bg_image_path):
            from PIL import Image, ImageTk
            img = Image.open(bg_image_path)
            img = img.resize((1000, 600))  # Điều chỉnh kích thước cửa sổ
            self.bg_photo = ImageTk.PhotoImage(img)
            self.bg_label = tk.Label(self.login_frame, image=self.bg_photo)
            self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)
        else:
            print(f"[Cảnh báo] Không tìm thấy ảnh nền: {bg_image_path}")

        # ----- Các thành phần giao diện đăng nhập -----
        login_label = ttk.Label(self.login_frame, text="Đăng nhập", font=('Arial', 24, 'bold'))
        login_label.pack(pady=20)

        input_frame = ttk.Frame(self.login_frame)
        input_frame.pack(pady=10)

        ttk.Label(input_frame, text="Tên đăng nhập:").grid(row=0, column=0, padx=5, pady=5, sticky='w')
        self.username_entry = ttk.Entry(input_frame, width=30)
        self.username_entry.grid(row=0, column=1, padx=5, pady=5)
        self.username_entry.bind("<Return>", lambda event: self.password_entry.focus_set())

        ttk.Label(input_frame, text="Mật khẩu:").grid(row=1, column=0, padx=5, pady=5, sticky='w')
        self.password_entry = ttk.Entry(input_frame, show="*", width=30)
        self.password_entry.grid(row=1, column=1, padx=5, pady=5)
        self.password_entry.bind("<Return>", self.login)

        login_button = ttk.Button(self.login_frame, text="Đăng nhập", command=self.login)
        login_button.pack(pady=10)

        register_button = ttk.Button(self.login_frame, text="Đăng ký tài khoản khách hàng", command=self.show_register_form)
        register_button.pack(pady=5)

        # ----- Đảm bảo các widget nổi lên trên ảnh nền -----
        login_label.lift()
        input_frame.lift()
        login_button.lift()
        register_button.lift()

        self.login_frame.focus_set()
        self.username_entry.focus_set()
    
    def login(self, event=None):
        """Xử lý đăng nhập."""
        username = self.username_entry.get()
        password = self.password_entry.get()

        try:
            if self.auth_manager.login(username, password):
                if self.auth_manager.current_user:
                    self.current_user_role = self.auth_manager.current_user['role']
                else:
                    messagebox.showerror("Lỗi", "Không lấy được thông tin người dùng sau khi đăng nhập.")
                    return
                messagebox.showinfo("Đăng nhập thành công", f"Chào mừng {username} ({self.current_user_role})")
                self.login_frame.pack_forget() # Ẩn khung đăng nhập
                self.root.resizable(True, True)  # Cho phép thay đổi kích thước cửa sổ chính
                self.setup_main_ui() # Hiển thị giao diện chính
            else:
                messagebox.showerror("Lỗi đăng nhập", "Tên đăng nhập hoặc mật khẩu không đúng.")
        except Exception as e:
            logging.error(f"Lỗi khi đăng nhập: {str(e)}", exc_info=True)
            messagebox.showerror("Lỗi hệ thống", f"Có lỗi xảy ra khi đăng nhập: {str(e)}")

    def show_register_form(self):
        """Hiển thị form đăng ký tài khoản khách hàng."""
        register_window = tk.Toplevel(self.root)
        register_window.title("Đăng ký tài khoản khách hàng")
        register_window.grab_set() # Chặn tương tác với cửa sổ chính

        input_frame = ttk.Frame(register_window)
        input_frame.pack(padx=20, pady=20)

        ttk.Label(input_frame, text="Tên đăng nhập:").grid(row=0, column=0, padx=5, pady=5, sticky='w')
        reg_username_entry = ttk.Entry(input_frame, width=30)
        reg_username_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(input_frame, text="Mật khẩu:").grid(row=1, column=0, padx=5, pady=5, sticky='w')
        reg_password_entry = ttk.Entry(input_frame, show="*", width=30)
        reg_password_entry.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(input_frame, text="Xác nhận mật khẩu:").grid(row=2, column=0, padx=5, pady=5, sticky='w')
        reg_confirm_password_entry = ttk.Entry(input_frame, show="*", width=30)
        reg_confirm_password_entry.grid(row=2, column=1, padx=5, pady=5)

        ttk.Label(input_frame, text="Tên khách hàng:").grid(row=3, column=0, padx=5, pady=5, sticky='w')
        customer_name_entry = ttk.Entry(input_frame, width=30)
        customer_name_entry.grid(row=3, column=1, padx=5, pady=5)

        ttk.Label(input_frame, text="Số điện thoại:").grid(row=4, column=0, padx=5, pady=5, sticky='w')
        customer_phone_entry = ttk.Entry(input_frame, width=30)
        customer_phone_entry.grid(row=4, column=1, padx=5, pady=5)

        def register_user():
            username = reg_username_entry.get()
            password = reg_password_entry.get()
            confirm_password = reg_confirm_password_entry.get()
            customer_name = customer_name_entry.get()
            customer_phone = customer_phone_entry.get()

            if not all([username, password, confirm_password, customer_name, customer_phone]):
                messagebox.showerror("Lỗi", "Vui lòng điền đầy đủ thông tin.")
                return

            if password != confirm_password:
                messagebox.showerror("Lỗi", "Mật khẩu xác nhận không khớp.")
                return
            
            customer_data = {
                'name': customer_name,
                'phone': customer_phone,
                'email': '', # Khách hàng có thể bổ sung sau
                'address': '' # Khách hàng có thể bổ sung sau
            }

            if self.auth_manager.register(username, password, role='customer', customer_data=customer_data):
                messagebox.showinfo("Thành công", "Đăng ký tài khoản khách hàng thành công!")
                register_window.destroy()
            else:
                # Lỗi đã được xử lý trong auth.py
                pass

        ttk.Button(register_window, text="Đăng ký", command=register_user).pack(pady=10)
        ttk.Button(register_window, text="Hủy", command=register_window.destroy).pack(pady=5)


    def setup_main_ui(self):
        """Thiết lập giao diện chính của ứng dụng"""
        self.main_frame.pack(fill='both', expand=True)
        
        # Xóa các widget cũ nếu có
        for widget in self.main_frame.winfo_children():
            widget.destroy()
        
        # Đảm bảo current_user tồn tại
        if not self.auth_manager.current_user:
            messagebox.showerror("Lỗi", "Không có thông tin người dùng")
            self.logout()
            return
        
        self.notebook = ttk.Notebook(self.main_frame)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)

        # Khởi tạo các manager
            # Khởi tạo các manager cho các vai trò khác
        self.product_manager = ProductManager(self.notebook, self.auth_manager)
        self.customer_manager = CustomerManager(self.notebook, self.auth_manager)
        self.order_manager = OrderManager(self.notebook, self.auth_manager)
        self.stats_manager = StatsManager(self.notebook, self.auth_manager)
        self.user_manager = UserManager(self.notebook, self.auth_manager)

        # Thêm các tab dựa trên vai trò
        if self.current_user_role == 'root':
            self.notebook.add(self.user_manager.frame, text="Quản lý User")
            self.notebook.add(self.product_manager.frame, text="Quản lý Sản phẩm")
            self.notebook.add(self.customer_manager.frame, text="Quản lý Khách hàng")
            self.notebook.add(self.order_manager.frame, text="Quản lý Đơn hàng")
            self.notebook.add(self.stats_manager.frame, text="Thống kê")
            trash_frame = ttk.Frame(self.notebook)
            self.notebook.add(trash_frame, text="Thùng rác")
            self.setup_trash_ui(trash_frame)
        elif self.current_user_role == 'admin':
            self.notebook.add(self.user_manager.frame, text="Quản lý User")
            self.notebook.add(self.product_manager.frame, text="Quản lý Sản phẩm")
            self.notebook.add(self.customer_manager.frame, text="Quản lý Khách hàng")
            self.notebook.add(self.order_manager.frame, text="Quản lý Đơn hàng")
            self.notebook.add(self.stats_manager.frame, text="Thống kê")
            trash_frame = ttk.Frame(self.notebook)
            self.notebook.add(trash_frame, text="Thùng rác")
            self.setup_trash_ui(trash_frame)
        elif self.current_user_role == 'staff':
            self.notebook.add(self.product_manager.frame, text="Quản lý Sản phẩm")
            self.notebook.add(self.customer_manager.frame, text="Quản lý Khách hàng")
            self.notebook.add(self.order_manager.frame, text="Quản lý Đơn hàng")
            self.notebook.add(self.stats_manager.frame, text="Thống kê")
            trash_frame = ttk.Frame(self.notebook)
            self.notebook.add(trash_frame, text="Thùng rác")
            self.setup_trash_ui(trash_frame)
        
        # Thêm menu bar
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # Menu Tùy chọn
        options_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tùy chọn", menu=options_menu)
        
        # Thông tin tài khoản
        options_menu.add_command(label="Thông tin tài khoản", command=self.show_account_info)
        
        # Đổi mật khẩu
        options_menu.add_command(label="Đổi mật khẩu", command=self.show_change_password)
        
        # Phân quyền (chỉ hiển thị cho admin/root)
        if self.auth_manager.current_user and self.auth_manager.current_user['role'] in ['admin', 'root']:
            options_menu.add_command(label="Xem phân quyền hệ thống", command=self.show_permissions)
        
        if self.auth_manager.current_user['role'] == 'customer':
            try:
                # Thay vì truyền self.notebook, hãy truyền một frame mới
                customer_frame = ttk.Frame(self.notebook)
                self.customer_ui = CustomerUI(self.notebook, self.auth_manager)
                self.notebook.add(self.customer_ui.main_frame, text="Mua hàng")
            except Exception as e:
                messagebox.showerror("Lỗi", f"Không thể khởi tạo giao diện khách hàng: {str(e)}")
                self.logout()

        # Đăng xuất
        options_menu.add_separator()
        options_menu.add_command(label="Đăng xuất", command=self.logout)
        
        # Cập nhật khi tab thay đổi
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_change)
        
        # Khởi tạo dữ liệu lần đầu cho các tab
        self.on_tab_change(None) # Kích hoạt lần đầu để tải dữ liệu tab mặc định


    def show_account_info(self):
        """Hiển thị thông tin tài khoản"""
        if not self.auth_manager.current_user:
            return
        
        info_window = tk.Toplevel(self.root)
        info_window.title("Thông tin tài khoản")
        info_window.grab_set()
        
        user = self.auth_manager.current_user
        users_data = load_data('users.json')
        user_details = users_data.get(user['username'], {})
        
        ttk.Label(info_window, text=f"Tên đăng nhập: {user['username']}", font=('Arial', 12)).pack(padx=10, pady=5, anchor='w')
        ttk.Label(info_window, text=f"Vai trò: {user['role']}", font=('Arial', 12)).pack(padx=10, pady=5, anchor='w')
        ttk.Label(info_window, text=f"Ngày tạo: {user_details.get('created_at', 'N/A')}", font=('Arial', 10)).pack(padx=10, pady=2, anchor='w')
        
        if user['role'] == 'customer' and user.get('customer_id'):
            customers = load_data('customers.json')
            customer = customers.get(user['customer_id'], {})
            ttk.Label(info_window, text="\nThông tin khách hàng:", font=('Arial', 11, 'bold')).pack(padx=10, pady=5, anchor='w')
            ttk.Label(info_window, text=f"Tên: {customer.get('name', 'N/A')}").pack(padx=15, pady=2, anchor='w')
            ttk.Label(info_window, text=f"Điện thoại: {customer.get('phone', 'N/A')}").pack(padx=15, pady=2, anchor='w')
            ttk.Label(info_window, text=f"Email: {customer.get('email', 'N/A')}").pack(padx=15, pady=2, anchor='w')
        
        ttk.Button(info_window, text="Đóng", command=info_window.destroy).pack(pady=10)

    def show_change_password(self):
        """Hiển thị form đổi mật khẩu"""
        if not self.auth_manager.current_user:
            return
        
        pw_window = tk.Toplevel(self.root)
        pw_window.title("Đổi mật khẩu")
        pw_window.grab_set()
        
        ttk.Label(pw_window, text="Mật khẩu hiện tại:").grid(row=0, column=0, padx=5, pady=5, sticky='e')
        current_pw_entry = ttk.Entry(pw_window, show="*")
        current_pw_entry.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(pw_window, text="Mật khẩu mới:").grid(row=1, column=0, padx=5, pady=5, sticky='e')
        new_pw_entry = ttk.Entry(pw_window, show="*")
        new_pw_entry.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(pw_window, text="Xác nhận mật khẩu:").grid(row=2, column=0, padx=5, pady=5, sticky='e')
        confirm_pw_entry = ttk.Entry(pw_window, show="*")
        confirm_pw_entry.grid(row=2, column=1, padx=5, pady=5)
        
        def change_password():
            current_pw = current_pw_entry.get()
            new_pw = new_pw_entry.get()
            confirm_pw = confirm_pw_entry.get()
            
            if not all([current_pw, new_pw, confirm_pw]):
                messagebox.showerror("Lỗi", "Vui lòng điền đầy đủ thông tin")
                return
            
            if new_pw != confirm_pw:
                messagebox.showerror("Lỗi", "Mật khẩu mới không khớp")
                return
            
            # Kiểm tra mật khẩu hiện tại
            users = load_data('users.json')
            username = self.auth_manager.current_user['username']
            user = users.get(username)
            
            import hashlib
            hashed_current = hashlib.sha256(current_pw.encode()).hexdigest()
            
            if user['password'] != hashed_current:
                messagebox.showerror("Lỗi", "Mật khẩu hiện tại không đúng")
                return
            
            # Cập nhật mật khẩu mới
            hashed_new = hashlib.sha256(new_pw.encode()).hexdigest()
            user['password'] = hashed_new
            save_data(users, 'users.json')
            
            messagebox.showinfo("Thành công", "Đã thay đổi mật khẩu")
            pw_window.destroy()
        
        ttk.Button(pw_window, text="Đổi mật khẩu", command=change_password).grid(row=3, column=0, columnspan=2, pady=10)

    def show_permissions(self):
        """Hiển thị thông tin phân quyền hệ thống"""
        perm_window = tk.Toplevel(self.root)
        perm_window.title("Phân quyền hệ thống")
        perm_window.grab_set()
        
        # Frame chứa thông tin
        frame = ttk.Frame(perm_window)
        frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Tạo cây phân quyền
        tree = ttk.Treeview(frame, columns=('Vai trò', 'Quyền'), show='headings')
        tree.heading('Vai trò', text='Vai trò')
        tree.heading('Quyền', text='Quyền')
        tree.pack(fill='both', expand=True)
        
        # Thêm dữ liệu phân quyền
        permissions = {
            'root': 'Toàn quyền hệ thống, bao gồm tất cả các chức năng',
            'admin': 'Quản lý user, sản phẩm, khách hàng, đơn hàng, thống kê',
            'staff': 'Quản lý sản phẩm, khách hàng, đơn hàng, thống kê',
            'customer': 'Xem sản phẩm, đặt hàng, xem đơn hàng của mình'
        }
        
        for role, perm in permissions.items():
            tree.insert('', 'end', values=(role, perm))
        
        # Thêm nút đóng
        ttk.Button(perm_window, text="Đóng", command=perm_window.destroy).pack(pady=10)

    def on_tab_change(self, event):
        """Xử lý sự kiện khi tab thay đổi."""
        selected_tab = self.notebook.tab(self.notebook.select(), "text")
        
        # Cập nhật Treeview của các manager khi chuyển tab
        if selected_tab == "Quản lý User":
            self.user_manager.refresh_list()
        elif selected_tab == "Quản lý Sản phẩm":
            self.product_manager.refresh_list()
        elif selected_tab == "Quản lý Khách hàng":
            self.customer_manager.refresh_list()
        elif selected_tab == "Quản lý Đơn hàng":
            self.order_manager.refresh_list_current_orders()
            self.order_manager.refresh_list_history_orders() # Cập nhật cả 2 tab con
        elif selected_tab == "Thống kê":
            # Tùy thuộc vào tab thống kê đang chọn bên trong StatsManager
            # Có thể cần gọi một phương thức chung để làm mới tất cả hoặc tab đang hiển thị
            self.stats_manager.refresh_order_stats()
            self.stats_manager.refresh_customer_stats()
            self.stats_manager.refresh_product_stats()
        elif selected_tab == "Thùng rác":
            self.refresh_trash_all_tabs()
        elif selected_tab == "Mua hàng": # Tab của CustomerUI
            # CustomerUI có logic làm mới riêng khi tab của nó thay đổi
            # không cần gọi cụ thể refresh_my_orders ở đây vì CustomerUI đã xử lý
            pass

    def permanently_delete_item(self, tree, item_type):
        """Xóa vĩnh viễn item khỏi thùng rác"""
        selected = tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn item cần xóa vĩnh viễn")
            return

        item_id = tree.item(selected[0])['values'][0]
        
        if messagebox.askyesno("Xác nhận Xóa Vĩnh Viễn", "Bạn có chắc chắn muốn xóa vĩnh viễn item này? Hành động này không thể hoàn tác."):
            trash_data = load_data(f'trash/{item_type}.json') or {}
            
            if item_id in trash_data:
                # Xóa ảnh nếu có
                if item_type == 'products' and trash_data[item_id].get('image'):
                    if os.path.exists(trash_data[item_id]['image']):
                        os.remove(trash_data[item_id]['image'])
                elif item_type == 'customers' and trash_data[item_id].get('image'):
                    if os.path.exists(trash_data[item_id]['image']):
                        os.remove(trash_data[item_id]['image'])
                
                del trash_data[item_id]
                save_data(trash_data, f'trash/{item_type}.json')
                self.refresh_trash(tree, item_type)
                messagebox.showinfo("Thành công", "Đã xóa vĩnh viễn item")

    def logout(self):
        """Đăng xuất người dùng."""
        if messagebox.askyesno("Đăng xuất", "Bạn có chắc chắn muốn đăng xuất?"):
            self.auth_manager.logout()
            # Xóa toàn bộ widget hiện tại
            for widget in self.root.winfo_children():
                widget.destroy()
            # Tạo lại giao diện đăng nhập
            self.__init__(self.root)  # Khởi tạo lại ứng dụng

    def setup_trash_ui(self, parent):
        """Thiết lập giao diện thùng rác."""
        self.trash_notebook = ttk.Notebook(parent)
        self.trash_notebook.pack(fill='both', expand=True, padx=10, pady=10)

        # Tab thùng rác cho sản phẩm
        product_trash_frame = ttk.Frame(self.trash_notebook)
        self.trash_notebook.add(product_trash_frame, text="Sản phẩm")
        self.setup_product_trash_ui(product_trash_frame)  

        # Tab thùng rác cho khách hàng
        customer_trash_frame = ttk.Frame(self.trash_notebook)
        self.trash_notebook.add(customer_trash_frame, text="Khách hàng")
        self.setup_customer_trash_ui(customer_trash_frame)
        
        # Tab thùng rác cho đơn hàng
        order_trash_frame = ttk.Frame(self.trash_notebook)
        self.trash_notebook.add(order_trash_frame, text="Đơn hàng")
        self.setup_order_trash_ui(order_trash_frame)
        
        # Tab thùng rác cho user (chỉ hiển thị cho admin/root)
        if self.auth_manager.current_user and self.auth_manager.current_user['role'] in ['root', 'admin']:
            user_trash_frame = ttk.Frame(self.trash_notebook)
            self.trash_notebook.add(user_trash_frame, text="Tài khoản")
            self.setup_user_trash_ui(user_trash_frame)

        self.trash_notebook.bind("<<NotebookTabChanged>>", self.on_trash_tab_change)

    def setup_user_trash_ui(self, parent):
        """Thiết lập giao diện thùng rác cho user"""
        self.user_trash_tree = ttk.Treeview(parent, columns=('Username', 'Role', 'Ngày xóa'), show='headings')
        self.user_trash_tree.heading('Username', text='Username')
        self.user_trash_tree.heading('Role', text='Role')
        self.user_trash_tree.heading('Ngày xóa', text='Ngày xóa')
        self.user_trash_tree.pack(fill='both', expand=True, padx=5, pady=5)
        
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill='x', pady=5)
        
        ttk.Button(btn_frame, text="Khôi phục", command=self.restore_user_from_trash).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Xóa vĩnh viễn", command=lambda: self.delete_permanently(self.user_trash_tree, 'users')).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Làm mới", command=lambda: self.refresh_trash(self.user_trash_tree, 'users')).pack(side='right', padx=5)

        self.refresh_trash(self.user_trash_tree, 'users')

    def restore_user_from_trash(self):
        """Khôi phục user từ thùng rác và cả khách hàng liên kết nếu có"""
        selected = self.user_trash_tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn tài khoản cần khôi phục")
            return
        
        username = self.user_trash_tree.item(selected[0])['values'][0]
        trash_data = load_data('trash/users.json') or {}
        user = trash_data.get(username)
        
        if not user:
            messagebox.showerror("Lỗi", "Không tìm thấy tài khoản trong thùng rác")
            return
        
        # Kiểm tra quyền: 
        # - Admin không thể khôi phục tài khoản admin khác
        # - Root có thể khôi phục mọi tài khoản
        if self.auth_manager.current_user and self.auth_manager.current_user['role'] == 'admin':
            if user.get('role') == 'admin':
                messagebox.showerror("Lỗi", "Admin không thể khôi phục tài khoản admin khác")
                return
        
        # Khôi phục user
        if restore_from_trash(username, 'users'):
            # Reload users data in AuthManager
            self.auth_manager.reload_users()
            
            # Kiểm tra và khôi phục khách hàng liên kết nếu có
            customers_trash = load_data('trash/customers.json') or {}
            for customer_id, customer in customers_trash.items():
                if customer.get('account_username') == username:
                    if restore_from_trash(customer_id, 'customers'):
                        # Refresh customer list
                        if hasattr(self, 'customer_manager'):
                            self.customer_manager.refresh_list()
                        messagebox.showinfo("Thành công", f"Đã khôi phục tài khoản {username} và khách hàng liên kết")
                    else:
                        messagebox.showinfo("Thành công", f"Đã khôi phục tài khoản {username} nhưng không thể khôi phục khách hàng liên kết")
                    break
            else:
                messagebox.showinfo("Thành công", f"Đã khôi phục tài khoản {username}")
            
            # Refresh UI
            self.refresh_trash(self.user_trash_tree, 'users')
            self.refresh_trash(self.customer_trash_tree, 'customers')
        else:
            messagebox.showerror("Lỗi", "Không thể khôi phục tài khoản")

    def restore_customer_from_trash(self):
        """Khôi phục khách hàng từ thùng rác và tài khoản liên kết nếu có"""
        selected = self.customer_trash_tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn khách hàng cần khôi phục")
            return
        
        customer_id = self.customer_trash_tree.item(selected[0])['values'][0]
        trash_data = load_data('trash/customers.json') or {}
        customer = trash_data.get(customer_id)
        
        if not customer:
            messagebox.showerror("Lỗi", "Không tìm thấy khách hàng trong thùng rác")
            return
        
        # Khôi phục khách hàng
        if restore_from_trash(customer_id, 'customers'):
            # Kiểm tra và khôi phục tài khoản liên kết nếu có
            if 'account_username' in customer:
                username = customer['account_username']
                user_trash = load_data('trash/users.json') or {}
                if username in user_trash:
                    if messagebox.askyesno("Xác nhận", 
                            f"Khách hàng này có tài khoản liên quan ({username}). Bạn có muốn khôi phục cả tài khoản này không?"):
                        if restore_from_trash(username, 'users'):
                            self.auth_manager.reload_users()
                            messagebox.showinfo("Thành công", "Đã khôi phục cả khách hàng và tài khoản liên kết")
                        else:
                            messagebox.showerror("Lỗi", "Không thể khôi phục tài khoản liên kết")
            
            # Refresh UI
            if hasattr(self, 'customer_manager'):
                self.customer_manager.refresh_list()
            self.refresh_trash(self.customer_trash_tree, 'customers')
            messagebox.showinfo("Thành công", "Đã khôi phục khách hàng")
        else:
            messagebox.showerror("Lỗi", "Không thể khôi phục khách hàng")

    def on_trash_tab_change(self, event):
        selected_tab = self.trash_notebook.tab(self.trash_notebook.select(), "text")
        if selected_tab == "Sản phẩm":
            self.refresh_trash(self.product_trash_tree, 'products')
        elif selected_tab == "Khách hàng":
            self.refresh_trash(self.customer_trash_tree, 'customers')
        elif selected_tab == "Đơn hàng":
            self.refresh_trash(self.order_trash_tree, 'orders')
        elif selected_tab == "Tài khoản":
            self.refresh_trash(self.user_trash_tree, 'users')


    def setup_product_trash_ui(self, parent):
        """Thiết lập giao diện thùng rác cho sản phẩm"""
        self.product_trash_tree = ttk.Treeview(parent, columns=('ID', 'Tên', 'Giá', 'Số lượng'), show='headings')
        self.product_trash_tree.heading('ID', text='ID')
        self.product_trash_tree.heading('Tên', text='Tên')
        self.product_trash_tree.heading('Giá', text='Giá')
        self.product_trash_tree.heading('Số lượng', text='Số lượng')
        self.product_trash_tree.pack(fill='both', expand=True, padx=5, pady=5)
        
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill='x', pady=5)
        
        # Chỉ hiển thị nút khôi phục và xóa vĩnh viễn cho admin/root
        if self.auth_manager.current_user and self.auth_manager.current_user['role'] in ['admin', 'root']:
            ttk.Button(btn_frame, text="Khôi phục", command=lambda: self.restore_item(self.product_trash_tree, 'products')).pack(side='left', padx=5)
            ttk.Button(btn_frame, text="Xóa vĩnh viễn", command=lambda: self.delete_permanently(self.product_trash_tree, 'products')).pack(side='left', padx=5)
        
        ttk.Button(btn_frame, text="Làm mới", command=lambda: self.refresh_trash(self.product_trash_tree, 'products')).pack(side='right', padx=5)

        self.refresh_trash(self.product_trash_tree, 'products')

    def setup_customer_trash_ui(self, parent):
        self.customer_trash_tree = ttk.Treeview(parent, columns=('ID', 'Tên', 'Điện thoại', 'Email'), show='headings')
        self.customer_trash_tree.heading('ID', text='ID')
        self.customer_trash_tree.heading('Tên', text='Tên')
        self.customer_trash_tree.heading('Điện thoại', text='Điện thoại')
        self.customer_trash_tree.heading('Email', text='Email')
        self.customer_trash_tree.pack(fill='both', expand=True, padx=5, pady=5)
        
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill='x', pady=5)
        
        # Chỉ hiển thị nút khôi phục và xóa vĩnh viễn cho admin/root
        if self.auth_manager.current_user and self.auth_manager.current_user['role'] in ['admin', 'root']:
            ttk.Button(btn_frame, text="Khôi phục", command=lambda: self.restore_item(self.customer_trash_tree, 'customers')).pack(side='left', padx=5)
            ttk.Button(btn_frame, text="Xóa vĩnh viễn", command=lambda: self.delete_permanently(self.customer_trash_tree, 'customers')).pack(side='left', padx=5)
        
        ttk.Button(btn_frame, text="Làm mới", command=lambda: self.refresh_trash(self.customer_trash_tree, 'customers')).pack(side='right', padx=5)

        self.refresh_trash(self.customer_trash_tree, 'customers')

    def setup_order_trash_ui(self, parent):
        self.order_trash_tree = ttk.Treeview(parent, columns=('ID', 'Khách hàng', 'Tổng tiền', 'Trạng thái', 'Ngày xóa'), show='headings')
        self.order_trash_tree.heading('ID', text='ID')
        self.order_trash_tree.heading('Khách hàng', text='Khách hàng')
        self.order_trash_tree.heading('Tổng tiền', text='Tổng tiền')
        self.order_trash_tree.heading('Trạng thái', text='Trạng thái')
        self.order_trash_tree.heading('Ngày xóa', text='Ngày xóa')
        self.order_trash_tree.pack(fill='both', expand=True, padx=5, pady=5)

        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill='x', pady=5)
        
        # Chỉ hiển thị nút khôi phục và xóa vĩnh viễn cho admin/root
        if self.auth_manager.current_user and self.auth_manager.current_user['role'] in ['admin', 'root']:
            ttk.Button(btn_frame, text="Khôi phục", command=lambda: self.restore_item(self.order_trash_tree, 'orders')).pack(side='left', padx=5)
            ttk.Button(btn_frame, text="Xóa vĩnh viễn", command=lambda: self.delete_permanently(self.order_trash_tree, 'orders')).pack(side='left', padx=5)
        
        ttk.Button(btn_frame, text="Làm mới", command=lambda: self.refresh_trash(self.order_trash_tree, 'orders')).pack(side='right', padx=5)

        self.refresh_trash(self.order_trash_tree, 'orders')
        


    def refresh_trash(self, tree, item_type):
        """Làm mới danh sách các item trong thùng rác."""
        for item in tree.get_children():
            tree.delete(item)
        
        trash_data = load_data(f'trash/{item_type}.json') or {}
        
        if item_type == 'users':
            for username, user in trash_data.items():
                tree.insert('', 'end', values=(
                    username,
                    user.get('role', 'N/A'),
                    user.get('deleted_at', 'N/A')
                ))
        elif item_type == 'customers':
            for customer_id, customer in trash_data.items():
                tree.insert('', 'end', values=(
                    customer_id,
                    customer.get('name', 'N/A'),
                    customer.get('phone', 'N/A'),
                    customer.get('email', 'N/A'),
                    customer.get('deleted_at', 'N/A')
                ))
        elif item_type == 'products':
            for product_id, product in trash_data.items():
                tree.insert('', 'end', values=(
                    product_id,
                    product.get('name', 'N/A'),
                    f"{product.get('price', 0):,.0f} VND",
                    product.get('quantity', 0),
                    product.get('deleted_at', 'N/A')
                ))
        elif item_type == 'orders':
            all_customers = load_data('customers.json')
            for order_id, order in trash_data.items():
                customer_name = all_customers.get(order.get('customer_id'), {}).get('name', 'N/A')
                tree.insert('', 'end', values=(
                    order_id,
                    customer_name,
                    f"{order.get('total', 0):,.0f} VND",
                    order.get('status', 'N/A'),
                    order.get('deleted_at', 'N/A')
                ))
            
    def refresh_trash_all_tabs(self):
        """Làm mới tất cả các tab trong thùng rác."""
        self.refresh_trash(self.product_trash_tree, 'products')
        self.refresh_trash(self.customer_trash_tree, 'customers')
        self.refresh_trash(self.order_trash_tree, 'orders')


    def restore_item(self, tree, item_type):
        """Khôi phục item từ thùng rác"""
        selected = tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn item cần khôi phục.")
            return

        item_id = tree.item(selected[0])['values'][0]

        if messagebox.askyesno("Xác nhận", "Bạn có chắc chắn muốn khôi phục item này?"):
            if item_type == 'customers':
                # Load dữ liệu thùng rác khách hàng
                trash_data = load_data(os.path.join('trash', 'customers.json')) or {}
                customer = trash_data.get(item_id)

                if customer and 'account_username' in customer:
                    # Kiểm tra xem tài khoản có trong thùng rác không
                    user_trash = load_data(os.path.join('trash', 'users.json')) or {}
                    if customer['account_username'] in user_trash:
                        if not messagebox.askyesno("Xác nhận", 
                                f"Khách hàng này có tài khoản liên quan ({customer['account_username']}). Bạn có muốn khôi phục cả tài khoản này không?"):
                            # Nếu không muốn khôi phục tài khoản, xóa thông tin tài khoản khỏi khách hàng
                            customer.pop('account_username')
                            save_data(trash_data, os.path.join('trash', 'customers.json'))
                        else:
                            # Khôi phục tài khoản trước
                            if not restore_from_trash(customer['account_username'], 'users'):
                                messagebox.showerror("Lỗi", "Không thể khôi phục tài khoản liên quan")
                                return

            # Tiến hành khôi phục item chính
            success = restore_from_trash(item_id, item_type)
            if success:
                messagebox.showinfo("Thành công", "Đã khôi phục item.")
                self.refresh_trash(tree, item_type)

                # Cập nhật danh sách chính
                if item_type == 'users':
                    self.user_manager.refresh_list()
                elif item_type == 'customers':
                    self.customer_manager.refresh_list()
                elif item_type == 'products':
                    self.product_manager.refresh_list()
                elif item_type == 'orders':
                    self.order_manager.refresh_list()
            else:
                messagebox.showerror("Lỗi", "Không thể khôi phục item.")

    def delete_permanently(self, tree, item_type):
        """Xóa vĩnh viễn item khỏi thùng rác."""
        selected_item = tree.selection()
        if not selected_item:
            messagebox.showerror("Lỗi", "Vui lòng chọn item cần xóa vĩnh viễn.")
            return
        
        item_id = tree.item(selected_item[0])['values'][0]
        
        if messagebox.askyesno("Xác nhận Xóa Vĩnh Viễn", "Bạn CÓ CHẮC CHẮN muốn xóa VĨNH VIỄN item này? Hành động này không thể hoàn tác."):
            trash_data = load_data(f'trash/{item_type}.json') or {}
            
            if item_id in trash_data:
                # Xóa ảnh nếu có
                if item_type == 'products' and trash_data[item_id].get('image'):
                    if os.path.exists(trash_data[item_id]['image']):
                        os.remove(trash_data[item_id]['image'])
                elif item_type == 'customers' and trash_data[item_id].get('image'):
                    if os.path.exists(trash_data[item_id]['image']):
                        os.remove(trash_data[item_id]['image'])
                
                del trash_data[item_id]
                save_data(trash_data, f'trash/{item_type}.json')
                self.refresh_trash(tree, item_type)
                messagebox.showinfo("Thành công", "Đã xóa vĩnh viễn item")


if __name__ == "__main__":
    
    try:
        root = tk.Tk()
        root.resizable(False, False) 
        app = StoreManagementApp(root)  # Tạo instance
        root.mainloop()
    except Exception as e:
        logging.critical(f"Lỗi không mong muốn: {e}", exc_info=True)
        messagebox.showerror("Lỗi nghiêm trọng", f"Ứng dụng gặp lỗi không mong muốn và sẽ thoát: {e}")