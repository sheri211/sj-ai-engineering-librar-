"""Functional research workbench for SJ Trader; Live exchange orders remain disabled."""
from __future__ import annotations

import sys
import time
import sqlite3
from decimal import Decimal
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QTimer, QStandardPaths
from PySide6.QtGui import QPainter, QPen
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QComboBox, QMessageBox, QFrame, QListWidget, QTextEdit, QFileDialog,
)

from sj_trader.market_data import NobitexPublicMarketData, OrderBook, parse_order_book
from sj_trader.trade_chart import append_new_trade_batch_prices
from sj_trader.live_feed import NobitexLiveTradeFeed
from sj_trader.storage import NobitexMarketStore
from sj_trader.historical_data import RESOLUTIONS
from sj_trader.dataset_manager import HistoricalDatasetManager
from sj_trader.research_runner import run_research, load_candles
from sj_trader.ai_paper import AIPaperOrchestrator, AIPaperError
from sj_trader.ml_forecaster import train_chronological_model
from sj_trader.prediction_ledger import PredictionLedger
from sj_trader.quality_monitor import evaluate_model_quality
from sj_trader.forecast_service import (save_active_model_snapshot, load_active_model_snapshot, run_forecast_cycle)
from sj_trader.paper import PaperTradingEngine, PaperTradingError
from sj_trader.paper_controller import PaperExecutionController
from sj_trader.risk import RiskGuard, RiskRejected
from sj_trader.windows_credentials import save_api_key, load_api_key, delete_api_key, CredentialStoreError
from sj_trader.nobitex_private import NobitexReadOnlyClient
from sj_trader.order_manager import OrderManager
from sj_trader.reconciliation import OrderSnapshot, BalanceSnapshot
from sj_trader.account_ledger import LocalAccountLedger
from sj_trader.account_sync import reconcile_account_snapshot
from sj_trader.reconciliation_store import ReconciliationStore
from sj_trader.paper_matching import PaperMatchingEngine
from sj_trader.agent_paper import AgentPaperBridge
from sj_trader.price_action_context import TimeframeInput, build_multi_timeframe_price_action_context
from sj_trader.meta_agent import MetaAgent
from sj_trader.order_flow_agent import OrderFlowAgent
from sj_trader.news_agent import NewsReport
from sj_trader.account_sync import parse_remote_balances, parse_remote_orders, parse_remote_trades
from sj_trader.skill_registry import load_skill_catalog, search_skills, read_skill
from sj_trader.skill_learning import SkillLearningStore



def app_dir() -> Path:
    location = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
    path = Path(location) if location else (Path.home() / ".sj-trader")
    path.mkdir(parents=True, exist_ok=True)
    return path


def market_db() -> Path:
    return app_dir() / "market-data.sqlite3"


def prediction_ledger_db() -> Path:
    return app_dir() / "prediction-ledger.sqlite3"


def model_snapshot_dir() -> Path:
    path = app_dir() / "model-snapshots"
    path.mkdir(parents=True, exist_ok=True)
    return path


class Chart(QWidget):
    def __init__(self):
        super().__init__()
        self.values = []
        self.setMinimumHeight(250)

    def set_values(self, values):
        self.values = list(values)[-500:]
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        area = self.rect().adjusted(12, 12, -12, -12)
        painter.setPen(QPen(Qt.darkGray, 1))
        painter.drawRect(area)
        if len(self.values) < 2:
            painter.setPen(QPen(Qt.gray, 1))
            painter.drawText(area, Qt.AlignCenter, "در انتظار داده واقعی BTCIRT")
            return
        lo, hi = min(self.values), max(self.values)
        span = hi - lo or Decimal(1)
        pts = []
        for i, value in enumerate(self.values):
            x = area.left() + i * area.width() / (len(self.values) - 1)
            y = area.bottom() - float((value - lo) / span) * area.height()
            pts.append((int(x), int(y)))
        painter.setPen(QPen(Qt.lightGray, 2))
        for a, b in zip(pts, pts[1:]):
            painter.drawLine(a[0], a[1], b[0], b[1])
        painter.setPen(QPen(Qt.gray, 1))
        painter.drawText(area.adjusted(6, 4, -6, -4), Qt.AlignTop | Qt.AlignLeft,
                         "نمودار معاملات نمونه‌برداری‌شده؛ نه Tape کامل بازار")


class MarketWorker(QThread):
    succeeded = Signal(object, object)
    failed = Signal(str)

    def run(self):
        store = None
        try:
            store = NobitexMarketStore(market_db())
            feed_result = NobitexLiveTradeFeed(store, min_interval_seconds=2.0).poll_once()
            client = NobitexPublicMarketData(timeout=8)
            raw_book = client.order_book_payload("BTCIRT")
            book = parse_order_book("BTCIRT", raw_book)
            store.store_raw_market_payload(endpoint="/v3/orderbook/BTCIRT",
                symbol="BTCIRT", raw_payload=raw_book,
                received_at_ms=int(time.time()*1000))
            self.succeeded.emit(feed_result, book)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            if store is not None:
                store.close()


class DatasetWorker(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, resolution, start_s, end_s):
        super().__init__()
        self.resolution, self.start_s, self.end_s = resolution, start_s, end_s

    def run(self):
        store = None
        try:
            store = NobitexMarketStore(market_db())
            result = HistoricalDatasetManager(store).download(
                resolution=self.resolution, from_seconds=self.start_s,
                to_seconds=self.end_s, max_pages_this_run=20)
            self.succeeded.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            if store is not None:
                store.close()


class ResearchWorker(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, resolution, strategy, initial, fee, slippage, quantity):
        super().__init__()
        self.args = (resolution, strategy, initial, fee, slippage, quantity)

    def run(self):
        store = None
        try:
            resolution, strategy, initial, fee, slippage, quantity = self.args
            store = NobitexMarketStore(market_db())
            result = run_research(store, interval_ms=RESOLUTIONS[resolution],
                strategy_name=strategy, initial_quote=Decimal(initial),
                fee_bps=Decimal(fee), slippage_bps=Decimal(slippage),
                quantity=Decimal(quantity))
            self.succeeded.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            if store is not None:
                store.close()


class AccountWorker(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, public_key, private_key):
        super().__init__()
        self.public_key, self.private_key = public_key, private_key

    def run(self):
        try:
            self.succeeded.emit(NobitexReadOnlyClient(
                self.public_key, self.private_key, timeout=12
            ).account_snapshot())
        except Exception as exc:
            self.failed.emit(str(exc))


class MLResearchWorker(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, resolution):
        super().__init__()
        self.resolution = resolution

    def run(self):
        store = None
        ledger = None
        try:
            interval_ms = RESOLUTIONS[self.resolution]
            store = NobitexMarketStore(market_db())
            candles = load_candles(store, interval_ms=interval_ms)
            report = train_chronological_model(
                candles, interval_ms=interval_ms,
                horizon=3, edge_bps=12.0, train_fraction=0.70, epochs=300)
            snapshot = save_active_model_snapshot(
                report.model, model_snapshot_dir(), interval_ms=interval_ms)
            ledger = PredictionLedger(prediction_ledger_db())
            cycle = run_forecast_cycle(
                ledger, model_snapshot_dir(), candles,
                interval_ms=interval_ms,
                now_ms=int(time.time() * 1000),
                symbol="BTCIRT")
            self.succeeded.emit({"report": report, "snapshot": snapshot, "cycle": cycle})
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            if ledger is not None:
                ledger.close()
            if store is not None:
                store.close()


class ForecastCycleWorker(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, interval_ms):
        super().__init__()
        self.interval_ms = interval_ms

    def run(self):
        store = None
        ledger = None
        try:
            store = NobitexMarketStore(market_db())
            candles = load_candles(store, interval_ms=self.interval_ms)
            ledger = PredictionLedger(prediction_ledger_db())
            result = run_forecast_cycle(
                ledger, model_snapshot_dir(), candles,
                interval_ms=self.interval_ms, now_ms=int(time.time() * 1000),
                symbol="BTCIRT")
            self.succeeded.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            if ledger is not None:
                ledger.close()
            if store is not None:
                store.close()


class ModelQualityWorker(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, model_version, window_size=100):
        super().__init__()
        self.model_version = model_version
        self.window_size = window_size

    def run(self):
        ledger = None
        try:
            ledger = PredictionLedger(prediction_ledger_db())
            report = evaluate_model_quality(
                ledger, model_version=self.model_version, symbol="BTCIRT",
                window_size=self.window_size, windows=3)
            self.succeeded.emit(report)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            if ledger is not None:
                ledger.close()


class AgentBridgeWorker(QThread):
    succeeded = Signal(object, object, object, object, object)
    failed = Signal(str)

    def __init__(self, interval_ms):
        super().__init__()
        self.interval_ms = interval_ms

    def run(self):
        store = None
        try:
            now_ms = int(time.time() * 1000)
            client = NobitexPublicMarketData(timeout=10)
            book = client.order_book("BTCIRT")
            trades = client.recent_trades("BTCIRT")
            flow = OrderFlowAgent(max_age_ms=15000).analyze(book, trades, now_ms=now_ms)
            store = NobitexMarketStore(market_db())
            candles = load_candles(store, interval_ms=self.interval_ms)
            model, _snapshot = load_active_model_snapshot(model_snapshot_dir(), interval_ms=self.interval_ms, symbol="BTCIRT")
            forecast = model.predict(candles)
            # Build point-in-time price action only from locally stored, closed BTCIRT bars.
            # Missing or gapped timeframe history is not fabricated or silently repaired.
            price_action_report = None
            timeframe_inputs = []
            for resolution in ("5", "15", "60", "240"):
                timeframe_candles = load_candles(store, interval_ms=RESOLUTIONS[resolution])
                if timeframe_candles:
                    timeframe_inputs.append(TimeframeInput(
                        resolution, RESOLUTIONS[resolution], timeframe_candles))
            if timeframe_inputs:
                try:
                    price_action_report = build_multi_timeframe_price_action_context(
                        tuple(timeframe_inputs), as_of_time_ms=now_ms)
                except ValueError:
                    # A gap or invalid local history makes this context unavailable.
                    price_action_report = None
            # No licensed/validated live news provider is configured. This is
            # intentionally insufficient evidence, forcing the council to abstain.
            news = NewsReport((), (), 0.0, "insufficient_verified_news")
            self.succeeded.emit(book, flow, news, forecast, price_action_report)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            if store is not None:
                store.close()


class Workbench(QMainWindow):
    def __init__(self, *, auto_start_market=True):
        super().__init__()
        app = QApplication.instance()
        if app is not None:
            app.setOrganizationName("SJ")
            app.setApplicationName("SJTrader")
        self.setWindowTitle("SJ Trader — Research Workbench")
        self.setMinimumSize(1100, 720)
        self.resize(1380, 900)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet("""
            QWidget { background:#111315; color:#E8E9E7; font-family:'Segoe UI'; font-size:10pt; }
            QTabWidget::pane { border:1px solid #30373B; top:-1px; }
            QTabBar::tab { background:#1A1E21; color:#B8BEC0; min-height:44px; padding:10px 16px; border:1px solid #30373B; }
            QTabBar::tab:selected { background:#30363A; color:#F1F0EA; border-bottom:2px solid #C6B783; }
            QTabBar::tab:focus { border:1px solid #C6B783; }
            QLineEdit,QComboBox { background:#171A1D; border:1px solid #343B3F; border-radius:6px; min-height:40px; padding:7px 10px; selection-background-color:#5D5846; }
            QLineEdit:focus,QComboBox:focus { border:1px solid #C6B783; }
            QPushButton { background:#30363A; color:#F1F0EA; border:1px solid #41494E; min-height:44px; padding:9px 14px; border-radius:8px; }
            QPushButton:hover { background:#3A4247; border-color:#667178; }
            QPushButton:pressed { background:#252B2F; }
            QPushButton:focus { border:1px solid #C6B783; }
            QPushButton:disabled { background:#1B1F22; color:#70787B; border-color:#30373B; }
            QLabel { background:transparent; border:0; padding:0; }
            QLabel#sectionTitle { color:#F1F0EA; font-size:12pt; font-weight:600; }
            QLabel#marketState { background:#1A1E21; color:#B8BEC0; border:1px solid #30373B; border-radius:8px; padding:10px 12px; }
            QLabel#marketMetric { background:#1A1E21; color:#F1F0EA; border:1px solid #30373B; border-radius:8px; padding:12px; font-weight:600; }
            QLabel#marketNote { color:#9AA2A6; }
            QListWidget::item { padding:8px; }
            QTextEdit { background:#171A1D; border:1px solid #343B3F; border-radius:6px; padding:8px; }
            QTextEdit:focus { border:1px solid #C6B783; }
        """)
        self.last_book = None
        self._last_market_request_monotonic = None
        self.market_worker = None
        self.dataset_worker = None
        self.research_worker = None
        self.account_worker = None
        self.ml_worker = None
        self.forecast_worker = None
        self.quality_worker = None
        self.active_model_interval = None
        self.forecast_timer = QTimer(self)
        self.forecast_timer.setInterval(30000)
        self.forecast_timer.timeout.connect(self.run_scheduled_forecast_cycle)
        self.order_manager = OrderManager(app_dir() / "observed-orders.sqlite3")
        self.safety_database = app_dir() / "safety-state.sqlite3"
        self.risk = RiskGuard(database=self.safety_database)
        self.skill_learning = SkillLearningStore(app_dir() / "skill-learning.sqlite3")
        self.reconciliation_store = ReconciliationStore(self.safety_database)
        self.account_ledger = LocalAccountLedger(app_dir() / "local-account-ledger.sqlite3")
        self.prices = []
        self.paper = PaperTradingEngine(app_dir() / "paper-account.sqlite3",
                                        initial_quote="10000000", fee_bps="10")
        self.paper_controller = PaperExecutionController(self.paper, self.risk)
        self.paper_matching = PaperMatchingEngine(app_dir() / "paper-matching.sqlite3", self.paper_controller, latency_ms=350, participation_rate="0.20")
        self.paper_matching_last_order_id = None
        self.tabs = QTabWidget()
        self.tabs.addTab(self._market_tab(), "بازار زنده")
        self.tabs.addTab(self._dataset_tab(), "تاریخچه BTCIRT")
        self.tabs.addTab(self._research_tab(), "Backtest / Walk-Forward")
        self.tabs.addTab(self._paper_tab(), "Paper و ریسک")
        self.tabs.addTab(self._ai_paper_tab(), "هوش استراتژی / Paper")
        self.tabs.addTab(self._security_tab(), "امنیت و API")
        self.tabs.addTab(self._skills_tab(), "کتابخانه مهارت‌ها")
        self.tabs.addTab(self._ml_tab(), "آزمایشگاه یادگیری ماشین")
        self.tabs.addTab(self._quality_tab(), "سلامت مدل و Drift")
        self.setCentralWidget(self.tabs)
        self.timer = QTimer(self)
        self.timer.setInterval(5000)
        self.timer.timeout.connect(self.refresh_market)
        if auto_start_market:
            self.timer.start()
            self.refresh_market()

    def _market_tab(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.setContentsMargins(18, 16, 18, 16)
        box.setSpacing(10)

        title = QLabel("BTCIRT — داده عمومی فقط‌خواندنی نوبیتکس")
        title.setObjectName("sectionTitle")
        box.addWidget(title)

        self.market_state = QLabel("در انتظار دریافت داده…")
        self.market_state.setObjectName("marketState")
        self.market_state.setMinimumHeight(44)
        self.market_state.setWordWrap(True)
        box.addWidget(self.market_state)

        self.chart = Chart()
        self.chart.setMinimumHeight(280)
        box.addWidget(self.chart, 1)

        row = QHBoxLayout()
        row.setSpacing(12)
        self.last_price = QLabel("Last: —")
        self.best_bid = QLabel("Bid: —")
        self.best_ask = QLabel("Ask: —")
        for metric in (self.last_price, self.best_bid, self.best_ask):
            metric.setObjectName("marketMetric")
            metric.setMinimumHeight(52)
            row.addWidget(metric, 1)
        box.addLayout(row)

        self.market_button = QPushButton("دریافت دستی")
        self.market_button.setMaximumHeight(48)
        self.market_button.clicked.connect(self.refresh_market)
        box.addWidget(self.market_button)

        note = QLabel("نمودار از معاملات عمومی نمونه‌برداری‌شده ساخته می‌شود؛ برای تحلیل تاریخی از OHLC رسمی استفاده کنید.")
        note.setObjectName("marketNote")
        note.setWordWrap(True)
        box.addWidget(note)
        return page

    def refresh_market(self):
        if self.market_worker is not None and self.market_worker.isRunning():
            return
        now = time.monotonic()
        if (self._last_market_request_monotonic is not None
                and now - self._last_market_request_monotonic < 2.0):
            self.market_state.setText("برای رعایت محدودیت درخواست، حداقل دو ثانیه فاصله لازم است.")
            return
        self._last_market_request_monotonic = now
        self.market_button.setEnabled(False) if hasattr(self, "market_button") else None
        self.market_worker = MarketWorker(self)
        self.market_worker.succeeded.connect(self.market_loaded)
        self.market_worker.failed.connect(self.market_failed)
        self.market_worker.finished.connect(lambda: self.market_button.setEnabled(True) if hasattr(self, "market_button") else None)
        self.market_worker.start()

    def market_loaded(self, feed_result, book):
        self.last_book = book
        # A repeated raw response is idempotent in SQLite; it must also be
        # idempotent in the chart. The public trade payload has no stable trade
        # ID, so do not guess at cross-response deduplication.
        self.prices = append_new_trade_batch_prices(self.prices, feed_result)
        self.chart.set_values(self.prices)
        self.last_price.setText("Last: " + format(book.last_trade_price, ",f"))
        self.best_bid.setText("Bid: " + format(book.best_bid, ",f"))
        self.best_ask.setText("Ask: " + format(book.best_ask, ",f"))
        age_ms = int(time.time()*1000) - book.last_update_ms
        age_text = "داده کهنه" if age_ms > 15000 else ("timestamp آینده/نامعتبر" if age_ms < -5000 else "داده تازه")
        self.market_state.setText(
            "ذخیره SQLite انجام شد؛ %d معامله مشاهده‌شده | SHA256 %s… | %s"
            % (feed_result.ingestion.trade_rows, feed_result.ingestion.payload_sha256[:16], age_text))

    def market_failed(self, message):
        self.market_state.setText("دریافت داده ناموفق: " + message)

    def _dataset_tab(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.addWidget(QLabel("دانلود صفحه‌ای OHLC تاریخی BTCIRT؛ هر صفحه قبل از درخواست بعدی در SQLite ذخیره می‌شود."))
        row = QHBoxLayout()
        self.ds_resolution = QComboBox()
        self.ds_resolution.addItems(list(RESOLUTIONS.keys()))
        self.ds_resolution.setCurrentText("60")
        self.ds_start = QLineEdit(str(int(time.time()) - 30*86400))
        self.ds_end = QLineEdit(str(int(time.time())))
        for title, widget in [("Resolution", self.ds_resolution),
                              ("From Unix seconds", self.ds_start),
                              ("To Unix seconds", self.ds_end)]:
            row.addWidget(QLabel(title))
            row.addWidget(widget)
        box.addLayout(row)
        self.ds_button = QPushButton("شروع / ادامه دانلود")
        self.ds_button.clicked.connect(self.start_dataset)
        box.addWidget(self.ds_button)
        self.ds_state = QLabel("دانلودی اجرا نشده است.")
        box.addWidget(self.ds_state)
        box.addWidget(QLabel("در صورت قطع اتصال، اجرای مجدد همان بازه از صفحه ذخیره‌شده ادامه می‌دهد. Manifest شکاف‌ها و پوشش مشاهده‌شده را گزارش می‌کند؛ کامل بودن قطعی داده تضمین نمی‌شود."))
        box.addStretch()
        return page

    def start_dataset(self):
        try:
            start_s, end_s = int(self.ds_start.text()), int(self.ds_end.text())
            if start_s <= 0 or end_s <= start_s:
                raise ValueError("بازه زمانی نامعتبر است")
        except Exception as exc:
            self.ds_state.setText(str(exc))
            return
        if self.dataset_worker is not None and self.dataset_worker.isRunning():
            return
        self.ds_button.setEnabled(False)
        self.ds_state.setText("در حال دریافت؛ هر صفحه ذخیره می‌شود…")
        self.dataset_worker = DatasetWorker(self.ds_resolution.currentText(), start_s, end_s)
        self.dataset_worker.succeeded.connect(self.dataset_done)
        self.dataset_worker.failed.connect(lambda msg: self.ds_state.setText("خطا؛ پیشرفت حفظ شده است: " + msg))
        self.dataset_worker.finished.connect(lambda: self.ds_button.setEnabled(True))
        self.dataset_worker.start()

    def dataset_done(self, result):
        self.ds_state.setText(
            "صفحه‌های این اجرا: %d | کندل‌ها: %d | صفحه بعدی: %d | دریافت بازه کامل: %s | Manifest: %s | کیفیت: %s"
            % (result.pages_this_run, result.candles_this_run, result.next_page,
               "بله" if result.completed else "خیر", result.manifest_id, result.completeness))

    def _research_tab(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.addWidget(QLabel("Backtest و Walk-Forward روی کندل‌های بسته‌شده ذخیره‌شده در SQLite"))
        row = QHBoxLayout()
        self.bt_resolution = QComboBox()
        self.bt_resolution.addItems(list(RESOLUTIONS.keys()))
        self.bt_resolution.setCurrentText("60")
        self.bt_strategy = QComboBox()
        self.bt_strategy.addItems(["EMA crossover", "RSI", "MACD", "Bollinger", "Breakout"])
        self.bt_initial = QLineEdit("10000000")
        self.bt_fee = QLineEdit("10")
        self.bt_slip = QLineEdit("5")
        self.bt_qty = QLineEdit("0.0001")
        for title, widget in [("Resolution", self.bt_resolution), ("Strategy", self.bt_strategy),
                              ("Virtual IRT", self.bt_initial), ("Fee bps", self.bt_fee),
                              ("Slippage bps", self.bt_slip), ("BTC quantity", self.bt_qty)]:
            row.addWidget(QLabel(title))
            row.addWidget(widget)
        box.addLayout(row)
        self.bt_button = QPushButton("اجرای Backtest + Walk-Forward")
        self.bt_button.clicked.connect(self.start_research)
        box.addWidget(self.bt_button)
        self.bt_result = QLabel("نتیجه‌ای اجرا نشده است.")
        self.bt_result.setWordWrap(True)
        box.addWidget(self.bt_result)
        box.addWidget(QLabel("در صورت وجود Gap، Walk-Forward متوقف می‌شود. Manifest با وضعیت observed_partial_stream برای رتبه‌بندی نهایی کافی نیست."))
        box.addStretch()
        return page

    def start_research(self):
        values = [self.bt_initial.text(), self.bt_fee.text(), self.bt_slip.text(), self.bt_qty.text()]
        try:
            nums = [Decimal(x) for x in values]
            if any(not x.is_finite() for x in nums) or nums[0] <= 0 or nums[1] < 0 or nums[2] < 0 or nums[3] <= 0:
                raise ValueError("پارامتر مالی نامعتبر است")
        except Exception as exc:
            self.bt_result.setText(str(exc))
            return
        if self.research_worker is not None and self.research_worker.isRunning():
            return
        self.bt_button.setEnabled(False)
        self.bt_result.setText("در حال محاسبه…")
        self.research_worker = ResearchWorker(
            self.bt_resolution.currentText(), self.bt_strategy.currentText(), *values)
        self.research_worker.succeeded.connect(self.research_done)
        self.research_worker.failed.connect(lambda msg: self.bt_result.setText("تحقیق ناموفق: " + msg))
        self.research_worker.finished.connect(lambda: self.bt_button.setEnabled(True))
        self.research_worker.start()

    def research_done(self, result):
        wf = "ساخته نشد (داده ناکافی)" if result.walk_forward is None else "%d fold" % len(result.walk_forward.folds)
        self.bt_result.setText(
            "Strategy: %s | Candles: %d | Fills: %d | Rejected: %d | Return: %.3f%% | Max DD: %.3f%% | WF: %s | Manifest: %s | Gaps: %d"
            % (result.strategy_name, result.candle_count, len(result.backtest.fills),
               len(result.backtest.rejections), float(result.backtest.total_return*100),
               float(result.backtest.max_drawdown*100), wf,
               result.manifest_completeness, len(result.gaps)) + ((' | Walk-Forward error: ' + result.walk_forward_error) if result.walk_forward_error else ''))

    def _paper_tab(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.addWidget(QLabel("Paper Trading — دفتر مجازی مستقل؛ هیچ درخواست سفارش واقعی ارسال نمی‌شود."))
        quote_balance, base_balance = self.paper.balances()
        self.paper_balance = QLabel("موجودی مجازی: %s IRT | %s BTC" %
                                    (format(quote_balance, ",f"), base_balance))
        box.addWidget(self.paper_balance)
        row = QHBoxLayout()
        self.paper_side = QComboBox()
        self.paper_side.addItems(["buy", "sell"])
        self.paper_qty = QLineEdit("0.0001")
        row.addWidget(QLabel("Side"))
        row.addWidget(self.paper_side)
        row.addWidget(QLabel("BTC quantity"))
        row.addWidget(self.paper_qty)
        box.addLayout(row)
        self.paper_enable = QPushButton("فعال‌سازی Paper (تأیید انسانی)")
        self.paper_enable.clicked.connect(self.enable_paper)
        self.paper_order = QPushButton("اجرای Paper با آخرین Order Book")
        self.paper_order.clicked.connect(self.execute_paper)
        self.paper_kill = QPushButton("توقف اضطراری")
        self.paper_kill.clicked.connect(self.kill_paper)
        box.addWidget(self.paper_enable)
        box.addWidget(self.paper_order)
        box.addWidget(self.paper_kill)
        box.addWidget(QLabel("Position Sizing خرید Spot — مقادیر حداقل سفارش/گام حجم را فقط از مشخصات معتبر بازار وارد کنید."))
        sizing_row = QHBoxLayout()
        self.sizing_stop = QLineEdit("")
        self.sizing_risk_fraction = QLineEdit("0.005")
        self.sizing_quantity_step = QLineEdit("")
        self.sizing_min_quantity = QLineEdit("")
        self.sizing_min_notional = QLineEdit("")
        self.sizing_round_trip_bps = QLineEdit("")
        for title, widget in [
            ("Stop IRT", self.sizing_stop),
            ("Risk fraction", self.sizing_risk_fraction),
            ("Qty step", self.sizing_quantity_step),
            ("Min qty", self.sizing_min_quantity),
            ("Min notional IRT", self.sizing_min_notional),
            ("Round-trip cost bps", self.sizing_round_trip_bps),
        ]:
            sizing_row.addWidget(QLabel(title))
            sizing_row.addWidget(widget)
        box.addLayout(sizing_row)
        self.sized_paper_buy = QPushButton("محاسبه حجم و اجرای خرید در Paper با تأیید انسانی")
        self.sized_paper_buy.clicked.connect(self.execute_sized_paper_buy)
        box.addWidget(self.sized_paper_buy)
        self.sized_paper_state = QLabel("برای محاسبه، Stop و مشخصات واقعی حداقل سفارش BTCIRT را وارد کنید.")
        self.sized_paper_state.setWordWrap(True)
        box.addWidget(self.sized_paper_state)
        box.addWidget(QLabel("Paper Limit Matching — تأخیر ۳۵۰ms و مشارکت حداکثر ۲۰٪ از نقدینگی قابل مشاهده"))
        matching_row = QHBoxLayout()
        self.matching_qty = QLineEdit("0.0001")
        self.matching_limit = QLineEdit("")
        matching_row.addWidget(QLabel("حجم BTC")); matching_row.addWidget(self.matching_qty)
        matching_row.addWidget(QLabel("قیمت Limit به IRT")); matching_row.addWidget(self.matching_limit)
        box.addLayout(matching_row)
        self.matching_submit = QPushButton("ثبت سفارش مجازی Limit")
        self.matching_process = QPushButton("پردازش با Order Book تازه")
        self.matching_submit.clicked.connect(self.submit_matching_order)
        self.matching_process.clicked.connect(self.process_matching_order)
        box.addWidget(self.matching_submit); box.addWidget(self.matching_process)
        self.matching_state = QLabel("هیچ سفارش شبیه‌سازی‌شده‌ای ثبت نشده است.")
        self.matching_state.setWordWrap(True); box.addWidget(self.matching_state)
        self.paper_state = QLabel("شروع در وضعیت توقف.")
        box.addWidget(self.paper_state)
        box.addWidget(QLabel("ریسک: محدودیت‌های سفارش، موقعیت، Spread و سن Order Book قبل از هر سفارش بررسی می‌شوند. Live همچنان غیرفعال است."))
        box.addStretch()
        return page


    def _ml_tab(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.addWidget(QLabel("مدل پژوهشی سه‌کلاسه BTCIRT — پیش‌بینی Down / Flat / Up؛ بدون اتصال به سفارش‌گذاری."))
        row = QHBoxLayout()
        self.ml_resolution = QComboBox()
        self.ml_resolution.addItems(list(RESOLUTIONS.keys()))
        self.ml_resolution.setCurrentText("60")
        self.ml_train_button = QPushButton("آموزش و ارزیابی زمانی مدل")
        self.ml_train_button.clicked.connect(self.train_ml_model)
        self.ml_load_model_button = QPushButton("بارگذاری مدل ذخیره‌شده")
        self.ml_load_model_button.clicked.connect(self.load_saved_model)
        self.ml_start_scheduler_button = QPushButton("شروع پایش خودکار مدل ذخیره‌شده")
        self.ml_start_scheduler_button.setEnabled(False)
        self.ml_start_scheduler_button.clicked.connect(self.start_forecast_scheduler)
        self.ml_stop_scheduler_button = QPushButton("توقف پایش")
        self.ml_stop_scheduler_button.setEnabled(False)
        self.ml_stop_scheduler_button.clicked.connect(self.stop_forecast_scheduler)
        row.addWidget(QLabel("بازه کندل"))
        row.addWidget(self.ml_resolution)
        row.addWidget(self.ml_train_button)
        row.addWidget(self.ml_load_model_button)
        row.addWidget(self.ml_start_scheduler_button)
        row.addWidget(self.ml_stop_scheduler_button)
        box.addLayout(row)
        self.ml_state = QLabel("مدل هنوز آموزش ندیده است. حداقل ۲۵۰ کندل بسته و پیوسته لازم است.")
        self.ml_state.setWordWrap(True)
        box.addWidget(self.ml_state)
        box.addWidget(QLabel("تقسیم داده به ترتیب زمان انجام می‌شود؛ افق برچسب از مرز آموزش عبور نمی‌کند و مقیاس‌سازی فقط روی داده آموزش است. معیارها روی بخش زمانی دست‌نخورده محاسبه می‌شوند."))
        box.addWidget(QLabel("مدل پس از آموزش به‌صورت JSON داده‌ای و نسخه‌دار ذخیره می‌شود. پایش خودکار فقط هر ۳۰ ثانیه SQLite محلی را بررسی می‌کند؛ داده جدید را از اینترنت دریافت یا مدل را دوباره آموزش نمی‌دهد."))
        box.addWidget(QLabel("این نسخه مدل پایه پژوهشی است؛ احتمال‌ها کالیبره‌شده نیستند و هیچ سیگنالی به Paper یا Live ارسال نمی‌شود."))
        box.addStretch()
        return page

    def train_ml_model(self):
        if self.ml_worker is not None and self.ml_worker.isRunning():
            self.ml_state.setText("آموزش قبلی هنوز در حال اجراست.")
            return
        self.ml_train_button.setEnabled(False)
        self.ml_state.setText("در حال خواندن کندل‌های بسته و آموزش مدل در پس‌زمینه…")
        self.ml_worker = MLResearchWorker(self.ml_resolution.currentText())
        self.ml_worker.succeeded.connect(self.ml_training_succeeded)
        self.ml_worker.failed.connect(self.ml_training_failed)
        self.ml_worker.start()

    def ml_training_succeeded(self, result):
        self.ml_train_button.setEnabled(True)
        report = result["report"]
        snapshot = result["snapshot"]
        cycle = result["cycle"]
        self.active_model_interval = snapshot.interval_ms
        self.ml_start_scheduler_button.setEnabled(True)
        self.ml_state.setText(
            f"آموزش و ارزیابی تمام شد — Train: {report.train_samples} | Test: {report.test_samples}\n"
            f"Accuracy: {report.accuracy:.3f} | Balanced Accuracy: {report.balanced_accuracy:.3f}\n"
            f"Multiclass Brier: {report.multiclass_brier:.4f} | Log-loss: {report.log_loss:.4f}\n"
            f"بازه آزمون: {report.test_start_ms} تا {report.test_end_ms}\n"
            f"SHA-256 دیتاست: {report.dataset_sha256}\n"
            f"مدل ثابت ذخیره شد: {snapshot.path.name}\n"
            f"پیش‌بینی جدید: {'ثبت شد' if cycle.recorded else 'قبلاً ثبت شده'} | برچسب‌های بالغ: {cycle.resolved} | در انتظار داده: {cycle.waiting}\n"
            f"دفتر پیش‌بینی — کل: {cycle.total} | برچسب‌خورده: {cycle.labelled} | در انتظار: {cycle.pending}\n"
            "مدل فقط پژوهشی است؛ به موتور تصمیم یا Paper متصل نشده است.")

    def load_saved_model(self):
        interval_ms = RESOLUTIONS[self.ml_resolution.currentText()]
        try:
            _model, snapshot = load_active_model_snapshot(
                model_snapshot_dir(), interval_ms=interval_ms, symbol="BTCIRT")
            self.active_model_interval = snapshot.interval_ms
            self.ml_start_scheduler_button.setEnabled(True)
            self.ml_state.setText(
                f"مدل ذخیره‌شده با موفقیت اعتبارسنجی و بارگذاری شد: {snapshot.path.name}\\n"
                "برای شروع پایش محلی، دکمه شروع پایش را بزنید. هیچ آموزشی اجرا نشد.")
        except Exception as exc:
            self.ml_state.setText("مدل ذخیره‌شده قابل بارگذاری نیست: " + str(exc))

    def start_forecast_scheduler(self):
        if self.active_model_interval is None:
            self.ml_state.setText("ابتدا باید یک مدل پژوهشی آموزش و ذخیره شود.")
            return
        self.forecast_timer.start()
        self.ml_start_scheduler_button.setEnabled(False)
        self.ml_stop_scheduler_button.setEnabled(True)
        self.run_scheduled_forecast_cycle()
        self.ml_state.setText("پایش محلی مدل فعال شد؛ هر ۳۰ ثانیه دفتر کندل‌های بسته بررسی می‌شود.")

    def stop_forecast_scheduler(self):
        self.forecast_timer.stop()
        self.ml_start_scheduler_button.setEnabled(self.active_model_interval is not None)
        self.ml_stop_scheduler_button.setEnabled(False)
        self.ml_state.setText("پایش خودکار متوقف شد. مدل و دفتر پیش‌بینی حفظ شده‌اند.")

    def run_scheduled_forecast_cycle(self):
        if self.active_model_interval is None:
            return
        if self.forecast_worker is not None and self.forecast_worker.isRunning():
            return
        self.forecast_worker = ForecastCycleWorker(self.active_model_interval)
        self.forecast_worker.succeeded.connect(self.forecast_cycle_succeeded)
        self.forecast_worker.failed.connect(self.forecast_cycle_failed)
        self.forecast_worker.start()

    def forecast_cycle_succeeded(self, cycle):
        self.ml_state.setText(
            f"پایش محلی — مدل: {cycle.model_version}\n"
            f"کندل بسته اخیر: {cycle.latest_closed_candle_ms}\n"
            f"پیش‌بینی: {'جدید ثبت شد' if cycle.recorded else 'بدون تکرار'} | "
            f"برچسب بالغ: {cycle.resolved} | منتظر داده: {cycle.waiting}\n"
            f"دفتر — کل: {cycle.total} | برچسب‌خورده: {cycle.labelled} | در انتظار: {cycle.pending}\n"
            "این چرخه فقط از SQLite محلی استفاده می‌کند؛ هیچ سفارش یا دریافت شبکه‌ای انجام نشده است.")

    def forecast_cycle_failed(self, message):
        self.ml_state.setText("چرخه پایش اجرا نشد؛ داده یا مدل معتبر در دسترس نیست: " + message)

    def ml_training_failed(self, message):
        self.ml_train_button.setEnabled(True)
        self.ml_state.setText("آموزش رد شد؛ هیچ سفارشی اجرا نشد: " + message)

    def _quality_tab(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.addWidget(QLabel("پایش کیفیت مدل — فقط پیش‌بینی‌های بالغ و دارای برچسب واقعی؛ بدون آموزش مجدد یا سفارش‌گذاری."))
        row = QHBoxLayout()
        self.quality_resolution = QComboBox()
        self.quality_resolution.addItems(list(RESOLUTIONS.keys()))
        self.quality_resolution.setCurrentText("60")
        self.quality_button = QPushButton("ارزیابی Drift و مقایسه پنجره‌ها")
        self.quality_button.clicked.connect(self.run_quality_check)
        row.addWidget(QLabel("بازه کندل مدل"))
        row.addWidget(self.quality_resolution)
        row.addWidget(self.quality_button)
        box.addLayout(row)
        self.quality_state = QLabel("برای ارزیابی، مدل ذخیره‌شده و حداقل ۳۰۰ پیش‌بینی بالغ لازم است.")
        self.quality_state.setWordWrap(True)
        box.addWidget(self.quality_state)
        self.quality_details = QTextEdit()
        self.quality_details.setReadOnly(True)
        box.addWidget(self.quality_details)
        box.addWidget(QLabel("هشدارها فقط گزارش می‌شوند. هر هشدار بحرانی یا پنجره ناکافی، ارتقای مدل به Paper را مسدود می‌کند؛ هیچ ارتقای خودکار، تعویض مدل یا تغییر وزن عامل‌ها انجام نمی‌شود."))
        return page

    def run_quality_check(self):
        if self.quality_worker is not None and self.quality_worker.isRunning():
            return
        interval_ms = RESOLUTIONS[self.quality_resolution.currentText()]
        try:
            _model, snapshot = load_active_model_snapshot(
                model_snapshot_dir(), interval_ms=interval_ms, symbol="BTCIRT")
        except Exception as exc:
            self.quality_state.setText("مدل ذخیره‌شده معتبر نیست: " + str(exc))
            return
        self.quality_button.setEnabled(False)
        self.quality_state.setText("در حال ارزیابی پنجره‌های زمانی و Drift کلی/رژیمی در پس‌زمینه…")
        self.quality_worker = ModelQualityWorker(snapshot.model_version, window_size=100)
        self.quality_worker.succeeded.connect(self.quality_check_done)
        self.quality_worker.failed.connect(self.quality_check_failed)
        self.quality_worker.finished.connect(lambda: self.quality_button.setEnabled(True))
        self.quality_worker.start()

    def quality_check_done(self, report):
        lines = [f"مدل: {report.model_version} | نماد: {report.symbol}",
                 f"Drift کلی: {report.overall_drift_status}",
                 f"ارتقای پژوهشی به Paper: {'مسدود' if report.promotion_blocked else 'از نظر این بررسی مسدود نیست؛ سایر شروط همچنان الزامی‌اند'}",
                 "", "مقایسه زمانی (هر پنجره ۱۰۰ برچسب بالغ):"]
        for window in report.windows:
            lines.append(
                f"{window.label}: n={window.samples} | accuracy={window.accuracy if window.accuracy is not None else '—'} "
                f"| balanced={window.balanced_accuracy if window.balanced_accuracy is not None else '—'} "
                f"| Brier={window.brier_score if window.brier_score is not None else '—'} "
                f"| log-loss={window.log_loss if window.log_loss is not None else '—'} "
                f"| {window.start_ms}..{window.end_ms}")
        lines.extend(["", "Drift به تفکیک رژیم:"])
        for item in report.regime_drift.slices:
            if item.report is None:
                lines.append(
                    f"{item.regime}: status={item.status} | labelled={item.labelled_samples} "
                    f"| baseline={item.baseline_samples} | current={item.current_samples} | metrics=warming-up")
            else:
                lines.append(
                    f"{item.regime}: status={item.status} | labelled={item.labelled_samples} "
                    f"| baseline={item.baseline_samples} | current={item.current_samples} "
                    f"| accuracy={item.report.accuracy:.3f} | baseline_accuracy={item.report.baseline_accuracy:.3f} "
                    f"| Brier={item.report.brier_score:.4f} | log-loss={item.report.log_loss:.4f} "
                    f"| alerts={','.join(item.report.alerts) or 'none'}")
        if not report.regime_drift.slices:
            lines.append("رژیم ثبت‌شده کافی وجود ندارد؛ داده‌های قدیمی بدون metadata به‌صورت خودکار برچسب‌گذاری نمی‌شوند.")
        lines.extend(["", "هشدارها:"])
        if report.alerts:
            for alert in report.alerts:
                lines.append(f"[{alert.severity}] {alert.code}: {alert.message}")
        else:
            lines.append("در پنجره‌های بررسی‌شده هشدار آستانه‌ای ثبت نشد؛ این به معنی اثبات سودآوری نیست.")
        self.quality_details.setPlainText("\n".join(lines))
        self.quality_state.setText(
            f"ارزیابی تمام شد | پیش‌بینی بالغ: {report.windows[-1].samples if report.windows else 0} در آخرین پنجره "
            f"| هشدار: {len(report.alerts)} | Promotion blocked: {report.promotion_blocked}")

    def quality_check_failed(self, message):
        self.quality_state.setText("ارزیابی کیفیت انجام نشد: " + message)

    def _ai_paper_tab(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.addWidget(QLabel("موتور تصمیم‌یار چنداستراتژی BTCIRT — تحلیل قطعی و Paper-only؛ بدون مدل زبانی یا سفارش واقعی."))
        row = QHBoxLayout()
        self.ai_resolution = QComboBox()
        self.ai_resolution.addItems(list(RESOLUTIONS.keys()))
        self.ai_resolution.setCurrentText("60")
        self.ai_quantity = QLineEdit("0.0001")
        row.addWidget(QLabel("بازه کندل"))
        row.addWidget(self.ai_resolution)
        row.addWidget(QLabel("حجم مجازی BTC"))
        row.addWidget(self.ai_quantity)
        box.addLayout(row)
        self.ai_analyze_button = QPushButton("تحلیل بازار و رأی‌گیری استراتژی‌ها")
        self.ai_analyze_button.clicked.connect(self.analyze_ai_paper)
        self.ai_execute_button = QPushButton("تأیید انسانی و اجرای سیگنال در Paper")
        self.ai_execute_button.setEnabled(False)
        self.ai_execute_button.clicked.connect(self.execute_ai_paper)
        box.addWidget(self.ai_analyze_button)
        box.addWidget(self.ai_execute_button)
        self.ai_state = QLabel("هنوز تحلیلی اجرا نشده است. Paper باید جداگانه در تب «Paper و ریسک» فعال شود.")
        self.ai_state.setWordWrap(True)
        box.addWidget(self.ai_state)
        box.addWidget(QLabel("موتور پنج رأی مستقل EMA، RSI، MACD، Bollinger و Breakout را با رژیم بازار ترکیب می‌کند. کندل ناقص/دارای شکاف، داده کهنه، رژیم ناشناخته یا نوسان شدید باعث HOLD می‌شود. اعتماد نمایش‌داده‌شده نسبت رأی‌هاست، نه احتمال سود."))
        box.addStretch()
        self.ai_last_decision = None
        box.addWidget(QLabel("Meta-Agent Bridge — Order Flow + مدل ML + News با دروازه اعتبارسنجی"))
        self.agent_bridge_button = QPushButton("اجرای تحلیل عامل‌های مستقل")
        self.agent_bridge_button.clicked.connect(self.run_agent_bridge)
        self.agent_bridge_submit = QPushButton("ارسال تصمیم عامل‌ها به Paper Limit (تأیید انسانی)")
        self.agent_bridge_submit.setEnabled(False)
        self.agent_bridge_submit.clicked.connect(self.submit_agent_bridge_to_paper)
        self.agent_bridge_state = QLabel("برای اجرا، مدل ML ذخیره‌شده و داده عمومی تازه لازم است. نبود خبر معتبر باعث ABSTAIN می‌شود.")
        self.agent_bridge_state.setWordWrap(True)
        box.addWidget(self.agent_bridge_button); box.addWidget(self.agent_bridge_submit); box.addWidget(self.agent_bridge_state)
        self.agent_price_action_state = QLabel("Price Action چندبازه‌ای: هنوز داده محلی معتبر بررسی نشده است؛ این لایه رأی مستقل یا مجوز معامله نیست.")
        self.agent_price_action_state.setWordWrap(True)
        box.addWidget(self.agent_price_action_state)
        self.agent_bridge_worker = None
        self.agent_bridge_result = None
        return page

    def _load_ai_candles(self):
        store = NobitexMarketStore(market_db())
        try:
            return load_candles(store, interval_ms=RESOLUTIONS[self.ai_resolution.currentText()])
        finally:
            store.close()

    def analyze_ai_paper(self):
        self.ai_execute_button.setEnabled(False)
        self.ai_last_decision = None
        if self.last_book is None:
            self.ai_state.setText("تحلیل متوقف شد: ابتدا در تب بازار Order Book تازه دریافت کن.")
            return
        try:
            candles = self._load_ai_candles()
            engine = AIPaperOrchestrator(self.paper_controller, quantity=self.ai_quantity.text())
            now_ms = int(time.time() * 1000)
            decision = engine.evaluate(candles, self.last_book,
                interval_ms=RESOLUTIONS[self.ai_resolution.currentText()],
                now_ms=now_ms, execute=False)
            self.ai_last_decision = decision
            self.ai_execute_button.setEnabled(decision.action in ("BUY", "SELL"))
            vote_text = " | ".join(f"{v.strategy}:{v.side or '—'}" for v in decision.votes)
            self.ai_state.setText(
                f"تصمیم: {decision.action} | رژیم: {decision.regime} | دلیل: {decision.reason}\n"
                f"نسبت رأی موافق: {decision.confidence:.0%} (احتمال سود نیست) | "
                f"خرید: {decision.buy_votes} | فروش: {decision.sell_votes} | سکوت: {decision.abstain_votes}\n"
                f"کندل بسته: {decision.candle_count} | رأی‌ها: {vote_text}\n"
                "تحلیل فقط انجام شد؛ هنوز هیچ Paper fill ایجاد نشده است.")
        except Exception as exc:
            self.ai_state.setText("تحلیل رد شد؛ هیچ سفارشی اجرا نشد: " + str(exc))

    def execute_ai_paper(self):
        decision = self.ai_last_decision
        if decision is None or decision.action not in ("BUY", "SELL"):
            self.ai_state.setText("سیگنال معتبر و قابل اجرا وجود ندارد؛ ابتدا تحلیل تازه اجرا کن.")
            return
        answer = QMessageBox.question(self, "تأیید اجرای Paper",
            f"تصمیم {decision.action} با حجم {self.ai_quantity.text()} BTC فقط در حساب مجازی اجرا شود؟" + chr(10) + "هیچ سفارش واقعی به نوبیتکس ارسال نمی‌شود.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        try:
            if self.last_book is None:
                raise AIPaperError("Order Book موجود نیست")
            candles = self._load_ai_candles()
            engine = AIPaperOrchestrator(self.paper_controller, quantity=self.ai_quantity.text())
            result = engine.evaluate(candles, self.last_book,
                interval_ms=RESOLUTIONS[self.ai_resolution.currentText()],
                now_ms=int(time.time() * 1000), execute=True)
            self.ai_last_decision = result
            self.ai_execute_button.setEnabled(False)
            if result.paper_fill is None:
                self.ai_state.setText("سیگنال در ارزیابی مجدد تغییر کرد یا به HOLD رسید؛ هیچ fill انجام نشد.")
                return
            account = self.paper.account(self.last_book.last_trade_price)
            self.paper_balance.setText("IRT %.0f | BTC %s | Equity %.0f" %
                (account.quote_balance, account.base_balance, account.equity_quote))
            self.ai_state.setText(
                f"Paper fill ثبت شد: {result.paper_fill.side} {result.paper_fill.quantity} BTC "
                f"@ {result.paper_fill.average_price} | کارمزد {result.paper_fill.fee_quote} IRT. Live خاموش است.")
        except Exception as exc:
            self.ai_execute_button.setEnabled(False)
            self.ai_state.setText("اجرای Paper رد شد؛ سفارش واقعی وجود ندارد: " + str(exc))

    def run_agent_bridge(self):
        if self.agent_bridge_worker is not None and self.agent_bridge_worker.isRunning():
            return
        self.agent_bridge_button.setEnabled(False)
        self.agent_bridge_state.setText("در حال دریافت Order Flow عمومی و پیش‌بینی مدل ذخیره‌شده؛ خبر زنده در این نسخه موجود نیست…")
        self.agent_bridge_worker = AgentBridgeWorker(RESOLUTIONS[self.ai_resolution.currentText()])
        self.agent_bridge_worker.succeeded.connect(self.agent_bridge_loaded)
        self.agent_bridge_worker.failed.connect(self.agent_bridge_failed)
        self.agent_bridge_worker.finished.connect(lambda: self.agent_bridge_button.setEnabled(True))
        self.agent_bridge_worker.start()

    def agent_bridge_loaded(self, book, flow, news, forecast, price_action_report):
        try:
            council = MetaAgent({"order_flow":"1.0", "news":"1.0", "ml":"1.0"},
                max_age_ms=15000, min_agents=3, min_confidence="0.60", min_agreement="0.60")
            bridge = AgentPaperBridge(council, self.paper_controller, quantity=self.ai_quantity.text())
            result = bridge.evaluate_specialists(flow, news, forecast, book,
                now_ms=int(time.time()*1000), execute=False,
                price_action_report=price_action_report)
            if price_action_report is None:
                self.agent_price_action_state.setText(
                    "Price Action چندبازه‌ای: ناموجود؛ تاریخچه بسته و پیوسته کافی نیست یا در داده محلی شکاف وجود دارد. هیچ داده‌ای ساخته یا حدس زده نشد.")
            else:
                timeframe_text = ", ".join(
                    f"{item.name} ({item.completed_candle_count} کندل)"
                    for item in price_action_report.timeframes) or "بدون بازه معتبر"
                unavailable_text = ", ".join(price_action_report.unavailable_timeframes) or "هیچ‌کدام"
                pattern_count = sum(len(item.patterns) for item in price_action_report.timeframes)
                self.agent_price_action_state.setText(
                    f"Price Action چندبازه‌ای: {price_action_report.structural_alignment.value} | "
                    f"بازه‌های معتبر: {timeframe_text} | الگوهای هندسی: {pattern_count} | "
                    f"بازه‌های فاقد کندل بسته: {unavailable_text}. این داده از همان OHLCV است؛ رأی مستقل و مجوز معامله نیست.")
            self.agent_bridge_result = result
            self.last_book = book
            decision = result.council
            self.agent_bridge_submit.setEnabled(decision.action in {"BULLISH_BIAS","BEARISH_BIAS"})
            self.agent_bridge_state.setText(
                f"Meta-Agent: {decision.action} | score={decision.score:.3f} | confidence={decision.confidence:.3f} | agreement={decision.agreement:.3f}\\n"
                f"Order Flow: {flow.signal} ({flow.trade_count} trades) | ML: {forecast.label} | News: {news.status}\\n"
                f"دلایل: {', '.join(decision.reasons) or 'consensus'} | abstentions: {', '.join(decision.abstentions) or 'none'}\\n"
                "این مرحله فقط تصمیم را می‌سازد؛ اجرای Paper از مسیر Limit Matching و پس از تأیید انسانی است.")
        except Exception as exc:
            self.agent_bridge_failed(str(exc))

    def agent_bridge_failed(self, message):
        self.agent_bridge_result = None
        self.agent_bridge_submit.setEnabled(False)
        self.agent_bridge_state.setText("Agent Bridge متوقف شد؛ هیچ Paper order ایجاد نشد: " + message)

    def submit_agent_bridge_to_paper(self):
        result = self.agent_bridge_result
        if result is None or result.council.action not in {"BULLISH_BIAS","BEARISH_BIAS"}:
            self.agent_bridge_state.setText("Meta-Agent شواهد کافی ندارد؛ اجرا ممنوع است.")
            return
        if self.last_book is None:
            self.agent_bridge_state.setText("Order Book تازه در دسترس نیست.")
            return
        side = "buy" if result.council.action == "BULLISH_BIAS" else "sell"
        price = self.last_book.best_ask if side == "buy" else self.last_book.best_bid
        answer = QMessageBox.question(self, "تأیید Agent → Paper",
            f"ثبت سفارش مجازی Limit: {side} {self.ai_quantity.text()} BTC با قیمت {price}؟ هیچ سفارش واقعی ارسال نمی‌شود.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        self.paper_side.setCurrentText(side)
        self.matching_qty.setText(self.ai_quantity.text())
        self.matching_limit.setText(str(price))
        self.submit_matching_order()
        self.agent_bridge_state.setText(self.agent_bridge_state.text() + "\\nتصمیم به صف Paper Limit Matching ارسال شد؛ هنوز fill تضمین نشده است.")

    def execute_sized_paper_buy(self):
        if self.last_book is None:
            self.sized_paper_state.setText("خرید مسدود شد: Order Book تازه در دسترس نیست.")
            return
        try:
            values = {
                "stop": Decimal(self.sizing_stop.text().strip()),
                "risk_fraction": Decimal(self.sizing_risk_fraction.text().strip()),
                "quantity_step": Decimal(self.sizing_quantity_step.text().strip()),
                "min_quantity": Decimal(self.sizing_min_quantity.text().strip()),
                "min_notional": Decimal(self.sizing_min_notional.text().strip()),
                "round_trip_bps": Decimal(self.sizing_round_trip_bps.text().strip()),
            }
            if any(not value.is_finite() for value in values.values()):
                raise ValueError("همه ورودی‌ها باید عدد متناهی باشند.")
            if any(value <= 0 for key, value in values.items() if key != "round_trip_bps"):
                raise ValueError("Stop، Risk fraction، گام حجم و حداقل‌ها باید مثبت باشند.")
            if values["round_trip_bps"] < 0:
                raise ValueError("هزینه رفت‌وبرگشت نمی‌تواند منفی باشد.")
            if not (Decimal("0") < values["risk_fraction"] <= Decimal("1")):
                raise ValueError("Risk fraction باید بین صفر و یک باشد.")
        except Exception as exc:
            self.sized_paper_state.setText("ورودی Position Sizing نامعتبر است: " + str(exc))
            return
        answer = QMessageBox.question(
            self, "تأیید خرید اندازه‌گذاری‌شده Paper",
            "حجم خرید با موجودی مجازی، فاصله Stop، کارمزد Paper و سقف‌های RiskGuard محاسبه و فقط در دفتر مجازی ثبت می‌شود. هیچ سفارش واقعی به نوبیتکس ارسال نمی‌شود. ادامه؟",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        try:
            result = self.paper_controller.sized_buy(
                self.last_book,
                stop_price=values["stop"],
                risk_fraction=values["risk_fraction"],
                quantity_step=values["quantity_step"],
                min_quantity=values["min_quantity"],
                min_notional_quote=values["min_notional"],
                round_trip_cost_bps=values["round_trip_bps"],
            )
            account = self.paper.account(self.last_book.last_trade_price)
            self.paper_balance.setText("IRT %.0f | BTC %s | Equity %.0f" %
                (account.quote_balance, account.base_balance, account.equity_quote))
            self.sized_paper_state.setText(
                f"Paper fill ثبت شد: {result.fill.quantity} BTC @ {result.fill.average_price} IRT | "
                f"Notional: {result.sizing.notional_quote} | ریسک برآوردی تا Stop: "
                f"{result.sizing.estimated_loss_at_stop_quote} IRT از بودجه "
                f"{result.sizing.risk_budget_quote} IRT. Live خاموش است.")
        except Exception as exc:
            self.sized_paper_state.setText("خرید اندازه‌گذاری‌شده رد شد؛ هیچ سفارش واقعی ارسال نشد: " + str(exc))

    def enable_paper(self):
        book = self.last_book
        if self.reconciliation_store.halted:
            self.paper_state.setText("فعال‌سازی مسدود است: قفل پایدار تطبیق هنوز آزاد نشده است.")
            return
        if book is None:
            self.paper_state.setText("فعال‌سازی مسدود شد: ابتدا Order Book دریافت کنید.")
            return
        age_ms = int(time.time()*1000) - book.last_update_ms
        try:
            quote, base = self.paper.balances()
            self.paper.db.execute("SELECT 1").fetchone()
            healthy = (
                book.symbol == "BTCIRT" and 0 <= age_ms <= self.risk.limits.max_book_age_ms
                and book.spread_bps <= self.risk.limits.max_spread_bps
                and quote >= 0 and base >= 0
            )
        except Exception as exc:
            self.paper_state.setText("بررسی سلامت Paper ناموفق: " + str(exc))
            return
        if not healthy:
            self.paper_state.setText("فعال‌سازی مسدود شد: داده بازار کهنه/نامعتبر یا کنترل ریسک ناموفق است.")
            return
        answer = QMessageBox.question(self, "فعال‌سازی Paper",
            "بررسی‌های سلامت موفق بود. فقط حساب مجازی فعال می‌شود؛ هیچ سفارش واقعی ارسال نمی‌شود. ادامه؟",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer == QMessageBox.Yes:
            self.risk.reset(operator_confirmed=True, health_checks_passed=healthy)
            self.paper_state.setText("Paper فعال است؛ Live غیرفعال است.")

    def submit_matching_order(self):
        if self.last_book is None:
            self.matching_state.setText("ثبت مسدود شد: ابتدا Order Book دریافت کنید.")
            return
        try:
            order = self.paper_matching.submit_limit(self.paper_side.currentText(), Decimal(self.matching_qty.text()), Decimal(self.matching_limit.text()), now_ms=int(time.time()*1000))
            self.paper_matching_last_order_id = order.order_id
            self.matching_state.setText(f"سفارش {order.order_id} ثبت شد؛ پردازش پس از {order.eligible_at_ms} مجاز است.")
        except Exception as exc:
            self.matching_state.setText("ثبت سفارش مجازی ناموفق: " + str(exc))

    def process_matching_order(self):
        if self.paper_matching_last_order_id is None or self.last_book is None:
            self.matching_state.setText("سفارش یا Order Book معتبر موجود نیست.")
            return
        try:
            order = self.paper_matching.process(self.paper_matching_last_order_id, self.last_book, now_ms=int(time.time()*1000))
            account = self.paper.account(self.last_book.last_trade_price)
            self.paper_balance.setText("IRT %.0f | BTC %s | Equity %.0f" % (account.quote_balance, account.base_balance, account.equity_quote))
            self.matching_state.setText(f"{order.order_id} | {order.status} | پرشده {order.filled}/{order.quantity} BTC؛ هر snapshot فقط یک بار مصرف می‌شود.")
        except Exception as exc:
            self.matching_state.setText("پردازش Paper Matching رد شد: " + str(exc))

    def execute_paper(self):
        if self.last_book is None:
            self.paper_state.setText("ابتدا در صفحه بازار یک Order Book معتبر دریافت کنید.")
            return
        try:
            fill = self.paper_controller.market_order(
                self.paper_side.currentText(), self.paper_qty.text(), self.last_book)
            account = self.paper.account(self.last_book.last_trade_price)
            self.paper_balance.setText("IRT %.0f | BTC %s | Equity %.0f" %
                (account.quote_balance, account.base_balance, account.equity_quote))
            self.paper_state.setText("Paper fill %s %s BTC @ %.0f | Fee %.0f IRT" %
                (fill.side, fill.quantity, fill.average_price, fill.fee_quote))
        except (PaperTradingError, RiskRejected, ValueError) as exc:
            self.paper_state.setText("سفارش رد شد: " + str(exc))

    def kill_paper(self):
        self.risk.emergency_stop("manual_kill_switch")
        self.paper_state.setText("توقف اضطراری فعال شد؛ سفارش Paper مسدود است.")

    def _skills_tab(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.addWidget(QLabel("آکادمی دانش معامله‌گری و کتابخانه مهارت‌ها — ۱۰۲ سند مرجع بسته‌بندی‌شده؛ محتوای آن‌ها اجرا نمی‌شود و به‌تنهایی به معنی آموزش یا اعتبارسنجی AI نیست."))
        self.skill_search = QLineEdit()
        self.skill_search.setPlaceholderText("جست‌وجوی فارسی یا انگلیسی در مهارت‌ها…")
        box.addWidget(self.skill_search)
        row = QHBoxLayout()
        self.skill_list = QListWidget()
        self.skill_content = QTextEdit()
        self.skill_content.setReadOnly(True)
        row.addWidget(self.skill_list, 1)
        row.addWidget(self.skill_content, 3)
        box.addLayout(row)
        try:
            self.skill_catalog = load_skill_catalog(expected_count=102)
            self.skill_list.addItems([f"{s.name} — {s.status}" for s in self.skill_catalog])
            self.skill_state = QLabel(f"{len(self.skill_catalog)} مهارت بارگذاری شد؛ وضعیت اعتبارسنجی هر مورد در فهرست مشخص است.")
        except Exception as exc:
            self.skill_catalog = ()
            self.skill_state = QLabel("بارگذاری مهارت‌ها ناموفق: " + str(exc))
        box.addWidget(self.skill_state)
        self.skill_progress = QLabel("")
        box.addWidget(self.skill_progress)
        self.skill_studied_button = QPushButton("این مهارت را مطالعه کردم")
        self.skill_studied_button.clicked.connect(self.mark_current_skill_studied)
        box.addWidget(self.skill_studied_button)
        self.refresh_skill_progress()
        self.skill_search.textChanged.connect(self.filter_skills)
        self.skill_list.currentRowChanged.connect(self.show_skill)
        if self.skill_list.count():
            self.skill_list.setCurrentRow(0)
        return page

    def filter_skills(self, query):
        self.skill_list.clear()
        if not query.strip():
            matches = self.skill_catalog
        else:
            try:
                matches = search_skills(query, limit=100, catalog=self.skill_catalog)
            except Exception:
                matches = ()
        for skill in matches:
            self.skill_list.addItem(f"{skill.name} — {skill.status}")

    def show_skill(self, row):
        if row < 0 or row >= self.skill_list.count():
            self.skill_content.clear()
            return
        label = self.skill_list.item(row).text()
        name = label.split(" — ", 1)[0]
        try:
            self.skill_learning.touch(name)
            self.skill_content.setPlainText(read_skill(name, self.skill_catalog))
            self.skill_studied_button.setEnabled(True)
            self.refresh_skill_progress()
        except Exception as exc:
            self.skill_content.setPlainText("خواندن مهارت ناموفق: " + str(exc))
            self.skill_studied_button.setEnabled(False)

    def mark_current_skill_studied(self):
        row = self.skill_list.currentRow()
        if row < 0:
            return
        name = self.skill_list.item(row).text().split(" — ", 1)[0]
        try:
            self.skill_learning.mark_studied(name)
            self.refresh_skill_progress()
            self.skill_state.setText(
                "مطالعه ثبت شد؛ این ثبت شخصی، وضعیت علمی مهارت را از Draft به Validated تغییر نمی‌دهد."
            )
        except Exception as exc:
            self.skill_state.setText("ثبت پیشرفت ناموفق: " + str(exc))

    def refresh_skill_progress(self):
        summary = self.skill_learning.summary()
        self.skill_progress.setText(
            f"پیشرفت مطالعه محلی: مطالعه‌شده {summary['studied']} | "
            f"در حال مطالعه {summary['in_progress']} | "
            f"شروع‌نشده {max(0, 102-summary['studied']-summary['in_progress'])} "
            f"از ۱۰۲ مهارت"
        )

    def _security_tab(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.addWidget(QLabel("اتصال خصوصی نوبیتکس — فقط خواندنی / بدون سفارش‌گذاری"))
        box.addWidget(QLabel("Public API Key"))
        self.api_public = QLineEdit()
        self.api_public.setPlaceholderText("کلید عمومی API")
        box.addWidget(self.api_public)
        box.addWidget(QLabel("Private API Key / Secret"))
        self.api_private = QLineEdit()
        self.api_private.setEchoMode(QLineEdit.Password)
        self.api_private.setPlaceholderText("کلید خصوصی؛ فقط در همین رایانه وارد شود")
        box.addWidget(self.api_private)
        row = QHBoxLayout()
        self.api_save = QPushButton("ذخیره امن در Windows Credential Manager")
        self.api_test = QPushButton("ذخیره و آزمایش اتصال فقط‌خواندنی")
        self.api_delete = QPushButton("حذف کلید ذخیره‌شده")
        row.addWidget(self.api_save)
        row.addWidget(self.api_test)
        row.addWidget(self.api_delete)
        box.addLayout(row)
        self.api_state = QLabel("وضعیت: هنوز متصل نشده است.")
        self.api_state.setWordWrap(True)
        box.addWidget(self.api_state)
        self.api_summary = QLabel("پروفایل / موجودی / سفارش‌های باز / معاملات اخیر پس از اتصال نمایش داده می‌شوند.")
        self.api_summary.setWordWrap(True)
        box.addWidget(self.api_summary)
        box.addWidget(QLabel("دفتر محلی مستقل: موجودی مبنا را از گزارش معتبر حسابداری وارد کنید؛ اطلاعات snapshot نوبیتکس خودکار به دفتر محلی کپی نمی‌شود."))
        baseline_row = QHBoxLayout()
        self.baseline_btc_available = QLineEdit("0")
        self.baseline_btc_locked = QLineEdit("0")
        self.baseline_irt_available = QLineEdit("0")
        self.baseline_irt_locked = QLineEdit("0")
        for title, widget in [("BTC آزاد",self.baseline_btc_available),("BTC مسدود",self.baseline_btc_locked),("IRT آزاد",self.baseline_irt_available),("IRT مسدود",self.baseline_irt_locked)]:
            baseline_row.addWidget(QLabel(title)); baseline_row.addWidget(widget)
        box.addLayout(baseline_row)
        self.baseline_save = QPushButton("ثبت غیرقابل‌ویرایش موجودی مبنا")
        self.baseline_save.clicked.connect(self.save_local_baseline)
        if self.account_ledger.has_opening_balances:
            self.baseline_save.setEnabled(False)
        box.addWidget(self.baseline_save)
        self.ledger_import_button = QPushButton("واردکردن دفتر معاملات محلی از فایل JSON")
        self.ledger_import_button.clicked.connect(self.import_local_ledger_bundle)
        box.addWidget(self.ledger_import_button)
        self.reconciliation_reset = QPushButton("تأیید انسانی و آزادسازی قفل تطبیق پس از گزارش سازگار")
        self.reconciliation_reset.clicked.connect(self.reset_reconciliation_latch)
        box.addWidget(self.reconciliation_reset)
        self.api_save.clicked.connect(self.save_credentials)
        self.api_test.clicked.connect(self.test_private_api)
        self.api_delete.clicked.connect(self.delete_credentials)
        try:
            saved = load_api_key()
            if saved:
                self.api_public.setText(saved[0])
                self.api_state.setText("کلید ذخیره‌شده در Windows Credential Manager پیدا شد؛ Secret نمایش داده نمی‌شود.")
        except CredentialStoreError as exc:
            self.api_state.setText("Credential Manager در دسترس نیست: " + str(exc))
        box.addWidget(QLabel(
            "این کلاینت چهار مسیر GET برای profile، wallets/list، orders/list و trades/list "
            "و فقط یک POST خواندنی برای orders/status را می‌پذیرد. هیچ endpoint ثبت/لغو سفارش، "
            "برداشت، انتقال یا Margin ندارد. برای اتصال اولیه فقط مجوز READ بده. "
            "محدودیت IP را مطابق پنل نوبیتکس تنظیم کن."))
        box.addStretch()
        return page

    def import_local_ledger_bundle(self):
        filename, _ = QFileDialog.getOpenFileName(self, "انتخاب فایل دفتر محلی", str(Path.home()), "JSON files (*.json)")
        if not filename:
            return
        try:
            target = Path(filename)
            if target.stat().st_size > 5 * 1024 * 1024:
                raise ValueError("حجم فایل از ۵ مگابایت بیشتر است.")
            import json
            def reject_duplicate_keys(pairs):
                result = {}
                for key, value in pairs:
                    if key in result:
                        raise ValueError("JSON contains a duplicate key: " + str(key))
                    result[key] = value
                return result
            bundle = json.loads(
                target.read_text(encoding="utf-8"),
                object_pairs_hook=reject_duplicate_keys,
                parse_constant=lambda value: (_ for _ in ()).throw(ValueError("invalid JSON constant: " + value)))
            result = self.account_ledger.import_bundle(bundle)
            self.baseline_save.setEnabled(not self.account_ledger.has_opening_balances)
            self.api_state.setText(f"دفتر محلی وارد شد: movements={result['movements']}, orders={result['orders']}, trades={result['trades']}. اکنون تطبیق فقط‌خواندنی را اجرا کنید.")
        except Exception as exc:
            self.api_state.setText("واردکردن دفتر محلی ناموفق؛ تراکنش اتمیک rollback شد: " + str(exc))

    def reset_reconciliation_latch(self):
        latest = self.reconciliation_store.latest()
        if (latest is None or not latest.get("consistent")
                or latest.get("checked_balances", 0) < 1
                or latest.get("checked_orders", 0) < 1
                or latest.get("checked_trades", 0) < 1
                or not latest.get("fee_audit_complete")
                or latest.get("fee_audit_total_fills", 0) < 1
                or latest.get("fee_audit_checked_fills", 0) != latest.get("fee_audit_total_fills", 0)
                or latest.get("fee_audit_unresolved_fills", 0) != 0):
            self.api_state.setText("آزادسازی ممنوع: علاوه بر موجودی/سفارش/معامله، ممیزی کامل ارز کارمزد و گردش دارایی تمام Fillها لازم است.")
            return
        if not self.account_ledger.has_opening_balances:
            self.api_state.setText("آزادسازی ممنوع: دفتر محلی و موجودی مبنا موجود نیست.")
            return
        try:
            local_balances = self.account_ledger.balances()
            local_orders = self.account_ledger.orders()
            local_trades = self.account_ledger.trades()
            if not local_balances or not local_orders or not local_trades:
                raise ValueError("دفتر مستقل ناقص است.")
            if int(time.time() * 1000) - latest["observed_at_ms"] > 5 * 60 * 1000:
                raise ValueError("گزارش تطبیق قدیمی‌تر از پنج دقیقه است؛ ابتدا snapshot تازه بگیرید.")
        except Exception as exc:
            self.api_state.setText("آزادسازی ممنوع؛ کنترل سلامت دفتر/گزارش رد شد: " + str(exc))
            return
        # Never use the reconciliation button to clear an unrelated manual or
        # daily-loss kill switch.
        resettable_reasons = {
            "startup_locked", "reconciliation_mismatch",
            "account_reconciliation_failed", "private_snapshot_validation_failed",
        }
        if self.risk.halted and self.risk.halt_reason not in resettable_reasons:
            self.api_state.setText("آزادسازی ممنوع: توقف فعلی از نوع تطبیق نیست و باید جداگانه بررسی شود (" + self.risk.halt_reason + ").")
            return
        answer = QMessageBox.question(
            self, "تأیید آزادسازی قفل تطبیق",
            "این عملیات فقط قفل ناشی از تطبیق را آزاد می‌کند. تأیید می‌کنید که دفتر محلی مستقل، تمام سفارش‌های مورد بررسی و تمام معاملات بازه سه‌روزه نوبیتکس را پوشش می‌دهد، کارمزدها و منبع خروجی بررسی شده‌اند و گزارش کمتر از پنج دقیقه عمر دارد؟ این یک اظهار مسئولیت‌پذیر انسانی است؛ برنامه کامل‌بودن منبع را مستقلاً اثبات نکرده است.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        try:
            self.reconciliation_store.reset(
                operator_confirmed=True, health_checks_passed=True,
                history_coverage_attested=True)
            if self.risk.halted:
                self.risk.reset(operator_confirmed=True, health_checks_passed=True)
            self.api_state.setText("قفل تطبیق آزاد شد؛ توقف‌های دستی/حد ضرر قابل آزادسازی از این مسیر نیستند.")
        except Exception as exc:
            self.api_state.setText("آزادسازی قفل ناموفق: " + str(exc))

    def save_local_baseline(self):
        if self.account_ledger.has_opening_balances:
            self.api_state.setText("موجودی مبنا قبلاً ثبت شده و قابل بازنویسی نیست.")
            return
        try:
            values = [Decimal(w.text()) for w in (self.baseline_btc_available,self.baseline_btc_locked,self.baseline_irt_available,self.baseline_irt_locked)]
            if any(not x.is_finite() or x < 0 for x in values):
                raise ValueError("مقادیر باید متناهی و غیرمنفی باشند.")
            answer = QMessageBox.question(self, "ثبت موجودی مبنا", "این مقادیر به‌عنوان وضعیت مستقل اولیه ذخیره و غیرقابل بازنویسی می‌شوند. منبع آن‌ها را بررسی کرده‌اید؟", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if answer != QMessageBox.Yes:
                return
            self.account_ledger.set_opening_balances((BalanceSnapshot("btc",values[0],values[1]),BalanceSnapshot("rls",values[2],values[3])), operator_confirmed=True)
            self.baseline_save.setEnabled(False)
            self.api_state.setText("موجودی مبنا در دفتر مستقل ثبت شد؛ اکنون اتصال فقط‌خواندنی را اجرا کنید.")
        except Exception as exc:
            self.api_state.setText("ثبت موجودی مبنا ناموفق: " + str(exc))

    def save_credentials(self):
        try:
            save_api_key(self.api_public.text().strip(), self.api_private.text().strip())
            self.api_private.clear()
            self.api_state.setText("کلیدها در Windows Credential Manager ذخیره شدند؛ Secret از فرم پاک شد.")
        except Exception as exc:
            self.api_state.setText("ذخیره ناموفق: " + str(exc))

    def test_private_api(self):
        if self.account_worker is not None and self.account_worker.isRunning():
            return
        public_key, private_key = self.api_public.text().strip(), self.api_private.text().strip()
        if not public_key or not private_key:
            try:
                stored = load_api_key()
            except Exception as exc:
                self.api_state.setText("خواندن Credential Manager ناموفق: " + str(exc))
                return
            if not stored:
                self.api_state.setText("ابتدا هر دو کلید را وارد کن.")
                return
            public_key, private_key = stored
        else:
            try:
                save_api_key(public_key, private_key)
            except Exception as exc:
                self.api_state.setText("ذخیره امن ناموفق؛ اتصال انجام نشد: " + str(exc))
                return
            self.api_private.clear()
        self.api_test.setEnabled(False)
        self.api_state.setText("در حال دریافت پروفایل، موجودی، سفارش‌ها و معاملات؛ فقط‌خواندنی…")
        self.account_worker = AccountWorker(public_key, private_key)
        self.account_worker.succeeded.connect(self.account_loaded)
        self.account_worker.failed.connect(self.account_failed)
        self.account_worker.finished.connect(lambda: self.api_test.setEnabled(True))
        self.account_worker.start()

    def account_loaded(self, snapshot):
        observed = 0
        try:
            # Validate every remote ledger independently; missing fee/timestamp/balance fields fail closed.
            remote_balances = parse_remote_balances(snapshot.wallets)
            remote_orders = parse_remote_orders(snapshot.orders)
            remote_trades = parse_remote_trades(snapshot.recent_trades)
            for order in remote_orders:
                self.order_manager.apply_remote_snapshot(order, observed_at_ms=snapshot.observed_at_ms)
                observed += 1
        except Exception as exc:
            self.risk.emergency_stop("private_snapshot_validation_failed")
            self.api_state.setText("Snapshot نامعتبر؛ توقف اضطراری فعال شد: " + str(exc))
            return
        reconciliation_text = "تطبیق انجام نشد: دفتر محلی موجودی مبنا ندارد."
        if self.account_ledger.has_opening_balances:
            try:
                report = reconcile_account_snapshot(snapshot, local_balances=self.account_ledger.balances(), local_orders=self.account_ledger.orders(), local_trades=self.account_ledger.trades())
                fee_audit = self.account_ledger.fee_reconciliation_status()
                self.reconciliation_store.record(
                    report, observed_at_ms=snapshot.observed_at_ms,
                    risk_guard=self.risk, fee_audit=fee_audit)
                reconciliation_text = (f"نتیجه تطبیق رکوردهای مشاهده‌شده: consistent={report.consistent}; balances={report.checked_balances}; orders={report.checked_orders}; trades={report.checked_trades}. "
                    f"ممیزی کارمزد: complete={fee_audit['complete']}; fills={fee_audit['checked_fills']}/{fee_audit['total_fills']}; unresolved={len(fee_audit['unresolved_fee_currency_trade_ids']) + len(fee_audit['zero_fee_missing_currency_trade_ids']) + len(fee_audit['unmatched_asset_movement_trade_ids'])}. "
                    "کامل‌بودن تاریخچه و ارز کارمزد در سمت صرافی مستقلاً تضمین نشده است.")
                if not report.checked_orders or not report.checked_trades:
                    reconciliation_text += "؛ سفارش/معامله بدون رکورد محلی مستقل، تأییدنشده است."
                if not report.consistent:
                    reconciliation_text += "؛ اختلاف ثبت شد و توقف اضطراری پایدار فعال است."
            except Exception as exc:
                self.risk.emergency_stop("account_reconciliation_failed")
                reconciliation_text = "خطای تطبیق؛ توقف اضطراری فعال شد: " + str(exc)
        wallet_lines = []
        for wallet in snapshot.wallets:
            currency = str(wallet.get("currency", "")).upper()
            if currency in {"BTC", "RLS", "IRT"}:
                wallet_lines.append(
                    f"{currency}: آزاد {wallet.get('activeBalance', '0')} | مسدود {wallet.get('blockedBalance', '0')}")
        username = str(snapshot.profile.get("username", "—"))
        self.api_state.setText(
            "اتصال موفق؛ چهار endpoint فقط‌خواندنی پاسخ معتبر دادند. هیچ سفارشی ارسال نشده است. | "
            + reconciliation_text)
        self.api_summary.setText(
            f"حساب: {username}\n" + "\n".join(wallet_lines) +
            f"\nکل سفارش‌های BTC/IRT: {observed} (باز: {len(snapshot.open_orders)})\nمعاملات اخیر BTC/IRT: {len(snapshot.recent_trades)}")

    def account_failed(self, message):
        self.api_state.setText("اتصال ناموفق؛ سفارش‌گذاری همچنان غیرفعال است. خطا: " + message)

    def delete_credentials(self):
        try:
            delete_api_key()
            self.api_public.clear()
            self.api_private.clear()
            self.api_state.setText("Credential ذخیره‌شده حذف شد.")
        except Exception as exc:
            self.api_state.setText("حذف ناموفق: " + str(exc))

    def closeEvent(self, event):
        self.timer.stop()
        self.forecast_timer.stop()
        for worker in (self.market_worker, self.dataset_worker, self.research_worker, self.account_worker, self.ml_worker, self.forecast_worker, self.quality_worker, getattr(self, "agent_bridge_worker", None)):
            if worker is not None and worker.isRunning():
                worker.wait(30000)
                if worker.isRunning():
                    event.ignore()
                    return
        self.paper.close()
        self.paper_matching.close()
        self.account_ledger.close()
        self.order_manager.close()
        self.reconciliation_store.close()
        self.risk.close()
        self.skill_learning.close()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    window = Workbench()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
