"""KugaDiag — Ford Kuga için Windows 11 Fluent tarzı ELM327 USB V1.5 Arıza Tespit Arayüzü."""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from elm327_client import ELM327Client, EcuInfo
from elm327_sim import (
    SCENARIOS,
    VEHICLE_PROFILES,
    SerialELM327Transport,
    SimulatedELM327Transport,
    VEHICLE_CATALOG,
    list_serial_ports,
    profile_catalog_location,
)
from obd_protocol import DTC_DATABASE, PIDS, PID_BY_CODE, lookup_dtc
from widgets import ArcGaugeWidget, KpiCard, LiveTelemetryChart

WMI_MAP = {
    "WF0": "Ford Werke GmbH (Avrupa / Valencia)",
    "1FA": "Ford Motor Company (ABD)",
    "NM0": "Ford Otosan (Türkiye)",
}


def build_qss(dark: bool) -> str:
    if dark:
        bg = "#1C1C1C"
        surface = "#242424"
        card = "#2B2B2B"
        border = "#383838"
        text = "#F5F5F5"
        muted = "#B0B0B0"
        subtle = "#2F2F2F"
        hover = "#353535"
        accent = "#4CC2FF"
        accent_bg = "#0067C0"
        accent_hover = "#1A7FD4"
        nav_active = "#323232"
        input_bg = "#202020"
        term_bg = "#141414"
        term_fg = "#E6E6E6"
    else:
        bg = "#F3F3F3"
        surface = "#F9F9F9"
        card = "#FFFFFF"
        border = "#E5E5E5"
        text = "#1B1B1B"
        muted = "#5F6368"
        subtle = "#EFEFEF"
        hover = "#EAEAEA"
        accent = "#0067C0"
        accent_bg = "#0067C0"
        accent_hover = "#005A9E"
        nav_active = "#EAEFF5"
        input_bg = "#FFFFFF"
        term_bg = "#FFFFFF"
        term_fg = "#1B1B1B"

    return f"""
* {{
    font-family: "Segoe UI Variable Text", "Segoe UI", Arial, sans-serif;
    color: {text};
}}
QMainWindow, QWidget#RootWidget {{
    background-color: {bg};
}}
QFrame#Sidebar {{
    background-color: {surface};
    border-right: 1px solid {border};
}}
QFrame#TopBar {{
    background-color: {surface};
    border-bottom: 1px solid {border};
}}
QFrame#StatusBarFrame {{
    background-color: {surface};
    border-top: 1px solid {border};
}}
QFrame#Card, QFrame#KpiCard {{
    background-color: {card};
    border: 1px solid {border};
    border-radius: 8px;
}}
QGroupBox {{
    background-color: {card};
    border: 1px solid {border};
    border-radius: 8px;
    margin-top: 18px;
    padding: 14px 12px 12px 12px;
    font-weight: 600;
    color: {text};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    top: 2px;
    padding: 0 4px;
    color: {accent};
    background-color: transparent;
}}
QLabel {{
    background-color: transparent;
}}
QLabel#KpiTitle {{
    color: {muted};
    font-size: 11px;
    font-weight: 600;
}}
QLabel#KpiValue {{
    color: {text};
    font-size: 22px;
    font-weight: 700;
}}
QPushButton#NavBtn {{
    text-align: left;
    padding: 9px 12px;
    border-radius: 6px;
    border: 1px solid transparent;
    border-left: 3px solid transparent;
    background-color: transparent;
    color: {text};
    font-size: 13px;
    font-weight: 400;
}}
QPushButton#NavBtn:hover {{
    background-color: {hover};
}}
QPushButton#NavBtn:checked {{
    background-color: {nav_active};
    border-left: 3px solid {accent};
    color: {accent};
    font-weight: 600;
}}
QPushButton#PrimaryBtn {{
    background-color: {accent_bg};
    border: 1px solid {accent_bg};
    border-radius: 6px;
    color: #FFFFFF;
    font-weight: 600;
    padding: 7px 14px;
}}
QPushButton#PrimaryBtn:hover {{
    background-color: {accent_hover};
}}
QPushButton#DangerBtn {{
    background-color: #C42B1C;
    border: 1px solid #C42B1C;
    border-radius: 6px;
    color: #FFFFFF;
    font-weight: 600;
    padding: 7px 14px;
}}
QPushButton#DangerBtn:hover {{
    background-color: #A82216;
}}
QPushButton#SecondaryBtn {{
    background-color: {card};
    border: 1px solid {border};
    border-bottom: 1px solid {'#4A4A4A' if dark else '#D0D0D0'};
    border-radius: 6px;
    color: {text};
    font-weight: 500;
    padding: 6px 12px;
}}
QPushButton#SecondaryBtn:hover {{
    background-color: {subtle};
}}
QPushButton#SecondaryBtn:checked {{
    background-color: {accent_bg};
    border: 1px solid {accent_bg};
    color: #FFFFFF;
}}
QLineEdit, QComboBox {{
    background-color: {input_bg};
    border: 1px solid {border};
    border-bottom: 1px solid {'#5A5A5A' if dark else '#BFBFBF'};
    border-radius: 5px;
    padding: 6px 10px;
    color: {text};
    font-size: 12px;
}}
QLineEdit:focus, QComboBox:focus {{
    border-bottom: 2px solid {accent};
}}
QComboBox QAbstractItemView {{
    background-color: {card};
    border: 1px solid {border};
    selection-background-color: {accent_bg};
    selection-color: #FFFFFF;
}}
QTableWidget {{
    background-color: {card};
    alternate-background-color: {surface};
    border: 1px solid {border};
    border-radius: 8px;
    gridline-color: {border};
    font-size: 12px;
}}
QTableWidget::item {{
    padding: 5px 8px;
}}
QTableWidget::item:selected {{
    background-color: {nav_active};
    color: {text};
}}
QHeaderView::section {{
    background-color: {surface};
    color: {muted};
    border: none;
    border-bottom: 1px solid {border};
    padding: 7px 8px;
    font-weight: 600;
    font-size: 11px;
}}
QPlainTextEdit#Terminal {{
    background-color: {term_bg};
    border: 1px solid {border};
    border-radius: 8px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 12px;
    padding: 8px;
    color: {term_fg};
}}
QScrollArea, QScrollArea > QWidget > QWidget, QWidget#SimContainer {{
    border: none;
    background-color: {bg};
}}
QSlider::groove:horizontal {{
    height: 4px;
    background: {'#444444' if dark else '#D6D6D6'};
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    background: {accent};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {card};
    border: 2px solid {accent};
    width: 16px;
    height: 16px;
    margin: -7px 0;
    border-radius: 9px;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: {'#555555' if dark else '#C4C4C4'};
    border-radius: 4px;
    min-height: 24px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
"""


class MainWindow(QMainWindow):
    def __init__(self, auto_connect: bool = True) -> None:
        super().__init__()
        self.setWindowTitle("KugaDiag — Ford Kuga 2018 1.5 EcoBoost 4x4 (182 HP)")
        self.resize(1340, 840)
        self.setMinimumSize(1080, 700)

        self._dark = False
        self.sim_transport = SimulatedELM327Transport("kuga_2018_ecoboost_182")
        self.client = ELM327Client(self)
        self.client.connected.connect(self._on_connected)
        self.client.disconnected.connect(self._on_disconnected)
        self.client.connection_error.connect(self._on_conn_error)
        self.client.telemetry_updated.connect(self._on_telemetry)
        self.client.dtcs_updated.connect(self._on_dtcs_updated)
        self.client.dtcs_cleared.connect(self._on_dtcs_cleared)
        self.client.raw_log.connect(self._append_terminal)
        self.client.stats_updated.connect(self._on_stats)

        self._pid_stats: dict[str, list[float]] = {}
        self._active_dtcs: list[str] = []
        self._pending_dtcs: list[str] = []
        self._latest_values: dict[str, float] = {}
        self._connected = False
        self._terminal_lines = 0
        self._dyno_up = False
        self._dyno_down = False
        self._dyno_throttle = 0.0
        self._dyno_brake = 0.0
        self._dyno_gear = 1
        self._dyno_timer = QTimer(self)
        self._dyno_timer.setInterval(50)
        self._dyno_timer.timeout.connect(self._dyno_tick)

        self._build_ui()
        self._apply_theme(dark=False)
        self._apply_live_chart_selection()
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

        if auto_connect:
            QTimer.singleShot(250, self._connect_clicked)

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("RootWidget")
        self.setCentralWidget(root)

        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        outer.addWidget(self._build_sidebar())

        right = QWidget()
        r_layout = QVBoxLayout(right)
        r_layout.setContentsMargins(0, 0, 0, 0)
        r_layout.setSpacing(0)

        r_layout.addWidget(self._build_topbar())

        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_dashboard_page())
        self.pages.addWidget(self._build_live_data_page())
        self.pages.addWidget(self._build_dtc_page())
        self.pages.addWidget(self._build_vehicle_page())
        self.pages.addWidget(self._build_terminal_page())
        self.pages.addWidget(self._build_simulator_page())
        r_layout.addWidget(self.pages, 1)

        r_layout.addWidget(self._build_statusbar())
        outer.addWidget(right, 1)

        self.nav_buttons[0].setChecked(True)
        self._update_mil_pill(0)

    def _build_sidebar(self) -> QFrame:
        sb = QFrame()
        sb.setObjectName("Sidebar")
        sb.setFixedWidth(252)
        lay = QVBoxLayout(sb)
        lay.setContentsMargins(12, 16, 12, 14)
        lay.setSpacing(6)

        # Ford Kuga brand header
        brand_row = QHBoxLayout()
        oval = QLabel("Ford")
        oval.setFixedSize(56, 26)
        oval.setAlignment(Qt.AlignmentFlag.AlignCenter)
        oval.setStyleSheet(
            "background-color: #003478; color: #FFFFFF; border-radius: 13px;"
            "font-size: 12px; font-weight: 700; font-style: italic; border: 1.5px solid #B6C6DC;"
        )
        brand_row.addWidget(oval)
        title_box = QVBoxLayout()
        title_box.setSpacing(0)
        b_lbl = QLabel("KugaDiag")
        b_lbl.setStyleSheet("font-size: 16px; font-weight: 700;")
        s_lbl = QLabel("ELM327 USB V1.5 • OBD-II")
        s_lbl.setStyleSheet("font-size: 10px; color: #5F6368;")
        title_box.addWidget(b_lbl)
        title_box.addWidget(s_lbl)
        brand_row.addLayout(title_box)
        brand_row.addStretch()
        lay.addLayout(brand_row)
        lay.addSpacing(6)

        # Connection card
        conn_card = QFrame()
        conn_card.setObjectName("Card")
        c_lay = QVBoxLayout(conn_card)
        c_lay.setContentsMargins(10, 10, 10, 10)
        c_lay.setSpacing(7)

        hdr = QHBoxLayout()
        self.conn_led = QLabel("●")
        self.conn_led.setStyleSheet("color: #8A8A8A; font-size: 11px;")
        self.conn_state_lbl = QLabel("Bağlı Değil")
        self.conn_state_lbl.setStyleSheet("font-size: 11px; font-weight: 600;")
        hdr.addWidget(self.conn_led)
        hdr.addWidget(self.conn_state_lbl)
        hdr.addStretch()
        self.can_lbl = QLabel("HS-CAN")
        self.can_lbl.setStyleSheet(
            "background-color: #E6F0FA; color: #0057B8; border-radius: 4px;"
            "padding: 2px 6px; font-size: 10px; font-weight: 700;"
        )
        hdr.addWidget(self.can_lbl)
        c_lay.addLayout(hdr)

        self.port_combo = QComboBox()
        self._refresh_ports()
        c_lay.addWidget(self.port_combo)

        row_b = QHBoxLayout()
        self.baud_combo = QComboBox()
        self.baud_combo.addItems(["38400 bps", "115200 bps", "9600 bps"])
        self.refresh_ports_btn = QPushButton("↻")
        self.refresh_ports_btn.setObjectName("SecondaryBtn")
        self.refresh_ports_btn.setFixedWidth(34)
        self.refresh_ports_btn.setToolTip("COM portlarını yenile")
        self.refresh_ports_btn.clicked.connect(self._refresh_ports)
        row_b.addWidget(self.baud_combo, 1)
        row_b.addWidget(self.refresh_ports_btn)
        c_lay.addLayout(row_b)

        self.connect_btn = QPushButton("Bağlan")
        self.connect_btn.setObjectName("PrimaryBtn")
        self.connect_btn.clicked.connect(self._toggle_connection)
        c_lay.addWidget(self.connect_btn)

        lay.addWidget(conn_card)
        lay.addSpacing(8)

        nav_lbl = QLabel("TANI MENÜSÜ")
        nav_lbl.setStyleSheet("color: #7A7A7A; font-size: 10px; font-weight: 600; padding-left: 8px;")
        lay.addWidget(nav_lbl)

        self.nav_titles = [
            "Gösterge Paneli",
            "Canlı Veriler (PID)",
            "Arıza Kodları (DTC)",
            "Araç && ECU Bilgisi",
            "ELM327 Terminal",
            "Simülatör Kontrolü",
        ]
        icons = ["◉", "∿", "⚠", "▤", ">_", "⚙"]
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons: list[QPushButton] = []
        for idx, (icon, label) in enumerate(zip(icons, self.nav_titles)):
            btn = QPushButton(f"  {icon}   {label}")
            btn.setObjectName("NavBtn")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, i=idx: self._switch_page(i))
            self.nav_group.addButton(btn, idx)
            self.nav_buttons.append(btn)
            lay.addWidget(btn)

        lay.addStretch()

        # Theme switcher
        self.theme_btn = QPushButton("🌙  Koyu Temaya Geç")
        self.theme_btn.setObjectName("SecondaryBtn")
        self.theme_btn.clicked.connect(self._toggle_theme)
        lay.addWidget(self.theme_btn)

        # Simulation info note
        self.sim_note = QFrame()
        self.sim_note.setObjectName("Card")
        sn_lay = QVBoxLayout(self.sim_note)
        sn_lay.setContentsMargins(10, 8, 10, 8)
        sn_t = QLabel("SİMÜLASYON MODU")
        sn_t.setStyleSheet("color: #0067C0; font-size: 10px; font-weight: 700;")
        sn_d = QLabel("Ford Kuga sanal ECU aktif. Kablo geldiğinde COM portunu seçin.")
        sn_d.setWordWrap(True)
        sn_d.setStyleSheet("color: #5F6368; font-size: 10px;")
        sn_lay.addWidget(sn_t)
        sn_lay.addWidget(sn_d)
        lay.addWidget(self.sim_note)

        return sb

    def _build_topbar(self) -> QFrame:
        tb = QFrame()
        tb.setObjectName("TopBar")
        tb.setFixedHeight(58)
        lay = QHBoxLayout(tb)
        lay.setContentsMargins(20, 0, 20, 0)
        lay.setSpacing(10)

        self.page_title_lbl = QLabel(self.nav_titles[0])
        self.page_title_lbl.setStyleSheet("font-size: 19px; font-weight: 700;")
        lay.addWidget(self.page_title_lbl)

        self.top_profile_combo = QComboBox()
        self.top_profile_combo.setFixedHeight(30)
        self.top_profile_combo.setMinimumWidth(280)
        self.top_profile_combo.setMaximumWidth(400)
        for k, p in VEHICLE_PROFILES.items():
            self.top_profile_combo.addItem(f"{p.name} • {p.engine.split('—')[0].strip()}", k)
        self.top_profile_combo.setStyleSheet(
            "QComboBox {"
            "  background-color: #EEF2F5; border: 1px solid #D8DFE6; border-radius: 15px;"
            "  padding: 0 12px; color: #1B1B1B; font-size: 11px; font-weight: 600;"
            "}"
            "QComboBox:hover { background-color: #E3EAF0; border-color: #B8C4D0; }"
            "QComboBox::drop-down { border: none; width: 22px; }"
            "QComboBox QAbstractItemView { font-size: 11px; padding: 4px; }"
        )
        self.top_profile_combo.currentIndexChanged.connect(self._on_top_profile_changed)
        lay.addWidget(self.top_profile_combo)

        lay.addStretch()

        self.top_boost_pill = QLabel("Turbo: — bar")
        self.top_boost_pill.setFixedHeight(30)
        self.top_boost_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.top_boost_pill.setStyleSheet(
            "background-color: #E6F0FA; border: 1px solid #C5DCF5; border-radius: 15px;"
            "padding: 0 12px; color: #0057B8; font-size: 11px; font-weight: 700;"
        )
        lay.addWidget(self.top_boost_pill)

        self.top_volt_pill = QLabel("Akü: — V")
        self.top_volt_pill.setFixedHeight(30)
        self.top_volt_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.top_volt_pill.setStyleSheet(
            "background-color: #EEF2F5; border: 1px solid #D8DFE6; border-radius: 15px;"
            "padding: 0 12px; color: #1B1B1B; font-size: 11px; font-weight: 700;"
        )
        lay.addWidget(self.top_volt_pill)

        self.mil_pill = QPushButton("✓ MIL KAPALI")
        self.mil_pill.setFixedHeight(30)
        self.mil_pill.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mil_pill.clicked.connect(lambda: self._switch_page(2))
        lay.addWidget(self.mil_pill)

        self.scenario_badge = QLabel("Şehir İçi Sürüş")
        self.scenario_badge.setFixedHeight(30)
        self.scenario_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scenario_badge.setStyleSheet(
            "background-color: #0067C0; border-radius: 15px;"
            "padding: 0 12px; color: #FFFFFF; font-size: 11px; font-weight: 600;"
        )
        lay.addWidget(self.scenario_badge)

        return tb

    def _build_statusbar(self) -> QFrame:
        sb = QFrame()
        sb.setObjectName("StatusBarFrame")
        sb.setFixedHeight(30)
        lay = QHBoxLayout(sb)
        lay.setContentsMargins(16, 0, 16, 0)
        lay.setSpacing(16)

        self.status_msg = QLabel("Hazır.")
        self.status_msg.setStyleSheet("color: #5F6368; font-size: 11px;")
        lay.addWidget(self.status_msg)
        lay.addStretch()

        self.hz_lbl = QLabel("0.0 Hz")
        self.hz_lbl.setStyleSheet("color: #0067C0; font-size: 11px; font-weight: 600;")
        self.txrx_lbl = QLabel("TX: 0  |  RX: 0  |  Hata: 0")
        self.txrx_lbl.setStyleSheet("color: #5F6368; font-size: 11px; font-family: Consolas, monospace;")
        lay.addWidget(self.hz_lbl)
        lay.addWidget(self.txrx_lbl)
        return sb

    # ---------------- PAGE 1: DASHBOARD ----------------
    def _build_dashboard_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(12)

        # Windows 11 InfoBar style DTC alert banner
        self.dtc_banner = QFrame()
        self.dtc_banner.setObjectName("DtcBanner")
        b_lay = QHBoxLayout(self.dtc_banner)
        b_lay.setContentsMargins(14, 9, 14, 9)
        self.dtc_banner_lbl = QLabel("Ford Kuga arıza hafızası okunuyor...")
        self.dtc_banner_lbl.setStyleSheet("font-size: 12px; font-weight: 600;")
        b_lay.addWidget(self.dtc_banner_lbl)
        b_lay.addStretch()
        self.go_dtc_btn = QPushButton("Arıza Kodlarını Gör")
        self.go_dtc_btn.setObjectName("DangerBtn")
        self.go_dtc_btn.clicked.connect(lambda: self._switch_page(2))
        b_lay.addWidget(self.go_dtc_btn)
        lay.addWidget(self.dtc_banner)

        # Hero gauges row
        gauges_row = QHBoxLayout()
        gauges_row.setSpacing(12)
        self.gauge_rpm = ArcGaugeWidget("Motor Devri", "rpm", 0, 7000, warn_val=5600, crit_val=6200, accent="#0067C0", major_ticks=7)
        self.gauge_speed = ArcGaugeWidget("Araç Hızı", "km/h", 0, 240, warn_val=170, crit_val=210, accent="#0F7B0F", major_ticks=6)
        self.gauge_coolant = ArcGaugeWidget("Hararet (ECT)", "°C", 40, 130, warn_val=104, crit_val=112, accent="#6B4C9A", major_ticks=6)
        gauges_row.addWidget(self.gauge_rpm, 3)
        gauges_row.addWidget(self.gauge_speed, 3)
        gauges_row.addWidget(self.gauge_coolant, 2)
        lay.addLayout(gauges_row, 5)

        # KPI row tailored for 2018 1.5 EcoBoost 182 HP
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(12)
        self.kpi_boost = KpiCard("Turbo Takviye", "bar", "#0067C0")
        self.kpi_rail = KpiCard("Yakıt Rayı (FRP)", "bar", "#6B4C9A")
        self.kpi_load = KpiCard("Motor Yükü", "%", "#0078D4")
        self.kpi_ltft = KpiCard("Yakıt Düz. (LTFT)", "%", "#0F7B0F")
        self.kpi_volt = KpiCard("Akü / BMS", "V", "#C47D00")
        for card in (self.kpi_boost, self.kpi_rail, self.kpi_load, self.kpi_ltft, self.kpi_volt):
            kpi_row.addWidget(card)
        lay.addLayout(kpi_row)

        # Live chart
        self.dash_chart = LiveTelemetryChart("Anlık Motor Devri, Araç Hızı ve Turbo (MAP)")
        self.dash_chart.configure_series([
            ("010C", "RPM", "#0067C0", 0, 7000),
            ("010D", "Hız (km/h)", "#0F7B0F", 0, 220),
            ("010B", "MAP (kPa)", "#C47D00", 0, 255),
        ])
        lay.addWidget(self.dash_chart, 4)
        return page

    # ---------------- PAGE 2: LIVE DATA ----------------
    def _build_live_data_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)

        toolbar = QHBoxLayout()
        self.pid_search = QLineEdit()
        self.pid_search.setPlaceholderText("Sensör adı veya PID ara... (ör: MAP, Turbo, MAF, 010C)")
        self.pid_search.textChanged.connect(self._filter_pid_table)
        toolbar.addWidget(self.pid_search, 2)

        self.cat_filter = QComboBox()
        cats = ["Tüm Kategoriler"] + sorted({p.category for p in PIDS})
        self.cat_filter.addItems(cats)
        self.cat_filter.currentTextChanged.connect(self._filter_pid_table)
        toolbar.addWidget(self.cat_filter)

        reset_stats_btn = QPushButton("Min/Max Sıfırla")
        reset_stats_btn.setObjectName("SecondaryBtn")
        reset_stats_btn.clicked.connect(self._reset_pid_stats)
        toolbar.addWidget(reset_stats_btn)

        self.pause_poll_btn = QPushButton("Duraklat")
        self.pause_poll_btn.setObjectName("SecondaryBtn")
        self.pause_poll_btn.setCheckable(True)
        self.pause_poll_btn.toggled.connect(self._toggle_polling)
        toolbar.addWidget(self.pause_poll_btn)
        lay.addLayout(toolbar)

        splitter = QSplitter(Qt.Orientation.Vertical)

        self.pid_table = QTableWidget(len(PIDS), 8)
        self.pid_table.setAlternatingRowColors(True)
        self.pid_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.pid_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.pid_table.verticalHeader().setVisible(False)
        self.pid_table.setHorizontalHeaderLabels(
            ["PID", "Sensör Adı", "Kategori", "Anlık", "Birim", "Min", "Max", "Durum"]
        )
        hdr = self.pid_table.horizontalHeader()
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for col in (0, 2, 3, 4, 5, 6, 7):
            hdr.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)

        self._pid_row_map: dict[str, int] = {}
        for r, spec in enumerate(PIDS):
            self._pid_row_map[spec.code] = r
            self.pid_table.setItem(r, 0, QTableWidgetItem(spec.code))
            self.pid_table.setItem(r, 1, QTableWidgetItem(spec.name))
            self.pid_table.setItem(r, 2, QTableWidgetItem(spec.category))
            self.pid_table.setItem(r, 3, QTableWidgetItem("—"))
            self.pid_table.setItem(r, 4, QTableWidgetItem(spec.unit))
            self.pid_table.setItem(r, 5, QTableWidgetItem("—"))
            self.pid_table.setItem(r, 6, QTableWidgetItem("—"))
            self.pid_table.setItem(r, 7, QTableWidgetItem("Bekleniyor"))

        splitter.addWidget(self.pid_table)

        chart_wrap = QWidget()
        cw_lay = QVBoxLayout(chart_wrap)
        cw_lay.setContentsMargins(0, 8, 0, 0)
        cw_lay.setSpacing(8)

        sel_row = QHBoxLayout()
        sel_row.addWidget(QLabel("Grafik Kanal 1:"))
        self.ch1_combo = QComboBox()
        self.ch2_combo = QComboBox()
        for spec in PIDS:
            label = f"{spec.code} — {spec.short_name} ({spec.unit})"
            self.ch1_combo.addItem(label, spec.code)
            self.ch2_combo.addItem(label, spec.code)
        self.ch1_combo.setCurrentIndex(0)  # RPM
        self.ch2_combo.setCurrentIndex(5)  # MAP / Turbo
        self.ch1_combo.currentIndexChanged.connect(self._apply_live_chart_selection)
        self.ch2_combo.currentIndexChanged.connect(self._apply_live_chart_selection)
        sel_row.addWidget(self.ch1_combo, 1)
        sel_row.addWidget(QLabel("Kanal 2:"))
        sel_row.addWidget(self.ch2_combo, 1)
        cw_lay.addLayout(sel_row)

        self.live_chart = LiveTelemetryChart("Seçili Sensör Grafiği")
        cw_lay.addWidget(self.live_chart, 1)
        splitter.addWidget(chart_wrap)
        splitter.setSizes([410, 260])

        lay.addWidget(splitter, 1)
        return page

    # ---------------- PAGE 3: DTC SCANNER ----------------
    def _build_dtc_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)

        bar = QHBoxLayout()
        read_btn = QPushButton("Arıza Kodlarını Oku (Mode 03 / 07)")
        read_btn.setObjectName("PrimaryBtn")
        read_btn.clicked.connect(self.client.request_read_dtcs)
        bar.addWidget(read_btn)

        clear_btn = QPushButton("Kodları Temizle (Mode 04)")
        clear_btn.setObjectName("DangerBtn")
        clear_btn.clicked.connect(self._confirm_clear_dtcs)
        bar.addWidget(clear_btn)

        export_btn = QPushButton("Rapor Kaydet")
        export_btn.setObjectName("SecondaryBtn")
        export_btn.clicked.connect(self._export_dtc_report)
        bar.addWidget(export_btn)

        bar.addStretch()
        self.dtc_summary_lbl = QLabel("Aktif: 0  |  Bekleyen: 0")
        self.dtc_summary_lbl.setStyleSheet("color: #5F6368; font-size: 12px; font-weight: 600;")
        bar.addWidget(self.dtc_summary_lbl)
        lay.addLayout(bar)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.dtc_table = QTableWidget(0, 5)
        self.dtc_table.setAlternatingRowColors(True)
        self.dtc_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.dtc_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.dtc_table.verticalHeader().setVisible(False)
        self.dtc_table.setHorizontalHeaderLabels(["Kod", "Tür", "Önem", "Sistem", "Açıklama"])
        hdr = self.dtc_table.horizontalHeader()
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        for col in (0, 1, 2, 3):
            hdr.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.dtc_table.itemSelectionChanged.connect(self._show_selected_dtc_detail)
        splitter.addWidget(self.dtc_table)

        detail = QFrame()
        detail.setObjectName("Card")
        detail.setMinimumWidth(340)
        d_lay = QVBoxLayout(detail)
        d_lay.setContentsMargins(16, 16, 16, 16)
        d_lay.setSpacing(8)

        self.dtc_detail_code = QLabel("Kod Seçin")
        self.dtc_detail_code.setStyleSheet("font-size: 22px; font-weight: 700; color: #0067C0;")
        d_lay.addWidget(self.dtc_detail_code)

        self.dtc_detail_title = QLabel("Ford Kuga arıza açıklaması ve kontrol adımları burada görünür.")
        self.dtc_detail_title.setWordWrap(True)
        self.dtc_detail_title.setStyleSheet("font-size: 13px; font-weight: 600;")
        d_lay.addWidget(self.dtc_detail_title)

        self.dtc_detail_meta = QLabel("")
        self.dtc_detail_meta.setStyleSheet("color: #5F6368; font-size: 11px;")
        d_lay.addWidget(self.dtc_detail_meta)

        self.dtc_detail_body = QPlainTextEdit()
        self.dtc_detail_body.setReadOnly(True)
        self.dtc_detail_body.setObjectName("Terminal")
        d_lay.addWidget(self.dtc_detail_body, 1)

        splitter.addWidget(detail)
        splitter.setSizes([720, 350])
        lay.addWidget(splitter, 1)
        return page

    # ---------------- PAGE 4: VEHICLE & ECU ----------------
    def _build_vehicle_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(12)

        top_row = QHBoxLayout()
        refresh_info = QPushButton("ECU Bilgilerini Yenile")
        refresh_info.setObjectName("PrimaryBtn")
        refresh_info.clicked.connect(self.client.request_refresh_info)
        top_row.addWidget(refresh_info)
        top_row.addStretch()
        self.can_info_lbl = QLabel("HS-CAN: PCM/ABS/TCM  •  MS-CAN: BCM/IPC/RCM")
        self.can_info_lbl.setStyleSheet("color: #0067C0; font-size: 12px; font-weight: 600;")
        top_row.addWidget(self.can_info_lbl)
        lay.addLayout(top_row)

        grid = QGridLayout()
        grid.setSpacing(10)
        self.info_cards: dict[str, KpiCard] = {}
        specs = [
            ("model", "Araç / Nesil", "", "#0067C0"),
            ("engine", "Motor / Çekiş", "", "#0F7B0F"),
            ("vin", "Şasi No (VIN)", "", "#6B4C9A"),
            ("wmi", "Üretim / WMI", "", "#C47D00"),
            ("ecu", "PCM / Kontrol Ünitesi", "", "#0078D4"),
            ("adapter", "Adaptör & Protokol", "", "#0067C0"),
        ]
        for i, (key, title, unit, color) in enumerate(specs):
            card = KpiCard(title, unit, color)
            card.value_lbl.setStyleSheet("font-size: 14px; font-weight: 700;")
            self.info_cards[key] = card
            grid.addWidget(card, i // 2, i % 2)
        lay.addLayout(grid)

        # EcoBoost & 4x4 AWD status summary
        ford_box = QGroupBox("1.5 EcoBoost GDI && 4x4 AWD Teknik Özeti")
        fb_lay = QHBoxLayout(ford_box)
        self.ecob_card_frp = KpiCard("Yakıt Rayı (FRP)", "bar", "#6B4C9A")
        self.ecob_card_timing = KpiCard("Ateşleme Avansı", "°", "#C47D00")
        self.ecob_card_awd = KpiCard("AWD Arka Tork (Sim)", "%", "#0F7B0F")
        self.ecob_card_bus = KpiCard("ELM327 Anahtar", "", "#0067C0")
        self.ecob_card_bus.value_lbl.setStyleSheet("font-size: 15px; font-weight: 700;")
        for c in (self.ecob_card_frp, self.ecob_card_timing, self.ecob_card_awd, self.ecob_card_bus):
            fb_lay.addWidget(c)
        lay.addWidget(ford_box)

        # I/M Readiness monitors
        im_box = QGroupBox("I/M Emisyon Hazırlık Monitörleri (Mode 01 PID 01)")
        im_grid = QGridLayout(im_box)
        im_grid.setSpacing(8)
        monitors = [
            ("Tekleme (Misfire)", True),
            ("Yakıt Sistemi (GDI)", True),
            ("Kapsamlı Bileşenler", True),
            ("Katalizör (Bank 1)", False),
            ("Isıtmalı Katalizör", True),
            ("O2 / Lambda Sensörü", True),
            ("EVAP Kanister", True),
            ("Boost / Turbo", True),
        ]
        for idx, (name, ok) in enumerate(monitors):
            lbl = QLabel(f"{'✓ HAZIR' if ok else '● BEKLİYOR'}  —  {name}")
            if ok:
                lbl.setStyleSheet(
                    "background-color: #DFF6DD; border: 1px solid #9FD89F; color: #0F7B0F;"
                    "border-radius: 6px; padding: 8px 10px; font-weight: 600; font-size: 12px;"
                )
            else:
                lbl.setStyleSheet(
                    "background-color: #FFF4CE; border: 1px solid #EBD08A; color: #9D5D00;"
                    "border-radius: 6px; padding: 8px 10px; font-weight: 600; font-size: 12px;"
                )
            im_grid.addWidget(lbl, idx // 4, idx % 4)
        lay.addWidget(im_box)

        lay.addStretch()
        return page

    # ---------------- PAGE 5: TERMINAL ----------------
    def _build_terminal_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)

        quick_row = QHBoxLayout()
        quick_lbl = QLabel("Hızlı Komutlar:")
        quick_lbl.setStyleSheet("color: #5F6368; font-weight: 600;")
        quick_row.addWidget(quick_lbl)
        for cmd in ("ATZ", "ATI", "ATRV", "ATDP", "0100", "010C", "010B", "03", "07", "0902"):
            b = QPushButton(cmd)
            b.setObjectName("SecondaryBtn")
            b.clicked.connect(lambda checked=False, c=cmd: self._send_terminal_cmd(c))
            quick_row.addWidget(b)
        quick_row.addStretch()
        clear_btn = QPushButton("Temizle")
        clear_btn.setObjectName("SecondaryBtn")
        clear_btn.clicked.connect(self._clear_terminal)
        quick_row.addWidget(clear_btn)
        lay.addLayout(quick_row)

        self.terminal = QPlainTextEdit()
        self.terminal.setObjectName("Terminal")
        self.terminal.setReadOnly(True)
        lay.addWidget(self.terminal, 1)

        input_row = QHBoxLayout()
        self.cmd_input = QLineEdit()
        self.cmd_input.setPlaceholderText("AT veya OBD-II hex komutu yazın (ör: ATRV, 010C, 03, 04, 0902)...")
        self.cmd_input.setStyleSheet("font-family: Consolas, monospace; font-size: 12px;")
        self.cmd_input.returnPressed.connect(lambda: self._send_terminal_cmd(self.cmd_input.text()))
        send_btn = QPushButton("Gönder")
        send_btn.setObjectName("PrimaryBtn")
        send_btn.clicked.connect(lambda: self._send_terminal_cmd(self.cmd_input.text()))
        input_row.addWidget(self.cmd_input, 1)
        input_row.addWidget(send_btn)
        lay.addLayout(input_row)
        return page

    # ---------------- PAGE 6: SIMULATOR CONTROL ----------------
    def _build_simulator_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        container = QWidget()
        container.setObjectName("SimContainer")
        lay = QVBoxLayout(container)
        lay.setContentsMargins(18, 14, 18, 16)
        lay.setSpacing(12)

        top_grid = QHBoxLayout()
        top_grid.setSpacing(12)

        prof_box = QGroupBox("Marka / Model / Motor")
        pb_lay = QVBoxLayout(prof_box)
        profile_grid = QHBoxLayout()
        self.profile_brand_combo = QComboBox()
        self.profile_model_combo = QComboBox()
        self.profile_engine_combo = QComboBox()
        self.profile_brand_combo.setMinimumWidth(150)
        self.profile_model_combo.setMinimumWidth(180)
        self.profile_engine_combo.setMinimumWidth(260)
        self.profile_brand_combo.currentIndexChanged.connect(self._on_profile_brand_changed)
        self.profile_model_combo.currentIndexChanged.connect(self._on_profile_model_changed)
        self.profile_engine_combo.currentIndexChanged.connect(self._on_profile_engine_changed)
        profile_grid.addWidget(self.profile_brand_combo)
        profile_grid.addWidget(self.profile_model_combo)
        profile_grid.addWidget(self.profile_engine_combo)
        pb_lay.addLayout(profile_grid)
        self.profile_desc_lbl = QLabel("")
        self.profile_desc_lbl.setWordWrap(True)
        self.profile_desc_lbl.setStyleSheet("color: #5F6368; font-size: 11px;")
        pb_lay.addWidget(self.profile_desc_lbl)
        top_grid.addWidget(prof_box, 1)
        self._populate_profile_hierarchy()

        scen_box = QGroupBox("Sürüş Senaryosu")
        sb_grid = QGridLayout(scen_box)
        sb_grid.setSpacing(7)
        self.scen_group = QButtonGroup(self)
        self.scen_group.setExclusive(True)
        self.scen_buttons: dict[str, QPushButton] = {}
        for i, (key, title) in enumerate(SCENARIOS.items()):
            btn = QPushButton(title)
            btn.setObjectName("SecondaryBtn")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked=False, k=key: self._set_scenario(k))
            self.scen_group.addButton(btn)
            self.scen_buttons[key] = btn
            sb_grid.addWidget(btn, i // 3, i % 3)
        self.scen_buttons["city"].setChecked(True)
        top_grid.addWidget(scen_box, 2)
        lay.addLayout(top_grid)
        self.dyno_status_lbl = QLabel(
            "Dyno: Yukarı Gaz • Aşağı Fren • Shift Vites + • Ctrl Vites -"
        )
        self.dyno_status_lbl.setWordWrap(True)
        self.dyno_status_lbl.setStyleSheet(
            "background-color: #EEF2F5; border: 1px solid #D8DFE6;"
            "border-radius: 6px; padding: 8px; color: #0057B8;"
            "font-size: 11px; font-weight: 600;"
        )
        lay.addWidget(self.dyno_status_lbl)

        man_box = QGroupBox("Manuel Sensör Kontrolü (Slider oynatınca 'Manuel Kontrol' moduna geçer)")
        m_grid = QGridLayout(man_box)
        m_grid.setHorizontalSpacing(16)
        m_grid.setVerticalSpacing(10)

        slider_specs = [
            ("rpm", "Motor Devri", 0, 6500, 2400, 1.0, "rpm"),
            ("speed", "Araç Hızı", 0, 220, 80, 1.0, "km/h"),
            ("throttle", "Gaz Kelebeği", 0, 100, 32, 1.0, "%"),
            ("coolant", "Hararet (ECT)", 40, 125, 92, 1.0, "°C"),
            ("voltage", "Akü / BMS", 95, 155, 142, 0.1, "V"),
        ]
        for row, (key, title, mn, mx, val, scale, unit) in enumerate(slider_specs):
            lbl = QLabel(title)
            lbl.setStyleSheet("font-weight: 600;")
            sl = QSlider(Qt.Orientation.Horizontal)
            sl.setRange(mn, mx)
            sl.setValue(val)
            val_lbl = QLabel(f"{val * scale:.1f} {unit}" if scale < 1 else f"{val} {unit}")
            val_lbl.setFixedWidth(88)
            val_lbl.setStyleSheet("color: #0067C0; font-weight: 700; font-family: Consolas, monospace;")
            sl.valueChanged.connect(lambda v, k=key, vl=val_lbl, sc=scale, u=unit: self._on_manual_slider(k, v, vl, sc, u))
            m_grid.addWidget(lbl, row, 0)
            m_grid.addWidget(sl, row, 1)
            m_grid.addWidget(val_lbl, row, 2)
        lay.addWidget(man_box)

        fault_box = QGroupBox("Ford Kuga Arıza Kodu Enjeksiyonu")
        f_lay = QVBoxLayout(fault_box)
        f_grid = QGridLayout()
        f_grid.setSpacing(7)
        for idx, (code, info) in enumerate(DTC_DATABASE.items()):
            short_sys = info.system.split("/")[0].strip()
            btn = QPushButton(f"+ {code} ({short_sys})")
            btn.setObjectName("SecondaryBtn")
            btn.setToolTip(f"{info.code}: {info.title}")
            btn.clicked.connect(lambda checked=False, c=code: self._inject_dtc(c, pending=False))
            f_grid.addWidget(btn, idx // 5, idx % 5)
        f_lay.addLayout(f_grid)

        f_actions = QHBoxLayout()
        self.custom_dtc_input = QLineEdit()
        self.custom_dtc_input.setPlaceholderText("Özel kod (ör: P0128)")
        self.custom_dtc_input.setMaximumWidth(170)
        inj_act_btn = QPushButton("Aktif Ekle")
        inj_act_btn.setObjectName("DangerBtn")
        inj_act_btn.clicked.connect(lambda: self._inject_dtc(self.custom_dtc_input.text(), pending=False))
        inj_pen_btn = QPushButton("Bekleyen Ekle")
        inj_pen_btn.setObjectName("SecondaryBtn")
        inj_pen_btn.clicked.connect(lambda: self._inject_dtc(self.custom_dtc_input.text(), pending=True))
        clr_sim_btn = QPushButton("Tüm Arızaları Temizle")
        clr_sim_btn.setObjectName("SecondaryBtn")
        clr_sim_btn.clicked.connect(self._sim_clear_dtcs)
        f_actions.addWidget(self.custom_dtc_input)
        f_actions.addWidget(inj_act_btn)
        f_actions.addWidget(inj_pen_btn)
        f_actions.addStretch()
        f_actions.addWidget(clr_sim_btn)
        f_lay.addLayout(f_actions)
        lay.addWidget(fault_box)

        link_box = QGroupBox("ELM327 V1.5 (HS/MS-CAN) Haberleşme Ayarları")
        l_lay = QHBoxLayout(link_box)
        self.can_hs_btn = QPushButton("HS-CAN (Motor)")
        self.can_hs_btn.setObjectName("SecondaryBtn")
        self.can_hs_btn.setCheckable(True)
        self.can_hs_btn.setChecked(True)
        self.can_ms_btn = QPushButton("MS-CAN (Gövde)")
        self.can_ms_btn.setObjectName("SecondaryBtn")
        self.can_ms_btn.setCheckable(True)
        can_grp = QButtonGroup(self)
        can_grp.addButton(self.can_hs_btn)
        can_grp.addButton(self.can_ms_btn)
        self.can_hs_btn.clicked.connect(lambda: self._set_can_bus("HS-CAN"))
        self.can_ms_btn.clicked.connect(lambda: self._set_can_bus("MS-CAN"))
        l_lay.addWidget(self.can_hs_btn)
        l_lay.addWidget(self.can_ms_btn)

        l_lay.addSpacing(14)
        self.noise_chk = QCheckBox("Sensör dalgalanması")
        self.noise_chk.setChecked(True)
        self.noise_chk.toggled.connect(self.sim_transport.set_noise)
        l_lay.addWidget(self.noise_chk)

        l_lay.addSpacing(14)
        l_lay.addWidget(QLabel("Gecikme:"))
        self.latency_sl = QSlider(Qt.Orientation.Horizontal)
        self.latency_sl.setRange(0, 150)
        self.latency_sl.setValue(18)
        self.latency_sl.setFixedWidth(95)
        self.latency_lbl = QLabel("18 ms")
        self.latency_sl.valueChanged.connect(self._on_latency_changed)
        l_lay.addWidget(self.latency_sl)
        l_lay.addWidget(self.latency_lbl)

        l_lay.addSpacing(12)
        l_lay.addWidget(QLabel("Kayıp:"))
        self.drop_sl = QSlider(Qt.Orientation.Horizontal)
        self.drop_sl.setRange(0, 30)
        self.drop_sl.setValue(0)
        self.drop_sl.setFixedWidth(80)
        self.drop_lbl = QLabel("%0")
        self.drop_sl.valueChanged.connect(self._on_drop_changed)
        l_lay.addWidget(self.drop_sl)
        l_lay.addWidget(self.drop_lbl)
        l_lay.addStretch()
        lay.addWidget(link_box)

        lay.addStretch()
        scroll.setWidget(container)
        self._update_profile_label()
        return scroll

    # ---------------- THEME ----------------
    def _toggle_theme(self) -> None:
        self._apply_theme(not self._dark)

    def _apply_theme(self, dark: bool) -> None:
        self._dark = dark
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(build_qss(dark))
        for g in (self.gauge_rpm, self.gauge_speed, self.gauge_coolant):
            g.set_dark_mode(dark)
        self.dash_chart.set_dark_mode(dark)
        self.live_chart.set_dark_mode(dark)
        self.theme_btn.setText("☀  Açık Temaya Geç" if dark else "🌙  Koyu Temaya Geç")
        if dark:
            self.top_profile_combo.setStyleSheet(
                "QComboBox {"
                "  background-color: #2B2B2B; border: 1px solid #404040; border-radius: 15px;"
                "  padding: 0 12px; color: #F2F2F2; font-size: 11px; font-weight: 600;"
                "}"
                "QComboBox:hover { background-color: #363636; border-color: #555555; }"
                "QComboBox::drop-down { border: none; width: 22px; }"
                "QComboBox QAbstractItemView { background-color: #252525; color: #F2F2F2; font-size: 11px; padding: 4px; }"
            )
            self.top_boost_pill.setStyleSheet(
                "background-color: #16324F; border: 1px solid #2A547E; border-radius: 15px;"
                "padding: 0 12px; color: #7CC7FF; font-size: 11px; font-weight: 700;"
            )
            self.top_volt_pill.setStyleSheet(
                "background-color: #2B2B2B; border: 1px solid #404040; border-radius: 15px;"
                "padding: 0 12px; color: #F2F2F2; font-size: 11px; font-weight: 700;"
            )
            self.can_lbl.setStyleSheet(
                "background-color: #16324F; color: #7CC7FF; border-radius: 4px;"
                "padding: 2px 6px; font-size: 10px; font-weight: 700;"
            )
            self.can_info_lbl.setStyleSheet("color: #7CC7FF; font-size: 12px; font-weight: 600;")
        else:
            self.top_profile_combo.setStyleSheet(
                "QComboBox {"
                "  background-color: #EEF2F5; border: 1px solid #D8DFE6; border-radius: 15px;"
                "  padding: 0 12px; color: #1B1B1B; font-size: 11px; font-weight: 600;"
                "}"
                "QComboBox:hover { background-color: #E3EAF0; border-color: #B8C4D0; }"
                "QComboBox::drop-down { border: none; width: 22px; }"
                "QComboBox QAbstractItemView { font-size: 11px; padding: 4px; }"
            )
            self.top_boost_pill.setStyleSheet(
                "background-color: #E6F0FA; border: 1px solid #C5DCF5; border-radius: 15px;"
                "padding: 0 12px; color: #0057B8; font-size: 11px; font-weight: 700;"
            )
            self.top_volt_pill.setStyleSheet(
                "background-color: #EEF2F5; border: 1px solid #D8DFE6; border-radius: 15px;"
                "padding: 0 12px; color: #1B1B1B; font-size: 11px; font-weight: 700;"
            )
            self.can_lbl.setStyleSheet(
                "background-color: #E6F0FA; color: #0057B8; border-radius: 4px;"
                "padding: 2px 6px; font-size: 10px; font-weight: 700;"
            )
            self.can_info_lbl.setStyleSheet("color: #0067C0; font-size: 12px; font-weight: 600;")
        self._update_mil_pill(len(self._active_dtcs))

    # ---------------- NAVIGATION & CONNECTION ----------------
    def _switch_page(self, idx: int) -> None:
        self.pages.setCurrentIndex(idx)
        self.page_title_lbl.setText(self.nav_titles[idx].replace("&&", "&"))
        self.nav_buttons[idx].setChecked(True)

    def _refresh_ports(self) -> None:
        current = self.port_combo.currentData()
        self.port_combo.clear()
        self.port_combo.addItem("Simülasyon (Ford Kuga)", "SIM")
        for port in list_serial_ports():
            self.port_combo.addItem(f"{port} (USB Seri)", port)
        if current:
            i = self.port_combo.findData(current)
            if i >= 0:
                self.port_combo.setCurrentIndex(i)

    def _toggle_connection(self) -> None:
        if self._connected:
            self.client.disconnect_transport()
        else:
            self._connect_clicked()

    def _connect_clicked(self) -> None:
        choice = self.port_combo.currentData()
        if choice == "SIM" or choice is None:
            transport = self.sim_transport
        else:
            baud = int(self.baud_combo.currentText().split()[0])
            transport = SerialELM327Transport(str(choice), baud)
        self.status_msg.setText(f"Bağlanılıyor: {transport.label}...")
        self.connect_btn.setEnabled(False)
        self.client.connect_transport(transport)

    def _on_connected(self, info: EcuInfo) -> None:
        self._connected = True
        self.connect_btn.setEnabled(True)
        self.connect_btn.setText("Bağlantıyı Kes")
        self.connect_btn.setObjectName("DangerBtn")
        self.connect_btn.style().unpolish(self.connect_btn)
        self.connect_btn.style().polish(self.connect_btn)
        self.conn_led.setStyleSheet("color: #0F7B0F; font-size: 11px;")
        self.conn_state_lbl.setText("Bağlı")
        self.conn_state_lbl.setStyleSheet("color: #0F7B0F; font-size: 11px; font-weight: 700;")

        p = self.sim_transport.state.profile
        wmi = WMI_MAP.get(info.vin[:3], "Ford Motor Company") if len(info.vin) >= 3 else "—"
        self.info_cards["model"].set_value(f"{p.name} • {p.generation}", "normal")
        self.info_cards["engine"].set_value(f"{p.engine} • {p.transmission}", "ok")
        self.info_cards["vin"].set_value(info.vin, "normal")
        self.info_cards["wmi"].set_value(f"2018 • {wmi}", "warning")
        self.info_cards["ecu"].set_value(p.ecu_name, "normal")
        self.info_cards["adapter"].set_value(f"{info.adapter} • {info.protocol.replace('AUTO, ', '')}", "normal")
        self.can_info_lbl.setText(p.can_bus_note)
        self.ecob_card_bus.set_value(self.sim_transport.state.can_switch, "normal")
        self.status_msg.setText(f"Bağlı: {p.name} — {info.adapter} ({info.protocol})")

    def _on_disconnected(self) -> None:
        self._connected = False
        self.connect_btn.setEnabled(True)
        self.connect_btn.setText("Bağlan")
        self.connect_btn.setObjectName("PrimaryBtn")
        self.connect_btn.style().unpolish(self.connect_btn)
        self.connect_btn.style().polish(self.connect_btn)
        self.conn_led.setStyleSheet("color: #8A8A8A; font-size: 11px;")
        self.conn_state_lbl.setText("Bağlı Değil")
        self.conn_state_lbl.setStyleSheet("color: #5F6368; font-size: 11px; font-weight: 600;")
        self.status_msg.setText("Bağlantı kesildi.")
        self.hz_lbl.setText("0.0 Hz")

    def _on_conn_error(self, msg: str) -> None:
        self.connect_btn.setEnabled(True)
        self.status_msg.setText(f"Hata: {msg}")
        QMessageBox.warning(self, "Bağlantı Hatası", msg)

    # ---------------- TELEMETRY UPDATES ----------------
    def _on_telemetry(self, values: dict[str, float], hz: float) -> None:
        self._latest_values.update(values)
        self.hz_lbl.setText(f"{hz:.1f} Hz")
        s = self.sim_transport.state
        p = s.profile

        if "010C" in values:
            self.gauge_rpm.set_value(values["010C"])
        if "010D" in values:
            self.gauge_speed.set_value(values["010D"])
        if "0105" in values:
            self.gauge_coolant.set_value(values["0105"])

        # Turbo boost (relative bar) derived from MAP - Baro
        map_kpa = values.get("010B")
        baro = values.get("0133", 101.0)
        if map_kpa is not None:
            boost_bar = max(0.0, (map_kpa - baro) / 100.0)
            self.kpi_boost.set_value(f"{boost_bar:.2f}", "warning" if boost_bar > 1.35 else "normal")
            self.top_boost_pill.setText(f"Turbo: {boost_bar:.2f} bar")

        if "0123" in values:
            frp_bar = values["0123"] / 100.0
            st_frp = "critical" if frp_bar < 25.0 or frp_bar > 235.0 else "normal"
            self.kpi_rail.set_value(f"{frp_bar:.0f}", st_frp)
            self.ecob_card_frp.set_value(f"{frp_bar:.0f}", st_frp)
        if "0104" in values:
            v = values["0104"]
            self.kpi_load.set_value(f"{v:.1f}", "critical" if v >= 94 else "warning" if v >= 85 else "normal")
        if "0107" in values:
            lt = values["0107"]
            st_lt = "critical" if abs(lt) >= 16.0 else "warning" if abs(lt) >= 10.0 else "ok"
            self.kpi_ltft.set_value(f"{lt:+.1f}", st_lt)
        if "010E" in values:
            self.ecob_card_timing.set_value(f"{values['010E']:.1f}", "normal")
        if "0142" in values:
            v = values["0142"]
            st = "critical" if v < 11.8 else "warning" if v < 12.6 or v > 15.0 else "ok"
            self.kpi_volt.set_value(f"{v:.2f}", st)
            self.top_volt_pill.setText(f"Akü: {v:.2f} V")
        self.ecob_card_awd.set_value(f"{s.awd_rear_pct:.0f}", "ok")

        self.dash_chart.push_values(values)
        self.live_chart.push_values(values)

        for code, val in values.items():
            spec = PID_BY_CODE.get(code)
            row = self._pid_row_map.get(code)
            if not spec or row is None:
                continue
            st = self._pid_stats.get(code)
            if st is None:
                self._pid_stats[code] = [val, val, val, 1, val]
            else:
                st[0] = min(st[0], val)
                st[1] = max(st[1], val)
                st[2] += val
                st[3] += 1
                st[4] = val
            mn, mx = self._pid_stats[code][0], self._pid_stats[code][1]
            fmt = f"{{:.{spec.decimals}f}}"
            self.pid_table.item(row, 3).setText(fmt.format(val))
            self.pid_table.item(row, 5).setText(fmt.format(mn))
            self.pid_table.item(row, 6).setText(fmt.format(mx))

            status_txt, status_col = "Normal", "#0F7B0F"
            if (spec.crit_high is not None and val >= spec.crit_high) or (
                spec.warn_low is not None and val < spec.warn_low - 0.5
            ):
                status_txt, status_col = "Kritik", "#C42B1C"
            elif (spec.warn_high is not None and val >= spec.warn_high) or (
                spec.warn_low is not None and val < spec.warn_low
            ):
                status_txt, status_col = "Uyarı", "#C47D00"
            s_item = self.pid_table.item(row, 7)
            s_item.setText(status_txt)
            s_item.setForeground(QColor(status_col))

    def _on_stats(self, tx: int, rx: int, err: int) -> None:
        self.txrx_lbl.setText(f"TX: {tx}  |  RX: {rx}  |  Hata: {err}")

    def _filter_pid_table(self) -> None:
        q = self.pid_search.text().strip().lower()
        cat = self.cat_filter.currentText()
        for r, spec in enumerate(PIDS):
            match_q = not q or q in spec.code.lower() or q in spec.name.lower() or q in spec.short_name.lower()
            match_c = cat == "Tüm Kategoriler" or spec.category == cat
            self.pid_table.setRowHidden(r, not (match_q and match_c))

    def _reset_pid_stats(self) -> None:
        self._pid_stats.clear()
        for r in range(self.pid_table.rowCount()):
            self.pid_table.item(r, 5).setText("—")
            self.pid_table.item(r, 6).setText("—")

    def _toggle_polling(self, paused: bool) -> None:
        self.client.set_polling(not paused)
        self.pause_poll_btn.setText("Devam Et" if paused else "Duraklat")

    def _apply_live_chart_selection(self) -> None:
        c1 = self.ch1_combo.currentData()
        c2 = self.ch2_combo.currentData()
        series = []
        if c1 in PID_BY_CODE:
            p = PID_BY_CODE[c1]
            series.append((c1, p.short_name, "#0067C0", p.min_val, p.max_val))
        if c2 in PID_BY_CODE and c2 != c1:
            p = PID_BY_CODE[c2]
            series.append((c2, p.short_name, "#0F7B0F", p.min_val, p.max_val))
        self.live_chart.configure_series(series)

    # ---------------- DTC HANDLING ----------------
    def _update_mil_pill(self, active_count: int) -> None:
        if active_count > 0:
            self.mil_pill.setText(f"⚠ MIL AÇIK ({active_count})")
            if self._dark:
                self.mil_pill.setStyleSheet(
                    "background-color: #442726; border: 1px solid #753B38; border-radius: 15px;"
                    "padding: 0 12px; color: #FFB4AB; font-size: 11px; font-weight: 700;"
                )
                self.dtc_banner.setStyleSheet(
                    "QFrame#DtcBanner { background-color: #442726; border: 1px solid #753B38; border-radius: 8px; }"
                )
                self.dtc_banner_lbl.setStyleSheet("color: #FFB4AB; font-size: 12px; font-weight: 600;")
            else:
                self.mil_pill.setStyleSheet(
                    "background-color: #FDE7E9; border: 1px solid #F1ACB2; border-radius: 15px;"
                    "padding: 0 12px; color: #C42B1C; font-size: 11px; font-weight: 700;"
                )
                self.dtc_banner.setStyleSheet(
                    "QFrame#DtcBanner { background-color: #FDE7E9; border: 1px solid #F1ACB2; border-radius: 8px; }"
                )
                self.dtc_banner_lbl.setStyleSheet("color: #8E1E14; font-size: 12px; font-weight: 600;")
            self.dtc_banner_lbl.setText(
                f"⚠  {active_count} adet aktif arıza kodu bulundu (Check Engine lambası açık)."
            )
            self.go_dtc_btn.setVisible(True)
        else:
            self.mil_pill.setText("✓ MIL KAPALI")
            if self._dark:
                self.mil_pill.setStyleSheet(
                    "background-color: #1F3B20; border: 1px solid #356338; border-radius: 15px;"
                    "padding: 0 12px; color: #B6E3B7; font-size: 11px; font-weight: 700;"
                )
                self.dtc_banner.setStyleSheet(
                    "QFrame#DtcBanner { background-color: #1F3B20; border: 1px solid #356338; border-radius: 8px; }"
                )
                self.dtc_banner_lbl.setStyleSheet("color: #B6E3B7; font-size: 12px; font-weight: 600;")
            else:
                self.mil_pill.setStyleSheet(
                    "background-color: #DFF6DD; border: 1px solid #9FD89F; border-radius: 15px;"
                    "padding: 0 12px; color: #0F7B0F; font-size: 11px; font-weight: 700;"
                )
                self.dtc_banner.setStyleSheet(
                    "QFrame#DtcBanner { background-color: #DFF6DD; border: 1px solid #9FD89F; border-radius: 8px; }"
                )
                self.dtc_banner_lbl.setStyleSheet("color: #0F7B0F; font-size: 12px; font-weight: 600;")
            self.dtc_banner_lbl.setText("✓  Aktif arıza kodu yok. Ford Kuga PCM temiz.")
            self.go_dtc_btn.setVisible(False)

    def _on_dtcs_updated(self, active: list[str], pending: list[str]) -> None:
        self._active_dtcs = list(active)
        self._pending_dtcs = list(pending)
        self._update_mil_pill(len(active))
        self.dtc_summary_lbl.setText(f"Aktif: {len(active)}  |  Bekleyen: {len(pending)}")

        rows = [(c, "Aktif (M03)") for c in active] + [(c, "Bekleyen (M07)") for c in pending]
        self.dtc_table.setRowCount(len(rows))
        sev_map = {
            "critical": ("Kritik", "#C42B1C"),
            "warning": ("Uyarı", "#C47D00"),
            "info": ("Bilgi", "#0067C0"),
        }
        for r, (code, kind) in enumerate(rows):
            info = lookup_dtc(code)
            sev_txt, sev_col = sev_map.get(info.severity, ("Uyarı", "#C47D00"))
            c_item = QTableWidgetItem(info.code)
            c_item.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
            s_item = QTableWidgetItem(sev_txt)
            s_item.setForeground(QColor(sev_col))
            self.dtc_table.setItem(r, 0, c_item)
            self.dtc_table.setItem(r, 1, QTableWidgetItem(kind))
            self.dtc_table.setItem(r, 2, s_item)
            self.dtc_table.setItem(r, 3, QTableWidgetItem(info.system))
            self.dtc_table.setItem(r, 4, QTableWidgetItem(info.title))
        if rows:
            self.dtc_table.selectRow(0)
        else:
            self.dtc_detail_code.setText("Temiz")
            self.dtc_detail_title.setText("Aktif veya bekleyen arıza kodu bulunmuyor.")
            self.dtc_detail_meta.setText("")
            self.dtc_detail_body.clear()

    def _show_selected_dtc_detail(self) -> None:
        sel = self.dtc_table.selectedItems()
        if not sel:
            return
        code = self.dtc_table.item(sel[0].row(), 0).text()
        kind = self.dtc_table.item(sel[0].row(), 1).text()
        info = lookup_dtc(code)
        self.dtc_detail_code.setText(info.code)
        self.dtc_detail_title.setText(info.title)
        self.dtc_detail_meta.setText(f"Tür: {kind}   •   Sistem: {info.system}")
        lines = ["OLASI NEDENLER:"]
        for c in info.causes:
            lines.append(f"  • {c}")
        lines.append("")
        lines.append("ÖNERİLEN KONTROLLER:")
        for chk in info.checks:
            lines.append(f"  ✓ {chk}")
        self.dtc_detail_body.setPlainText("\n".join(lines))

    def _confirm_clear_dtcs(self) -> None:
        if not self._connected:
            QMessageBox.information(self, "Bağlantı Yok", "Önce cihaza veya simülatöre bağlanın.")
            return
        ans = QMessageBox.question(
            self,
            "Arıza Kodlarını Temizle",
            "Mode 04 komutu ile Ford Kuga PCM arıza hafızası ve MIL lambası sıfırlanacak.\nDevam edilsin mi?",
        )
        if ans == QMessageBox.StandardButton.Yes:
            self.client.request_clear_dtcs()

    def _on_dtcs_cleared(self, ok: bool, msg: str) -> None:
        self.status_msg.setText(msg)
        if ok:
            QMessageBox.information(self, "Temizlendi", msg)
        else:
            QMessageBox.warning(self, "Hata", msg)

    def _export_dtc_report(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Ford Kuga Arıza Raporu Kaydet",
            f"kuga_rapor_{datetime.now().strftime('%Y%m%d_%H%M')}.json",
            "JSON (*.json);;Metin (*.txt)",
        )
        if not path:
            return
        payload = {
            "tarih": datetime.now().isoformat(timespec="seconds"),
            "arac": self.sim_transport.state.profile.name,
            "motor": self.sim_transport.state.profile.engine,
            "vin": self.client.ecu_info.vin,
            "aktif_dtc": [lookup_dtc(c).__dict__ for c in self._active_dtcs],
            "bekleyen_dtc": [lookup_dtc(c).__dict__ for c in self._pending_dtcs],
        }
        p = Path(path)
        if p.suffix.lower() == ".txt":
            lines = [
                f"KugaDiag Raporu — {payload['tarih']}",
                f"Araç: {payload['arac']} ({payload['motor']})",
                f"VIN: {payload['vin']}",
                f"Aktif DTC: {', '.join(self._active_dtcs) or 'Yok'}",
                f"Bekleyen DTC: {', '.join(self._pending_dtcs) or 'Yok'}",
            ]
            p.write_text("\n".join(lines), encoding="utf-8")
        else:
            p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        self.status_msg.setText(f"Rapor kaydedildi: {p.name}")

    # ---------------- TERMINAL ----------------
    def _append_terminal(self, direction: str, text: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        prefix_map = {"TX": "→ TX", "RX": "← RX", "SYS": "● SYS", "ERR": "✕ ERR"}
        line = f"[{ts}] {prefix_map.get(direction, direction):5s}  {text}"
        self.terminal.appendPlainText(line)
        self._terminal_lines += 1
        if self._terminal_lines > 400:
            self.terminal.clear()
            self._terminal_lines = 0

    def _send_terminal_cmd(self, cmd: str) -> None:
        cmd = cmd.strip()
        if not cmd:
            return
        self.cmd_input.clear()
        if not self._connected:
            self._append_terminal("ERR", "Komut gönderilemedi: önce bağlanın.")
            return
        self.client.send_manual_command(cmd)

    def _clear_terminal(self) -> None:
        self.terminal.clear()
        self._terminal_lines = 0

    # ---------------- SIMULATOR CONTROLS ----------------
    def _on_top_profile_changed(self) -> None:
        key = self.top_profile_combo.currentData()
        if not key:
            return
        self._apply_profile(key, source="top")

    def _on_profile_engine_changed(self) -> None:
        key = self.profile_engine_combo.currentData()
        if not key:
            return
        self._apply_profile(key, source="sim")

    def _populate_profile_hierarchy(self) -> None:
        self.profile_brand_combo.blockSignals(True)
        self.profile_brand_combo.clear()
        for brand in VEHICLE_CATALOG:
            self.profile_brand_combo.addItem(brand, brand)
        self.profile_brand_combo.setCurrentIndex(
            self.profile_brand_combo.findData("Ford")
        )
        self.profile_brand_combo.blockSignals(False)
        self._on_profile_brand_changed()
        self._sync_profile_hierarchy("kuga_2018_ecoboost_182")

    def _on_profile_brand_changed(self) -> None:
        brand = self.profile_brand_combo.currentData()
        if not brand:
            return
        self.profile_model_combo.blockSignals(True)
        self.profile_model_combo.clear()
        for model in VEHICLE_CATALOG.get(brand, {}):
            self.profile_model_combo.addItem(model, model)
        self.profile_model_combo.setCurrentIndex(0)
        self.profile_model_combo.blockSignals(False)
        self._on_profile_model_changed()

    def _on_profile_model_changed(self) -> None:
        brand = self.profile_brand_combo.currentData()
        model = self.profile_model_combo.currentData()
        if not brand or not model:
            return
        self.profile_engine_combo.blockSignals(True)
        self.profile_engine_combo.clear()
        for key in VEHICLE_CATALOG.get(brand, {}).get(model, []):
            profile = VEHICLE_PROFILES[key]
            self.profile_engine_combo.addItem(profile.engine, key)
        self.profile_engine_combo.setCurrentIndex(0)
        self.profile_engine_combo.blockSignals(False)
        key = self.profile_engine_combo.currentData()
        if key:
            self._apply_profile(key, source="sim")

    def _sync_profile_hierarchy(self, key: str) -> None:
        location = profile_catalog_location(key)
        if location is None:
            return
        brand, model = location
        self.profile_brand_combo.blockSignals(True)
        self.profile_brand_combo.setCurrentIndex(self.profile_brand_combo.findData(brand))
        self.profile_brand_combo.blockSignals(False)
        self.profile_model_combo.blockSignals(True)
        self.profile_model_combo.clear()
        for model_name in VEHICLE_CATALOG.get(brand, {}):
            self.profile_model_combo.addItem(model_name, model_name)
        self.profile_model_combo.setCurrentIndex(self.profile_model_combo.findData(model))
        self.profile_model_combo.blockSignals(False)
        self.profile_engine_combo.blockSignals(True)
        self.profile_engine_combo.clear()
        for profile_key in VEHICLE_CATALOG.get(brand, {}).get(model, []):
            profile = VEHICLE_PROFILES[profile_key]
            self.profile_engine_combo.addItem(profile.engine, profile_key)
        self.profile_engine_combo.setCurrentIndex(self.profile_engine_combo.findData(key))
        self.profile_engine_combo.blockSignals(False)

    def _apply_profile(self, key: str, source: str = "sim") -> None:
        self.sim_transport.set_profile(key, reset_dtcs=True)
        # Keep both profile combo boxes in sync without recursive signals
        if source != "top" and hasattr(self, "top_profile_combo"):
            idx = self.top_profile_combo.findData(key)
            if idx >= 0:
                self.top_profile_combo.blockSignals(True)
                self.top_profile_combo.setCurrentIndex(idx)
                self.top_profile_combo.blockSignals(False)
        if source != "sim":
            self._sync_profile_hierarchy(key)
        self._update_profile_label()
        p = self.sim_transport.state.profile
        self.setWindowTitle(f"KugaDiag — {p.name} ({p.engine})")
        if hasattr(self, "status_msg"):
            self.status_msg.setText(f"Araç değiştirildi: {p.name}")
        if self._connected:
            self.client.request_refresh_info()
            self.client.request_read_dtcs()

    def _update_profile_label(self) -> None:
        p = self.sim_transport.state.profile
        self.profile_desc_lbl.setText(
            f"{p.generation}  •  ECU: {p.ecu_name}  •  {p.drivetrain}  •  {p.transmission}  •  VIN: {p.vin}"
        )

    def _set_scenario(self, key: str) -> None:
        self.sim_transport.set_scenario(key)
        self.scen_buttons[key].setChecked(True)
        self.scenario_badge.setText(SCENARIOS[key])
        if key == "dyno":
            self._dyno_up = False
            self._dyno_down = False
            self._dyno_throttle = 0.0
            self._dyno_brake = 0.0
            self._dyno_gear = 1
            self.sim_transport.set_dyno_controls(throttle=0.0, brake=0.0, gear=1)
            self._dyno_timer.start()
            self.dyno_status_lbl.setText(
                "Dyno Aktif — Gaz %0 • Fren %0 • Vites 1"
            )
            self.setFocus()
        else:
            self._dyno_up = False
            self._dyno_down = False
            self._dyno_timer.stop()
            self.dyno_status_lbl.setText(
                "Dyno: Yukarı Gaz • Aşağı Fren • Shift Vites + • Ctrl Vites -"
            )

    def _dyno_tick(self) -> None:
        if self.sim_transport.state.scenario != "dyno":
            return
        dt = 0.05
        if self._dyno_up:
            self._dyno_throttle = min(100.0, self._dyno_throttle + 35.0 * dt)
        else:
            self._dyno_throttle = max(0.0, self._dyno_throttle - 55.0 * dt)
        if self._dyno_down:
            self._dyno_brake = min(100.0, self._dyno_brake + 45.0 * dt)
        else:
            self._dyno_brake = max(0.0, self._dyno_brake - 65.0 * dt)
        self.sim_transport.set_dyno_controls(
            throttle=self._dyno_throttle,
            brake=self._dyno_brake,
            gear=self._dyno_gear,
        )
        self.dyno_status_lbl.setText(
            f"Dyno Aktif — Gaz %{self._dyno_throttle:.0f} • "
            f"Fren %{self._dyno_brake:.0f} • Vites {self._dyno_gear}"
        )

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if self.sim_transport.state.scenario == "dyno":
            key = event.key()
            if key == Qt.Key_Up:
                self._dyno_up = True
                event.accept()
                return
            if key == Qt.Key_Down:
                self._dyno_down = True
                event.accept()
                return
            if key == Qt.Key_Shift and not event.isAutoRepeat():
                self._dyno_gear = min(6, self._dyno_gear + 1)
                self.sim_transport.set_dyno_controls(gear=self._dyno_gear)
                event.accept()
                return
            if key == Qt.Key_Control and not event.isAutoRepeat():
                self._dyno_gear = max(1, self._dyno_gear - 1)
                self.sim_transport.set_dyno_controls(gear=self._dyno_gear)
                event.accept()
                return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event) -> None:  # noqa: N802
        if self.sim_transport.state.scenario == "dyno":
            key = event.key()
            if key == Qt.Key_Up:
                self._dyno_up = False
                event.accept()
                return
            if key == Qt.Key_Down:
                self._dyno_down = False
                event.accept()
                return
        super().keyReleaseEvent(event)

    def eventFilter(self, watched, event) -> bool:
        if self.sim_transport.state.scenario != "dyno":
            return super().eventFilter(watched, event)
        if event.type() == QEvent.Type.KeyPress:
            key = event.key()
            if key == Qt.Key_Up:
                self._dyno_up = True
                return True
            if key == Qt.Key_Down:
                self._dyno_down = True
                return True
            if key == Qt.Key_Shift and not event.isAutoRepeat():
                self._dyno_gear = min(6, self._dyno_gear + 1)
                self.sim_transport.set_dyno_controls(gear=self._dyno_gear)
                return True
            if key == Qt.Key_Control and not event.isAutoRepeat():
                self._dyno_gear = max(1, self._dyno_gear - 1)
                self.sim_transport.set_dyno_controls(gear=self._dyno_gear)
                return True
        elif event.type() == QEvent.Type.KeyRelease:
            key = event.key()
            if key == Qt.Key_Up:
                self._dyno_up = False
                return True
            if key == Qt.Key_Down:
                self._dyno_down = False
                return True
        return super().eventFilter(watched, event)

    def _set_can_bus(self, bus: str) -> None:
        self.sim_transport.set_can_switch(bus)
        self.can_lbl.setText(bus)
        self.ecob_card_bus.set_value(bus, "normal")
        self.status_msg.setText(f"ELM327 V1.5 CAN anahtarı: {bus}")

    def _on_manual_slider(self, key: str, raw: int, lbl: QLabel, scale: float, unit: str) -> None:
        val = raw * scale
        lbl.setText(f"{val:.1f} {unit}" if scale < 1 else f"{int(val)} {unit}")
        if self.sim_transport.state.scenario != "manual":
            self._set_scenario("manual")
        self.sim_transport.set_manual_targets(**{key: val})

    def _inject_dtc(self, code: str, pending: bool = False) -> None:
        code = code.strip().upper()
        if len(code) != 5:
            QMessageBox.information(self, "Geçersiz Kod", "Lütfen 5 karakterli bir OBD-II kodu girin (ör: P2002).")
            return
        self.sim_transport.inject_dtc(code, pending=pending)
        self.status_msg.setText(f"Simülatöre {'bekleyen' if pending else 'aktif'} arıza eklendi: {code}")
        if self._connected:
            self.client.request_read_dtcs()

    def _sim_clear_dtcs(self) -> None:
        self.sim_transport.clear_all_dtcs()
        if self._connected:
            self.client.request_read_dtcs()
        self.status_msg.setText("Simülatördeki tüm arıza kodları temizlendi.")

    def _on_latency_changed(self, ms: int) -> None:
        self.latency_lbl.setText(f"{ms} ms")
        self.sim_transport.set_latency(ms)

    def _on_drop_changed(self, pct: int) -> None:
        self.drop_lbl.setText(f"%{pct}")
        self.sim_transport.set_drop_rate(pct / 100.0)

    def closeEvent(self, event) -> None:  # noqa: N802
        self.client.disconnect_transport()
        super().closeEvent(event)


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = MainWindow(auto_connect=True)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
