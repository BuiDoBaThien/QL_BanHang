import tkinter as tk
from tkinter import ttk, messagebox
from order_manager import OrderManager
from customer_manager import CustomerManager
from stats import StatsManager
from utils import load_data, save_data, resize_image
from datetime import datetime
import os
from PIL import Image, ImageTk
from auth import AuthManager
from tkinter import filedialog
import logging
import shutil


class CustomerUI:
    def __init__(self, root, auth_manager, app=None):
        self.root = root
        self.auth_manager = auth_manager
        self.app = app
        self.customer_manager = CustomerManager(root, auth_manager)
        self.customers = load_data('customers.json')
        self.customer_image_path = None
        self.setup_ui()

    def setup_ui(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Accent.TButton', font=('Arial', 10, 'bold'))
        style.configure('TNotebook.Tab', padding=[10, 5], font=('Arial', 10))

        self.main_frame = ttk.Frame(self.root)
        self.main_frame.pack(fill='both', expand=True)

        # Thanh tùy chọn phía trên
        options_frame = ttk.Frame(self.main_frame)
        options_frame.pack(fill='x', pady=5)
        ttk.Button(options_frame, text="Tài khoản", command=self.show_account_tab).pack(side='left', padx=5)
        ttk.Button(options_frame, text="Giỏ hàng", command=self.show_cart_tab).pack(side='left', padx=5)
        ttk.Button(options_frame, text="Đơn hàng của tôi", command=self.show_orders_tab).pack(side='left', padx=5)
        ttk.Button(options_frame, text="Thống kê", command=self.show_stats_tab).pack(side='left', padx=5)

        self.content_frame = ttk.Frame(self.main_frame)
        self.content_frame.pack(fill='both', expand=True)

        self.account_tab = ttk.Frame(self.content_frame)
        self.cart_tab = ttk.Frame(self.content_frame)
        self.orders_tab = ttk.Frame(self.content_frame)
        self.stats_tab = ttk.Frame(self.content_frame)

        self.setup_account_ui(self.account_tab)
        self.setup_cart_ui(self.cart_tab)
        self.setup_my_orders_ui(self.orders_tab)
        self.setup_stats_ui(self.stats_tab)

        self.show_account_tab()

    def _show_tab(self, tab):
        for child in self.content_frame.winfo_children():
            child.pack_forget()
        tab.pack(fill='both', expand=True)

    def show_account_tab(self):
        self.refresh_account_info()
        self._show_tab(self.account_tab)

    def show_cart_tab(self):
        self._show_tab(self.cart_tab)

    def show_orders_tab(self):
        self._show_tab(self.orders_tab)

    def show_stats_tab(self):
        self.refresh_stats_display()
        self._show_tab(self.stats_tab)

    def refresh_account_info(self):
        """Làm mới hoàn toàn thông tin tài khoản"""
        for widget in self.account_tab.winfo_children():
            widget.destroy()
        
        self.customers = load_data('customers.json')
        self.auth_manager.reload_users()
        
        self.setup_account_ui(self.account_tab)
        self.account_tab.update_idletasks()

    def setup_account_ui(self, parent):
        frame = ttk.Frame(parent)
        frame.pack(pady=20, padx=20, fill='both', expand=True)

        current_user = self.auth_manager.get_current_user()
        customer_id, customer_data = self.customer_manager.get_customer_by_account(current_user['username'])

        info_frame = ttk.LabelFrame(frame, text="Thông tin tài khoản", padding=10)
        info_frame.pack(fill='x', pady=10)

        ttk.Label(info_frame, text=f"Tên đăng nhập: {current_user['username']}").pack(anchor='w', pady=2)
        ttk.Label(info_frame, text=f"Vai trò: {current_user['role']}").pack(anchor='w', pady=2)

        if customer_data:
            content_frame = ttk.Frame(info_frame)
            content_frame.pack(fill='x', pady=5)

            left_frame = ttk.Frame(content_frame)
            left_frame.pack(side='left', padx=10)
            right_frame = ttk.Frame(content_frame)
            right_frame.pack(side='left', fill='x', expand=True)

            image_path = customer_data.get('image')
            if image_path and os.path.exists(image_path):
                try:
                    img = resize_image(image_path, (100, 100))
                    if img:
                        img_label = ttk.Label(left_frame, image=img)
                        img_label.image = img
                        img_label.pack()
                except Exception as e:
                    logging.error(f"Lỗi khi tải ảnh: {str(e)}")

            ttk.Label(right_frame, text=f"Tên khách hàng: {customer_data.get('name', 'N/A')}").pack(anchor='w', pady=2)
            ttk.Label(right_frame, text=f"Điện thoại: {customer_data.get('phone', 'N/A')}").pack(anchor='w', pady=2)
            ttk.Label(right_frame, text=f"Email: {customer_data.get('email', 'N/A')}").pack(anchor='w', pady=2)
            ttk.Label(right_frame, text=f"Địa chỉ: {customer_data.get('address', 'N/A')}").pack(anchor='w', pady=2)

            btn_frame = ttk.Frame(info_frame)
            btn_frame.pack(fill='x', pady=10)
            ttk.Button(btn_frame, text="Cập nhật thông tin", command=self.show_update_form).pack(side='left', padx=5)

    def show_update_form(self):
        current_user = self.auth_manager.get_current_user()
        customer_id, customer_data = self.customer_manager.get_customer_by_account(current_user['username'])

        if not customer_data:
            messagebox.showerror("Lỗi", "Không tìm thấy thông tin khách hàng")
            return

        self.password_window = tk.Toplevel(self.root)
        self.password_window.title("Xác nhận mật khẩu")
        self.password_window.grab_set()

        ttk.Label(self.password_window, text="Vui lòng nhập mật khẩu hiện tại để tiếp tục:").pack(padx=10, pady=5)
        self.current_pass_entry = ttk.Entry(self.password_window, show="*")
        self.current_pass_entry.pack(padx=10, pady=5)
        
        ttk.Button(self.password_window, text="Xác nhận", 
                 command=lambda: self.verify_password_for_update(customer_id, customer_data)).pack(pady=10)

    def verify_password_for_update(self, customer_id, customer_data):
        current_pass = self.current_pass_entry.get()
        if not current_pass:
            messagebox.showerror("Lỗi", "Vui lòng nhập mật khẩu")
            return
        
        users = load_data('users.json')
        username = self.auth_manager.current_user['username']
        
        import hashlib
        hashed_current = hashlib.sha256(current_pass.encode()).hexdigest()
        
        if users[username]['password'] != hashed_current:
            messagebox.showerror("Lỗi", "Mật khẩu không đúng")
            return
        
        self.password_window.destroy()
        self.show_customer_update_form(customer_id, customer_data)

    def show_customer_update_form(self, customer_id, customer_data):
        self.update_window = tk.Toplevel(self.root)
        self.update_window.title("Cập nhật thông tin")
        self.update_window.grab_set()

        ttk.Label(self.update_window, text="Tên khách hàng:").grid(row=0, column=0, padx=5, pady=5, sticky='e')
        self.name_entry = ttk.Entry(self.update_window, width=30)
        self.name_entry.grid(row=0, column=1, padx=5, pady=5)
        self.name_entry.insert(0, customer_data.get('name', ''))

        ttk.Label(self.update_window, text="Điện thoại:").grid(row=1, column=0, padx=5, pady=5, sticky='e')
        self.phone_entry = ttk.Entry(self.update_window, width=30)
        self.phone_entry.grid(row=1, column=1, padx=5, pady=5)
        self.phone_entry.insert(0, customer_data.get('phone', ''))

        ttk.Label(self.update_window, text="Email:").grid(row=2, column=0, padx=5, pady=5, sticky='e')
        self.email_entry = ttk.Entry(self.update_window, width=30)
        self.email_entry.grid(row=2, column=1, padx=5, pady=5)
        self.email_entry.insert(0, customer_data.get('email', ''))

        ttk.Label(self.update_window, text="Địa chỉ:").grid(row=3, column=0, padx=5, pady=5, sticky='e')
        self.address_entry = ttk.Entry(self.update_window, width=30)
        self.address_entry.grid(row=3, column=1, padx=5, pady=5)
        self.address_entry.insert(0, customer_data.get('address', ''))

        ttk.Button(self.update_window, text="Chọn ảnh", command=self.select_image_for_update).grid(row=4, column=0, columnspan=2, pady=5)
        ttk.Button(self.update_window, text="Lưu thay đổi", 
                 command=lambda: self.save_customer_info(customer_id)).grid(row=5, column=0, columnspan=2, pady=10)

    def select_image_for_update(self):
        self.customer_image_path = filedialog.askopenfilename(
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.gif")]
        )
        if self.customer_image_path:
            messagebox.showinfo("Thông báo", "Đã chọn ảnh thành công")

    def save_customer_info(self, customer_id):
        name = self.name_entry.get().strip()
        phone = self.phone_entry.get().strip()
        email = self.email_entry.get().strip()
        address = self.address_entry.get().strip()

        if not name or not phone:
            messagebox.showerror("Lỗi", "Tên và số điện thoại không được để trống")
            return

        try:
            customers = load_data('customers.json')
            
            if customer_id not in customers:
                messagebox.showerror("Lỗi", "Không tìm thấy khách hàng")
                return

            customer = customers[customer_id]
            updates = {
                'name': name,
                'phone': phone,
                'email': email,
                'address': address,
                'updated_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'updated_by': self.auth_manager.current_user['username']
            }
            
            if hasattr(self, 'customer_image_path') and self.customer_image_path:
                os.makedirs('images/customers', exist_ok=True)
                
                old_image = customer.get('image')
                if old_image and os.path.exists(old_image):
                    os.remove(old_image)
                
                ext = os.path.splitext(self.customer_image_path)[1]
                new_image_path = f'images/customers/{customer_id}{ext}'
                shutil.copy(self.customer_image_path, new_image_path)
                updates['image'] = new_image_path
            
            customer.update(updates)
            save_data(customers, 'customers.json')
            
            self.update_window.destroy()
            self.refresh_account_info()
            messagebox.showinfo("Thành công", "Cập nhật thông tin thành công")
        except Exception as e:
            logging.error(f"Lỗi khi lưu thông tin: {str(e)}", exc_info=True)
            messagebox.showerror("Lỗi", f"Có lỗi xảy ra: {str(e)}")

    def setup_cart_ui(self, parent):
        self.cart_frame = ttk.Frame(parent)
        self.cart_frame.pack(fill='both', expand=True)
        
        control_frame = ttk.Frame(self.cart_frame)
        control_frame.pack(fill='x', pady=5)
        
        ttk.Button(control_frame, text="Xem chi tiết sản phẩm", command=self.view_product_detail).pack(side='left', padx=5)
        
        self.products_tree = ttk.Treeview(self.cart_frame, columns=('ID', 'Tên', 'Giá', 'Số lượng'), show='headings')
        self.products_tree.heading('ID', text='ID')
        self.products_tree.heading('Tên', text='Tên')
        self.products_tree.heading('Giá', text='Giá (VND)')
        self.products_tree.heading('Số lượng', text='Số lượng')
        self.products_tree.pack(fill='both', expand=True, padx=10, pady=10)
        
        control_frame_2 = ttk.Frame(self.cart_frame)
        control_frame_2.pack(fill='x', pady=5)
        
        ttk.Label(control_frame_2, text="Số lượng:").pack(side='left', padx=5)
        self.quantity_entry = ttk.Entry(control_frame_2, width=10)
        self.quantity_entry.pack(side='left', padx=5)
        self.quantity_entry.insert(0, "1")
        
        ttk.Button(control_frame_2, text="Thêm vào giỏ", command=self.add_to_cart).pack(side='left', padx=5)
        ttk.Button(control_frame_2, text="Tạo đơn hàng", command=self.create_order_from_cart, style='Accent.TButton').pack(side='left', padx=5)
        
        self.cart_tree = ttk.Treeview(self.cart_frame, columns=('Tên', 'Số lượng', 'Đơn giá', 'Thành tiền'), show='headings')
        self.cart_tree.heading('Tên', text='Tên')
        self.cart_tree.heading('Số lượng', text='Số lượng')
        self.cart_tree.heading('Đơn giá', text='Đơn giá (VND)')
        self.cart_tree.heading('Thành tiền', text='Thành tiền (VND)')
        self.cart_tree.pack(fill='both', expand=True, padx=10, pady=10)
        
        cart_btn_frame = ttk.Frame(self.cart_frame)
        cart_btn_frame.pack(fill='x', pady=5)  

        ttk.Button(cart_btn_frame, text="Xóa khỏi giỏ", command=self.remove_from_cart).pack(side='left', padx=5)
        ttk.Button(cart_btn_frame, text="Xóa tất cả", command=self.clear_cart).pack(side='left', padx=5)
        
        self.total_label = ttk.Label(self.cart_frame, text="Tổng tiền: 0 VND", font=('Arial', 12, 'bold'))
        self.total_label.pack(anchor='e', padx=10, pady=5)
        
        self.order_manager = OrderManager(parent, self.auth_manager)
        self.order_manager.cart = []
        
        self.load_products()

    def view_product_detail(self):
        selected = self.products_tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn sản phẩm cần xem")
            return
        
        product_id = self.products_tree.item(selected[0])['values'][0]
        products = load_data('products.json')
        product = products.get(product_id)
        
        if not product:
            messagebox.showerror("Lỗi", "Không tìm thấy sản phẩm")
            return
        
        detail_window = tk.Toplevel(self.root)
        detail_window.title(f"Chi tiết sản phẩm: {product['name']}")
        detail_window.grab_set()
        
        ttk.Label(detail_window, text=f"Tên sản phẩm: {product['name']}", font=('Arial', 12, 'bold')).pack(pady=5)
        
        if product.get('image') and os.path.exists(product['image']):
            try:
                img = resize_image(product['image'], (200, 200))
                img_label = ttk.Label(detail_window, image=img)
                img_label.image = img
                img_label.pack(pady=5)
            except Exception as e:
                logging.error(f"Lỗi khi tải ảnh: {str(e)}")
        
        info_frame = ttk.Frame(detail_window)
        info_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(info_frame, text=f"Giá: {product['price']:,.0f} VND").pack(anchor='w')
        ttk.Label(info_frame, text=f"Số lượng tồn kho: {product['quantity']}").pack(anchor='w')
        ttk.Label(info_frame, text=f"Mô tả: {product.get('description', 'Không có mô tả')}").pack(anchor='w')
        
        ttk.Button(detail_window, text="Đóng", command=detail_window.destroy).pack(pady=10)

    def create_order_from_cart(self):
        if not self.auth_manager.current_user:
            messagebox.showerror("Lỗi", "Vui lòng đăng nhập để đặt hàng")
            return

        customer_id = self.auth_manager.current_user.get('customer_id')

        if not customer_id:
            messagebox.showerror("Lỗi", "Không tìm thấy thông tin khách hàng liên kết.")
            return

        if not self.order_manager.cart:
            messagebox.showerror("Lỗi", "Giỏ hàng trống, vui lòng thêm sản phẩm")
            return
            
        total_amount = sum(item['quantity'] * item['price'] for item in self.order_manager.cart)
        products = load_data('products.json')
        confirm_msg = "Bạn có chắc chắn muốn đặt hàng?\n\nChi tiết đơn hàng:\n"
        
        for item in self.order_manager.cart:
            product = products.get(item['product_id'])
            if product:
                item_total = item['quantity'] * item['price']
                confirm_msg += f"- {product['name']} x {item['quantity']}: {item_total:,.0f} VND\n"
        
        confirm_msg += f"\nTổng cộng: {total_amount:,.0f} VND"

        if messagebox.askyesno("Xác nhận đặt hàng", confirm_msg):
            if self.order_manager.place_order(customer_id, self.order_manager.cart):
                messagebox.showinfo("Thành công", "Đặt hàng thành công!")
                self.order_manager.cart = []
                self.update_cart_display()
                self.refresh_my_orders()

    def load_products(self):
        products = load_data('products.json')
        for item in self.products_tree.get_children():
            self.products_tree.delete(item)
        
        for product_id, product in products.items():
            self.products_tree.insert('', 'end', values=(
                product_id,
                product['name'],
                f"{product['price']:,.0f}",
                product['quantity']
            ))

    def add_to_cart(self):
        selected = self.products_tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn sản phẩm")
            return
        
        try:
            quantity = int(self.quantity_entry.get())
            if quantity <= 0:
                messagebox.showerror("Lỗi", "Số lượng phải lớn hơn 0")
                return
        except ValueError:
            messagebox.showerror("Lỗi", "Số lượng không hợp lệ")
            return
        
        product_id = self.products_tree.item(selected[0])['values'][0]
        products = load_data('products.json')
        product = products.get(product_id)
        
        if not product:
            messagebox.showerror("Lỗi", "Sản phẩm không tồn tại")
            return
        
        if product['quantity'] < quantity:
            messagebox.showerror("Lỗi", "Số lượng trong kho không đủ")
            return
        
        for item in self.order_manager.cart:
            if item['product_id'] == product_id:
                item['quantity'] += quantity
                break
        else:
            self.order_manager.cart.append({
                'product_id': product_id,
                'quantity': quantity,
                'price': product['price']
            })
        
        self.update_cart_display()
        messagebox.showinfo("Thành công", "Đã thêm sản phẩm vào giỏ hàng")

    def remove_from_cart(self):
        selected = self.cart_tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn sản phẩm trong giỏ hàng")
            return
        
        product_name_to_remove = self.cart_tree.item(selected[0])['values'][0]
        products = load_data('products.json')
        
        product_id_to_remove = None
        for pid, pdata in products.items():
            if pdata['name'] == product_name_to_remove:
                product_id_to_remove = pid
                break

        if product_id_to_remove:
            self.order_manager.cart[:] = [item for item in self.order_manager.cart if item['product_id'] != product_id_to_remove]
        
        self.update_cart_display()

    def clear_cart(self):
        if not self.order_manager.cart:
            messagebox.showerror("Lỗi", "Giỏ hàng đã trống")
            return
            
        if messagebox.askyesno("Xác nhận", "Bạn có chắc chắn muốn xóa tất cả sản phẩm trong giỏ hàng?"):
            self.order_manager.cart = []
            self.update_cart_display()

    def update_cart_display(self):
        for item in self.cart_tree.get_children():
            self.cart_tree.delete(item)
        
        total_amount = 0
        products = load_data('products.json')
        for item in self.order_manager.cart:
            product = products.get(item['product_id'])
            if product:
                item_total = item['price'] * item['quantity']
                total_amount += item_total
                self.cart_tree.insert('', 'end', values=(
                    product['name'],
                    item['quantity'],
                    f"{item['price']:,.0f}",
                    f"{item_total:,.0f}"
                ))
        
        self.total_label.config(text=f"Tổng tiền: {total_amount:,.0f} VND")

    def setup_my_orders_ui(self, parent):
        frame = ttk.Frame(parent)
        frame.pack(fill='both', expand=True, padx=10, pady=10)

        ttk.Label(frame, text="Đơn hàng của tôi", font=('Arial', 12, 'bold')).pack(anchor='w', pady=5)

        columns = ('Mã đơn', 'Ngày', 'Giờ', 'Tổng tiền', 'Trạng thái')
        self.orders_tree = ttk.Treeview(frame, columns=columns, show='headings')
        for col in columns:
            self.orders_tree.heading(col, text=col)
        self.orders_tree.pack(fill='both', expand=True)

        my_orders_btn_frame = ttk.Frame(frame)
        my_orders_btn_frame.pack(pady=5, fill='x')
        
        ttk.Button(my_orders_btn_frame, text="Xem chi tiết", command=self.view_my_order).pack(side='left', padx=5)
        ttk.Button(my_orders_btn_frame, text="Hủy đơn hàng", command=self.cancel_my_order).pack(side='left', padx=5)
        ttk.Button(my_orders_btn_frame, text="Làm mới", command=self.refresh_my_orders).pack(side='right', padx=5)

        self.refresh_my_orders()

    def setup_stats_ui(self, parent):
        self.stats_tab_frame = ttk.Frame(parent)
        self.stats_tab_frame.pack(fill='both', expand=True, padx=10, pady=10)

        control_frame = ttk.Frame(self.stats_tab_frame)
        control_frame.pack(fill='x', pady=5)

        ttk.Label(control_frame, text="Thống kê sản phẩm đã mua (Đã xác nhận/Đã giao hàng):", 
                font=('Arial', 12, 'bold')).pack(anchor='w', side='left')
        ttk.Button(control_frame, text="Làm mới", command=self.refresh_stats_display).pack(side='right')

        columns = ('Tên sản phẩm', 'Số lượng', 'Đơn giá', 'Thành tiền')
        self.stats_tree = ttk.Treeview(self.stats_tab_frame, columns=columns, show='headings')
        for col in columns:
            self.stats_tree.heading(col, text=col)
        self.stats_tree.pack(fill='both', expand=True, pady=(0, 5))

        self.stats_total_label = ttk.Label(self.stats_tab_frame, 
                                        text="Tổng chi tiêu: 0 VND", 
                                        font=('Arial', 11, 'bold'))
        self.stats_total_label.pack(anchor='e', pady=5)

        self.refresh_stats_display()

    def refresh_stats_display(self):
        """Làm mới hiển thị thống kê"""
        if hasattr(self, 'stats_tree'):
            for item in self.stats_tree.get_children():
                self.stats_tree.delete(item)
        else:
            return

        orders = load_data('orders.json')
        products = load_data('products.json')
        customers = load_data('customers.json')
        current_user = self.auth_manager.get_current_user()

        if not current_user:
            return

        customer_id = current_user.get('customer_id')

        product_stats = {}
        total_spent = 0

        if customer_id and orders:
            for order in orders.values():
                # Kiểm tra cả các trạng thái đã hoàn thành
                if order.get('customer_id') == customer_id and order.get('status') in ['Đã xác nhận', 'Đã giao hàng']:
                    for item in order.get('items', []):
                        pid = item.get('product_id')
                        if pid:
                            if pid not in product_stats:
                                product_name = products.get(pid, {}).get('name', 'Sản phẩm không xác định')
                                product_stats[pid] = {
                                    'name': product_name,
                                    'quantity': 0,
                                    'price': item.get('price', 0)
                                }
                            product_stats[pid]['quantity'] += item.get('quantity', 0)

        for pid, stat in product_stats.items():
            item_total = stat['quantity'] * stat['price']
            total_spent += item_total
            self.stats_tree.insert('', 'end', values=(
                stat['name'],
                stat['quantity'],
                f"{stat['price']:,.0f} VND",
                f"{item_total:,.0f} VND"
            ))

        self.stats_total_label.config(text=f"Tổng chi tiêu: {total_spent:,.0f} VND")

    def refresh_my_orders(self):
        orders = load_data('orders.json')
        current_user = self.auth_manager.get_current_user()
        
        if not current_user: return

        customer_id = current_user.get('customer_id')

        for row in self.orders_tree.get_children():
            self.orders_tree.delete(row)

        for oid, order in sorted(orders.items(), key=lambda item: item[1].get('created_at', ''), reverse=True):
            if order.get('customer_id') == customer_id:
                dt_str = order.get('created_at', '')
                try:
                    if '.' in dt_str:
                        dt_obj = datetime.strptime(dt_str, '%Y-%m-%d %H:%M:%S.%f')
                    else:
                        dt_obj = datetime.strptime(dt_str, '%Y-%m-%d %H:%M:%S')
                    date_str = dt_obj.strftime('%Y-%m-%d')
                    time_str = dt_obj.strftime('%H:%M:%S')
                except (ValueError, TypeError):
                    date_str = dt_str.split(' ')[0] if ' ' in dt_str else dt_str
                    time_str = dt_str.split(' ')[1] if ' ' in dt_str else ''

                self.orders_tree.insert('', 'end', values=(
                    oid,
                    date_str,
                    time_str,
                    f"{order.get('total', 0):,.0f} VND",
                    order.get('status', '')
                ))

    def view_my_order(self):
        selected = self.orders_tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn đơn hàng cần xem")
            return
        
        order_id = self.orders_tree.item(selected[0])['values'][0]
        orders = load_data('orders.json')
        order = orders.get(order_id)

        if order:
            detail_window = tk.Toplevel(self.root)
            detail_window.title(f"Chi tiết đơn hàng: {order_id}")
            detail_window.grab_set()

            ttk.Label(detail_window, text=f"ID Đơn hàng: {order_id}").pack(anchor='w', padx=10, pady=2)
            ttk.Label(detail_window, text=f"Ngày đặt: {order.get('created_at', 'N/A')}").pack(anchor='w', padx=10, pady=2)
            ttk.Label(detail_window, text=f"Tổng tiền: {order.get('total', 0):,.0f} VND").pack(anchor='w', padx=10, pady=2)
            ttk.Label(detail_window, text=f"Trạng thái: {order.get('status', 'N/A')}").pack(anchor='w', padx=10, pady=2)

            ttk.Label(detail_window, text="Sản phẩm:", font=('Arial', 10, 'bold')).pack(anchor='w', padx=10, pady=5)
            products_tree = ttk.Treeview(detail_window, columns=('Tên sản phẩm', 'Số lượng', 'Giá'), show='headings')
            products_tree.heading('Tên sản phẩm', text='Tên sản phẩm')
            products_tree.heading('Số lượng', text='Số lượng')
            products_tree.heading('Giá', text='Giá')
            products_tree.pack(fill='both', expand=True, padx=10, pady=5)

            products_data = load_data('products.json')
            for item in order.get('items', []):
                product_name = products_data.get(item.get('product_id'), {}).get('name', 'N/A')
                products_tree.insert('', 'end', values=(product_name, item.get('quantity', 0), f"{item.get('price', 0):,.0f} VND"))

            ttk.Button(detail_window, text="Đóng", command=detail_window.destroy).pack(pady=10)
        else:
            messagebox.showerror("Lỗi", "Không tìm thấy thông tin đơn hàng này.")

    def cancel_my_order(self):
        selected = self.orders_tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn đơn hàng cần hủy")
            return
        
        order_id = self.orders_tree.item(selected[0])['values'][0]
        
        if self.order_manager.cancel_order_by_customer(order_id):
            self.refresh_my_orders()

    def logout(self):
        if messagebox.askyesno("Xác nhận", "Bạn có chắc chắn muốn đăng xuất?"):
            try:
                self.auth_manager.logout()
                self.root.pack_forget()
                self.app.main_frame.pack_forget()
                self.app.login_frame.pack(fill='both', expand=True)
                self.app.setup_login_ui()
            except Exception as e:
                messagebox.showerror("Lỗi", str(e))