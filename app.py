from __future__ import annotations
import sys, os, traceback
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import Qt, QObject, Signal, QThread
from PySide6.QtGui import QAction, QFont, QColor, QDragEnterEvent, QDropEvent, QIcon
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFileDialog, QListWidget, QListWidgetItem, QFrame, QSplitter,
    QTextEdit, QProgressBar, QMessageBox, QLineEdit, QCheckBox, QComboBox,
    QStackedWidget, QStatusBar, QToolButton, QAbstractItemView
)

APP_NAME = "Inkwell"
APP_TAGLINE = "Your files, ready for AI."


def resource_path(relative_path: str) -> str:
    base_path = getattr(sys, "_MEIPASS", str(Path(__file__).resolve().parent))
    return str(Path(base_path) / relative_path)


APP_ICON = resource_path("assets/inkwell.ico")

DARK_QSS = r"""
* { font-family: 'Segoe UI'; }
QWidget { background: #0b1020; color: #e8edf8; font-size: 10pt; }
QMainWindow { background: #0b1020; }
QLabel { background: transparent; border: none; }
QFrame#sidebar { background: #0e1628; border-right: 1px solid #1d2a42; }
QFrame#topbar { background: transparent; border-bottom: 1px solid #202d45; }
QFrame#panel, QFrame#dropzone, QFrame#preview, QFrame#statcard { background: #111c30; border: 1px solid #23334f; border-radius: 16px; }
QFrame#dropzone { background: #101d32; border: 2px dashed #385779; }
QFrame#dropzone:hover { border-color: #69d8c6; background: #13243a; }
QLabel#brand { font-size: 25pt; font-weight: 850; letter-spacing: -1px; color: #f7f9ff; }
QLabel#eyebrow { color: #83a1c9; font-size: 8pt; font-weight: 750; letter-spacing: 2px; }
QLabel#muted { color: #91a1ba; }
QLabel#hero { font-size: 29pt; font-weight: 800; letter-spacing: -0.8px; color: #f5f7fd; }
QLabel#section { font-size: 12pt; font-weight: 750; color: #edf3ff; }
QLabel#stat { font-size: 25pt; font-weight: 800; color: #f5f8ff; }
QLabel#statcaption { color: #8ea4c5; font-size: 8pt; font-weight: 750; letter-spacing: 1.5px; }
QLabel#empty { color: #778ba8; font-size: 10pt; }
QPushButton { background: #1a2941; color: #eaf1fc; border: 1px solid #2d4262; border-radius: 10px; padding: 10px 16px; font-weight: 650; }
QPushButton:hover { background: #243955; border-color: #52759b; }
QPushButton:disabled { color: #627087; background: #172236; }
QPushButton#primary { background: #6ce0ca; color: #06251f; border: none; font-weight: 800; padding: 13px 22px; }
QPushButton#primary:hover { background: #8aefdc; }
QPushButton#nav { text-align: left; background: transparent; border: none; padding: 13px 15px; color: #91a2bc; }
QPushButton#nav:checked, QPushButton#nav:hover { color: #ffffff; background: #1b2c46; border-radius: 10px; }
QListWidget { background: transparent; border: none; outline: none; padding: 4px; }
QListWidget::item { background: #17253b; border: 1px solid #263a57; border-radius: 10px; padding: 13px; margin: 4px 0; }
QListWidget::item:selected { background: #1d3a4a; border: 1px solid #6ce0ca; }
QTextEdit, QLineEdit, QComboBox { background: #0c1526; color: #dce7f7; border: 1px solid #263a57; border-radius: 11px; padding: 12px; selection-background-color: #267d78; }
QTextEdit { font-family: 'Cascadia Code', 'Consolas'; font-size: 9pt; line-height: 1.5; }
QProgressBar { background: #1b2b43; border: none; border-radius: 5px; height: 8px; text-align: center; }
QProgressBar::chunk { background: #6ce0ca; border-radius: 5px; }
QCheckBox { color: #aab9ce; spacing: 9px; }
QCheckBox::indicator { width: 16px; height: 16px; }
QStatusBar { color: #8193ad; background: #0b1020; border-top: 1px solid #202d45; }
QToolButton { background: transparent; color: #9fb0c8; border: none; padding: 7px 9px; }
QToolButton:hover { color: white; background: #1d2b40; border-radius: 7px; }
"""

class ConverterWorker(QObject):
    file_started = Signal(str, int, int)
    file_finished = Signal(str, str, str)
    completed = Signal()

    def __init__(self, sources):
        super().__init__()
        self.sources = sources

    def run(self):
        try:
            from markitdown import MarkItDown
            converter = MarkItDown(enable_plugins=False)
        except Exception as exc:
            message = f"Could not initialise MarkItDown: {type(exc).__name__}: {exc}"
            for source in self.sources:
                self.file_finished.emit(source, "", message)
            self.completed.emit()
            return

        total = len(self.sources)
        for index, source in enumerate(self.sources, start=1):
            self.file_started.emit(source, index, total)
            try:
                result = converter.convert_local(source)
                markdown = result.markdown or ""
                if not markdown.strip():
                    raise ValueError("No text could be extracted. The file may be scanned or unsupported.")
                self.file_finished.emit(source, markdown, "")
            except Exception as exc:
                self.file_finished.emit(source, "", f"{type(exc).__name__}: {exc}")
        self.completed.emit()

class DropFrame(QFrame):
    files_dropped = Signal(list)
    def __init__(self):
        super().__init__(); self.setAcceptDrops(True)
    def dragEnterEvent(self, e: QDragEnterEvent):
        if e.mimeData().hasUrls(): e.acceptProposedAction()
    def dropEvent(self, e: QDropEvent):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        self.files_dropped.emit(paths); e.acceptProposedAction()

class InkwellWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle(f"{APP_NAME} | {APP_TAGLINE}"); self.setWindowIcon(QIcon(APP_ICON)); self.resize(1380, 880); self.setMinimumSize(1050, 700)
        self.files: dict[str, dict] = {}; self.current_path: str | None = None
        self.thread: QThread | None = None; self.worker: ConverterWorker | None = None
        self._build_ui(); self.setAcceptDrops(True); self.statusBar().showMessage("Ready · Your files stay on this device unless a selected converter requires a cloud service.")

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(248)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(22, 28, 22, 22)
        sl.setSpacing(12)

        brand = QLabel("inkwell.")
        brand.setObjectName("brand")
        sl.addWidget(brand)
        tagline = QLabel("DOCUMENT INTELLIGENCE")
        tagline.setObjectName("eyebrow")
        sl.addWidget(tagline)
        sl.addSpacing(34)

        self.nav_convert = QPushButton("  ◈    Converter")
        self.nav_convert.setObjectName("nav")
        self.nav_convert.setCheckable(True)
        self.nav_convert.setChecked(True)
        sl.addWidget(self.nav_convert)
        self.nav_history = QPushButton("  ◷    Recent exports")
        self.nav_history.setObjectName("nav")
        self.nav_history.setCheckable(True)
        sl.addWidget(self.nav_history)
        sl.addStretch()

        powered = QLabel("POWERED BY")
        powered.setObjectName("eyebrow")
        sl.addWidget(powered)
        credit = QLabel("Microsoft MarkItDown\n\nIndependent community desktop interface\nMIT licensed engine")
        credit.setObjectName("muted")
        credit.setWordWrap(True)
        credit.setStyleSheet("line-height: 1.4;")
        sl.addWidget(credit)
        outer.addWidget(side)

        main = QWidget()
        ml = QVBoxLayout(main)
        ml.setContentsMargins(34, 25, 34, 24)
        ml.setSpacing(18)
        outer.addWidget(main, 1)

        top = QFrame()
        top.setObjectName("topbar")
        tl = QHBoxLayout(top)
        tl.setContentsMargins(0, 0, 0, 14)
        self.breadcrumb = QLabel("WORKSPACE   /   CONVERTER")
        self.breadcrumb.setObjectName("eyebrow")
        tl.addWidget(self.breadcrumb)
        tl.addStretch()
        self.mode = QLabel("●  LOCAL-FIRST WORKFLOW")
        self.mode.setObjectName("muted")
        self.mode.setStyleSheet("color: #6ce0ca; font-size: 8pt; font-weight: 700; letter-spacing: 1px;")
        tl.addWidget(self.mode)
        ml.addWidget(top)

        hero_row = QHBoxLayout()
        hero_col = QVBoxLayout()
        hero_col.setSpacing(7)
        hero = QLabel("Your documents.\nMarkdown, beautifully.")
        hero.setObjectName("hero")
        hero_col.addWidget(hero)
        sub = QLabel("Convert files into clean, portable Markdown ready for your AI workflow.")
        sub.setObjectName("muted")
        hero_col.addWidget(sub)
        hero_row.addLayout(hero_col)
        hero_row.addStretch()
        self.btn_add = QPushButton("＋  Add files")
        self.btn_add.setMinimumHeight(44)
        self.btn_add.clicked.connect(self.pick_files)
        hero_row.addWidget(self.btn_add, 0, Qt.AlignBottom)
        ml.addLayout(hero_row)

        stats = QHBoxLayout()
        stats.setSpacing(14)
        self.stat_files = self._stat_card("0", "FILES IN QUEUE")
        self.stat_done = self._stat_card("0", "SUCCESSFULLY CONVERTED")
        self.stat_size = self._stat_card(".md", "OUTPUT FORMAT")
        stats.addWidget(self.stat_files)
        stats.addWidget(self.stat_done)
        stats.addWidget(self.stat_size)
        ml.addLayout(stats)

        drop = DropFrame()
        drop.setObjectName("dropzone")
        drop.setMinimumHeight(132)
        drop.setMaximumHeight(150)
        dl = QVBoxLayout(drop)
        dl.setContentsMargins(20, 13, 20, 13)
        dl.setSpacing(4)
        dl.setAlignment(Qt.AlignCenter)
        drop_icon = QLabel("↥")
        drop_icon.setAlignment(Qt.AlignCenter)
        drop_icon.setStyleSheet("font-size: 27pt; color: #6ce0ca; font-weight: 700;")
        drop_title = QLabel("Drop your files here")
        drop_title.setObjectName("section")
        drop_title.setAlignment(Qt.AlignCenter)
        drop_hint = QLabel("or click Add files above  ·  Batch conversion supported")
        drop_hint.setObjectName("muted")
        drop_hint.setAlignment(Qt.AlignCenter)
        dl.addWidget(drop_icon)
        dl.addWidget(drop_title)
        dl.addWidget(drop_hint)
        drop.files_dropped.connect(self.add_files)
        ml.addWidget(drop)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(12)

        left = QFrame()
        left.setObjectName("panel")
        ll = QVBoxLayout(left)
        ll.setContentsMargins(19, 18, 19, 16)
        ll.setSpacing(12)
        hdr = QHBoxLayout()
        ltitle = QLabel("Conversion queue")
        ltitle.setObjectName("section")
        hdr.addWidget(ltitle)
        hdr.addStretch()
        self.btn_clear = QToolButton()
        self.btn_clear.setText("Clear all")
        self.btn_clear.clicked.connect(self.clear_queue)
        hdr.addWidget(self.btn_clear)
        ll.addLayout(hdr)

        self.empty_queue = QLabel("Your workspace is clear.\nAdd a document to get started.")
        self.empty_queue.setObjectName("empty")
        self.empty_queue.setAlignment(Qt.AlignCenter)
        ll.addWidget(self.empty_queue, 1)
        self.queue = QListWidget()
        self.queue.setSelectionMode(QAbstractItemView.SingleSelection)
        self.queue.currentItemChanged.connect(self.select_item)
        self.queue.hide()
        ll.addWidget(self.queue, 1)

        bottom = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setFixedWidth(115)
        self.progress.setTextVisible(False)
        bottom.addWidget(self.progress)
        self.progress_label = QLabel("Ready when you are")
        self.progress_label.setObjectName("muted")
        bottom.addWidget(self.progress_label)
        bottom.addStretch()
        ll.addLayout(bottom)

        right = QFrame()
        right.setObjectName("preview")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(19, 18, 19, 16)
        rl.setSpacing(12)
        rh = QHBoxLayout()
        rtitle = QLabel("Markdown preview")
        rtitle.setObjectName("section")
        rh.addWidget(rtitle)
        rh.addStretch()
        self.btn_copy = QPushButton("Copy")
        self.btn_copy.clicked.connect(self.copy_markdown)
        self.btn_save = QPushButton("Export .md")
        self.btn_save.clicked.connect(self.export_current)
        rh.addWidget(self.btn_copy)
        rh.addWidget(self.btn_save)
        rl.addLayout(rh)
        self.preview = QTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setPlaceholderText("Your converted Markdown will appear here.\n\nSelect a file from the queue to inspect its output.")
        rl.addWidget(self.preview, 1)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([430, 650])
        ml.addWidget(splitter, 1)

        actions = QHBoxLayout()
        self.keep_names = QCheckBox("Keep original file names")
        self.keep_names.setChecked(True)
        self.keep_names.setToolTip("Export each output using the source file name with a .md extension.")
        self.btn_convert = QPushButton("Convert files   →")
        self.btn_convert.setObjectName("primary")
        self.btn_convert.setMinimumHeight(46)
        self.btn_convert.clicked.connect(self.convert_queue)
        actions.addWidget(self.keep_names)
        actions.addStretch()
        actions.addWidget(self.btn_convert)
        ml.addLayout(actions)

        self.nav_convert.clicked.connect(lambda: self.switch_nav(False))
        self.nav_history.clicked.connect(lambda: self.switch_nav(True))

    def _stat_card(self, value, label):
        f = QFrame()
        f.setObjectName("statcard")
        l = QVBoxLayout(f)
        l.setContentsMargins(19, 14, 19, 14)
        l.setSpacing(3)
        v = QLabel(value)
        v.setObjectName("stat")
        t = QLabel(label)
        t.setObjectName("statcaption")
        l.addWidget(v)
        l.addWidget(t)
        f.value_label = v
        return f

    def switch_nav(self, history):
        self.nav_history.setChecked(history); self.nav_convert.setChecked(not history)
        self.breadcrumb.setText("WORKSPACE   /   RECENT EXPORTS" if history else "WORKSPACE   /   CONVERTER")
        if history:
            items=[(p,d) for p,d in self.files.items() if d.get("markdown") is not None]
            self.statusBar().showMessage(f"{len(items)} converted item(s) in this session. Select Converter to return to the workspace.")
        else: self.statusBar().showMessage("Converter workspace ready.")

    def pick_files(self):
        paths,_=QFileDialog.getOpenFileNames(self,"Select files to convert","","All files (*.*)")
        if paths: self.add_files(paths)

    def add_files(self, paths):
        added=0
        for raw in paths:
            p=str(Path(raw).expanduser().resolve())
            if not Path(p).is_file() or p in self.files: continue
            self.files[p]={"markdown":None,"error":None,"size":Path(p).stat().st_size}
            item=QListWidgetItem(f"◻   {Path(p).name}\n      {self._human_size(self.files[p]['size'])}  ·  Ready")
            item.setData(Qt.UserRole,p); self.queue.addItem(item); added+=1
        self._refresh_stats()
        self.empty_queue.setVisible(self.queue.count() == 0)
        self.queue.setVisible(self.queue.count() > 0)
        if added: self.queue.setCurrentRow(self.queue.count()-1); self.statusBar().showMessage(f"Added {added} file(s) to the queue.")

    def _human_size(self,n):
        for unit in ("B","KB","MB","GB"):
            if n<1024: return f"{n:.0f} {unit}" if unit=="B" else f"{n:.1f} {unit}"
            n/=1024
        return f"{n:.1f} TB"

    def _refresh_stats(self):
        done=sum(v['markdown'] is not None for v in self.files.values())
        self.stat_files.value_label.setText(str(len(self.files))); self.stat_done.value_label.setText(str(done))

    def clear_queue(self):
        if self.thread and self.thread.isRunning(): return
        self.files.clear(); self.queue.clear(); self.preview.clear(); self.current_path=None; self.progress.setValue(0); self.progress_label.setText("Ready when you are"); self.empty_queue.show(); self.queue.hide(); self._refresh_stats()

    def select_item(self, current, previous=None):
        if not current: return
        p=current.data(Qt.UserRole); self.current_path=p; data=self.files.get(p,{})
        if data.get('markdown') is not None: self.preview.setPlainText(data['markdown'])
        elif data.get('error'): self.preview.setPlainText("# Conversion failed\n\n"+data['error'])
        else: self.preview.setPlainText(f"# {Path(p).name}\n\nThis file is queued and ready to convert.")

    def convert_queue(self):
        if self.thread and self.thread.isRunning():
            return
        pending = [path for path, data in self.files.items() if data["markdown"] is None and not data["error"]]
        if not pending:
            QMessageBox.information(self, "Nothing to convert", "Add files to the queue before starting a conversion.")
            return
        self.btn_convert.setEnabled(False)
        self.btn_add.setEnabled(False)
        self.btn_clear.setEnabled(False)
        self.progress.setRange(0, len(pending))
        self.progress.setValue(0)
        self.progress_label.setText(f"Preparing {len(pending)} file(s)…")
        self.thread = QThread(self)
        self.worker = ConverterWorker(pending)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.file_started.connect(self._on_file_started)
        self.worker.file_finished.connect(self._on_file_finished)
        self.worker.completed.connect(self.thread.quit)
        self.thread.finished.connect(self._on_batch_finished)
        self.thread.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.thread.start()

    def _on_file_started(self, source, index, total):
        self.progress_label.setText(f"Converting {index} of {total}: {Path(source).name}")

    def _on_file_finished(self, source, markdown, error):
        if source not in self.files:
            return
        if error:
            self.files[source]["error"] = error
            self._update_queue_item(source, "Failed")
            if self.current_path == source:
                self.preview.setPlainText("# Conversion failed\\n\\n" + error)
        else:
            self.files[source]["markdown"] = markdown
            self._update_queue_item(source, "Converted")
            if self.current_path == source:
                self.preview.setPlainText(markdown)
        completed = sum(1 for data in self.files.values() if data["markdown"] is not None or data["error"])
        self.progress.setValue(completed)
        self._refresh_stats()

    def _on_batch_finished(self):
        self.btn_convert.setEnabled(True)
        self.btn_add.setEnabled(True)
        self.btn_clear.setEnabled(True)
        self.progress.setRange(0, 100)
        self.progress.setValue(100)
        converted = sum(1 for data in self.files.values() if data["markdown"] is not None)
        failed = sum(1 for data in self.files.values() if data["error"])
        self.progress_label.setText(f"Finished · {converted} converted · {failed} failed")
        self.statusBar().showMessage(f"Batch complete. {converted} converted, {failed} failed.", 7000)
        self.worker = None
        self.thread = None

    def _update_queue_item(self, path, status):
        for index in range(self.queue.count()):
            item = self.queue.item(index)
            if item.data(Qt.UserRole) == path:
                icon = "✓" if status == "Converted" else "!" if status == "Failed" else "◻"
                item.setText(f"{icon}   {Path(path).name}\\n      {self._human_size(self.files[path]['size'])} · {status}")
                break

    def copy_markdown(self):
        text=self.preview.toPlainText()
        if not text.strip(): return
        QApplication.clipboard().setText(text); self.statusBar().showMessage("Markdown copied to clipboard.",3000)

    def export_current(self):
        if not self.current_path: return
        md=self.files[self.current_path].get('markdown')
        if md is None: QMessageBox.information(self,"Not converted","Convert this file before exporting."); return
        suggested=str(Path(self.current_path).with_suffix('.md')) if self.keep_names.isChecked() else "output.md"
        path,_=QFileDialog.getSaveFileName(self,"Export Markdown",suggested,"Markdown files (*.md);;Text files (*.txt)")
        if path:
            try: Path(path).write_text(md,encoding='utf-8'); self.statusBar().showMessage(f"Exported {Path(path).name}",4000)
            except OSError as e: QMessageBox.critical(self,"Export failed",str(e))

    def dragEnterEvent(self,e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()
    def dropEvent(self,e):
        self.add_files([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]); e.acceptProposedAction()

def main():
    app=QApplication(sys.argv); app.setApplicationName(APP_NAME); app.setWindowIcon(QIcon(APP_ICON)); app.setStyle("Fusion"); app.setStyleSheet(DARK_QSS)
    w=InkwellWindow(); w.show(); sys.exit(app.exec())
if __name__=='__main__': main()