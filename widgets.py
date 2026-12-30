"""Windows 11 Fluent-styled custom QPainter gauges, charts, and KPI cards."""

from __future__ import annotations

from collections import deque
import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget


def make_palette(dark: bool) -> dict[str, str]:
    if dark:
        return {
            "card": "#202020",
            "border": "#323232",
            "track": "#303030",
            "text": "#FFFFFF",
            "muted": "#A0A0A0",
            "grid": "#2D2D2D",
            "plot_border": "#3A3A3A",
            "needle": "#F5F5F5",
            "hub_inner": "#202020",
            "tick_major": "#8A8A8A",
            "tick_minor": "#4A4A4A",
            "accent": "#4CC2FF",
            "warn": "#FCE100",
            "crit": "#FF6B6B",
            "ok": "#6CCB5F",
        }
    return {
        "card": "#FFFFFF",
        "border": "#E5E5E5",
        "track": "#E9ECEF",
        "text": "#1B1B1B",
        "muted": "#5F6368",
        "grid": "#ECEFF1",
        "plot_border": "#DCDCDC",
        "needle": "#1B1B1B",
        "hub_inner": "#FFFFFF",
        "tick_major": "#8A949E",
        "tick_minor": "#CBD2D9",
        "accent": "#0067C0",
        "warn": "#C47D00",
        "crit": "#C42B1C",
        "ok": "#0F7B0F",
    }


class ArcGaugeWidget(QWidget):
    """Crisp Windows 11 Fluent arc gauge with smooth animation and alert zones."""

    def __init__(
        self,
        title: str,
        unit: str,
        min_val: float,
        max_val: float,
        warn_val: float | None = None,
        crit_val: float | None = None,
        decimals: int = 0,
        accent: str = "#0067C0",
        major_ticks: int = 6,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.title = title
        self.unit = unit
        self.min_val = min_val
        self.max_val = max_val
        self.warn_val = warn_val
        self.crit_val = crit_val
        self.decimals = decimals
        self.accent = QColor(accent)
        self.major_ticks = major_ticks
        self._pal = make_palette(dark=False)

        self._target = min_val
        self._display = min_val
        self.setMinimumSize(175, 165)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(33)
        self._anim_timer.timeout.connect(self._step_anim)
        self._anim_timer.start()

    def set_dark_mode(self, dark: bool) -> None:
        self._pal = make_palette(dark)
        self.update()

    def set_value(self, value: float) -> None:
        self._target = max(self.min_val, min(self.max_val, float(value)))

    def _step_anim(self) -> None:
        diff = self._target - self._display
        if abs(diff) > (self.max_val - self.min_val) * 0.001:
            self._display += diff * 0.25
            self.update()
        elif self._display != self._target:
            self._display = self._target
            self.update()

    def _active_color(self) -> QColor:
        if self.crit_val is not None and self._display >= self.crit_val:
            return QColor(self._pal["crit"])
        if self.warn_val is not None and self._display >= self.warn_val:
            return QColor(self._pal["warn"])
        return self.accent

    def paintEvent(self, event) -> None:  # noqa: N802
        p = self._pal
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        side = min(w, h)
        cx, cy = w / 2.0, h * 0.52
        radius = side * 0.37

        # Fluent elevated card
        bg_rect = QRectF(2, 2, w - 4, h - 4)
        painter.setPen(QPen(QColor(p["border"]), 1))
        painter.setBrush(QColor(p["card"]))
        painter.drawRoundedRect(bg_rect, 8, 8)

        start_deg = 215.0
        span_deg = -250.0
        arc_rect = QRectF(cx - radius, cy - radius, radius * 2, radius * 2)
        track_w = max(8.0, side * 0.05)

        # Base track arc
        painter.setPen(QPen(QColor(p["track"]), track_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(arc_rect, int(start_deg * 16), int(span_deg * 16))

        def val_to_deg(v: float) -> float:
            frac = (v - self.min_val) / max(1e-6, self.max_val - self.min_val)
            return start_deg + span_deg * frac

        # Subtle warning/critical outer arc
        if self.warn_val is not None:
            zone_rect = arc_rect.adjusted(-track_w * 0.72, -track_w * 0.72, track_w * 0.72, track_w * 0.72)
            warn_end = self.crit_val if self.crit_val is not None else self.max_val
            a1 = val_to_deg(self.warn_val)
            a2 = val_to_deg(warn_end)
            painter.setPen(QPen(QColor(p["warn"]), 3.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
            painter.drawArc(zone_rect, int(a1 * 16), int((a2 - a1) * 16))

        if self.crit_val is not None:
            zone_rect = arc_rect.adjusted(-track_w * 0.72, -track_w * 0.72, track_w * 0.72, track_w * 0.72)
            a1 = val_to_deg(self.crit_val)
            a2 = val_to_deg(self.max_val)
            painter.setPen(QPen(QColor(p["crit"]), 3.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
            painter.drawArc(zone_rect, int(a1 * 16), int((a2 - a1) * 16))

        # Active arc
        frac = (self._display - self.min_val) / max(1e-6, self.max_val - self.min_val)
        active_col = self._active_color()
        painter.setPen(QPen(active_col, track_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(arc_rect, int(start_deg * 16), int(span_deg * frac * 16))

        # Tick marks and labels
        tick_font = QFont("Segoe UI", max(7, int(side * 0.042)))
        painter.setFont(tick_font)
        total_minor = self.major_ticks * 2
        for i in range(total_minor + 1):
            t_frac = i / total_minor
            deg = start_deg + span_deg * t_frac
            rad = math.radians(deg)
            is_major = i % 2 == 0
            r_out = radius - track_w * 0.88
            r_in = r_out - (side * 0.042 if is_major else side * 0.022)
            p1 = QPointF(cx + r_out * math.cos(rad), cy - r_out * math.sin(rad))
            p2 = QPointF(cx + r_in * math.cos(rad), cy - r_in * math.sin(rad))
            painter.setPen(QPen(QColor(p["tick_major"] if is_major else p["tick_minor"]), 1.5 if is_major else 1.0))
            painter.drawLine(p1, p2)

            if is_major and side >= 200:
                val = self.min_val + (self.max_val - self.min_val) * t_frac
                lbl = f"{val / 1000:.0f}" if self.max_val >= 5000 else f"{val:.0f}"
                r_txt = r_in - side * 0.072
                tx = cx + r_txt * math.cos(rad)
                ty = cy - r_txt * math.sin(rad)
                painter.setPen(QColor(p["muted"]))
                painter.drawText(QRectF(tx - 20, ty - 10, 40, 20), Qt.AlignmentFlag.AlignCenter, lbl)

        # Needle
        needle_deg = val_to_deg(self._display)
        n_rad = math.radians(needle_deg)
        tip = QPointF(cx + (radius - track_w * 0.45) * math.cos(n_rad), cy - (radius - track_w * 0.45) * math.sin(n_rad))
        tail = QPointF(cx - side * 0.045 * math.cos(n_rad), cy + side * 0.045 * math.sin(n_rad))
        painter.setPen(QPen(QColor(p["needle"]), max(2.0, side * 0.011), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(tail, tip)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(active_col)
        hub_r = max(5.0, side * 0.03)
        painter.drawEllipse(QPointF(cx, cy), hub_r, hub_r)
        painter.setBrush(QColor(p["hub_inner"]))
        painter.drawEllipse(QPointF(cx, cy), hub_r * 0.46, hub_r * 0.46)

        # Title top
        title_font = QFont("Segoe UI", max(8, int(side * 0.046)), QFont.Weight.DemiBold)
        painter.setFont(title_font)
        painter.setPen(QColor(p["muted"]))
        painter.drawText(QRectF(12, 12, w - 24, 22), Qt.AlignmentFlag.AlignCenter, self.title)

        # Value readout bottom center
        val_font = QFont("Segoe UI", max(14, int(side * 0.105)), QFont.Weight.Bold)
        painter.setFont(val_font)
        painter.setPen(QColor(p["text"]))
        fmt = f"{{:.{self.decimals}f}}"
        painter.drawText(
            QRectF(10, cy + radius * 0.34, w - 20, side * 0.17),
            Qt.AlignmentFlag.AlignCenter,
            fmt.format(self._display),
        )

        unit_font = QFont("Segoe UI", max(8, int(side * 0.042)), QFont.Weight.DemiBold)
        painter.setFont(unit_font)
        painter.setPen(active_col)
        unit_extra = " (×1000)" if self.max_val >= 5000 and side >= 200 else ""
        painter.drawText(
            QRectF(10, cy + radius * 0.34 + side * 0.15, w - 20, 20),
            Qt.AlignmentFlag.AlignCenter,
            f"{self.unit}{unit_extra}",
        )


class LiveTelemetryChart(QWidget):
    """Fluent Windows 11 multi-series scrolling chart with clean grid and legend."""

    def __init__(self, title: str = "Canlı Sensör Grafiği", max_points: int = 120, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.title = title
        self.max_points = max_points
        self._series: dict[str, dict] = {}
        self._pal = make_palette(dark=False)
        self.setMinimumHeight(195)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_dark_mode(self, dark: bool) -> None:
        self._pal = make_palette(dark)
        self.update()

    def configure_series(self, specs: list[tuple[str, str, str, float, float]]) -> None:
        self._series.clear()
        for key, label, color, mn, mx in specs:
            self._series[key] = {
                "label": label,
                "color": QColor(color),
                "min": mn,
                "max": mx,
                "data": deque(maxlen=self.max_points),
            }
        self.update()

    def push_values(self, values: dict[str, float]) -> None:
        updated = False
        for key, meta in self._series.items():
            if key in values:
                meta["data"].append(float(values[key]))
                updated = True
        if updated:
            self.update()

    def clear_data(self) -> None:
        for meta in self._series.values():
            meta["data"].clear()
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = self._pal
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        painter.setPen(QPen(QColor(p["border"]), 1))
        painter.setBrush(QColor(p["card"]))
        painter.drawRoundedRect(QRectF(1, 1, w - 2, h - 2), 8, 8)

        header_font = QFont("Segoe UI", 10, QFont.Weight.DemiBold)
        painter.setFont(header_font)
        painter.setPen(QColor(p["text"]))
        painter.drawText(QRectF(16, 10, w - 32, 22), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.title)

        legend_font = QFont("Segoe UI", 9, QFont.Weight.Medium)
        painter.setFont(legend_font)
        lx = w - 16
        for meta in reversed(list(self._series.values())):
            last_txt = f"{meta['data'][-1]:.1f}" if meta["data"] else "—"
            txt = f"{meta['label']}: {last_txt}"
            tw = painter.fontMetrics().horizontalAdvance(txt) + 20
            lx -= tw
            painter.setBrush(QColor(meta["color"]))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(lx + 6, 21), 4, 4)
            painter.setPen(QColor(p["muted"]))
            painter.drawText(QRectF(lx + 14, 10, tw - 14, 22), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, txt)
            lx -= 12

        plot = QRectF(16, 42, w - 32, h - 58)
        if plot.width() < 20 or plot.height() < 20:
            return

        painter.setPen(QPen(QColor(p["grid"]), 1, Qt.PenStyle.SolidLine))
        for i in range(5):
            gy = plot.top() + (plot.height() / 4.0) * i
            painter.drawLine(QPointF(plot.left(), gy), QPointF(plot.right(), gy))
        for i in range(7):
            gx = plot.left() + (plot.width() / 6.0) * i
            painter.drawLine(QPointF(gx, plot.top()), QPointF(gx, plot.bottom()))

        painter.setPen(QPen(QColor(p["plot_border"]), 1))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(plot)

        for meta in self._series.values():
            data = meta["data"]
            if len(data) < 2:
                continue
            mn, mx = meta["min"], meta["max"]
            span = max(1e-6, mx - mn)
            color: QColor = meta["color"]

            path = QPainterPath()
            fill_path = QPainterPath()
            n = len(data)
            step_x = plot.width() / max(1, self.max_points - 1)
            start_offset = (self.max_points - n) * step_x

            for idx, val in enumerate(data):
                frac = max(0.0, min(1.0, (val - mn) / span))
                x = plot.left() + start_offset + idx * step_x
                y = plot.bottom() - frac * plot.height()
                if idx == 0:
                    path.moveTo(x, y)
                    fill_path.moveTo(x, plot.bottom())
                    fill_path.lineTo(x, y)
                else:
                    path.lineTo(x, y)
                    fill_path.lineTo(x, y)

            last_x = plot.left() + start_offset + (n - 1) * step_x
            fill_path.lineTo(last_x, plot.bottom())
            fill_path.closeSubpath()

            grad = QLinearGradient(0, plot.top(), 0, plot.bottom())
            top_c = QColor(color)
            top_c.setAlpha(38)
            bot_c = QColor(color)
            bot_c.setAlpha(0)
            grad.setColorAt(0.0, top_c)
            grad.setColorAt(1.0, bot_c)
            painter.fillPath(fill_path, QBrush(grad))

            painter.setPen(QPen(color, 2.1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            painter.drawPath(path)

            last_frac = max(0.0, min(1.0, (data[-1] - mn) / span))
            last_y = plot.bottom() - last_frac * plot.height()
            painter.setBrush(color)
            painter.setPen(QPen(QColor(p["card"]), 2))
            painter.drawEllipse(QPointF(last_x, last_y), 4.0, 4.0)


class KpiCard(QFrame):
    """Windows 11 Fluent KPI metric card."""

    def __init__(self, title: str, unit: str = "", accent: str = "#0067C0", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("KpiCard")
        self._accent = accent
        self._dark = False
        self.setMinimumHeight(82)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 11, 14, 11)
        layout.setSpacing(3)

        top = QHBoxLayout()
        self.title_lbl = QLabel(title)
        self.title_lbl.setObjectName("KpiTitle")
        top.addWidget(self.title_lbl)
        top.addStretch()

        self.dot = QLabel("●")
        self.dot.setStyleSheet(f"color: {accent}; font-size: 9px; background: transparent; border: none;")
        top.addWidget(self.dot)
        layout.addLayout(top)

        bottom = QHBoxLayout()
        self.value_lbl = QLabel("—")
        self.value_lbl.setObjectName("KpiValue")
        bottom.addWidget(self.value_lbl)

        self.unit_lbl = QLabel(unit)
        self.unit_lbl.setStyleSheet(
            f"color: {accent}; font-size: 12px; font-weight: 600; padding-top: 5px; background: transparent; border: none;"
        )
        bottom.addWidget(self.unit_lbl)
        bottom.addStretch()
        layout.addLayout(bottom)

    def set_value(self, text: str, state: str = "normal") -> None:
        self.value_lbl.setText(text)
        colors = {"normal": self._accent, "warning": "#C47D00", "critical": "#C42B1C", "ok": "#0F7B0F"}
        c = colors.get(state, self._accent)
        self.dot.setStyleSheet(f"color: {c}; font-size: 9px; background: transparent; border: none;")
        self.unit_lbl.setStyleSheet(
            f"color: {c}; font-size: 12px; font-weight: 600; padding-top: 5px; background: transparent; border: none;"
        )
