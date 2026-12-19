"""Persian-first Windows desktop shell for SJ Trader.

The current shell is deliberately read-only. It displays verified implementation
status and the 102-skill knowledge catalog; it does not fabricate market data or
expose live order actions.
"""
from __future__ import annotations

import sys
import time
from datetime import datetime, timezone
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QMainWindow, QPushButton, QStackedWidget, QTextBrowser, QVBoxLayout,
    QWidget,
)

from sj_trader.skill_registry import SkillCatalogError, load_skill_catalog, read_skill
from sj_trader.market_data import NobitexPublicMarketData, OrderBook


DARK_STYLE = """
QWidget { background: #111315; color: #E8E9E7; font-family: "Segoe UI"; font-size: 10pt; }
QFrame#Sidebar { background: #171A1D; border-right: 1px solid #2B3034; }
QLabel#Brand { color: #F1F0EA; font-size: 19pt; font-weight: 700; letter-spacing: 2px; }
QLabel#Muted { color: #929A9D; }
QLabel#PageTitle { color: #F2F1EC; font-size: 20pt; font-weight: 650; }
QLabel#ModeBadge { color: #D7C79C; background: #302B20; border: 1px solid #64583A; border-radius: 8px; padding: 7px 12px; font-weight: 700; }
QPushButton { background: transparent; color: #B8BEC0; border: 0; border-radius: 7px; padding: 11px 12px; text-align: right; }
QPushButton:hover { background: #252A2E; color: #FFFFFF; }
QPushButton:checked { background: #30363A; color: #FFFFFF; border-right: 3px solid #C6B783; }
QFrame#Card { background: #1A1E21; border: 1px solid #30373B; border-radius: 12px; }
QLabel#CardTitle { color: #929A9D; font-size: 9pt; }
QLabel#CardValue { color: #F1F0EA; font-size: 17pt; font-weight: 650; }
QLineEdit, QListWidget, QTextBrowser { background: #171A1D; border: 1px solid #343B3F; border-radius: 8px; padding: 9px; selection-background-color: #5D5846; }
QListWidget::item { padding: 8px; border-radius: 5px; }
QListWidget::item:selected { background: #30363A; color: #FFFFFF; }
QTextBrowser { color: #D5D9D8; }
"""


def _label(text: str, object_name: str | None = None) -> QLabel:
    widget = QLabel(text)
    if object_name:
        widget.setObjectName(object_name)
    widget.setWordWrap(True)
    return widget


def _card(title: str, value: str, detail: str) -> QFrame:
    frame = QFrame()
    frame.setObjectName("Card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(17, 15, 17, 15)
    layout.addWidget(_label(title, "CardTitle"))
    layout.addWidget(_label(value, "CardValue"))
    layout.addWidget(_label(detail, "Muted"))
    layout.addStretch(1)
    return frame


def _notice(title: str, detail: str) -> QFrame:
    frame = QFrame()
    frame.setObjectName("Card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 15, 18, 15)
    layout.addWidget(_label(title))
    layout.addWidget(_label(detail, "Muted"))
    return frame


class MarketRefreshWorker(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def run(self) -> None:
        try:
            book = NobitexPublicMarketData(timeout=8.0).order_book("BTCIRT")
            self.succeeded.emit(book)
        except Exception as exc:
            self.failed.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SJ Trader")
        self.resize(1440, 900)
        self.setMinimumSize(1100, 720)
        self.pages: dict[str, QWidget] = {}
        self.page_titles: dict[str, str] = {}
        self._build_shell()
        self._navigate("overview")

    def _build_shell(self) -> None:
        root = QWidget()
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(238)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(18, 24, 18, 20)
        side.setSpacing(8)
        side.addWidget(_label("SJ TRADER", "Brand"))
        side.addWidget(_label("AUTONOMOUS CRYPTO RESEARCH", "Muted"))
        side.addSpacing(22)

        self.stack = QStackedWidget()
        self.nav_buttons: dict[str, QPushButton] = {}
        navigation = [
            ("overview", "نمای کلی"),
            ("market", "بازار"),
            ("strategies", "استراتژی‌ها"),
            ("backtest", "بک‌تست و تحقیق"),
            ("skills", "کتابخانه ۱۰۲ مهارت"),
            ("risk", "مدیریت ریسک"),
            ("orders", "سفارش‌ها"),
            ("logs", "گزارش رویدادها"),
            ("settings", "تنظیمات"),
        ]
        for key, title in navigation:
            button = QPushButton(title)
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, page=key: self._navigate(page))
            side.addWidget(button)
            self.nav_buttons[key] = button
        side.addStretch(1)
        side.addWidget(_notice("وضعیت ایمنی", "معاملات واقعی غیرفعال است. این نسخه فقط قابلیت‌های پیاده‌سازی‌شده و وضعیت واقعی اتصال را نمایش می‌دهد."))

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(28, 22, 28, 20)
        content_layout.setSpacing(18)

        top = QHBoxLayout()
        self.title_label = _label("نمای کلی", "PageTitle")
        top.addWidget(self.title_label)
        top.addStretch(1)
        top.addWidget(_label("RESEARCH MODE  •  LIVE DISABLED", "ModeBadge"))
        content_layout.addLayout(top)

        for key, page in self._create_pages().items():
            self.pages[key] = page
            self.stack.addWidget(page)
        content_layout.addWidget(self.stack, 1)
        content_layout.addWidget(_label("SJ Trader  |  Nobitex BTCIRT Spot  |  داده و وضعیت فقط بر اساس شواهد تأییدشده", "Muted"))

        outer.addWidget(sidebar)
        outer.addWidget(content, 1)
        self.setCentralWidget(root)

    def _create_pages(self) -> dict[str, QWidget]:
        return {
            "overview": self._overview_page(),
            "market": self._market_page(),
            "strategies": self._status_page("استراتژی‌ها", "موتور مرجع تحقیق شامل اندیکاتورها و استراتژی‌های قابل آزمون است؛ هیچ سیگنالی به‌تنهایی سفارش ایجاد نمی‌کند.", [
                ("اندیکاتورها", "SMA • EMA • RSI • MACD", "محاسبات مرجع؛ نیازمند داده معتبر و کافی."),
                ("ابزارهای تحقیق", "Bollinger • Breakout", "ارزیابی فقط با هزینه و داده خارج از نمونه."),
                ("انتخاب استراتژی", "غیرفعال تا ارزیابی", "بدون رتبه‌بندی معتبر، انتخاب خودکار انجام نمی‌شود."),
            ]),
            "backtest": self._status_page("بک‌تست و تحقیق", "نتیجه واقعی فقط پس از اجرای تحقیق روی دیتاست محلی معتبر قابل نمایش است.", [
                ("دیتاست BTCIRT", "تأیید نشده", "manifest ناقص یا دارای gap برای رتبه‌بندی کافی نیست."),
                ("Walk-Forward", "موتور مرجع موجود", "تعداد fold و معاملات باید از معیارهای پذیرش عبور کند."),
                ("Buy & Hold", "Baseline موجود", "هزینه و زمان ورود باید با استراتژی هم‌تراز باشد."),
            ]),
            "skills": self._skills_page(),
            "risk": self._status_page("مدیریت ریسک", "قواعد سیاستی در این نسخه سخت‌گیرانه هستند؛ رابط کاربری اجازه تغییر خودکار محدودیت‌ها را نمی‌دهد.", [
                ("نوع بازار", "Spot Only", "بدون مارجین، اهرم، Futures یا Short."),
                ("حد ضرر و توقف", "نیازمند اتصال موتور ریسک", "تا تکمیل کنترل‌های اجرایی، Live مسدود می‌ماند."),
                ("Kill Switch", "سیاست تعریف شده", "اتصال کامل به مسیر سفارش هنوز در حال توسعه است."),
            ]),
            "orders": self._status_page("سفارش‌ها", "اتصال خصوصی و موتور ارسال سفارش در این نسخه پیاده‌سازی نشده است؛ هیچ سفارش واقعی ارسال نمی‌شود.", [
                ("وضعیت API خصوصی", "پیاده‌سازی نشده", "کلید API را در این نسخه وارد نکنید."),
                ("سفارش‌های باز", "در دسترس نیست", "هیچ وضعیت حسابی جعل یا شبیه‌سازی نمی‌شود."),
                ("حالت Paper", "در حال توسعه", "Paper باید از نظر فنی از endpoint سفارش واقعی جدا باشد."),
            ]),
            "logs": self._status_page("گزارش رویدادها", "ثبت رویدادهای مرجع موجود است؛ اتصال گزارش‌گیری کامل محصول در دست توسعه است.", [
                ("رویدادهای تحقیق", "محلی", "هر اجرا باید شناسه داده و تنظیمات داشته باشد."),
                ("رخدادهای امنیتی", "نیازمند تکمیل", "کلیدها و اطلاعات محرمانه نباید وارد گزارش شوند."),
                ("گزارش معاملات", "در دسترس نیست", "تا اتصال واقعی، سابقه معامله‌ای نمایش داده نمی‌شود."),
            ]),
            "settings": self._status_page("تنظیمات", "پیکربندی حساب و کلید API هنوز فعال نیست. اطلاعات محرمانه را در چت یا فایل پروژه قرار ندهید.", [
                ("صرافی", "Nobitex", "قرارداد رسمی و دسترسی حساب باید جداگانه بررسی شود."),
                ("ذخیره امن کلید", "پیاده‌سازی نشده", "هدف نهایی: Windows Credential Manager / DPAPI."),
                ("زبان", "فارسی • RTL", "زیرساخت چندزبانه بعداً اضافه می‌شود."),
            ]),
        }

    def _overview_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(18)
        cards = QHBoxLayout()
        cards.addWidget(_card("حالت اجرا", "RESEARCH", "هیچ سفارش واقعی مجاز نیست."))
        cards.addWidget(_card("اتصال صرافی", "قطع", "اتصال حساب یا API فعال نیست."))
        cards.addWidget(_card("داده بازار", "ناموجود", "قیمت زنده یا ساختگی نمایش داده نمی‌شود."))
        cards.addWidget(_card("کتابخانه مهارت", "۱۰۲ مهارت", "درجه بلوغ همه موارد: Draft"))
        layout.addLayout(cards)
        layout.addWidget(_notice("وضعیت توسعه", "موتور مرجع داده عمومی، ذخیره‌سازی، اندیکاتورها، بک‌تست و Walk-Forward در مخزن موجود است. پوسته دسکتاپ به‌تازگی اضافه شده؛ اتصال API خصوصی، Paper execution، مدیریت سفارش و انتشار نهایی هنوز کامل نیست."))
        layout.addWidget(_notice("دروازه ایمنی", "Live Trading به‌صورت پیش‌فرض خاموش است. هیچ مهارت، مدل هوش مصنوعی یا استراتژی اجازه دور زدن کنترل ریسک و تأیید انسانی را ندارد."))
        layout.addStretch(1)
        return page

    def _status_page(self, title: str, intro: str, cards: list[tuple[str, str, str]]) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)
        layout.addWidget(_label(title, "PageTitle"))
        layout.addWidget(_label(intro, "Muted"))
        for item in cards:
            layout.addWidget(_card(*item))
        layout.addStretch(1)
        return page


    def _market_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)
        layout.addWidget(_label("بازار BTCIRT", "PageTitle"))
        layout.addWidget(_label("دریافت دستی داده عمومی و فقط‌خواندنی از نوبیتکس؛ بدون کلید API و بدون امکان سفارش‌گذاری.", "Muted"))
        self.market_status = _label("وضعیت: هنوز داده‌ای دریافت نشده است", "Muted")
        layout.addWidget(self.market_status)
        self.market_refresh_button = QPushButton("دریافت آخرین Order Book")
        self.market_refresh_button.clicked.connect(self._refresh_market)
        layout.addWidget(self.market_refresh_button)
        metrics = [
            ("last", "آخرین معامله", "IRT"),
            ("bid", "بهترین خرید", "IRT"),
            ("ask", "بهترین فروش", "IRT"),
            ("spread", "فاصله خرید/فروش", "basis points"),
            ("updated", "زمان آخرین به‌روزرسانی", "UTC"),
        ]
        self.market_value_labels = {}
        row = QHBoxLayout()
        for key, title, unit in metrics:
            frame = QFrame()
            frame.setObjectName("Card")
            box = QVBoxLayout(frame)
            box.setContentsMargins(14, 14, 14, 14)
            box.addWidget(_label(title, "CardTitle"))
            value = _label("—", "CardValue")
            value.setTextInteractionFlags(Qt.TextSelectableByMouse)
            box.addWidget(value)
            box.addWidget(_label(unit, "Muted"))
            self.market_value_labels[key] = value
            row.addWidget(frame, 1)
        layout.addLayout(row)
        layout.addWidget(_notice("قانون کیفیت داده", "زمان دریافت از صرافی بررسی می‌شود. داده کهنه یا دارای timestamp غیرمعتبر، فقط با برچسب هشدار نمایش داده می‌شود و مبنای سیگنال یا معامله نیست."))
        layout.addStretch(1)
        self.market_worker = None
        self._last_market_request_monotonic = None
        return page

    def _refresh_market(self) -> None:
        if self.market_worker is not None and self.market_worker.isRunning():
            return
        now = time.monotonic()
        if self._last_market_request_monotonic is not None and now - self._last_market_request_monotonic < 2.0:
            self.market_status.setText("برای رعایت محدودیت درخواست نوبیتکس، حداقل ۲ ثانیه بین درخواست‌ها فاصله لازم است.")
            return
        self._last_market_request_monotonic = now
        self.market_refresh_button.setEnabled(False)
        self.market_status.setText("در حال دریافت داده عمومی BTCIRT از نوبیتکس…")
        self.market_worker = MarketRefreshWorker(self)
        self.market_worker.succeeded.connect(self._market_loaded)
        self.market_worker.failed.connect(self._market_failed)
        self.market_worker.finished.connect(lambda: self.market_refresh_button.setEnabled(True))
        self.market_worker.start()

    def _market_loaded(self, book: OrderBook) -> None:
        age_ms = int(time.time() * 1000) - book.last_update_ms
        updated = datetime.fromtimestamp(book.last_update_ms / 1000, tz=timezone.utc)
        self.market_value_labels["updated"].setText(updated.strftime("%Y-%m-%d %H:%M:%S"))
        if age_ms < -5000:
            for key in ("last", "bid", "ask", "spread"):
                self.market_value_labels[key].setText("نامعتبر")
            self.market_status.setText("زمان داده در آینده است؛ قیمت‌ها برای تصمیم‌گیری معتبر نیستند.")
            return
        self.market_value_labels["last"].setText(format(book.last_trade_price, ",f"))
        self.market_value_labels["bid"].setText(format(book.best_bid, ",f"))
        self.market_value_labels["ask"].setText(format(book.best_ask, ",f"))
        self.market_value_labels["spread"].setText(f"{book.spread_bps:.2f}")
        if age_ms > 15000:
            state = f"هشدار: داده کهنه است؛ سن داده {age_ms / 1000:.1f} ثانیه."
        else:
            state = f"داده عمومی دریافت شد؛ سن داده {max(0, age_ms) / 1000:.1f} ثانیه."
        self.market_status.setText(state)

    def _market_failed(self, message: str) -> None:
        self.market_status.setText(f"دریافت داده ناموفق بود: {message}")

    def _skills_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(_label("کتابخانه مهارت‌های SJ Trader", "PageTitle"))
        layout.addWidget(_label("۱۰۲ مهارت به‌صورت دارایی متنی در بسته Python قرار می‌گیرند. متن مهارت‌ها راهنمای غیرقابل‌اعتماد است و هیچ مجوز اجرایی ایجاد نمی‌کند.", "Muted"))
        self.skill_search = QLineEdit()
        self.skill_search.setPlaceholderText("جست‌وجوی مهارت به فارسی یا انگلیسی...")
        layout.addWidget(self.skill_search)
        row = QHBoxLayout()
        self.skill_list = QListWidget()
        self.skill_detail = QTextBrowser()
        self.skill_detail.setLayoutDirection(Qt.LeftToRight)
        self.skill_detail.setOpenExternalLinks(False)
        row.addWidget(self.skill_list, 1)
        row.addWidget(self.skill_detail, 2)
        layout.addLayout(row, 1)
        try:
            self.skill_catalog = load_skill_catalog(expected_count=102)
            self._populate_skills(self.skill_catalog)
        except SkillCatalogError as exc:
            self.skill_catalog = ()
            self.skill_detail.setPlainText(f"خطای بارگذاری کتابخانه مهارت‌ها:\n{exc}")
        self.skill_search.textChanged.connect(self._filter_skills)
        self.skill_list.currentTextChanged.connect(self._show_skill)
        if self.skill_list.count():
            self.skill_list.setCurrentRow(0)
        return page

    def _populate_skills(self, skills) -> None:
        self.skill_list.clear()
        for skill in skills:
            self.skill_list.addItem(f"{skill.name}   [{skill.status.upper()}]")

    def _filter_skills(self, query: str) -> None:
        from sj_trader.skill_registry import search_skills
        if not query.strip():
            selected = self.skill_catalog
        else:
            try:
                selected = search_skills(query, limit=102, catalog=self.skill_catalog)
            except ValueError:
                selected = self.skill_catalog
        self._populate_skills(selected)
        if self.skill_list.count():
            self.skill_list.setCurrentRow(0)
        else:
            self.skill_detail.setPlainText("مهارتی با این عبارت پیدا نشد.")

    def _show_skill(self, item: str) -> None:
        if not item:
            return
        skill_id = item.split("   [", 1)[0]
        try:
            self.skill_detail.setMarkdown(read_skill(skill_id, self.skill_catalog))
        except (KeyError, SkillCatalogError, OSError) as exc:
            self.skill_detail.setPlainText(f"بارگذاری مهارت ناموفق بود:\n{exc}")

    def _navigate(self, key: str) -> None:
        titles = {
            "overview": "نمای کلی", "market": "بازار", "strategies": "استراتژی‌ها",
            "backtest": "بک‌تست و تحقیق", "skills": "کتابخانه مهارت‌ها",
            "risk": "مدیریت ریسک", "orders": "سفارش‌ها", "logs": "گزارش رویدادها",
            "settings": "تنظیمات",
        }
        for button_key, button in self.nav_buttons.items():
            button.setChecked(button_key == key)
        self.title_label.setText(titles[key])
        self.stack.setCurrentWidget(self.pages[key])


    def closeEvent(self, event) -> None:
        worker = getattr(self, "market_worker", None)
        if worker is not None and worker.isRunning():
            worker.wait(8500)
        super().closeEvent(event)


def create_window() -> MainWindow:
    return MainWindow()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("SJ Trader")
    app.setFont(QFont("Segoe UI", 10))
    app.setLayoutDirection(Qt.RightToLeft)
    app.setStyleSheet(DARK_STYLE)
    window = create_window()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
