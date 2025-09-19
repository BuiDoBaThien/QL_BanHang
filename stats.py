from tkinter import ttk
import tkinter as tk
from utils import load_data
from datetime import datetime
import calendar
from tkinter import messagebox
from tkcalendar import DateEntry

class StatsManager:
    def __init__(self, root, auth_manager):
        self.root = root
        self.auth = auth_manager
        self.setup_ui()

    def setup_ui(self):
        """Thiết lập giao diện thống kê"""
        self.frame = ttk.Frame(self.root)
        
        # Notebook để chuyển đổi giữa các loại thống kê
        self.notebook = ttk.Notebook(self.frame)
        self.notebook.pack(fill='both', expand=True)
        
        # Tab thống kê đơn hàng
        order_frame = ttk.Frame(self.notebook)
        self.notebook.add(order_frame, text="Thống kê đơn hàng")
        self.setup_order_stats(order_frame)
        
        # Tab thống kê khách hàng
        customer_frame = ttk.Frame(self.notebook)
        self.notebook.add(customer_frame, text="Thống kê khách hàng")
        self.setup_customer_stats(customer_frame)
        
        # Tab thống kê sản phẩm
        product_frame = ttk.Frame(self.notebook)
        self.notebook.add(product_frame, text="Thống kê sản phẩm")
        self.setup_product_stats(product_frame)
    
    def setup_order_stats(self, parent):
        """Thiết lập giao diện thống kê đơn hàng"""
        control_frame = ttk.Frame(parent)
        control_frame.pack(fill='x', pady=5, padx=10)

        ttk.Label(control_frame, text="Từ ngày:").pack(side='left', padx=5)
        self.start_date_entry = DateEntry(control_frame, date_pattern='yyyy-mm-dd')
        self.start_date_entry.set_date(datetime.now().replace(day=1))
        self.start_date_entry.pack(side='left', padx=5)

        ttk.Label(control_frame, text="Đến ngày:").pack(side='left', padx=5)
        self.end_date_entry = DateEntry(control_frame, date_pattern='yyyy-mm-dd')
        self.end_date_entry.set_date(datetime.now())
        self.end_date_entry.pack(side='left', padx=5)
        
        ttk.Button(control_frame, text="Xem thống kê", command=self.refresh_order_stats).pack(side='left', padx=5)
        
        # Treeview để hiển thị thống kê
        self.order_stats_tree = ttk.Treeview(parent, columns=('Trạng thái', 'Số lượng', 'Tổng doanh thu'), show='headings')
        self.order_stats_tree.heading('Trạng thái', text='Trạng thái')
        self.order_stats_tree.heading('Số lượng', text='Số lượng')
        self.order_stats_tree.heading('Tổng doanh thu', text='Tổng doanh thu')
        self.order_stats_tree.pack(fill='both', expand=True, padx=10, pady=5)

        self.total_revenue_label = ttk.Label(parent, text="Tổng doanh thu: 0 VND", font=('Arial', 12, 'bold'))
        self.total_revenue_label.pack(anchor='e', padx=10, pady=5)
        
        self.refresh_order_stats()


    def refresh_order_stats(self):
        """Làm mới thống kê đơn hàng"""
        for item in self.order_stats_tree.get_children():
            self.order_stats_tree.delete(item)
        
        try:
            start_date = datetime.strptime(self.start_date_entry.get(), '%Y-%m-%d')
            end_date = datetime.strptime(self.end_date_entry.get(), '%Y-%m-%d')
        except ValueError:
            messagebox.showerror("Lỗi", "Định dạng ngày không hợp lệ (YYYY-MM-DD)")
            return
        
        orders = load_data('orders.json')
        if not orders:
            return
            
        stats = {}
        total_revenue = 0

        for order_id, order in orders.items():
            try:
                if not order.get('created_at'):
                    continue
                    
                # Xử lý chuỗi ngày tháng
                created_at = order['created_at']
                if '.' in created_at:  # Nếu có milliseconds
                    created_at = created_at.split('.')[0]
                order_date = datetime.strptime(created_at, '%Y-%m-%d %H:%M:%S')
                
                # Chỉ thống kê các đơn đã giao hàng thành công
                if start_date.date() <= order_date.date() <= end_date.date() and order.get('status') == 'Đã giao hàng':
                    status = order.get('status', 'N/A')
                    total = order.get('total', 0)
                    
                    if status not in stats:
                        stats[status] = {'count': 0, 'revenue': 0}
                    
                    stats[status]['count'] += 1
                    stats[status]['revenue'] += total
                    total_revenue += total
            except Exception as e:
                print(f"Lỗi khi xử lý đơn hàng {order_id}: {str(e)}")
                continue
        
        # Hiển thị kết quả
        for status, data in stats.items():
            self.order_stats_tree.insert('', 'end', values=(
                status,
                data['count'],
                f"{data['revenue']:,.0f} VND"
            ))
        
        self.total_revenue_label.config(text=f"Tổng doanh thu: {total_revenue:,.0f} VND")

    def setup_customer_stats(self, parent):
        """Thiết lập giao diện thống kê khách hàng"""
        control_frame = ttk.Frame(parent)
        control_frame.pack(fill='x', pady=5, padx=10)

        ttk.Label(control_frame, text="Tiêu chí:").pack(side='left', padx=5)
        self.customer_criteria_var = tk.StringVar(value='tổng chi tiêu cao nhất')
        ttk.Radiobutton(control_frame, text="Tổng chi tiêu cao nhất", value="tổng chi tiêu cao nhất", 
                        variable=self.customer_criteria_var, command=self.refresh_customer_stats).pack(side='left', padx=5)
        ttk.Radiobutton(control_frame, text="Số lượng đơn hàng nhiều nhất", value="số lượng đơn hàng nhiều nhất", 
                        variable=self.customer_criteria_var, command=self.refresh_customer_stats).pack(side='left', padx=5)
        
        # Treeview để hiển thị thống kê
        self.customer_tree = ttk.Treeview(parent, columns=('ID', 'Tên khách hàng', 'Tổng chi tiêu', 'Số lượng đơn hàng'), show='headings')
        self.customer_tree.heading('ID', text='ID')
        self.customer_tree.heading('Tên khách hàng', text='Tên khách hàng')
        self.customer_tree.heading('Tổng chi tiêu', text='Tổng chi tiêu (VND)')
        self.customer_tree.heading('Số lượng đơn hàng', text='Số lượng đơn hàng')
        self.customer_tree.pack(fill='both', expand=True, padx=10, pady=5)
        
        self.refresh_customer_stats()

    def refresh_customer_stats(self):
        """Làm mới thống kê khách hàng (top 10)"""
        for item in self.customer_tree.get_children():
            self.customer_tree.delete(item)
        
        orders = load_data('orders.json')
        customers = load_data('customers.json')
        
        if not orders or not customers:
            return
            
        customer_stats = {}
        
        # Tính toán thống kê cho từng khách hàng
        for order_id, order in orders.items():
            # Chỉ tính các đơn đã giao hàng thành công
            if order.get('status') == 'Đã giao hàng':
                customer_id = order.get('customer_id')
                total = order.get('total', 0)
                if customer_id and customer_id in customers:
                    if customer_id not in customer_stats:
                        customer_stats[customer_id] = {
                            'id': customer_id,
                            'name': customers[customer_id].get('name', 'N/A'),
                            'total_spend': 0,
                            'order_count': 0
                        }
                    customer_stats[customer_id]['total_spend'] += total
                    customer_stats[customer_id]['order_count'] += 1
        
        # Sắp xếp theo tiêu chí
        criteria = self.customer_criteria_var.get()
        if criteria == 'tổng chi tiêu cao nhất':
            sorted_customers = sorted(customer_stats.values(), key=lambda x: x['total_spend'], reverse=True)
        else: # 'số lượng đơn hàng nhiều nhất'
            sorted_customers = sorted(customer_stats.values(), key=lambda x: x['order_count'], reverse=True)
        
        # Giới hạn top 10
        sorted_customers = sorted_customers[:10]
        
        # Hiển thị kết quả
        for customer in sorted_customers:
            self.customer_tree.insert('', 'end', values=(
                customer['id'],
                customer['name'],
                f"{customer['total_spend']:,.0f}",
                customer['order_count']
            ))

    def setup_product_stats(self, parent):
        """Thiết lập giao diện thống kê sản phẩm"""
        control_frame = ttk.Frame(parent)
        control_frame.pack(fill='x', pady=5, padx=10)

        ttk.Label(control_frame, text="Tiêu chí:").pack(side='left', padx=5)
        self.product_criteria_var = tk.StringVar(value='bán chạy nhất')
        ttk.Radiobutton(control_frame, text="Bán chạy nhất (theo số lượng)", value="bán chạy nhất", 
                        variable=self.product_criteria_var, command=self.refresh_product_stats).pack(side='left', padx=5)
        ttk.Radiobutton(control_frame, text="Doanh thu cao nhất", value="doanh thu cao nhất", 
                        variable=self.product_criteria_var, command=self.refresh_product_stats).pack(side='left', padx=5)
        
        # Treeview để hiển thị thống kê
        self.product_tree = ttk.Treeview(parent, columns=('ID', 'Tên sản phẩm', 'Số lượng đã bán', 'Tổng doanh thu'), show='headings')
        self.product_tree.heading('ID', text='ID')
        self.product_tree.heading('Tên sản phẩm', text='Tên sản phẩm')
        self.product_tree.heading('Số lượng đã bán', text='Số lượng đã bán')
        self.product_tree.heading('Tổng doanh thu', text='Tổng doanh thu (VND)')
        self.product_tree.pack(fill='both', expand=True, padx=10, pady=5)
        
        self.refresh_product_stats()

    def refresh_product_stats(self):
        """Làm mới thống kê sản phẩm (top 10)"""
        for item in self.product_tree.get_children():
            self.product_tree.delete(item)
        
        orders = load_data('orders.json')
        products = load_data('products.json')
        
        if not orders or not products:
            return
            
        stats = {}
        criteria = self.product_criteria_var.get()

        # Tính toán thống kê cho từng sản phẩm
        for order_id, order in orders.items():
            # Chỉ tính các đơn đã giao hàng thành công
            if order.get('status') == 'Đã giao hàng':
                for item in order.get('items', []):
                    product_id = item.get('product_id')
                    if not product_id or product_id not in products:
                        continue
                    
                    if product_id not in stats:
                        stats[product_id] = {
                            'id': product_id,
                            'name': products[product_id]['name'],
                            'quantity': 0,
                            'revenue': 0
                        }
                    
                    stats[product_id]['quantity'] += item.get('quantity', 0)
                    stats[product_id]['revenue'] += item.get('price', 0) * item.get('quantity', 0)
        
        # Sắp xếp theo tiêu chí
        if criteria == 'bán chạy nhất':
            sorted_stats = sorted(stats.values(), key=lambda x: x['quantity'], reverse=True)
        else:  # 'doanh thu cao nhất'
            sorted_stats = sorted(stats.values(), key=lambda x: x['revenue'], reverse=True)
        
        # Giới hạn top 10
        sorted_stats = sorted_stats[:10]
        
        # Hiển thị kết quả
        for product in sorted_stats:
            self.product_tree.insert('', 'end', values=(
                product['id'],
                product['name'],
                product['quantity'],
                f"{product['revenue']:,.0f}"
            ))

    def get_total_spend_by_customer(self, customer_id):
        """Tính tổng chi tiêu của một khách hàng"""
        orders = load_data('orders.json')
        total_spend = 0
        for order_id, order in orders.items():
            if order.get('customer_id') == customer_id and order.get('status') == 'Đã giao hàng':
                total_spend += order.get('total', 0)
        return total_spend

    def get_monthly_spend_by_customer(self, customer_id, year):
        """Tính chi tiêu hàng tháng của một khách hàng cho một năm cụ thể"""
        orders = load_data('orders.json')
        monthly_spend = {month: 0 for month in range(1, 13)}
        
        for order_id, order in orders.items():
            if order.get('customer_id') == customer_id and order.get('status') == 'Đã giao hàng':
                try:
                    order_date = datetime.strptime(order.get('created_at').split('.')[0], '%Y-%m-%d %H:%M:%S')
                    if order_date.year == year:
                        month = order_date.month
                        monthly_spend[month] += order.get('total', 0)
                except ValueError:
                    continue
        
        return monthly_spend
    
    def get_customer_stats(self, customer_id):
        """Lấy thống kê chi tiêu của một khách hàng cụ thể"""
        orders = load_data('orders.json')
        stats = {
            'total_spend': 0,
            'total_orders': 0,
            'monthly_spend': {month: 0 for month in range(1, 13)}
        }
        
        for order_id, order in orders.items():
            if order.get('customer_id') == customer_id and order.get('status') == 'Đã giao hàng':
                stats['total_spend'] += order.get('total', 0)
                stats['total_orders'] += 1
                
                try:
                    order_date = datetime.strptime(order.get('created_at').split('.')[0], '%Y-%m-%d %H:%M:%S')
                    stats['monthly_spend'][order_date.month] += order.get('total', 0)
                except (ValueError, AttributeError):
                    continue
        
        return stats