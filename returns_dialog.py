"""
Returns Dialog Module for Invoice System
Handles processing of customer returns and refunds
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, 
    QLabel, QLineEdit, QPushButton, QTableWidget, 
    QTableWidgetItem, QSpinBox, QGroupBox, 
    QDialogButtonBox, QMessageBox, QHeaderView
)
from PySide6.QtCore import Qt, QDate


class ReturnsDialog(QDialog):
    """Dialog to process returns for sold items."""
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Process Returns")
        self.setMinimumSize(800, 600)
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Header
        header = QLabel("<h2>🔄 Process Returns</h2>")
        header.setAlignment(Qt.AlignCenter)
        layout.addWidget(header)
        
        # Invoice search
        search_group = QGroupBox("Search Invoice")
        search_layout = QHBoxLayout(search_group)
        
        self.invoice_search = QLineEdit()
        self.invoice_search.setPlaceholderText("Enter Invoice # (e.g., INV-20240101-0001)")
        self.invoice_search.setMinimumHeight(18)
        self.invoice_search.setStyleSheet("""
            QLineEdit {
                font-size: 14px;
                font-weight: 400;
                padding: 3px 6px;
                min-height: 18px;
                border: 1px solid #d1d5db;
                border-radius: 3px;
                background-color: white;
            }
            QLineEdit:focus {
                border-color: #3b82f6;
                background-color: #f8f9ff;
            }
        """)
        
        search_btn = QPushButton("🔍 Search Invoice")
        search_btn.setMinimumHeight(18)
        search_btn.setMaximumHeight(18)
        search_btn.setStyleSheet("""
            QPushButton {
                font-size: 16px;
                font-weight: 500;
                padding: 2px 8px;
                min-height: 18px;
                max-height: 18px;
                background-color: #3b82f6;
                color: white;
                border: 1px solid #3b82f6;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #2563eb;
                border-color: #2563eb;
            }
        """)
        search_btn.clicked.connect(self.search_invoice)
        
        search_layout.addWidget(QLabel("Invoice #:"))
        search_layout.addWidget(self.invoice_search)
        search_layout.addWidget(search_btn)
        layout.addWidget(search_group)
        
        # Invoice details
        self.details_group = QGroupBox("Invoice Details")
        self.details_layout = QFormLayout(self.details_group)
        layout.addWidget(self.details_group)
        self.details_group.hide()
        
        # Items table for returns
        self.items_group = QGroupBox("Select Items to Return")
        items_layout = QVBoxLayout(self.items_group)
        
        self.items_table = QTableWidget(0, 5)
        self.items_table.setHorizontalHeaderLabels(["Product", "Original Qty", "Return Qty", "Unit Price", "Refund Amount"])
        self.items_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        # Compact table styling
        self.items_table.setStyleSheet("""
            QTableWidget {
                font-size: 14px;
                font-weight: 400;
                gridline-color: #e5e7eb;
                background-color: white;
                border: 1px solid #d1d5db;
                border-radius: 4px;
                selection-background-color: #eff6ff;
            }
            QTableWidget::item {
                padding: 2px 4px;
                min-height: 18px;
                max-height: 18px;
                border-bottom: 1px solid #f3f4f6;
            }
            QHeaderView::section {
                background-color: #f9fafb;
                padding: 4px 6px;
                font-weight: 600;
                font-size: 14px;
                min-height: 18px;
                max-height: 18px;
                color: #374151;
                border: none;
                border-bottom: 1px solid #e5e7eb;
                border-right: 1px solid #e5e7eb;
            }
        """)
        
        # Set minimum row height
        self.items_table.verticalHeader().setDefaultSectionSize(18)
        items_layout.addWidget(self.items_table)
        
        layout.addWidget(self.items_group)
        self.items_group.hide()
        
        # Total refund
        self.total_group = QGroupBox("Refund Summary")
        total_layout = QFormLayout(self.total_group)
        self.total_refund_label = QLabel("0.00 PKR")
        total_layout.addRow("Total Refund:", self.total_refund_label)
        layout.addWidget(self.total_group)
        self.total_group.hide()
        
        # Buttons
        buttons = QDialogButtonBox()
        self.process_btn = QPushButton("Process Return")
        self.process_btn.setMinimumHeight(18)
        self.process_btn.setMaximumHeight(18)
        self.process_btn.setStyleSheet("""
            QPushButton {
                font-size: 16px;
                font-weight: 500;
                padding: 2px 8px;
                min-height: 18px;
                max-height: 18px;
                background-color: #10b981;
                color: white;
                border: 1px solid #10b981;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #059669;
                border-color: #059669;
            }
        """)
        self.process_btn.clicked.connect(self.process_return)
        buttons.addButton(self.process_btn, QDialogButtonBox.ActionRole)
        buttons.addButton(QDialogButtonBox.Cancel)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
        self.current_sale = None
    
    def search_invoice(self):
        invoice_num = self.invoice_search.text().strip()
        if not invoice_num:
            return
        
        # Extract sale ID from invoice number
        try:
            if invoice_num.startswith("INV-"):
                sale_id = int(invoice_num.split("-")[-1].lstrip("0"))
            else:
                sale_id = int(invoice_num)
        except (ValueError, IndexError):
            QMessageBox.warning(self, "Error", "Invalid invoice number format")
            return
        
        # Get sale details
        try:
            sale = self.db.cursor.execute(
                "SELECT * FROM Sales WHERE SaleID=?", (sale_id,)
            ).fetchone()
            
            if not sale:
                QMessageBox.warning(self, "Error", "Invoice not found")
                return
            
            self.current_sale = dict(sale)
            self.load_invoice_details()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to search invoice: {str(e)}")
    
    def load_invoice_details(self):
        if not self.current_sale:
            return
        
        # Clear and rebuild details layout
        for i in reversed(range(self.details_layout.count())):
            item = self.details_layout.takeAt(i)
            if item.widget():
                item.widget().deleteLater()
        
        self.details_layout.addRow("Customer:", QLabel(self.current_sale.get("CustomerName", "N/A")))
        self.details_layout.addRow("Date:", QLabel(self.current_sale.get("SaleDate", "N/A")))
        self.details_layout.addRow("Total:", QLabel(f"{self.current_sale.get('TotalAmount', 0):.2f} PKR"))
        
        self.details_group.show()
        
        # Load sale items
        try:
            sale_items = self.db.cursor.execute(
                """
                SELECT si.*, inv.Name 
                FROM SaleItems si 
                JOIN Inventory inv ON si.MedicineID = inv.MedicineID 
                WHERE si.SaleID=?
                """, (self.current_sale["SaleID"],)
            ).fetchall()
            
            self.items_table.setRowCount(0)
            for item in sale_items:
                self.add_return_item_row(item)
            
            self.items_group.show()
            self.total_group.show()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load items: {str(e)}")
    
    def add_return_item_row(self, item):
        row = self.items_table.rowCount()
        self.items_table.insertRow(row)
        
        item_dict = dict(item)
        
        # Product name
        self.items_table.setItem(row, 0, QTableWidgetItem(item_dict.get("Name", "N/A")))
        
        # Original quantity
        orig_qty = item_dict.get("Quantity", 0)
        self.items_table.setItem(row, 1, QTableWidgetItem(str(orig_qty)))
        
        # Return quantity spinbox - Enhanced visibility
        return_qty = QSpinBox()
        return_qty.setRange(0, orig_qty)
        return_qty.setMinimumHeight(18)
        return_qty.setMaximumHeight(18)
        return_qty.setStyleSheet("""
            QSpinBox {
                font-size: 14px;
                font-weight: 500;
                padding: 2px 6px;
                min-height: 18px;
                max-height: 18px;
                border: 1px solid #d1d5db;
                border-radius: 3px;
                background-color: white;
            }
            QSpinBox::up-button, QSpinBox::down-button {
                width: 14px;
                height: 14px;
                border: none;
                background-color: transparent;
                color: #111827;
            }
        """)
        return_qty.valueChanged.connect(self.calculate_refund)
        self.items_table.setCellWidget(row, 2, return_qty)
        
        # Unit price
        unit_price = item_dict.get("PriceAtSale", 0)
        self.items_table.setItem(row, 3, QTableWidgetItem(f"{unit_price:.2f}"))
        
        # Refund amount (calculated) - Enhanced visibility
        refund_label = QLabel("0.00")
        refund_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        refund_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: 600;
                padding: 2px 6px;
                min-height: 18px;
                max-height: 18px;
                background-color: #ffffff;
                border: 1px solid #e5e7eb;
                border-radius: 3px;
                color: #111827;
            }
        """)
        self.items_table.setCellWidget(row, 4, refund_label)
        
        # Store item data as user data
        self.items_table.item(row, 0).setData(Qt.UserRole, item_dict)
        
        # Set minimum row height for clear visibility
        self.items_table.setRowHeight(row, 18)
    
    def calculate_refund(self):
        total_refund = 0.0
        
        for row in range(self.items_table.rowCount()):
            try:
                return_qty_widget = self.items_table.cellWidget(row, 2)
                unit_price_item = self.items_table.item(row, 3)
                refund_label = self.items_table.cellWidget(row, 4)
                
                if return_qty_widget and unit_price_item and refund_label:
                    return_qty = return_qty_widget.value()
                    unit_price = float(unit_price_item.text())
                    refund_amount = return_qty * unit_price
                    
                    refund_label.setText(f"{refund_amount:.2f}")
                    total_refund += refund_amount
            except Exception:
                continue
        
        self.total_refund_label.setText(f"{total_refund:.2f} PKR")
    
    def process_return(self):
        if not self.current_sale:
            return
        
        returns_data = []
        total_refund = 0.0
        
        for row in range(self.items_table.rowCount()):
            try:
                item_data = self.items_table.item(row, 0).data(Qt.UserRole)
                return_qty_widget = self.items_table.cellWidget(row, 2)
                refund_label = self.items_table.cellWidget(row, 4)
                
                if return_qty_widget and return_qty_widget.value() > 0:
                    return_qty = return_qty_widget.value()
                    refund_amount = float(refund_label.text())
                    
                    returns_data.append({
                        "medicine_id": item_data["MedicineID"],
                        "quantity": return_qty,
                        "refund_amount": refund_amount
                    })
                    total_refund += refund_amount
            except Exception:
                continue
        
        if not returns_data:
            QMessageBox.warning(self, "Error", "Please select items and quantities to return")
            return
        
        # Confirm return
        reply = QMessageBox.question(
            self, "Confirm Return",
            f"Process return for {len(returns_data)} item(s) with total refund of {total_refund:.2f} PKR?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        try:
            cursor = self.db.cursor
            return_date = QDate.currentDate().toString("yyyy-MM-dd")
            
            for return_item in returns_data:
                # Insert return record
                cursor.execute(
                    "INSERT INTO Returns (SaleID, MedicineID, QuantityReturned, RefundAmount, ReturnDate) VALUES (?, ?, ?, ?, ?)",
                    (
                        self.current_sale["SaleID"],
                        return_item["medicine_id"],
                        return_item["quantity"],
                        return_item["refund_amount"],
                        return_date
                    )
                )
                
                # Restore inventory
                try:
                    cursor.execute(
                        "UPDATE Inventory SET QuantityInStock = QuantityInStock + ? WHERE MedicineID = ?",
                        (return_item["quantity"], return_item["medicine_id"])
                    )
                except Exception:
                    # Handle case where QuantityInStock column doesn't exist
                    pass
            
            # Update sale balance if BalanceDue column exists
            try:
                new_balance = self.current_sale.get("BalanceDue", 0) - total_refund
                cursor.execute(
                    "UPDATE Sales SET BalanceDue = ? WHERE SaleID = ?",
                    (max(0, new_balance), self.current_sale["SaleID"])
                )
            except Exception:
                # Handle case where BalanceDue column doesn't exist
                pass
            
            self.db.conn.commit()
            
            QMessageBox.information(self, "Success", f"Return processed successfully. Total refund: {total_refund:.2f} PKR")
            self.accept()
            
        except Exception as e:
            self.db.conn.rollback()
            QMessageBox.critical(self, "Error", f"Failed to process return: {str(e)}")