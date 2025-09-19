import os
import uuid
import tkinter as tk
import shutil
from datetime import datetime
from tkinter import ttk, messagebox
from utils import load_data, save_data, move_to_trash, resize_image, validate_number,generate_simple_id
from PIL import Image, ImageTk

class ProductManager:
    def __init__(self, root, auth_manager):
        self.root = root
        self.auth = auth_manager
        self.products = load_data('products.json')
        self.setup_ui()

    def setup_ui(self):
        """Thiết lập giao diện quản lý sản phẩm"""
        self.frame = ttk.Frame(self.root)
        
        # Treeview để hiển thị sản phẩm
        self.tree = ttk.Treeview(self.frame, columns=('ID', 'Tên', 'Giá', 'Số lượng'), show='headings')
        self.tree.heading('ID', text='ID')
        self.tree.heading('Tên', text='Tên')
        self.tree.heading('Giá', text='Giá')
        self.tree.heading('Số lượng', text='Số lượng')
        self.tree.pack(fill='both', expand=True)
        
        # Nút chức năng
        btn_frame = ttk.Frame(self.frame)
        btn_frame.pack(fill='x', pady=5)
        
        ttk.Button(btn_frame, text='Thêm', command=self.add_product).pack(side='left', padx=5)
        ttk.Button(btn_frame, text='Sửa', command=self.edit_product).pack(side='left', padx=5)
        ttk.Button(btn_frame, text='Xóa', command=self.delete_product).pack(side='left', padx=5)
        ttk.Button(btn_frame, text='Xem chi tiết', command=self.view_product_detail).pack(side='left', padx=5)  
        ttk.Button(btn_frame, text='Làm mới', command=self.refresh_list).pack(side='right', padx=5)
        
        # Hiển thị ảnh sản phẩm
        self.image_label = ttk.Label(self.frame)
        self.image_label.pack()
        
        self.refresh_list()

    def view_product_detail(self):
        """Xem chi tiết sản phẩm"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn sản phẩm cần xem")
            return
        
        product_id = self.tree.item(selected[0])['values'][0]
        product = self.products.get(product_id)
        
        if not product:
            messagebox.showerror("Lỗi", "Không tìm thấy sản phẩm")
            return
        
        # Tạo cửa sổ chi tiết
        detail_window = tk.Toplevel(self.root)
        detail_window.title(f"Chi tiết sản phẩm: {product['name']}")
        detail_window.grab_set()
        
        # Hiển thị thông tin chi tiết
        ttk.Label(detail_window, text=f"ID: {product_id}", font=('Arial', 10)).pack(anchor='w', padx=10, pady=2)
        ttk.Label(detail_window, text=f"Tên sản phẩm: {product['name']}", font=('Arial', 12, 'bold')).pack(anchor='w', padx=10, pady=5)
        
        # Hiển thị ảnh lớn hơn nếu có
        if product.get('image') and os.path.exists(product['image']):
            try:
                img = resize_image(product['image'], (300, 300))
                img_label = ttk.Label(detail_window, image=img)
                img_label.image = img  # Giữ reference
                img_label.pack(pady=10)
            except Exception as e:
                print(f"Lỗi khi tải ảnh: {str(e)}")
        
        info_frame = ttk.Frame(detail_window)
        info_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(info_frame, text=f"Giá: {product['price']:,.0f} VND").pack(anchor='w', pady=2)
        ttk.Label(info_frame, text=f"Số lượng tồn kho: {product['quantity']}").pack(anchor='w', pady=2)
        ttk.Label(info_frame, text=f"Ngày tạo: {product.get('created_at', 'N/A')}").pack(anchor='w', pady=2)
        ttk.Label(info_frame, text=f"Người tạo: {product.get('created_by', 'N/A')}").pack(anchor='w', pady=2)
        
        if 'updated_at' in product:
            ttk.Label(info_frame, text=f"Cập nhật lần cuối: {product['updated_at']}").pack(anchor='w', pady=2)
            ttk.Label(info_frame, text=f"Người cập nhật: {product['updated_by']}").pack(anchor='w', pady=2)
        
        # Thêm frame cho mô tả
        desc_frame = ttk.LabelFrame(detail_window, text="Mô tả sản phẩm", padding=10)
        desc_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        desc_text = tk.Text(desc_frame, wrap='word', height=5, width=40)
        desc_text.insert('1.0', product.get('description', 'Không có mô tả'))
        desc_text.config(state='disabled')
        desc_text.pack(fill='both', expand=True)
        
        ttk.Button(detail_window, text="Đóng", command=detail_window.destroy).pack(pady=10)

    def refresh_list(self):
        """Làm mới danh sách sản phẩm"""
        self.products = load_data('products.json')
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        for product_id, product in self.products.items():
            self.tree.insert('', 'end', values=(
                product_id,
                product['name'],
                f"{product['price']:,.0f} VND",
                product['quantity'],
                product['description']
            ))
    
    def add_product(self):
        """Thêm sản phẩm mới"""
        if not self.auth.has_permission('staff'):
            messagebox.showerror("Lỗi", "Bạn không có quyền thực hiện thao tác này")
            return
        
        self.product_form("Thêm sản phẩm mới", self.save_new_product)

    def save_new_product(self, name, price, quantity, description, _):
        """Lưu sản phẩm mới"""
        try:
            # Validate input
            if not all([name, price, quantity]):
                messagebox.showerror("Lỗi", "Vui lòng điền đầy đủ thông tin")
                return
            
            if not validate_number(price) or not validate_number(quantity):
                messagebox.showerror("Lỗi", "Giá và số lượng phải là số")
                return
            
            # Tạo ID mới
            product_id = generate_simple_id('products')
            
            # Lưu ảnh nếu có
            image_path = None
            if hasattr(self, 'product_image_path') and self.product_image_path:
                try:
                    os.makedirs('images/products', exist_ok=True)
                    ext = os.path.splitext(self.product_image_path)[1]
                    image_path = f'images/products/{product_id}{ext}'
                    shutil.copy(self.product_image_path, image_path)
                except Exception as e:
                    messagebox.showwarning("Cảnh báo", f"Không thể lưu ảnh: {str(e)}")
            
            # Thêm sản phẩm mới
            self.products[product_id] = {
                'id': product_id,
                'name': name,
                'price': float(price),
                'quantity': int(quantity),
                'description': description.strip(),
                'image': image_path,
                'created_at': str(datetime.now()),
                'created_by': self.auth.current_user['username']
            }
            
            save_data(self.products, 'products.json')
            self.form_window.destroy()
            
            # Load lại dữ liệu từ file trước khi refresh
            self.products = load_data('products.json')
            self.refresh_list()
            
            messagebox.showinfo("Thành công", "Đã thêm sản phẩm mới")
            
        except Exception as e:
            messagebox.showerror("Lỗi", f"Có lỗi xảy ra khi tạo sản phẩm: {str(e)}")
            # Xóa ảnh đã tạo nếu có lỗi
            if image_path and os.path.exists(image_path):
                try:
                    os.remove(image_path)
                except:
                    pass
    
    def edit_product(self):
        """Sửa sản phẩm"""
        if not self.auth.has_permission('staff'):
            messagebox.showerror("Lỗi", "Bạn không có quyền thực hiện thao tác này")
            return
        
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn sản phẩm cần sửa")
            return
        
        product_id = self.tree.item(selected[0])['values'][0]
        product = self.products.get(product_id)
        
        if not product:
            messagebox.showerror("Lỗi", "Không tìm thấy sản phẩm")
            return
        
        self.product_form("Sửa sản phẩm", self.save_edited_product, product)
    
    def delete_product(self):
        """Xóa sản phẩm"""
        if not self.auth.has_permission('admin'):  # Chỉ admin/root mới có quyền xóa
            messagebox.showerror("Lỗi", "Chỉ quản trị viên mới có quyền xóa sản phẩm")
            return
            
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn sản phẩm cần xóa")
            return
        
        product_id = self.tree.item(selected[0])['values'][0]
        product = self.products.get(product_id)
        
        if not product:
            messagebox.showerror("Lỗi", "Không tìm thấy sản phẩm")
            return
        
        if messagebox.askyesno("Xác nhận", f"Bạn có chắc chắn muốn xóa sản phẩm {product['name']}?"):
            # Ensure the product has an 'id' field before moving to trash
            product['id'] = product_id  # Add this line
            if move_to_trash(product, 'products'):
                del self.products[product_id]
                save_data(self.products, 'products.json')
                self.refresh_list()
                messagebox.showinfo("Thành công", "Đã xóa sản phẩm vào thùng rác")
            else:
                messagebox.showerror("Lỗi", "Không thể xóa sản phẩm")
    
    def product_form(self, title, save_callback, product=None):
        """Hiển thị form nhập thông tin sản phẩm"""
        self.form_window = tk.Toplevel(self.root)
        self.form_window.title(title)
        self.form_window.grab_set()
        
        # Biến lưu thông tin
        self.current_product_image = None
        self.product_image_path = product['image'] if product else None
        
        # Tạo các widget
        ttk.Label(self.form_window, text="Tên sản phẩm:").grid(row=0, column=0, padx=5, pady=5, sticky='e')
        name_entry = ttk.Entry(self.form_window, width=30)
        name_entry.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(self.form_window, text="Giá:").grid(row=1, column=0, padx=5, pady=5, sticky='e')
        price_entry = ttk.Entry(self.form_window, width=30)
        price_entry.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(self.form_window, text="Số lượng:").grid(row=2, column=0, padx=5, pady=5, sticky='e')
        quantity_entry = ttk.Entry(self.form_window, width=30)
        quantity_entry.grid(row=2, column=1, padx=5, pady=5)
        
        ttk.Label(self.form_window, text="Mô tả:").grid(row=3, column=0, padx=5, pady=5, sticky='ne')
        description_entry = tk.Text(self.form_window, width=25, height=5)
        description_entry.grid(row=3, column=1, padx=5, pady=5)
        
        # Hiển thị ảnh
        self.image_preview = ttk.Label(self.form_window)
        self.image_preview.grid(row=4, column=0, columnspan=2, pady=5)
        
        # Nút chọn ảnh
        ttk.Button(self.form_window, text="Chọn ảnh", command=self.select_image).grid(row=5, column=0, columnspan=2, pady=5)
        
        # Nút lưu
        ttk.Button(self.form_window, text="Lưu", command=lambda: save_callback(
            name_entry.get(),
            price_entry.get(),
            quantity_entry.get(),
            description_entry.get("1.0", tk.END),
            product['id'] if product else None
        )).grid(row=6, column=0, columnspan=2, pady=5)
        
        # Điền dữ liệu nếu là sửa
        if product:
            name_entry.insert(0, product['name'])
            price_entry.insert(0, str(product['price']))
            quantity_entry.insert(0, str(product['quantity']))
            description_entry.insert("1.0", product['description'])
            
            if product.get('image'):
                self.show_image(product['image'])
    
    def select_image(self):
        """Chọn ảnh từ file"""
        from tkinter import filedialog
        file_path = filedialog.askopenfilename(
            title="Chọn ảnh sản phẩm",
            filetypes=[("Image files", "*.jpg *.jpeg *.png")]
        )
        
        if file_path:
            self.product_image_path = file_path
            self.show_image(file_path)
    def show_image(self, image_path):
        """Hiển thị ảnh"""
        if not image_path or not os.path.exists(image_path):
            return
            
        try:
            img = resize_image(image_path, (200, 200))
            if img:
                self.image_preview.config(image=img)
                self.image_preview.image = img  # Giữ reference
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể tải ảnh: {str(e)}")
    
    def save_edited_product(self, name, price, quantity, description, product_id):
        """Lưu sản phẩm sau khi chỉnh sửa"""
        try:
            # Validate input
            if not all([name, price, quantity]):
                messagebox.showerror("Lỗi", "Vui lòng điền đầy đủ thông tin")
                return
            
            if not validate_number(price) or not validate_number(quantity):
                messagebox.showerror("Lỗi", "Giá và số lượng phải là số")
                return
            
            product = self.products.get(product_id)
            if not product:
                messagebox.showerror("Lỗi", "Không tìm thấy sản phẩm")
                return
            
            # Lưu ảnh cũ để rollback nếu có lỗi
            old_image = product.get('image')
            new_image_path = None
            
            # Cập nhật ảnh nếu có
            if self.product_image_path and self.product_image_path != old_image:
                try:
                    os.makedirs('images/products', exist_ok=True)
                    ext = os.path.splitext(self.product_image_path)[1]
                    new_image_path = f'images/products/{product_id}{ext}'
                    shutil.copy(self.product_image_path, new_image_path)
                except Exception as e:
                    messagebox.showwarning("Cảnh báo", f"Không thể lưu ảnh mới: {str(e)}")
                    new_image_path = old_image
            
            # Cập nhật thông tin
            product.update({
                'name': name,
                'price': float(price),
                'quantity': int(quantity),
                'description': description.strip(),
                'updated_at': str(datetime.now()),
                'updated_by': self.auth.current_user['username'],
                'image': new_image_path
            })
            
            save_data(self.products, 'products.json')
            
            # Xóa ảnh cũ nếu đã lưu thành công ảnh mới
            if new_image_path and new_image_path != old_image and old_image and os.path.exists(old_image):
                try:
                    os.remove(old_image)
                except:
                    pass
            
            self.form_window.destroy()
            self.refresh_list()
            messagebox.showinfo("Thành công", "Đã cập nhật sản phẩm")
            
        except Exception as e:
            messagebox.showerror("Lỗi", f"Có lỗi xảy ra khi cập nhật sản phẩm: {str(e)}")
            # Xóa ảnh mới nếu có lỗi
            if new_image_path and new_image_path != old_image and os.path.exists(new_image_path):
                try:
                    os.remove(new_image_path)
                except:
                    pass
    
    def save_edited_product(self, name, price, quantity, description, product_id):
        """Lưu sản phẩm sau khi chỉnh sửa"""
        if not all([name, price, quantity]):
            messagebox.showerror("Lỗi", "Vui lòng điền đầy đủ thông tin")
            return
        
        if not validate_number(price) or not validate_number(quantity):
            messagebox.showerror("Lỗi", "Giá và số lượng phải là số")
            return
        
        product = self.products.get(product_id)
        if not product:
            messagebox.showerror("Lỗi", "Không tìm thấy sản phẩm")
            return
        
        # Cập nhật thông tin
        product['name'] = name
        product['price'] = float(price)
        product['quantity'] = int(quantity)
        product['description'] = description.strip()
        product['updated_at'] = str(datetime.now())
        product['updated_by'] = self.auth.current_user['username']
        
        # Cập nhật ảnh nếu có
        if self.product_image_path and self.product_image_path != product.get('image'):
            # Xóa ảnh cũ nếu tồn tại
            if product.get('image') and os.path.exists(product['image']):
                os.remove(product['image'])
            
            # Lưu ảnh mới
            os.makedirs('images/products', exist_ok=True)
            ext = os.path.splitext(self.product_image_path)[1]
            image_path = f'images/products/{product_id}{ext}'
            shutil.copy(self.product_image_path, image_path)
            product['image'] = image_path
        
        save_data(self.products, 'products.json')
        self.form_window.destroy()
        self.refresh_list()
        messagebox.showinfo("Thành công", "Đã cập nhật sản phẩm")