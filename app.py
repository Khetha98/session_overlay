from datetime import datetime, time, timedelta
import random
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

# 2026 South African & Major Financial Holidays (YYYY-MM-DD)
SA_PUBLIC_HOLIDAYS_2026 = {
    "2026-01-01": "New Year's Day",
    "2026-03-21": "Human Rights Day",
    "2026-04-03": "Good Friday",
    "2026-04-06": "Family Day",
    "2026-04-27": "Freedom Day",
    "2026-05-01": "Workers' Day",
    "2026-06-16": "Youth Day",
    "2026-08-09": "National Women's Day",
    "2026-08-10": "Women's Day Observed",
    "2026-09-24": "Heritage Day",
    "2026-12-16": "Day of Reconciliation",
    "2026-12-25": "Christmas Day",
    "2026-12-26": "Day of Goodwill",
}

STUDY_MOTIVATIONS = [
    "“Slow is the new fast. Value dull and boring consistency over chaotic excitement.”",
    "“Markets are closed today. Use this time to refine M2 EA logic, clean up logs, and review backtest MFE/MAE distributions.”",
    "“Automated trading is superior when paired with human discretionary oversight. Master the strategy while the charts are still.”",
    "“The best traders sharpen their edge off-hours. Review your Oliver Velez Elephant Bar, 180s, and Tail Bar triggers today.”",
    "“Consistently profitable traders treat weekends like a laboratory: analyze, tune, backtest, and prepare for Monday.”",
    "“Patience in setup identification beats impulse in execution every single time.”",
]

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
QLabel#WindowBadge[off="true"] {
    color: #e0e7ff;
    background-color: #4338ca;
    border-radius: 5px;
    padding: 2px 6px;
    font-family: "JetBrains Mono", "Consolas", monospace;
    font-size: 11px;
    font-weight: bold;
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
QDialog#StudyDialog {
    background-color: #0f172a;
    border: 2px solid #6366f1;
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


class HolidayStudyDialog(QDialog):
    def __init__(self, reason: str, motivation: str, parent=None):
        super().__init__(parent)
        self.setObjectName("StudyDialog")
        self.setWindowTitle("Market Closed — Study & Strategy Time")
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Dialog
        )
        self.resize(400, 210)

        layout = QVBoxLayout(self)
        title = QLabel(f"MARKET CLOSED ({reason.upper()})")
        title.setStyleSheet("color: #818cf8; font-size: 14px; font-weight: bold;")

        sub = QLabel("No M2 Execution Today — Time to Refine & Backtest")
        sub.setStyleSheet("color: #94a3b8; font-size: 11px; font-weight: bold;")

        quote = QLabel(motivation)
        quote.setWordWrap(True)
        quote.setStyleSheet(
            "color: #f1f5f9; font-size: 12px; font-style: italic; "
            "background-color: #1e293b; padding: 10px; border-radius: 6px;"
        )

        btn = QPushButton("Got It — Let's Study!")
        btn.setStyleSheet(
            "background-color: #6366f1; color: #ffffff; font-weight: bold; "
            "padding: 6px 14px; border-radius: 6px;"
        )
        btn.clicked.connect(self.accept)

        layout.addWidget(title)
        layout.addWidget(sub)
        layout.addWidget(quote)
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
        self._holiday_alerted_date = None
        self._alarm_dialog: QDialog | None = None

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

    def _show_holiday_popup(self, reason: str):
        if self._alarm_dialog is not None:
            self._alarm_dialog.close()
        quote = random.choice(STUDY_MOTIVATIONS)
        dialog = HolidayStudyDialog(reason, quote, self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        dialog.finished.connect(lambda _code: setattr(self, "_alarm_dialog", None))
        self._alarm_dialog = dialog
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def _update_clock(self):
        now = datetime.now(SAST)
        today = now.date()
        date_str = today.strftime("%Y-%m-%d")

        # 1. Check Weekend or Public Holiday
        is_weekend = now.weekday() in (5, 6)  # 5=Saturday, 6=Sunday
        holiday_name = SA_PUBLIC_HOLIDAYS_2026.get(date_str, None)

        if is_weekend or holiday_name:
            reason = holiday_name if holiday_name else ("Weekend (Saturday)" if now.weekday() == 5 else "Weekend (Sunday)")

            # Trigger non-trading study popup once per day
            if self._holiday_alerted_date != today:
                self._holiday_alerted_date = today
                self._show_holiday_popup(reason)

            self.clock_label.setText(f"SAST {now.strftime('%H:%M:%S')}  |  {now.strftime('%A, %d %b')}")
            self.status_label.setText(f"MARKET CLOSED — {reason.upper()}")
            self.status_label.setStyleSheet("color: #818cf8; font-family: monospace; font-size: 11px; font-weight: bold;")

            self.window_badge.setText("OFF-HOURS — TIME TO STUDY & OPTIMIZE EA")
            self.window_badge.setProperty("active", False)
            self.window_badge.setProperty("off", True)
            self.window_badge.style().unpolish(self.window_badge)
            self.window_badge.style().polish(self.window_badge)
            return

        # Reset off-hours badge property for normal trading days
        self.window_badge.setProperty("off", False)

        # 2. Normal Trading Day Logic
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

        self.window_badge.setText("M2 ENTRY 01:45-01:50")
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