import os
from PySide6.QtCore import Qt, Signal, QSize, QPoint
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QFrame, QListWidget, QListWidgetItem,
    QStackedWidget, QTextEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QCheckBox, QScrollArea, QSplitter,
    QLayout
)
from PySide6.QtGui import QPixmap, QColor, QPainter, QPen

# Mock Databases for Library Sub-categories
LIBRARY_MOCK_DATA: dict[str, list[dict[str, str]]] = {
    "products": [
        {"id": "GC001", "name": "Gun Cleaner Pro", "category": "Cleaning", "price": "Rp 89.000", "commission": "12%", "stock": "Tersedia", "status": "Ready", "sku": "GC001", "duration": "00:45", "size": "3.2 MB", "updated": "21/05/2025", "created": "18/05/2025", "tag": "Viral"},
        {"id": "BP023", "name": "Blender Portable", "category": "Kitchen", "price": "Rp 120.000", "commission": "15%", "stock": "Tersedia", "status": "Ready", "sku": "BP023", "duration": "00:30", "size": "5.1 MB", "updated": "21/05/2025", "created": "19/05/2025", "tag": "Best Seller"},
        {"id": "VC090", "name": "Vacuum Cleaner Mini", "category": "Cleaning", "price": "Rp 150.000", "commission": "10%", "stock": "Tersedia", "status": "Draft", "sku": "VC090", "duration": "00:42", "size": "4.8 MB", "updated": "20/05/2025", "created": "20/05/2025", "tag": "Trending"},
        {"id": "HD011", "name": "Hair Dryer Ionic", "category": "Beauty", "price": "Rp 175.000", "commission": "15%", "stock": "Tersedia", "status": "Ready", "sku": "HD011", "duration": "00:32", "size": "2.7 MB", "updated": "20/05/2025", "created": "20/05/2025", "tag": "New"},
        {"id": "UF005", "name": "USB Fan Portable", "category": "Electronics", "price": "Rp 45.000", "commission": "10%", "stock": "Tersedia", "status": "Ready", "sku": "UF005", "duration": "00:29", "size": "2.1 MB", "updated": "21/05/2025", "created": "21/05/2025", "tag": "Hot"},
        {"id": "MG007", "name": "Mouse RGB Gaming", "category": "Electronics", "price": "Rp 199.000", "commission": "12%", "stock": "Tersedia", "status": "Draft", "sku": "MG007", "duration": "00:40", "size": "3.6 MB", "updated": "19/05/2025", "created": "19/05/2025", "tag": "Gaming"},
        {"id": "KB003", "name": "Keyboard Mechanical", "category": "Electronics", "price": "Rp 350.000", "commission": "15%", "stock": "Tersedia", "status": "Ready", "sku": "KB003", "duration": "00:51", "size": "6.3 MB", "updated": "19/05/2025", "created": "19/05/2025", "tag": "Premium"},
        {"id": "SW008", "name": "Smart Watch S8", "category": "Wearables", "price": "Rp 299.000", "commission": "12%", "stock": "Tersedia", "status": "Ready", "sku": "SW008", "duration": "00:36", "size": "3.0 MB", "updated": "19/05/2025", "created": "19/05/2025", "tag": "Fitness"},
        {"id": "PB200", "name": "Powerbank 20000mAh", "category": "Electronics", "price": "Rp 189.000", "commission": "10%", "stock": "Tersedia", "status": "Draft", "sku": "PB200", "duration": "00:30", "size": "2.9 MB", "updated": "18/05/2025", "created": "18/05/2025", "tag": "Travel"},
        {"id": "EB012", "name": "Earbuds Bluetooth", "category": "Electronics", "price": "Rp 149.000", "commission": "12%", "stock": "Tersedia", "status": "Ready", "sku": "EB012", "duration": "00:28", "size": "2.4 MB", "updated": "18/05/2025", "created": "18/05/2025", "tag": "Music"},
        {"id": "PH360", "name": "Phone Holder 360°", "category": "Accessories", "price": "Rp 25.000", "commission": "10%", "stock": "Tersedia", "status": "Ready", "sku": "PH360", "duration": "00:26", "size": "1.7 MB", "updated": "18/05/2025", "created": "18/05/2025", "tag": "Office"},
        {"id": "SPK09", "name": "Speaker Bluetooth", "category": "Electronics", "price": "Rp 249.000", "commission": "15%", "stock": "Tersedia", "status": "Archived", "sku": "SPK09", "duration": "00:44", "size": "3.9 MB", "updated": "17/05/2025", "created": "17/05/2025", "tag": "Audio"}
    ],
    "videos": [
        {"id": "V001", "name": "Unboxing Gun Cleaner.mp4", "category": "Promotional", "duration": "00:45", "resolution": "1080x1920", "fps": "30", "codec": "H.264", "size": "15.4 MB", "updated": "21/05/2025", "created": "20/05/2025", "status": "Ready", "tag": "Media"},
        {"id": "V002", "name": "Blender Demo.mp4", "category": "Review", "duration": "00:30", "resolution": "1080x1920", "fps": "60", "codec": "H.264", "size": "18.2 MB", "updated": "21/05/2025", "created": "21/05/2025", "status": "Ready", "tag": "Media"},
        {"id": "V003", "name": "Vacuum Test.mp4", "category": "Testing", "duration": "01:15", "resolution": "1080x1920", "fps": "30", "codec": "H.264", "size": "32.5 MB", "updated": "20/05/2025", "created": "20/05/2025", "status": "Draft", "tag": "Raw"},
        {"id": "V004", "name": "Hair Dryer Tutorial.mp4", "category": "Tutorial", "duration": "02:00", "resolution": "1080x1920", "fps": "30", "codec": "HEVC", "size": "45.0 MB", "updated": "20/05/2025", "created": "20/05/2025", "status": "Ready", "tag": "Guide"}
    ],
    "images": [
        {"id": "I001", "name": "Gun Cleaner Cover.png", "category": "Thumbnail", "resolution": "1080x1080", "format": "PNG", "size": "1.2 MB", "updated": "21/05/2025", "created": "21/05/2025", "status": "Ready", "tag": "Cover"},
        {"id": "I002", "name": "Blender Cover.png", "category": "Thumbnail", "resolution": "1080x1080", "format": "PNG", "size": "1.5 MB", "updated": "21/05/2025", "created": "21/05/2025", "status": "Ready", "tag": "Cover"},
        {"id": "I003", "name": "Vacuum Cover.png", "category": "Thumbnail", "resolution": "1080x1080", "format": "PNG", "size": "980 KB", "updated": "20/05/2025", "created": "20/05/2025", "status": "Draft", "tag": "Cover"}
    ],
    "captions": [
        {"id": "C001", "name": "Caption TikTok - Gun Cleaner", "category": "Social Media", "text": "Cobain Gun Cleaner Pro yang viral ini! Bersih instan dalam 5 detik! Link di bio 🔥 #cleaninghack #viral #shopeefind", "updated": "21/05/2025", "created": "21/05/2025", "status": "Ready", "tag": "TikTok"},
        {"id": "C002", "name": "Caption Shopee - Blender Portable", "category": "Affiliate", "text": "Blender portable tanpa kabel, praktis dibawa ke mana aja buat bikin jus sehat kapan saja! 🥤✨ #blenderportable #racunshopee", "updated": "21/05/2025", "created": "21/05/2025", "status": "Ready", "tag": "Shopee"}
    ],
    "templates": [
        {"id": "T001", "name": "Caption Default Affiliate", "category": "Affiliate", "text": "Beli produk ini sekarang juga hanya di link berikut: [LINK_AFFILIATE] #affiliate #toksobot", "updated": "21/05/2025", "created": "21/05/2025", "status": "Ready", "tag": "Affiliate"},
        {"id": "T002", "name": "AI TikTok Hook Generator", "category": "AI Prompts", "text": "Buat 5 kalimat hook pembuka video TikTok yang kontroversial dan memancing rasa ingin tahu tentang produk [NAMA_PRODUK].", "updated": "20/05/2025", "created": "20/05/2025", "status": "Ready", "tag": "AI"}
    ],
    "music": [
        {"id": "M001", "name": "Viral TikTok Beat.mp3", "category": "Trending", "duration": "00:15", "bitrate": "320kbps", "size": "1.2 MB", "updated": "21/05/2025", "created": "21/05/2025", "status": "Ready", "tag": "Upbeat"},
        {"id": "M002", "name": "Soft Background Chill.mp3", "category": "Lo-Fi", "duration": "02:30", "bitrate": "256kbps", "size": "4.5 MB", "updated": "21/05/2025", "created": "21/05/2025", "status": "Ready", "tag": "Relaxing"}
    ],
    "apk_files": [
        {"id": "A001", "name": "TikTok_v30.5.2.apk", "package": "com.zhiliaoapp.musically", "version": "30.5.2", "size": "85 MB", "signature": "SHA-256: 8a9f02c...", "updated": "21/05/2025", "created": "21/05/2025", "status": "Ready", "tag": "App"},
        {"id": "A002", "name": "Shopee_v3.4.1.apk", "package": "com.shopee.id", "version": "3.4.1", "size": "92 MB", "signature": "SHA-256: 4df902c...", "updated": "21/05/2025", "created": "21/05/2025", "status": "Ready", "tag": "App"}
    ],
    "json_workflows": [
        {"id": "J001", "name": "TikTok Upload Video.json", "category": "Upload", "steps": "12", "content": '{\n  "name": "TikTok Upload Video",\n  "actions": [\n    {"type": "open_app", "package": "com.zhiliaoapp.musically"},\n    {"type": "wait", "seconds": 5},\n    {"type": "click", "selector": "add_post_btn"},\n    {"type": "select_file", "asset": "video"}\n  ]\n}', "updated": "21/05/2025", "created": "21/05/2025", "status": "Ready", "tag": "Workflow"},
        {"id": "J002", "name": "Shopee Share Affiliate.json", "category": "Share", "steps": "8", "content": '{\n  "name": "Shopee Share Affiliate",\n  "actions": [\n    {"type": "open_app", "package": "com.shopee.id"},\n    {"type": "wait", "seconds": 4},\n    {"type": "click", "selector": "share_button"}\n  ]\n}', "updated": "21/05/2025", "created": "21/05/2025", "status": "Ready", "tag": "Workflow"}
    ]
}


class MockVideoPlayer(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(180)
        self.setStyleSheet("background-color: #0B0F19; border-radius: 6px;")
        
    def paintEvent(self, event: object) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Draw mock play button symbol
        painter.setBrush(QColor("#7C3AED"))
        painter.setPen(Qt.PenStyle.NoPen)
        w, h = self.width(), self.height()
        painter.drawEllipse(QPoint(w // 2, h // 2), 24, 24)
        
        painter.setBrush(QColor("#FFFFFF"))
        from PySide6.QtGui import QPolygon
        poly = QPolygon([
            QPoint(w // 2 - 6, h // 2 - 8),
            QPoint(w // 2 - 6, h // 2 + 8),
            QPoint(w // 2 + 10, h // 2)
        ])
        painter.drawPolygon(poly)
        
        # Draw timeline seekbar mock
        painter.setPen(QPen(QColor("#4B5563"), 2))
        painter.drawLine(15, h - 25, w - 15, h - 25)
        painter.setPen(QPen(QColor("#7C3AED"), 2))
        painter.drawLine(15, h - 25, w // 2 - 20, h - 25)
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawEllipse(QPoint(w // 2 - 20, h - 25), 5, 5)


class AssetCard(QFrame):
    clicked = Signal(dict)

    def __init__(self, item: dict[str, str], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.item = item
        self.setObjectName("glassCard")
        self.setStyleSheet("QFrame#glassCard { background: #0B0F19; border: 1px solid #1E293B; border-radius: 6px; } QFrame#glassCard:hover { border-color: #7C3AED; }")
        self.setFixedSize(140, 160)
        
        card_lay = QVBoxLayout(self)
        card_lay.setContentsMargins(8, 8, 8, 8)
        card_lay.setSpacing(4)
        
        # Thumbnail area
        thumb = QLabel()
        thumb.setFixedSize(124, 80)
        thumb.setStyleSheet("background-color: #0F172A; border-radius: 4px; color: #7D8AAB; font-size: 7.5pt;")
        thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        thumb.setText(item.get("sku") or item.get("format") or "Asset")
        card_lay.addWidget(thumb)
        
        # Name
        name_lbl = QLabel(item["name"])
        name_lbl.setStyleSheet("font-weight: bold; font-size: 8pt; color: #FFFFFF;")
        card_lay.addWidget(name_lbl)
        
        # Details row
        details = item.get("duration") or item.get("resolution") or item.get("category") or ""
        det_lbl = QLabel(details)
        det_lbl.setStyleSheet("font-size: 7.5pt; color: #7D8AAB;")
        card_lay.addWidget(det_lbl)

    def mousePressEvent(self, event: object) -> None:
        self.clicked.emit(self.item)


class LibraryPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.current_category = "products"
        self.is_grid_view = True
        self.selected_item: dict[str, str] | None = None
        self.all_items: list[dict[str, str]] = []
        
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Root layout Splitter
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setHandleWidth(1)
        self.splitter.setStyleSheet("QSplitter::handle { background-color: #1E293B; }")
        
        # 1. Explorer Panel (Middle Pane)
        self.explorer_widget = QWidget()
        self.explorer_layout = QVBoxLayout(self.explorer_widget)
        self.explorer_layout.setContentsMargins(16, 16, 16, 16)
        self.explorer_layout.setSpacing(12)
        
        self._build_explorer_header()
        self._build_explorer_toolbar()
        
        # Scroll Area for Grid / List Items representation
        self.items_scroll = QScrollArea()
        self.items_scroll.setWidgetResizable(True)
        self.items_scroll.setObjectName("dashboardScroll")
        self.items_content = QWidget()
        self.items_content.setObjectName("dashboardContent")
        self.items_layout = QVBoxLayout(self.items_content)
        self.items_layout.setContentsMargins(0, 0, 0, 0)
        self.items_layout.setSpacing(10)
        
        self.items_scroll.setWidget(self.items_content)
        self.explorer_layout.addWidget(self.items_scroll, 1)
        
        # Pagination panel
        self._build_pagination_bar()
        
        self.splitter.addWidget(self.explorer_widget)
        
        # 2. Preview Panel (Right Pane)
        self.preview_panel = QFrame()
        self.preview_panel.setObjectName("panelCard")
        self.preview_panel.setFixedWidth(280)
        self.preview_layout = QVBoxLayout(self.preview_panel)
        self.preview_layout.setContentsMargins(12, 12, 12, 12)
        self.preview_layout.setSpacing(10)
        
        self._build_preview_panel()
        self.splitter.addWidget(self.preview_panel)
        
        main_layout.addWidget(self.splitter)
        
        # Load Initial Database Category
        self.set_category("products")
        
    def _clear_layout(self, layout: QLayout) -> None:
        if layout is None:
            return
        while layout.count() > 0:
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
            else:
                sub_layout = item.layout()
                if sub_layout is not None:
                    self._clear_layout(sub_layout)
                    
    def _build_explorer_header(self) -> None:
        header_box = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        
        self.breadcrumb_lbl = QLabel("Library  >  Products")
        self.breadcrumb_lbl.setStyleSheet("font-size: 11pt; font-weight: bold; color: #7C3AED;")
        self.caption_lbl = QLabel("Kelola semua produk affiliate dan konten yang akan digunakan untuk posting.")
        self.caption_lbl.setStyleSheet("font-size: 8.5pt; color: #7D8AAB;")
        
        title_box.addWidget(self.breadcrumb_lbl)
        title_box.addWidget(self.caption_lbl)
        header_box.addLayout(title_box)
        header_box.addStretch()
        
        self.explorer_layout.addLayout(header_box)

    def _build_explorer_toolbar(self) -> None:
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        
        # Add Product Button
        self.add_btn = QPushButton("+ Add Product")
        self.add_btn.setObjectName("primaryButton")
        self.add_btn.setStyleSheet("background-color: #6D28D9; color: #FFFFFF; font-weight: bold; padding: 4px 10px; border-radius: 4px;")
        toolbar.addWidget(self.add_btn)
        
        # Utility buttons
        self.import_btn = QPushButton("📥 Import")
        self.import_btn.setObjectName("toolbarButton")
        self.import_btn.setStyleSheet("color: #7D8AAB; border: 1px solid #1E293B; border-radius: 4px; padding: 4px 8px;")
        toolbar.addWidget(self.import_btn)
        
        self.export_btn = QPushButton("📤 Export")
        self.export_btn.setObjectName("toolbarButton")
        self.export_btn.setStyleSheet("color: #7D8AAB; border: 1px solid #1E293B; border-radius: 4px; padding: 4px 8px;")
        toolbar.addWidget(self.export_btn)
        
        self.delete_btn = QPushButton("🗑️ Delete")
        self.delete_btn.setStyleSheet("color: #EF4444; border: 1px solid #EF4444; border-radius: 4px; padding: 4px 8px; background: transparent;")
        self.delete_btn.setEnabled(False)
        toolbar.addWidget(self.delete_btn)
        
        toolbar.addStretch()
        
        # Search Box
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search products...")
        self.search_box.setFixedWidth(160)
        self.search_box.textChanged.connect(self._on_search_changed)
        toolbar.addWidget(self.search_box)
        
        # Filter Button
        self.filter_btn = QPushButton("Filter")
        self.filter_btn.setStyleSheet("color: #7D8AAB; border: 1px solid #1E293B; border-radius: 4px; padding: 4px 8px;")
        toolbar.addWidget(self.filter_btn)
        
        # Grid/List Toggle Icon Buttons
        self.grid_toggle_btn = QPushButton("Grid")
        self.grid_toggle_btn.setCheckable(True)
        self.grid_toggle_btn.setChecked(True)
        self.grid_toggle_btn.clicked.connect(lambda: self.set_view_style(True))
        
        self.list_toggle_btn = QPushButton("List")
        self.list_toggle_btn.setCheckable(True)
        self.list_toggle_btn.clicked.connect(lambda: self.set_view_style(False))
        
        toolbar.addWidget(self.grid_toggle_btn)
        toolbar.addWidget(self.list_toggle_btn)
        
        self.explorer_layout.addLayout(toolbar)
        
    def _build_pagination_bar(self) -> None:
        pagi = QHBoxLayout()
        
        self.showing_lbl = QLabel("Showing 1 to 12 of 128 products")
        self.showing_lbl.setStyleSheet("color: #7D8AAB; font-size: 8pt;")
        pagi.addWidget(self.showing_lbl)
        
        pagi.addStretch()
        
        prev_btn = QPushButton("<")
        prev_btn.setFixedWidth(24)
        pagi.addWidget(prev_btn)
        
        for p in ["1", "2", "3", "4", "5"]:
            btn = QPushButton(p)
            btn.setFixedWidth(24)
            if p == "1":
                btn.setStyleSheet("background-color: #6D28D9; color: white;")
            pagi.addWidget(btn)
            
        next_btn = QPushButton(">")
        next_btn.setFixedWidth(24)
        pagi.addWidget(next_btn)
        
        self.page_size_combo = QComboBox()
        self.page_size_combo.addItem("24 / page")
        self.page_size_combo.addItem("50 / page")
        self.page_size_combo.setFixedWidth(90)
        pagi.addWidget(self.page_size_combo)
        
        self.explorer_layout.addLayout(pagi)
        
    def _build_preview_panel(self) -> None:
        # Title of Right Panel
        header = QHBoxLayout()
        self.preview_title_lbl = QLabel("Asset Details")
        self.preview_title_lbl.setStyleSheet("font-size: 10pt; font-weight: bold;")
        close_btn = QPushButton("X")
        close_btn.setFixedSize(20, 20)
        close_btn.setStyleSheet("border: none; background: transparent; color: #EF4444; font-weight: bold;")
        header.addWidget(self.preview_title_lbl)
        header.addStretch()
        header.addWidget(close_btn)
        self.preview_layout.addLayout(header)
        
        # 1. Preview Media Stack
        self.preview_stack = QStackedWidget()
        self.preview_stack.setMinimumHeight(150)
        self.preview_stack.setMaximumHeight(200)
        
        self.mock_image_lbl = QLabel()
        self.mock_image_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.mock_image_lbl.setText("No Preview Available")
        self.mock_image_lbl.setStyleSheet("background-color: #0F172A; border-radius: 6px; color: #7D8AAB;")
        
        self.mock_player = MockVideoPlayer()
        
        self.preview_stack.addWidget(self.mock_image_lbl)
        self.preview_stack.addWidget(self.mock_player)
        self.preview_layout.addWidget(self.preview_stack)
        
        # 2. Asset Name & Meta
        name_row = QHBoxLayout()
        self.detail_name_lbl = QLabel("Select an item")
        self.detail_name_lbl.setStyleSheet("font-size: 10.5pt; font-weight: bold;")
        
        self.detail_status_lbl = QLabel("Ready")
        self.detail_status_lbl.setStyleSheet("color: #3DCCAA; background-color: rgba(61, 204, 170, 0.12); padding: 2px 6px; border-radius: 4px; font-weight: bold; font-size: 7.5pt;")
        self.detail_status_lbl.hide()
        
        name_row.addWidget(self.detail_name_lbl)
        name_row.addStretch()
        name_row.addWidget(self.detail_status_lbl)
        self.preview_layout.addLayout(name_row)
        
        # 3. Info Tabs
        tabs_box = QHBoxLayout()
        self.info_tab_btn = QPushButton("Info")
        self.info_tab_btn.setStyleSheet("font-weight: bold; color: #7C3AED; background: transparent; border: none;")
        self.media_tab_btn = QPushButton("Media")
        self.media_tab_btn.setStyleSheet("color: #7D8AAB; background: transparent; border: none;")
        self.caption_tab_btn = QPushButton("Caption")
        self.caption_tab_btn.setStyleSheet("color: #7D8AAB; background: transparent; border: none;")
        
        tabs_box.addWidget(self.info_tab_btn)
        tabs_box.addWidget(self.media_tab_btn)
        tabs_box.addWidget(self.caption_tab_btn)
        tabs_box.addStretch()
        self.preview_layout.addLayout(tabs_box)
        
        # 4. Text/Metadata Scroll View Area
        info_scroll = QScrollArea()
        info_scroll.setWidgetResizable(True)
        info_scroll.setStyleSheet("background: transparent; border: none;")
        
        info_content = QWidget()
        self.info_list_layout = QVBoxLayout(info_content)
        self.info_list_layout.setContentsMargins(0, 0, 0, 0)
        self.info_list_layout.setSpacing(6)
        
        info_scroll.setWidget(info_content)
        self.preview_layout.addWidget(info_scroll, 1)
        
        # 5. Right Panel Bottom Actions
        actions_row = QHBoxLayout()
        edit_btn = QPushButton("Edit Asset")
        edit_btn.setStyleSheet("background-color: #6D28D9; color: white; border-radius: 4px; padding: 4px 10px; font-weight: bold;")
        dup_btn = QPushButton("Duplicate")
        dup_btn.setStyleSheet("border: 1px solid #1E293B; color: #7D8AAB; border-radius: 4px; padding: 4px 10px; background: transparent;")
        del_btn = QPushButton("Delete")
        del_btn.setStyleSheet("border: 1px solid #EF4444; color: #EF4444; border-radius: 4px; padding: 4px 10px; background: transparent;")
        
        actions_row.addWidget(edit_btn)
        actions_row.addWidget(dup_btn)
        actions_row.addWidget(del_btn)
        self.preview_layout.addLayout(actions_row)

    def set_category(self, key: str) -> None:
        self.current_category = key
        self.breadcrumb_lbl.setText(f"Library  >  {key.replace('_', ' ').title()}")
        self.caption_lbl.setText(f"Kelola semua {key.replace('_', ' ')} asset reusable yang digunakan oleh workflows.")
        self.search_box.setPlaceholderText(f"Search {key.replace('_', ' ')}...")
        self.add_btn.setText(f"+ Add {key.replace('_', ' ').rstrip('s').title()}")
        
        self.all_items = LIBRARY_MOCK_DATA.get(key, [])
        self.render_items()
        
        if self.all_items:
            self.select_item(self.all_items[0])
            
    def set_view_style(self, grid: bool) -> None:
        self.is_grid_view = grid
        self.grid_toggle_btn.setChecked(grid)
        self.list_toggle_btn.setChecked(not grid)
        self.render_items()
        
    def render_items(self) -> None:
        # Clear current layout using recursive helper
        self._clear_layout(self.items_layout)
                
        # Generate List View or Grid View
        if self.is_grid_view:
            grid_widget = QWidget()
            from PySide6.QtWidgets import QGridLayout
            grid_lay = QGridLayout(grid_widget)
            grid_lay.setContentsMargins(0, 0, 0, 0)
            grid_lay.setSpacing(12)
            
            for index, item in enumerate(self.all_items):
                card = AssetCard(item, self)
                card.clicked.connect(self.select_item)
                
                row = index // 4
                col = index % 4
                grid_lay.addWidget(card, row, col)
                
            grid_lay.setRowStretch(grid_lay.rowCount(), 1)
            grid_lay.setColumnStretch(4, 1)
            self.items_layout.addWidget(grid_widget)
        else:
            # Render as List View table
            table = QTableWidget(len(self.all_items), 4)
            table.setHorizontalHeaderLabels(["Name", "Type / Format", "Updated", "Status"])
            table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            table.setShowGrid(False)
            table.verticalHeader().setVisible(False)
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            table.setStyleSheet("QTableWidget { background-color: transparent; border: none; } QHeaderView::section { background-color: #0B0F19; border: none; color: #7D8AAB; font-weight: bold; }")
            
            for index, item in enumerate(self.all_items):
                table.setItem(index, 0, QTableWidgetItem(item["name"]))
                table.setItem(index, 1, QTableWidgetItem(item.get("category") or item.get("format") or "Asset"))
                table.setItem(index, 2, QTableWidgetItem(item.get("updated", "")))
                table.setItem(index, 3, QTableWidgetItem(item.get("status", "Ready")))
                
            table.itemSelectionChanged.connect(lambda: self._on_table_selection(table))
            self.items_layout.addWidget(table)
            
    def _on_table_selection(self, table: QTableWidget) -> None:
        rows = table.selectedItems()
        if not rows:
            return
        selected_name = rows[0].text()
        for item in self.all_items:
            if item["name"] == selected_name:
                self.select_item(item)
                break
                
    def select_item(self, item: dict[str, str]) -> None:
        self.selected_item = item
        self.detail_name_lbl.setText(item["name"])
        
        # Set status pill
        status = item.get("status", "Ready")
        self.detail_status_lbl.setText(status)
        self.detail_status_lbl.show()
        
        # Clear details info layout using recursive helper
        self._clear_layout(self.info_list_layout)
                
        # Populate details info
        details = []
        if self.current_category == "products":
            self.preview_stack.setCurrentIndex(0)
            self.mock_image_lbl.setText("📦 Product Thumbnail")
            details = [
                ("SKU / ID", item.get("sku", "")),
                ("Kategori", item.get("category", "")),
                ("Harga", item.get("price", "")),
                ("Komisi", item.get("commission", "")),
                ("Stok", item.get("stock", "")),
                ("Updated", item.get("updated", "")),
                ("Created", item.get("created", ""))
            ]
        elif self.current_category == "videos":
            self.preview_stack.setCurrentIndex(1) # Show Video Player
            details = [
                ("Durasi", item.get("duration", "")),
                ("Resolusi", item.get("resolution", "")),
                ("FPS", item.get("fps", "")),
                ("Codec", item.get("codec", "")),
                ("Size", item.get("size", "")),
                ("Updated", item.get("updated", ""))
            ]
        elif self.current_category == "images":
            self.preview_stack.setCurrentIndex(0)
            self.mock_image_lbl.setText("🖼️ Image Preview")
            details = [
                ("Resolusi", item.get("resolution", "")),
                ("Format", item.get("format", "")),
                ("Size", item.get("size", "")),
                ("Updated", item.get("updated", ""))
            ]
        elif self.current_category in ["captions", "templates"]:
            self.preview_stack.setCurrentIndex(0)
            self.mock_image_lbl.setText("📝 Text Content")
            details = [
                ("Length", f"{len(item.get('text', ''))} chars"),
                ("Kategori", item.get("category", "")),
                ("Content", item.get("text", ""))
            ]
        elif self.current_category == "music":
            self.preview_stack.setCurrentIndex(0)
            self.mock_image_lbl.setText("🎵 Audio Waveform")
            details = [
                ("Durasi", item.get("duration", "")),
                ("Bitrate", item.get("bitrate", "")),
                ("Size", item.get("size", "")),
                ("Updated", item.get("updated", ""))
            ]
        elif self.current_category == "apk_files":
            self.preview_stack.setCurrentIndex(0)
            self.mock_image_lbl.setText("🤖 APK Metadata")
            details = [
                ("Package Name", item.get("package", "")),
                ("Version", item.get("version", "")),
                ("Size", item.get("size", "")),
                ("Signature", item.get("signature", ""))
            ]
        elif self.current_category == "json_workflows":
            self.preview_stack.setCurrentIndex(0)
            self.mock_image_lbl.setText("⚡ Workflow Steps")
            details = [
                ("Steps", item.get("steps", "")),
                ("Category", item.get("category", "")),
                ("JSON Schema", item.get("content", ""))
            ]
            
        for key, val in details:
            row = QHBoxLayout()
            key_lbl = QLabel(key)
            key_lbl.setStyleSheet("color: #7D8AAB; font-size: 8pt;")
            row.addWidget(key_lbl)
            
            if len(val) > 40:
                val_edit = QTextEdit(val)
                val_edit.setReadOnly(True)
                val_edit.setMaximumHeight(80)
                val_edit.setStyleSheet("border: 1px solid #1E293B; background-color: #0F172A; color: #EEF0FF; font-size: 8pt;")
                row.addWidget(val_edit)
            else:
                val_label = QLabel(val)
                val_label.setStyleSheet("font-weight: bold; color: #FFFFFF; font-size: 8pt;")
                row.addStretch()
                row.addWidget(val_label)
                
            self.info_list_layout.addLayout(row)
            
    def _on_search_changed(self, text: str) -> None:
        text = text.lower().strip()
        category_items = LIBRARY_MOCK_DATA.get(self.current_category, [])
        if not text:
            self.all_items = category_items
        else:
            self.all_items = [i for i in category_items if text in i["name"].lower() or text in i.get("sku", "").lower()]
        self.render_items()
