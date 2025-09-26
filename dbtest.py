# file: premium_ui_blue_icons.py
import sys
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLineEdit,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QCheckBox,
    QDateEdit,
    QLabel,
    QFrame,
)
from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QIcon


class PremiumUIIcons(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("💎 Premium Blue+White Dashboard with Icons")
        self.setMinimumSize(1200, 800)

        central = QWidget()
        main_layout = QVBoxLayout(central)
        self.setCentralWidget(central)

        # --- KPI CARDS ---
        kpi_layout = QHBoxLayout()
        for title, value, icon in [
            ("Sales", "$12,340", "icons/sales.png"),
            ("Orders", "230", "icons/orders.png"),
            ("Customers", "89", "icons/customers.png"),
        ]:
            card = self.create_kpi_card(title, value, icon)
            kpi_layout.addWidget(card)
        main_layout.addLayout(kpi_layout)

        # --- BUTTON with ICON ---
        btn = QPushButton(" Add Product")
        btn.setIcon(QIcon("icons/add.png"))
        main_layout.addWidget(btn)

        # --- INPUT with ICON ---
        input_field = QLineEdit()
        input_field.setPlaceholderText(" Search...")
        input_field.setClearButtonEnabled(True)
        main_layout.addWidget(input_field)

        # --- COMBOBOX ---
        cb = QComboBox()
        cb.addItems(["💵 Cash", "💳 Card", "📦 Credit"])
        main_layout.addWidget(cb)

        # --- DATE ---
        date = QDateEdit(QDate.currentDate())
        date.setCalendarPopup(True)
        main_layout.addWidget(date)

        # --- CHECKBOX with ICON ---
        chk = QCheckBox(" Accept Terms")
        chk.setIcon(QIcon("icons/check.png"))
        main_layout.addWidget(chk)

        # --- TABLE with ICONS ---
        table = QTableWidget(5, 3)
        table.setHorizontalHeaderLabels(["📦 Product", "🔢 Qty", "💲 Price"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for i in range(5):
            for j in range(3):
                table.setItem(i, j, QTableWidgetItem(f"Item {i}-{j}"))
        main_layout.addWidget(table)

    def create_kpi_card(self, title, value, icon_path):
        """Create a KPI card with icon, title & value"""
        frame = QFrame()
        frame.setObjectName("KpiCard")
        layout = QHBoxLayout(frame)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(QIcon(icon_path).pixmap(32, 32))
        layout.addWidget(icon_lbl)

        text_layout = QVBoxLayout()
        lbl_title = QLabel(title)
        lbl_title.setObjectName("KpiTitle")
        lbl_value = QLabel(value)
        lbl_value.setObjectName("KpiValue")
        text_layout.addWidget(lbl_title)
        text_layout.addWidget(lbl_value)
        layout.addLayout(text_layout)

        return frame


if __name__ == "__main__":
    app = QApplication(sys.argv)

    # --- QSS Stylesheet ---
    qss = """
    QWidget {
        background-color: #ffffff;
        color: #1a1a1a;
        font-family: "Segoe UI", Arial, sans-serif;
        font-size: 14px;
    }

    /* KPI CARDS */
    QFrame#KpiCard {
        background: #f9fbff;
        border-radius: 20px;
        padding: 18px;
        border: 2px solid #e0e6f5;
        transition: all 300ms ease-in-out;
    }
    QFrame#KpiCard:hover {
        background: #ffffff;
        border: 2px solid #1f3c88;
        box-shadow: 0px 4px 20px rgba(31,60,136,0.3);
        transform: scale(1.05);
    }
    QLabel#KpiTitle {
        font-size: 13px;
        color: #666666;
    }
    QLabel#KpiValue {
        font-size: 22px;
        font-weight: bold;
        color: #1f3c88;
    }

    QPushButton {
        background-color: #1f3c88;
        color: #ffffff;
        border-radius: 20px;
        padding: 10px 22px;
        font-weight: bold;
        border: none;
        transition: all 250ms ease-in-out;
    }
    QPushButton:hover {
        background-color: #2851a3;
        box-shadow: 0px 4px 15px rgba(31,60,136,0.4);
        transform: scale(1.04);
    }
    QPushButton:pressed {
        background-color: #162d66;
        transform: scale(0.98);
    }

    QLineEdit {
        padding: 10px;
        border: 2px solid #d0d0d0;
        border-radius: 12px;
        background: #ffffff url('icons/search.png') no-repeat 10px center;
        padding-left: 35px;
        transition: all 250ms ease-in-out;
    }
    QLineEdit:focus {
        border: 2px solid #1f3c88;
        background-color: #f9fbff;
        box-shadow: 0px 0px 10px rgba(31,60,136,0.3);
    }

    QComboBox {
        padding: 8px 12px;
        border-radius: 12px;
        border: 2px solid #d0d0d0;
        background: #ffffff;
        color: #1a1a1a;
        transition: all 200ms ease-in-out;
    }
    QComboBox:hover {
        border: 2px solid #1f3c88;
    }

    QCheckBox {
        spacing: 8px;
        font-size: 14px;
    }

    QTableWidget {
        background: #ffffff;
        alternate-background-color: #f0f4ff;
        border: 1px solid #c0c0c0;
        border-radius: 10px;
        gridline-color: #ddd;
        selection-background-color: #2851a3;
        selection-color: #ffffff;
    }
    QHeaderView::section {
        background-color: #1f3c88;
        color: #ffffff;
        font-weight: bold;
        padding: 10px;
        border: none;
    }
    QTableWidget::item:hover {
        background: #dbe5ff;
        transition: background 200ms ease-in-out;
    }

    QDateEdit {
        padding: 8px 12px;
        border-radius: 12px;
        border: 2px solid #d0d0d0;
        background: #ffffff;
        color: #1a1a1a;
        transition: all 250ms ease-in-out;
    }
    QDateEdit:focus {
        border: 2px solid #1f3c88;
        box-shadow: 0px 0px 8px rgba(31,60,136,0.3);
    }
    """

    app.setStyleSheet(qss)

    w = PremiumUIIcons()
    w.show()
    sys.exit(app.exec())
