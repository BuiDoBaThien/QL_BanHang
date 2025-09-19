import uuid
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox
from utils import load_data, save_data, move_to_trash, validate_number,generate_simple_id, resize_image
import os

class OrderManager:
    def __init__(self, root, auth_manager):
        self.root = root
        self.auth = auth_manager
        self.orders = load_data('orders.json')
        self.products = load_data('products.json')
        self.customers = load_data('customers.json')
        self.cart = []  # Thêm giỏ hàng
        self.setup_ui()

    def setup_ui(self):
        """Thiết lập giao diện quản lý đơn hàng"""
        self.frame = ttk.Frame(self.root)
        
        # Notebook để chuyển đổi giữa đơn hàng hiện tại và lịch sử
        self.notebook = ttk.Notebook(self.frame)
        self.notebook.pack(fill='both', expand=True)
        
        # Tab đơn hàng hiện tại
        current_frame = ttk.Frame(self.notebook)
        self.notebook.add(current_frame, text="Đơn hàng hiện tại")
        self.setup_current_orders_ui(current_frame)
        
        # Tab Lịch sử đơn hàng (chỉ hiển thị cho admin/staff/root)
        # Customers will view their orders in CustomerUI, not here.
        if self.auth.has_permission('staff'): 
            history_frame = ttk.Frame(self.notebook)
            self.notebook.add(history_frame, text="Lịch sử đơn hàng")
            self.setup_history_orders_ui(history_frame)

    def add_to_cart(self, product_id, quantity):
        """Thêm sản phẩm vào giỏ hàng"""
        product = self.products.get(product_id)
        if not product:
            messagebox.showerror("Lỗi", "Sản phẩm không tồn tại")
            return False
        
        if product['quantity'] < quantity:
            messagebox.showerror("Lỗi", "Số lượng trong kho không đủ")
            return False
        
        # Kiểm tra xem sản phẩm đã có trong giỏ chưa
        for item in self.cart:
            if item['product_id'] == product_id:
                item['quantity'] += quantity
                break
        else:
            self.cart.append({
                'product_id': product_id,
                'quantity': quantity,
                'price': product['price']
            })
        
        messagebox.showinfo("Thành công", "Đã thêm vào giỏ hàng")
        return True

    def setup_current_orders_ui(self, parent):
        """Thiết lập giao diện đơn hàng hiện tại"""
        # Treeview để hiển thị đơn hàng
        self.current_orders_tree = ttk.Treeview(parent, columns=('ID', 'Khách hàng', 'Tổng tiền', 'Trạng thái', 'Ngày tạo'), show='headings')
        self.current_orders_tree.heading('ID', text='ID')
        self.current_orders_tree.heading('Khách hàng', text='Khách hàng')
        self.current_orders_tree.heading('Tổng tiền', text='Tổng tiền')
        self.current_orders_tree.heading('Trạng thái', text='Trạng thái')
        self.current_orders_tree.heading('Ngày tạo', text='Ngày tạo')
        self.current_orders_tree.pack(fill='both', expand=True)
        
        # Nút chức năng
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill='x', pady=5)
        
        ttk.Button(btn_frame, text='Tạo đơn hàng', command=self.create_order).pack(side='left', padx=5)
        ttk.Button(btn_frame, text='Xem chi tiết', command=self.view_order_details).pack(side='left', padx=5)
        
        # Only staff/admin/root can confirm/cancel orders
        if self.auth.has_permission('staff'):
            ttk.Button(btn_frame, text='Cập nhật trạng thái', command=self.update_order_status).pack(side='left', padx=5)
            ttk.Button(btn_frame, text='Xóa', command=self.delete_order).pack(side='left', padx=5)
        
        # Thêm nút Làm mới
        ttk.Button(btn_frame, text='Làm mới', command=self.refresh_list).pack(side='right', padx=5)
        
        self.refresh_current_orders()

    def create_order(self):
        """Tạo đơn hàng mới"""
        if not self.auth.has_permission('staff'):
            messagebox.showerror("Lỗi", "Bạn không có quyền tạo đơn hàng")
            return
        
        self.form_window = tk.Toplevel(self.root)
        self.form_window.title("Tạo đơn hàng mới")
        self.form_window.grab_set()
        
        # Load lại dữ liệu sản phẩm mới nhất
        self.products = load_data('products.json')
        
        # Danh sách sản phẩm
        product_frame = ttk.Frame(self.form_window)
        product_frame.grid(row=0, column=0, padx=5, pady=5)
        
        ttk.Label(product_frame, text="Sản phẩm:").grid(row=0, column=0, padx=5, pady=5)
        self.product_var = tk.StringVar()
        products = load_data('products.json')
        product_names = [products[p]['name'] for p in products]
        self.product_combobox = ttk.Combobox(product_frame, textvariable=self.product_var, values=product_names, state='readonly')
        self.product_combobox.grid(row=0, column=1, padx=5, pady=5)
        
        # Nút xem chi tiết sản phẩm
        ttk.Button(product_frame, text="Xem chi tiết", 
                command=lambda: self.view_selected_product_detail()).grid(row=0, column=2, padx=5)
        
        # Số lượng
        ttk.Label(self.form_window, text="Số lượng:").grid(row=1, column=0, padx=5, pady=5)
        self.quantity_entry = ttk.Entry(self.form_window)
        self.quantity_entry.grid(row=1, column=1, padx=5, pady=5)
        self.quantity_entry.insert(0, "1")
        
        # Thêm vào danh sách
        ttk.Button(self.form_window, text="Thêm vào đơn", command=self.add_to_order_list).grid(row=2, column=0, columnspan=2, pady=5)
        
        # Danh sách sản phẩm trong đơn
        self.order_items_tree = ttk.Treeview(self.form_window, columns=('Tên', 'Số lượng', 'Đơn giá', 'Thành tiền'), show='headings')
        self.order_items_tree.heading('Tên', text='Tên')
        self.order_items_tree.heading('Số lượng', text='Số lượng')
        self.order_items_tree.heading('Đơn giá', text='Đơn giá')
        self.order_items_tree.heading('Thành tiền', text='Thành tiền')
        self.order_items_tree.grid(row=3, column=0, columnspan=2, padx=5, pady=5)
        
        # Tổng tiền
        self.total_label = ttk.Label(self.form_window, text="Tổng tiền: 0 VND")
        self.total_label.grid(row=4, column=0, columnspan=2)
        
        # Khách hàng
        ttk.Label(self.form_window, text="Khách hàng:").grid(row=5, column=0, padx=5, pady=5)
        self.customer_var = tk.StringVar()
        customers = load_data('customers.json')
        customer_names = [customers[c]['name'] for c in customers]
        self.customer_combobox = ttk.Combobox(self.form_window, textvariable=self.customer_var, values=customer_names, state='readonly')
        self.customer_combobox.grid(row=5, column=1, padx=5, pady=5)
        
        # Nút tạo đơn hàng
        ttk.Button(self.form_window, text="Tạo đơn hàng", command=self.save_new_order).grid(row=6, column=0, columnspan=2, pady=10)
        
        # Danh sách sản phẩm tạm
        self.temp_order_items = []

    def save_new_order(self):
        """Lưu đơn hàng mới"""
        if not self.temp_order_items:
            messagebox.showerror("Lỗi", "Đơn hàng không có sản phẩm nào")
            return
        
        customer_name = self.customer_var.get()
        if not customer_name:
            messagebox.showerror("Lỗi", "Vui lòng chọn khách hàng")
            return
        
        # Tìm ID khách hàng
        customers = load_data('customers.json')
        customer_id = None
        for c_id, c_data in customers.items():
            if c_data['name'] == customer_name:
                customer_id = c_id
                break
        
        if not customer_id:
            messagebox.showerror("Lỗi", "Không tìm thấy khách hàng")
            return
        
        # Tạo đơn hàng mới
        order_id = generate_simple_id('orders')
        total_amount = sum(item['price'] * item['quantity'] for item in self.temp_order_items)
        
        # Cập nhật số lượng sản phẩm trong kho
        products = load_data('products.json')
        for item in self.temp_order_items:
            product_id = item['product_id']
            if product_id in products:
                products[product_id]['quantity'] -= item['quantity']
                if products[product_id]['quantity'] < 0:
                    products[product_id]['quantity'] = 0
        
        save_data(products, 'products.json')
        
        self.orders[order_id] = {
            'customer_id': customer_id,
            'items': self.temp_order_items,
            'total': total_amount,
            'status': 'Chờ xử lý',
            'created_at': str(datetime.now()),
            'created_by': self.auth.current_user['username']
        }
        
        save_data(self.orders, 'orders.json')
        messagebox.showinfo("Thành công", f"Đã tạo đơn hàng mới! Mã đơn hàng: {order_id}")
        self.form_window.destroy()
        self.refresh_current_orders()

    def add_to_order_list(self):
        """Thêm sản phẩm vào danh sách đơn hàng"""
        product_name = self.product_var.get()
        quantity = self.quantity_entry.get()
        
        if not product_name or not quantity:
            messagebox.showerror("Lỗi", "Vui lòng chọn sản phẩm và nhập số lượng")
            return
        
        try:
            quantity = int(quantity)
            if quantity <= 0:
                messagebox.showerror("Lỗi", "Số lượng phải lớn hơn 0")
                return
        except ValueError:
            messagebox.showerror("Lỗi", "Số lượng phải là số nguyên")
            return
        
        # Tìm sản phẩm trong danh sách
        products = load_data('products.json')
        product_id = None
        product_price = 0
        for p_id, p_data in products.items():
            if p_data['name'] == product_name:
                product_id = p_id
                product_price = p_data['price']
                break
        
        if not product_id:
            messagebox.showerror("Lỗi", "Không tìm thấy sản phẩm")
            return
        
        # Kiểm tra số lượng tồn kho
        if products[product_id]['quantity'] < quantity:
            messagebox.showerror("Lỗi", "Số lượng trong kho không đủ")
            return
        
        # Thêm vào danh sách tạm
        item_total = product_price * quantity
        self.temp_order_items.append({
            'product_id': product_id,
            'quantity': quantity,
            'price': product_price
        })
        
        # Thêm vào treeview
        self.order_items_tree.insert('', 'end', values=(
            product_name,
            quantity,
            f"{product_price:,.0f} VND",
            f"{item_total:,.0f} VND"
        ))
        
        # Cập nhật tổng tiền
        self.update_order_total()

    def update_order_total(self):
        """Cập nhật tổng tiền đơn hàng"""
        total = sum(item['price'] * item['quantity'] for item in self.temp_order_items)
        self.total_label.config(text=f"Tổng tiền: {total:,.0f} VND")

    def setup_history_orders_ui(self, parent):
        """Thiết lập giao diện lịch sử đơn hàng"""
        # Treeview để hiển thị lịch sử đơn hàng
        self.history_orders_tree = ttk.Treeview(parent, columns=('ID', 'Khách hàng', 'Tổng tiền', 'Trạng thái', 'Ngày tạo'), show='headings')
        self.history_orders_tree.heading('ID', text='ID')
        self.history_orders_tree.heading('Khách hàng', text='Khách hàng')
        self.history_orders_tree.heading('Tổng tiền', text='Tổng tiền')
        self.history_orders_tree.heading('Trạng thái', text='Trạng thái')
        self.history_orders_tree.heading('Ngày tạo', text='Ngày tạo')
        self.history_orders_tree.pack(fill='both', expand=True)

        # Nút chức năng
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill='x', pady=5)

        # Đã xóa dòng tạo nút "Xoá lịch sử" ở đây
        
        ttk.Button(btn_frame, text='Xem chi tiết', command=self.view_order_details_history).pack(side='left', padx=5)
        
        # Thêm nút Làm mới
        ttk.Button(btn_frame, text='Làm mới', command=self.refresh_list).pack(side='right', padx=5)
        
        self.refresh_history_orders()

    def delete_selected_history(self):
        selected = self.history_orders_tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn đơn hàng cần xóa")
            return

        order_id = self.history_orders_tree.item(selected[0])['values'][0]
        if order_id not in self.orders:
            messagebox.showerror("Lỗi", "Không tìm thấy đơn hàng")
            return

        if messagebox.askyesno("Xác nhận", f"Bạn có chắc chắn muốn xoá đơn hàng {order_id}?"):
            move_to_trash(self.orders[order_id] | {'id': order_id}, 'orders')
            del self.orders[order_id]
            save_data(self.orders, 'orders.json')
            self.refresh_history_orders()
            messagebox.showinfo("Thành công", "Đã xoá đơn hàng vào thùng rác")

    def refresh_list(self):
        """Làm mới cả hai danh sách đơn hàng"""
        self.refresh_current_orders()
        if self.auth.has_permission('staff'):  # Chỉ refresh lịch sử nếu có quyền
            self.refresh_history_orders()

    def refresh_current_orders(self):
        """Làm mới danh sách đơn hàng hiện tại"""
        self.orders = load_data('orders.json')  # Đảm bảo load dữ liệu mới
        for item in self.current_orders_tree.get_children():
            self.current_orders_tree.delete(item)
        
        for order_id, order in self.orders.items():
            if order.get('status') not in ['Đã giao hàng', 'Đã hủy', 'Giao hàng thất bại']:
                customer_name = self.customers.get(order.get('customer_id'), {}).get('name', 'N/A')
                self.current_orders_tree.insert('', 'end', values=(
                    order_id,
                    customer_name,
                    f"{order.get('total', 0):,.0f} VND",
                    order.get('status', 'N/A'),
                    order.get('created_at', 'N/A')
                ))

    def refresh_history_orders(self):
        """Làm mới danh sách Lịch sử đơn hàng"""
        self.orders = load_data('orders.json')  # Đảm bảo load dữ liệu mới
        for item in self.history_orders_tree.get_children():
            self.history_orders_tree.delete(item)
        
        for order_id, order in self.orders.items():
            if order.get('status') in ['Đã giao hàng', 'Đã hủy', 'Giao hàng thất bại']:
                customer_name = self.customers.get(order.get('customer_id'), {}).get('name', 'N/A')
                self.history_orders_tree.insert('', 'end', values=(
                    order_id,
                    customer_name,
                    f"{order.get('total', 0):,.0f} VND",
                    order.get('status', 'N/A'),
                    order.get('created_at', 'N/A')
                ))

    def view_order_details(self):
        """Xem chi tiết đơn hàng hiện tại"""
        selected = self.current_orders_tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn đơn hàng cần xem")
            return
        
        order_id = self.current_orders_tree.item(selected[0])['values'][0]
        self.show_order_details_window(order_id)

    def view_order_details_history(self):
        """Xem chi tiết Lịch sử đơn hàng"""
        selected = self.history_orders_tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn đơn hàng cần xem")
            return
        
        order_id = self.history_orders_tree.item(selected[0])['values'][0]
        self.show_order_details_window(order_id)

    def view_selected_product_detail(self):
        """Hiển thị chi tiết sản phẩm được chọn trong combobox"""
        product_name = self.product_var.get()
        if not product_name:
            messagebox.showerror("Lỗi", "Vui lòng chọn sản phẩm trước")
            return
        
        products = load_data('products.json')
        for product_id, product in products.items():
            if product['name'] == product_name:
                # Tạo cửa sổ chi tiết
                detail_window = tk.Toplevel(self.form_window)  # Sửa thành self.form_window thay vì self.root
                detail_window.title(f"Chi tiết sản phẩm: {product['name']}")
                detail_window.grab_set()  # Đảm bảo cửa sổ chi tiết là modal
                
                # Hiển thị thông tin cơ bản
                ttk.Label(detail_window, text=f"Tên: {product['name']}").pack(anchor='w', padx=10, pady=5)
                ttk.Label(detail_window, text=f"Giá: {product['price']:,.0f} VND").pack(anchor='w', padx=10, pady=2)
                ttk.Label(detail_window, text=f"Số lượng tồn: {product['quantity']}").pack(anchor='w', padx=10, pady=2)
                
                # Hiển thị ảnh nếu có
                if product.get('image') and os.path.exists(product['image']):
                    try:
                        img = resize_image(product['image'], (200, 200))
                        img_label = ttk.Label(detail_window, image=img)
                        img_label.image = img
                        img_label.pack(pady=10)
                    except Exception as e:
                        print(f"Lỗi khi tải ảnh: {str(e)}")
                
                # Thêm mô tả sản phẩm
                desc_frame = ttk.LabelFrame(detail_window, text="Mô tả sản phẩm", padding=10)
                desc_frame.pack(fill='both', expand=True, padx=10, pady=5)
                
                desc_text = tk.Text(desc_frame, wrap='word', height=5, width=40)
                desc_text.insert('1.0', product.get('description', 'Không có mô tả'))
                desc_text.config(state='disabled')
                desc_text.pack(fill='both', expand=True)
                
                ttk.Button(detail_window, text="Đóng", command=detail_window.destroy).pack(pady=10)
                return
        
        messagebox.showerror("Lỗi", "Không tìm thấy thông tin sản phẩm")

    def view_product_from_order(self, tree):
        """Xem chi tiết sản phẩm từ đơn hàng"""
        selected = tree.selection()
        if not selected:
            return
            
        product_id = tree.item(selected[0], 'tags')[0]
        products = load_data('products.json')
        product = products.get(product_id)
        
        if not product:
            messagebox.showerror("Lỗi", "Không tìm thấy sản phẩm")
            return
            
        # Tạo cửa sổ chi tiết
        detail_window = tk.Toplevel(self.root)
        detail_window.title(f"Chi tiết sản phẩm: {product['name']}")
        detail_window.grab_set()
        
        # Hiển thị thông tin chi tiết
        ttk.Label(detail_window, text=f"Tên: {product['name']}").pack(anchor='w', padx=10, pady=5)
        ttk.Label(detail_window, text=f"Giá: {product['price']:,.0f} VND").pack(anchor='w', padx=10, pady=2)
        ttk.Label(detail_window, text=f"Số lượng tồn: {product['quantity']}").pack(anchor='w', padx=10, pady=2)
        
        # Hiển thị ảnh nếu có
        if product.get('image') and os.path.exists(product['image']):
            try:
                img = resize_image(product['image'], (200, 200))
                img_label = ttk.Label(detail_window, image=img)
                img_label.image = img
                img_label.pack(pady=10)
            except Exception as e:
                print(f"Lỗi khi tải ảnh: {str(e)}")
        
        # Thêm mô tả sản phẩm
        desc_frame = ttk.LabelFrame(detail_window, text="Mô tả sản phẩm", padding=10)
        desc_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        desc_text = tk.Text(desc_frame, wrap='word', height=5, width=40)
        desc_text.insert('1.0', product.get('description', 'Không có mô tả'))
        desc_text.config(state='disabled')
        desc_text.pack(fill='both', expand=True)
        
        ttk.Button(detail_window, text="Đóng", command=detail_window.destroy).pack(pady=10)

    def show_order_details_window(self, order_id):
        """Hiển thị cửa sổ chi tiết đơn hàng"""
        order = self.orders.get(order_id)
        if not order or not order.get('items'):
            messagebox.showerror("Lỗi", "Không tìm thấy thông tin đơn hàng")
            return

        details_window = tk.Toplevel(self.root)
        details_window.title(f"Chi tiết đơn hàng {order_id}")
        details_window.grab_set()
        
        # Notebook để phân chia thông tin
        notebook = ttk.Notebook(details_window)
        notebook.pack(fill='both', expand=True, padx=10, pady=5)
        
        # Tab thông tin cơ bản
        info_frame = ttk.Frame(notebook)
        notebook.add(info_frame, text="Thông tin chung")
        
        # Thông tin cơ bản
        customers = load_data('customers.json')
        customer_name = customers.get(order.get('customer_id'), {}).get('name', 'N/A')
        
        ttk.Label(info_frame, text=f"ID đơn hàng: {order_id}", font=('Arial', 11, 'bold')).grid(row=0, column=0, sticky='w', pady=2)
        ttk.Label(info_frame, text=f"Khách hàng: {customer_name}").grid(row=1, column=0, sticky='w', pady=2)
        ttk.Label(info_frame, text=f"Tổng tiền: {order.get('total', 0):,.0f} VND").grid(row=2, column=0, sticky='w', pady=2)
        ttk.Label(info_frame, text=f"Trạng thái: {order.get('status', 'N/A')}").grid(row=3, column=0, sticky='w', pady=2)
        ttk.Label(info_frame, text=f"Ngày tạo: {order.get('created_at', 'N/A')}").grid(row=0, column=1, sticky='w', pady=2, padx=10)
        ttk.Label(info_frame, text=f"Người tạo: {order.get('created_by', 'N/A')}").grid(row=1, column=1, sticky='w', pady=2, padx=10)
        
        if 'updated_at' in order:
            ttk.Label(info_frame, text=f"Cập nhật lần cuối: {order['updated_at']}").grid(row=2, column=1, sticky='w', pady=2, padx=10)
            ttk.Label(info_frame, text=f"Người cập nhật: {order['updated_by']}").grid(row=3, column=1, sticky='w', pady=2, padx=10)
        
        # Tab sản phẩm
        products_frame = ttk.Frame(notebook)
        notebook.add(products_frame, text="Sản phẩm")
        
        products_tree = ttk.Treeview(products_frame, columns=('Tên sản phẩm', 'Số lượng', 'Đơn giá', 'Thành tiền'), show='headings')
        products_tree.heading('Tên sản phẩm', text='Tên sản phẩm')
        products_tree.heading('Số lượng', text='Số lượng')
        products_tree.heading('Đơn giá', text='Đơn giá (VND)')
        products_tree.heading('Thành tiền', text='Thành tiền (VND)')
        products_tree.pack(fill='both', expand=True, padx=5, pady=5)
        
        products = load_data('products.json')
        for item in order.get('items', []):
            product = products.get(item.get('product_id'), {})
            products_tree.insert('', 'end', values=(
                product.get('name', 'N/A'),
                item.get('quantity', 0),
                f"{item.get('price', 0):,.0f}",
                f"{item.get('price', 0) * item.get('quantity', 0):,.0f}"
            ), tags=(item.get('product_id')))  # Thêm tag để có thể xem chi tiết
        
        # Thêm nút xem chi tiết sản phẩm
        btn_frame = ttk.Frame(products_frame)
        btn_frame.pack(fill='x', pady=5)
        
        ttk.Button(btn_frame, text="Xem chi tiết sản phẩm", 
                command=lambda: self.view_product_from_order(products_tree)).pack(pady=5)
        
        # Tab lịch sử trạng thái (nếu có)
        if 'notes' in order and order['notes']:
            history_frame = ttk.Frame(notebook)
            notebook.add(history_frame, text="Lịch sử trạng thái")
            
            history_tree = ttk.Treeview(history_frame, columns=('Thời gian', 'Trạng thái', 'Ghi chú', 'Người thực hiện'), show='headings')
            history_tree.heading('Thời gian', text='Thời gian')
            history_tree.heading('Trạng thái', text='Trạng thái')
            history_tree.heading('Ghi chú', text='Ghi chú')
            history_tree.heading('Người thực hiện', text='Người thực hiện')
            history_tree.pack(fill='both', expand=True, padx=5, pady=5)
            
            for note in order['notes']:
                history_tree.insert('', 'end', values=(
                    note.get('created_at', 'N/A'),
                    note.get('status', 'N/A'),
                    note.get('note', 'N/A'),
                    note.get('created_by', 'N/A')
                ))
        
        # Nút đóng
        ttk.Button(details_window, text="Đóng", command=details_window.destroy).pack(pady=10)

    def update_order_status(self):
        """Cập nhật trạng thái đơn hàng"""
        if not self.auth.has_permission('staff'):
            messagebox.showerror("Lỗi", "Bạn không có quyền cập nhật trạng thái đơn hàng")
            return

        selected = self.current_orders_tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn đơn hàng cần cập nhật")
            return
        
        order_id = self.current_orders_tree.item(selected[0])['values'][0]
        order = self.orders.get(order_id)
        
        if not order:
            messagebox.showerror("Lỗi", "Không tìm thấy đơn hàng")
            return
        
        self.status_form(order_id, order)

    def delete_order(self):
        """Xóa đơn hàng (đưa vào thùng rác) - chỉ cho staff/admin/root"""
        if not self.auth.has_permission('staff'):
            messagebox.showerror("Lỗi", "Bạn không có quyền thực hiện chức năng này.")
            return

        selected = self.current_orders_tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn đơn hàng cần xóa")
            return
        
        order_id = self.current_orders_tree.item(selected[0])['values'][0]
        order = self.orders.get(order_id)
        
        if not order:
            messagebox.showerror("Lỗi", "Không tìm thấy đơn hàng")
            return
        
        if messagebox.askyesno("Xác nhận xóa", f"Bạn có chắc chắn muốn xóa đơn hàng {order_id}?\nĐơn hàng sẽ được chuyển vào thùng rác."):
            # Thêm ID vào order trước khi chuyển vào thùng rác
            order['id'] = order_id
            if move_to_trash(order, 'orders'):
                del self.orders[order_id]
                save_data(self.orders, 'orders.json')
                self.refresh_current_orders()
                messagebox.showinfo("Thành công", "Đã xóa đơn hàng và chuyển vào thùng rác.")
            else:
                messagebox.showerror("Lỗi", "Không thể xóa đơn hàng.")

    def place_order(self, customer_id, cart_items):
        """Tạo đơn hàng mới cho khách hàng"""
        if not cart_items:
            messagebox.showerror("Lỗi", "Giỏ hàng rỗng. Vui lòng thêm sản phẩm.")
            return False
        
        if not customer_id:
            messagebox.showerror("Lỗi", "Không tìm thấy thông tin khách hàng.")
            return False

        order_id = generate_simple_id('orders')
        total_amount = sum(item['quantity'] * item['price'] for item in cart_items)
        
        # Cập nhật số lượng sản phẩm trong kho
        products = load_data('products.json')
        for item in cart_items:
            product_id = item['product_id']
            if product_id in products:
                products[product_id]['quantity'] -= item['quantity']
                if products[product_id]['quantity'] < 0:
                    products[product_id]['quantity'] = 0
        
        save_data(products, 'products.json')

        self.orders[order_id] = {
            'customer_id': customer_id,
            'items': cart_items,
            'total': total_amount,
            'status': 'Chờ xử lý',
            'created_at': str(datetime.now()),
            'created_by': self.auth.current_user['username'] if self.auth.current_user else 'System'
        }
        
        save_data(self.orders, 'orders.json')
        messagebox.showinfo("Thành công", f"Đã đặt hàng thành công! Mã đơn hàng: {order_id}")
        self.cart = []  # Xóa giỏ hàng sau khi đặt
        return True

    def cancel_order_by_customer(self, order_id):
        """Cho phép khách hàng hủy đơn hàng của chính họ"""
        order = self.orders.get(order_id)
        if not order:
            messagebox.showerror("Lỗi", "Không tìm thấy đơn hàng.")
            return False
        
        # Lấy customer_id từ tài khoản hiện tại
        customer_id = None
        for cid, cust_data in self.customers.items():
            if cust_data.get('account_username') == self.auth.current_user['username']:
                customer_id = cid
                break

        if not customer_id or order.get('customer_id') != customer_id:
            messagebox.showerror("Lỗi", "Bạn không có quyền hủy đơn hàng này.")
            return False

        if order['status'] in ['Chờ xử lý', 'Đã xác nhận']:
            if messagebox.askyesno("Xác nhận hủy", f"Bạn có chắc chắn muốn hủy đơn hàng {order_id}?"):
                order['status'] = 'Đã hủy'
                order['updated_at'] = str(datetime.now())
                order['updated_by'] = self.auth.current_user['username']
                save_data(self.orders, 'orders.json')
                messagebox.showinfo("Thành công", f"Đơn hàng {order_id} đã được hủy.")
                return True
        else:
            messagebox.showerror("Lỗi", "Không thể hủy đơn hàng này do trạng thái hiện tại.")
            return False
        return False
    
    def status_form(self, order_id, order):
        """Form cập nhật trạng thái đơn hàng"""
        status_window = tk.Toplevel(self.root)
        status_window.title(f"Cập nhật trạng thái đơn hàng {order_id}")
        status_window.grab_set()
        
        current_status = order.get('status', 'Chờ xử lý')
        
        ttk.Label(status_window, text=f"Trạng thái hiện tại: {current_status}").pack(padx=10, pady=5)
        
        ttk.Label(status_window, text="Chọn trạng thái mới:").pack(padx=10, pady=5)
        
        status_var = tk.StringVar(value=current_status)
        
        # Tùy thuộc vào trạng thái hiện tại để hiển thị các lựa chọn phù hợp
        if current_status == 'Chờ xử lý':
            statuses = ['Đã xác nhận', 'Đã hủy']
        elif current_status == 'Đã xác nhận':
            statuses = ['Đang giao hàng', 'Đã hủy']
        elif current_status == 'Đang giao hàng':
            statuses = ['Đã giao hàng', 'Giao hàng thất bại']
        else:
            statuses = []
            messagebox.showinfo("Thông báo", "Không thể thay đổi trạng thái đơn hàng này")
            status_window.destroy()
            return
        
        for status in statuses:
            ttk.Radiobutton(status_window, text=status, value=status, variable=status_var).pack(anchor='w', padx=20)
        
        # Ghi chú (nếu cần)
        ttk.Label(status_window, text="Ghi chú (nếu có):").pack(padx=10, pady=5)
        note_entry = tk.Text(status_window, height=3, width=30)
        note_entry.pack(padx=10, pady=5)
        
        ttk.Button(status_window, text="Cập nhật", 
                command=lambda: self.save_status(order_id, status_var.get(), note_entry.get("1.0", tk.END), status_window)).pack(pady=10)
    
    def save_status(self, order_id, new_status, note, window):
        """Lưu trạng thái mới"""
        order = self.orders.get(order_id)
        if not order:
            messagebox.showerror("Lỗi", "Không tìm thấy đơn hàng")
            return
        
        # Cập nhật trạng thái
        order['status'] = new_status
        order['updated_at'] = str(datetime.now())
        order['updated_by'] = self.auth.current_user['username']
        
        # Thêm ghi chú nếu có
        if note.strip():
            if 'notes' not in order:
                order['notes'] = []
            order['notes'].append({
                'status': new_status,
                'note': note.strip(),
                'created_at': str(datetime.now()),
                'created_by': self.auth.current_user['username']
            })
        
        save_data(self.orders, 'orders.json')
        window.destroy()
        self.refresh_current_orders()
        self.refresh_history_orders()
        messagebox.showinfo("Thành công", "Đã cập nhật trạng thái đơn hàng")