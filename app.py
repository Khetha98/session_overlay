from datetime import datetime, time, timedelta
import subprocess
import sys
from zoneinfo import ZoneInfo

from PySide6.QtCore import Qt, QTimer, QPoint
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QDialog,
)

SAST = ZoneInfo("Africa/Johannesburg")
LONDON = ZoneInfo("Europe/London")
NY = ZoneInfo("America/New_York")

OVERLAP_START_SAST = time(15, 0)
OVERLAP_END_SAST = time(19, 0)
CANDLE_SECONDS = 120  # M2 = 120s

STYLESHEET = """
QWidget#OverlayPanel {
    background-color: rgba(15, 23, 42, 235);
    border: 1px solid #38bdf8;
    border-radius: 10px;
}
QLabel#TitleLabel {
    color: #38bdf8;
    font-family: "JetBrains Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: bold;
}
QLabel#ClockLabel {
    color: #f8fafc;
    font-family: "JetBrains Mono", "Consolas", monospace;
    font-size: 15px;
    font-weight: bold;
}
QLabel#StatusLabel {
    color: #fbbf24;
    font-family: "JetBrains Mono", "Consolas", monospace;
    font-size: 11px;
}
QLabel#WindowBadge[active="true"] {
    color: #052e16;
    background-color: #4ade80;
    border-radius: 5px;
    padding: 2px 6px;
    font-family: "JetBrains Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: bold;
}
QLabel#WindowBadge[active="false"] {
    color: #94a3b8;
    background-color: #1e293b;
    border-radius: 5px;
    padding: 2px 6px;
    font-family: "JetBrains Mono", "Consolas", monospace;
    font-size: 11px;
}
QPushButton#CloseBtn {
    background-color: transparent;
    color: #94a3b8;
    border: none;
    font-weight: bold;
    padding: 2px 6px;
}
QPushButton#CloseBtn:hover {
    color: #f87171;
}
QDialog#AlarmDialog {
    background-color: #111827;
    border: 2px solid #10b981;
    border-radius: 10px;
}
"""


def trigger_sound():
    for cmd in (
        ["paplay", "/usr/share/sounds/freedesktop/stereo/alarm-clock-elapsed.oga"],
        ["aplay", "/usr/share/sounds/freedesktop/stereo/complete.oga"],
    ):
        try:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except FileNotFoundError:
            continue
    print("\a", end="", flush=True)


class OverlapAlarmDialog(QDialog):
    def __init__(self, now_sast: datetime, parent=None):
        super().__init__(parent)
        self.setObjectName("AlarmDialog")
        self.setWindowTitle("London / NY Overlap Started")
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Dialog
        )
        self.resize(360, 150)

        layout = QVBoxLayout(self)
        title = QLabel("LONDON / NY OVERLAP STARTED")
        title.setStyleSheet("color: #34d399; font-size: 14px; font-weight: bold;")

        details = QLabel(
            f"SAST: {now_sast.strftime('%H:%M:%S')}\n"
            f"New York: {now_sast.astimezone(NY).strftime('%H:%M:%S')}  |  "
            f"London: {now_sast.astimezone(LONDON).strftime('%H:%M:%S')}"
        )
        details.setStyleSheet("color: #e5e7eb; font-size: 12px;")

        btn = QPushButton("OK")
        btn.setStyleSheet(
            "background-color: #10b981; color: #052e16; font-weight: bold; "
            "padding: 6px 14px; border-radius: 6px;"
        )
        btn.clicked.connect(self.accept)

        layout.addWidget(title)
        layout.addWidget(details)
        layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignRight)


class SessionOverlay(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("OverlayPanel")
        self.setWindowFlags(
            Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self._drag_pos: QPoint | None = None
        self._alerted_date = None
        self._alarm_dialog: OverlapAlarmDialog | None = None

        self._build_ui()
        self.move(1180, 90)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_clock)
        self.timer.start(200)
        self._update_clock()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.card = QWidget(self)
        self.card.setObjectName("OverlayPanel")
        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(12, 10, 12, 10)
        card_layout.setSpacing(6)

        top_row = QHBoxLayout()
        title = QLabel("VELEZ M2 SESSION HUD")
        title.setObjectName("TitleLabel")

        close_btn = QPushButton("✕")
        close_btn.setObjectName("CloseBtn")
        close_btn.clicked.connect(QApplication.quit)

        top_row.addWidget(title)
        top_row.addStretch()
        top_row.addWidget(close_btn)

        self.clock_label = QLabel()
        self.clock_label.setObjectName("ClockLabel")

        self.status_label = QLabel()
        self.status_label.setObjectName("StatusLabel")

        self.window_badge = QLabel("M2 ENTRY 01:45-01:50")
        self.window_badge.setObjectName("WindowBadge")
        self.window_badge.setProperty("active", False)

        card_layout.addLayout(top_row)
        card_layout.addWidget(self.clock_label)
        card_layout.addWidget(self.status_label)
        card_layout.addWidget(self.window_badge)

        outer.addWidget(self.card)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None

    def _show_overlap_alarm(self, now_sast: datetime):
            trigger_sound()
            if self._alarm_dialog is not None:
                self._alarm_dialog.close()
            dialog = OverlapAlarmDialog(now_sast, self)
            dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
            dialog.finished.connect(lambda _code: setattr(self, "_alarm_dialog", None))
            self._alarm_dialog = dialog
            dialog.show()
            dialog.raise_()
            dialog.activateWindow()

    def _update_clock(self):
        now = datetime.now(SAST)
        today = now.date()

        start_dt = datetime.combine(today, OVERLAP_START_SAST, tzinfo=SAST)
        end_dt = datetime.combine(today, OVERLAP_END_SAST, tzinfo=SAST)
        if end_dt <= start_dt:
            end_dt += timedelta(days=1)

        if self._alerted_date != today and start_dt <= now < end_dt:
            self._alerted_date = today
            self._show_overlap_alarm(now)

        sec_of_day = now.hour * 3600 + now.minute * 60 + now.second
        elapsed = sec_of_day % CANDLE_SECONDS
        rem = CANDLE_SECONDS - elapsed
        in_window = 105 <= elapsed <= 110

        self.clock_label.setText(
            f"SAST {now.strftime('%H:%M:%S')}  |  "
            f"Elap {elapsed // 60:02d}:{elapsed % 60:02d} (Rem {rem // 60:02d}:{rem % 60:02d})"
        )

        if now < start_dt:
            countdown = str(start_dt - now).split(".")[0]
            self.status_label.setText(f"Overlap starts in {countdown}")
            self.status_label.setStyleSheet("color: #fbbf24; font-family: monospace; font-size: 11px;")
        elif start_dt <= now < end_dt:
            left = str(end_dt - now).split(".")[0]
            self.status_label.setText(f"OVERLAP ACTIVE — {left} remaining")
            self.status_label.setStyleSheet("color: #34d399; font-family: monospace; font-size: 11px;")
        else:
            self.status_label.setText("Overlap finished for today")
            self.status_label.setStyleSheet("color: #94a3b8; font-family: monospace; font-size: 11px;")

        if self.window_badge.property("active") != in_window:
            self.window_badge.setProperty("active", in_window)
            self.window_badge.style().unpolish(self.window_badge)
            self.window_badge.style().polish(self.window_badge)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet(STYLESHEET)
    win = SessionOverlay()
    win.show()
    sys.exit(app.exec())
