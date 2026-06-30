from __future__ import annotations

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, QPoint, Qt, QTimer, pyqtSignal, QRect, QRectF
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient
from PyQt6.QtWidgets import QGraphicsDropShadowEffect, QWidget, QLabel, QVBoxLayout


class RobotMicButton(QWidget):
    clicked = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._dragging = False
        self._drag_start_global = QPoint()
        self._drag_start_pos = QPoint()
        self.setFixedSize(72, 72)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 150))
        self.setGraphicsEffect(shadow)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        rect = self.rect().adjusted(4, 4, -4, -4)
        center = rect.center()

        # Get state from parent FloatingMicWidget
        parent = self.parent()
        state = "idle"
        pulse = False
        if isinstance(parent, FloatingMicWidget):
            state = parent._state
            pulse = parent._pulse

        # Configure outer gradient based on state
        outer_gradient = QRadialGradient(float(center.x()), float(center.y()), 34.0)
        if state == "recording":
            # Pulse the red colors
            c1 = QColor("#fecaca") if pulse else QColor("#ef4444")
            c2 = QColor("#dc2626")
            c3 = QColor("#450a0a")
            outer_gradient.setColorAt(0.0, c1)
            outer_gradient.setColorAt(0.45, c2)
            outer_gradient.setColorAt(1.0, c3)
            painter.setPen(QPen(QColor("#7f1d1d"), 2))
        elif state == "processing":
            c1 = QColor("#fef08a")
            c2 = QColor("#d97706")
            c3 = QColor("#451a03")
            outer_gradient.setColorAt(0.0, c1)
            outer_gradient.setColorAt(0.45, c2)
            outer_gradient.setColorAt(1.0, c3)
            painter.setPen(QPen(QColor("#78350f"), 2))
        elif state == "error":
            c1 = QColor("#fca5a5")
            c2 = QColor("#ef4444")
            c3 = QColor("#7f1d1d")
            outer_gradient.setColorAt(0.0, c1)
            outer_gradient.setColorAt(0.45, c2)
            outer_gradient.setColorAt(1.0, c3)
            painter.setPen(QPen(QColor("#991b1b"), 2))
        else: # idle / default
            outer_gradient.setColorAt(0.0, QColor("#9ca3af"))
            outer_gradient.setColorAt(0.45, QColor("#4b5563"))
            outer_gradient.setColorAt(1.0, QColor("#111827"))
            painter.setPen(QPen(QColor("#0f172a"), 2))

        painter.setBrush(outer_gradient)
        painter.drawEllipse(rect)

        head_path = QPainterPath()
        head_rect = rect.adjusted(10, 12, -10, -16)
        head_path.addRoundedRect(QRectF(head_rect), 12.0, 12.0)
        head_gradient = QLinearGradient(
            float(head_rect.left()), float(head_rect.top()),
            float(head_rect.right()), float(head_rect.bottom())
        )
        head_gradient.setColorAt(0.0, QColor("#e5e7eb"))
        head_gradient.setColorAt(0.5, QColor("#9ca3af"))
        head_gradient.setColorAt(1.0, QColor("#374151"))
        painter.setPen(QPen(QColor("#111827"), 1.5))
        painter.setBrush(head_gradient)
        painter.drawPath(head_path)

        # Antenna configuration
        antenna_pen = QPen(QColor("#cbd5e1"), 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(antenna_pen)
        painter.drawLine(center.x(), head_rect.top() - 6, center.x(), head_rect.top())
        
        # Antenna tip color
        if state == "recording":
            antenna_tip_color = QColor("#ef4444")
        elif state == "processing":
            antenna_tip_color = QColor("#fbbf24")
        elif state == "error":
            antenna_tip_color = QColor("#f43f5e")
        else:
            antenna_tip_color = QColor("#60a5fa")
            
        painter.setBrush(antenna_tip_color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPoint(center.x(), head_rect.top() - 8), 4, 4)

        eye_y = head_rect.top() + 13
        painter.setBrush(QColor("#0f172a"))
        painter.drawEllipse(QPoint(head_rect.left() + 14, eye_y), 4, 4)
        painter.drawEllipse(QPoint(head_rect.right() - 14, eye_y), 4, 4)

        # Glow configurations
        glow = QRadialGradient(float(center.x()), float(head_rect.bottom() - 6), 14.0)
        if state == "recording":
            glow.setColorAt(0.0, QColor(239, 68, 68, 230))
            glow.setColorAt(1.0, QColor(69, 10, 10, 0))
        elif state == "processing":
            glow.setColorAt(0.0, QColor(245, 158, 11, 230))
            glow.setColorAt(1.0, QColor(69, 26, 3, 0))
        elif state == "error":
            glow.setColorAt(0.0, QColor(244, 63, 94, 230))
            glow.setColorAt(1.0, QColor(76, 5, 25, 0))
        else:
            glow.setColorAt(0.0, QColor(96, 165, 250, 230))
            glow.setColorAt(1.0, QColor(30, 41, 59, 0))
            
        painter.setBrush(glow)
        painter.drawEllipse(QPoint(center.x(), head_rect.bottom() - 5), 10, 10)

        # Mic body configurations
        mic_body_rect = head_rect.adjusted(14, 20, -14, -4)
        mic_gradient = QLinearGradient(
            float(mic_body_rect.left()), float(mic_body_rect.top()),
            float(mic_body_rect.right()), float(mic_body_rect.bottom())
        )
        if state == "recording":
            mic_gradient.setColorAt(0.0, QColor("#fca5a5") if pulse else QColor("#ef4444"))
            mic_gradient.setColorAt(1.0, QColor("#b91c1c"))
        elif state == "processing":
            mic_gradient.setColorAt(0.0, QColor("#fef08a"))
            mic_gradient.setColorAt(1.0, QColor("#d97706"))
        elif state == "error":
            mic_gradient.setColorAt(0.0, QColor("#fda4af"))
            mic_gradient.setColorAt(1.0, QColor("#be123c"))
        else:
            mic_gradient.setColorAt(0.0, QColor("#38bdf8"))
            mic_gradient.setColorAt(1.0, QColor("#0ea5e9"))
            
        painter.setBrush(mic_gradient)
        painter.setPen(QPen(QColor("#1e293b"), 1.2))
        painter.drawRoundedRect(mic_body_rect, 8, 8)

        painter.setPen(QPen(QColor("#eff6ff"), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        stem_x = center.x()
        painter.drawLine(stem_x, mic_body_rect.top() + 3, stem_x, mic_body_rect.bottom() - 3)
        painter.setPen(QPen(QColor("#eff6ff"), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(mic_body_rect.adjusted(5, 4, -5, -5), 200 * 16, 140 * 16)
        painter.drawLine(stem_x - 6, mic_body_rect.bottom() + 1, stem_x + 6, mic_body_rect.bottom() + 1)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            self._drag_start_global = event.globalPosition().toPoint()
            self._drag_start_pos = self.window().pos()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if event.buttons() & Qt.MouseButton.LeftButton:
            delta = event.globalPosition().toPoint() - self._drag_start_global
            if delta.manhattanLength() >= 4:
                self._dragging = True
                self.window().move(self._drag_start_pos + delta)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            if not self._dragging:
                self.clicked.emit()
            else:
                parent = self.window()
                if isinstance(parent, FloatingMicWidget):
                    parent._is_manually_positioned = True
            self._dragging = False
            event.accept()
            return
        super().mouseReleaseEvent(event)


class TranscriptionPreviewTooltip(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.NoDropShadowWindowHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(12, 8, 12, 8)

        self.label = QLabel("", self)
        self.label.setStyleSheet(
            "color: #f3f4f6; font-family: 'Segoe UI', Arial; font-size: 13px; font-weight: 500;"
        )
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setWordWrap(True)
        self.layout.addWidget(self.label)

        self.setMinimumWidth(140)
        self.setMaximumWidth(280)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 120))
        self.setGraphicsEffect(shadow)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        painter.setBrush(QColor(31, 41, 55, 230))
        painter.setPen(QPen(QColor(75, 85, 99, 100), 1))
        painter.drawRoundedRect(rect, 8, 8)

    def reposition_near(self, parent_geometry: QRect) -> None:
        parent_center_x = parent_geometry.x() + parent_geometry.width() // 2
        tooltip_width = self.width()
        tooltip_height = self.height()
        x = parent_center_x - tooltip_width // 2
        y = parent_geometry.y() + parent_geometry.height() + 8
        
        from PyQt6.QtWidgets import QApplication
        screen = QApplication.primaryScreen()
        if screen:
            screen_geo = screen.availableGeometry()
            x = max(screen_geo.left() + 4, min(x, screen_geo.right() - tooltip_width - 4))
            y = max(screen_geo.top() + 4, min(y, screen_geo.bottom() - tooltip_height - 4))
            
        self.move(x, y)

    def show_text(self, text: str, parent_geometry: QRect) -> None:
        if not text.strip():
            self.clear_text()
            return
        self.label.setText(text)
        self.adjustSize()
        self.reposition_near(parent_geometry)
        if not self.isVisible():
            self.show()
            self.raise_()

    def clear_text(self) -> None:
        self.label.clear()
        self.hide()


class FloatingMicWidget(QWidget):
    clicked = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._state = "idle"
        self._pulse = False
        self._default_position = QPoint()
        self._has_default_position = False
        self._is_manually_positioned = False
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.NoDropShadowWindowHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(72, 72)

        self.button = RobotMicButton(self)
        self.button.move(0, 0)
        self.button.clicked.connect(self.clicked.emit)

        self.tooltip = TranscriptionPreviewTooltip()

        self._pulse_timer = QTimer(self)
        self._pulse_timer.setInterval(450)
        self._pulse_timer.timeout.connect(self._toggle_pulse)

        self._fade = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade.setDuration(120)

    def set_state(self, state: str) -> None:
        self._state = state
        if state == "idle":
            self._pulse_timer.stop()
            self.setWindowOpacity(1.0)
            self.tooltip.clear_text()
        elif state == "recording":
            if not self._pulse_timer.isActive():
                self._pulse_timer.start()
            self.tooltip.clear_text()
        elif state == "processing":
            self._pulse_timer.stop()
            self.setWindowOpacity(0.92)
        elif state == "error":
            self._pulse_timer.stop()
            self.setWindowOpacity(1.0)
        self.button.update()

    def show_near(self, rect: tuple[int, int, int, int]) -> None:
        if not self._is_manually_positioned:
            left, top, right, bottom = rect
            x = right + 12 if right else 24
            y = max(top - 8, 24) if top else 24
            
            from PyQt6.QtWidgets import QApplication
            screen = QApplication.primaryScreen()
            if screen:
                screen_geo = screen.availableGeometry()
                x = max(screen_geo.left() + 4, min(x, screen_geo.right() - self.width() - 4))
                y = max(screen_geo.top() + 4, min(y, screen_geo.bottom() - self.height() - 4))
                
            self._default_position = QPoint(x, y)
            self._has_default_position = True
            self.move(x, y)
        self.show()
        self.raise_()
        self.activateWindow()
        self._fade.stop()
        self._fade.setStartValue(0.85)
        self._fade.setEndValue(1.0)
        self._fade.start()

    def reset_to_default_position(self) -> None:
        if not self._has_default_position:
            return
        self.move(self._default_position)
        self.show()
        self.raise_()
        self.activateWindow()

    def hide_overlay(self) -> None:
        self.hide()
        self.tooltip.clear_text()

    def _toggle_pulse(self) -> None:
        self._pulse = not self._pulse
        self.button.update()

    def moveEvent(self, event) -> None:  # noqa: N802
        super().moveEvent(event)
        if hasattr(self, "tooltip") and self.tooltip.isVisible():
            self.tooltip.reposition_near(self.geometry())

    def show_preview_text(self, text: str) -> None:
        if self.isVisible():
            self.tooltip.show_text(text, self.geometry())

