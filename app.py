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
QWidget { background: #0d111b; color: #e8edf7; font-family: 'Segoe UI'; font-size: 10pt; }
QMainWindow { background: #0d111b; }
QFrame#sidebar { background: #111827; border-right: 1px solid #222d41; }
QFrame#topbar { background: #0d111b; border-bottom: 1px solid #222d41; }
QFrame#panel, QFrame#dropzone, QFrame#preview { background: #131c2b; border: 1px solid #253249; border-radius: 14px; }
QFrame#dropzone { border: 2px dashed #3b587d; background: #111d2e; }
QLabel#brand { font-size: 22pt; font-weight: 800; letter-spacing: 1px; color: #f4f7ff; }
QLabel#eyebrow { color: #7f9dc7; font-size: 8pt; font-weight: 700; letter-spacing: 2px; }
QLabel#muted { color: #8d9bb2; }
QLabel#hero { font-size: 25pt; font-weight: 750; color: #f5f7fc; }
QLabel#section { font-size: 12pt; font-weight: 700; color: #eaf0fb; }
QLabel#stat { font-size: 20pt; font-weight: 800; color: #eaf0fb; }
QPushButton { background: #202d42; color: #eaf0fb; border: 1px solid #30425e; border-radius: 9px; padding: 9px 14px; font-weight: 650; }
QPushButton:hover { background: #2a3b57; border-color: #5578a8; }
QPushButton:disabled { color: #627087; background: #182131; }
QPushButton#primary { background: #66d6c2; color: #06251f; border: none; font-weight: 800; padding: 11px 18px; }
QPushButton#primary:hover { background: #83e7d5; }
QPushButton#nav { text-align: left; background: transparent; border: none; padding: 11px 14px; color: #9eacc2; }
QPushButton#nav:checked, QPushButton#nav:hover { color: #ffffff; background: #1b2a40; border-radius: 9px; }
QListWidget { background: transparent; border: none; outline: none; }
QListWidget::item { background: #172235; border: 1px solid #253650; border-radius: 8px; padding: 10px; margin: 3px 0; }
QListWidget::item:selected { background: #213b4a; border: 1px solid #66d6c2; }
QTextEdit, QLineEdit, QComboBox { background: #0f1725; color: #dce6f5; border: 1px solid #2a3a53; border-radius: 9px; padding: 9px; selection-background-color: #3c8e86; }
QTextEdit { font-family: 'Cascadia Code', 'Consolas'; font-size: 9pt; }
QProgressBar { background: #1b293b; border: none; border-radius: 5px; height: 8px; text-align: center; }
QProgressBar::chunk { background: #66d6c2; border-radius: 5px; }
QCheckBox { color: #a9b7cb; spacing: 8px; }
QCheckBox::indicator { width: 16px; height: 16px; }
QStatusBar { color: #8190a7; background: #0d111b; border-top: 1px solid #222d41; }
QToolButton { background: transparent; color: #9fb0c8; border: none; padding: 6px; }
QToolButton:hover { color: white; background: #1d2b40; border-radius: 6px; }
"""

class ConverterWorker(QObject):
    finished = Signal(str, str)
    failed = Signal(str, str)
    def __init__(self, source: str):
        super().__init__(); self.source = source
    def run(self):
        try:
            from markitdown import MarkItDown
            converter = MarkItDown(enable_plugins=False)
            result = converter.convert_local(self.source)
            self.finished.emit(self.source, result.markdown or "")
        except Exception as e:
            self.failed.emit(self.source, f"{type(e).__name__}: {e}")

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
        root = QWidget(); self.setCentralWidget(root); outer = QHBoxLayout(root); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        side = QFrame(); side.setObjectName("sidebar"); side.setFixedWidth(235); sl = QVBoxLayout(side); sl.setContentsMargins(18,24,18,18); sl.setSpacing(10)
        brand = QLabel("inkwell."); brand.setObjectName("brand"); sl.addWidget(brand)
        tagline = QLabel("DOCUMENT INTELLIGENCE"); tagline.setObjectName("eyebrow"); sl.addWidget(tagline); sl.addSpacing(28)
        self.nav_convert = QPushButton("  ◈    Converter"); self.nav_convert.setObjectName("nav"); self.nav_convert.setCheckable(True); self.nav_convert.setChecked(True); sl.addWidget(self.nav_convert)
        self.nav_history = QPushButton("  ◷    Recent exports"); self.nav_history.setObjectName("nav"); self.nav_history.setCheckable(True); sl.addWidget(self.nav_history)
        sl.addStretch()
        credit = QLabel("POWERED BY\nMicrosoft MarkItDown\n\nIndependent community desktop interface\nMIT licensed engine"); credit.setObjectName("muted"); credit.setWordWrap(True); sl.addWidget(credit)
        outer.addWidget(side)

        main = QWidget(); ml = QVBoxLayout(main); ml.setContentsMargins(30,22,30,22); ml.setSpacing(18); outer.addWidget(main,1)
        top = QFrame(); top.setObjectName("topbar"); tl=QHBoxLayout(top); tl.setContentsMargins(0,0,0,13)
        self.breadcrumb=QLabel("WORKSPACE   /   CONVERTER"); self.breadcrumb.setObjectName("eyebrow"); tl.addWidget(self.breadcrumb); tl.addStretch()
        self.mode=QLabel("LOCAL-FIRST WORKFLOW"); self.mode.setObjectName("muted"); tl.addWidget(self.mode); ml.addWidget(top)

        hero_row=QHBoxLayout(); hero_col=QVBoxLayout(); hero=QLabel("Turn anything into\nAI-ready Markdown."); hero.setObjectName("hero"); hero_col.addWidget(hero)
        sub=QLabel("Bring documents, spreadsheets, slides and more into one clean, portable format."); sub.setObjectName("muted"); hero_col.addWidget(sub); hero_row.addLayout(hero_col); hero_row.addStretch()
        self.btn_add=QPushButton("＋  Add files"); self.btn_add.clicked.connect(self.pick_files); hero_row.addWidget(self.btn_add,0,Qt.AlignBottom); ml.addLayout(hero_row)

        stats=QHBoxLayout(); self.stat_files=self._stat_card("0","FILES IN QUEUE"); self.stat_done=self._stat_card("0","CONVERTED"); self.stat_size=self._stat_card(".md","OUTPUT FORMAT")
        stats.addWidget(self.stat_files); stats.addWidget(self.stat_done); stats.addWidget(self.stat_size); ml.addLayout(stats)

        drop=DropFrame(); drop.setObjectName("dropzone"); dl=QVBoxLayout(drop); dl.setContentsMargins(20,20,20,20); dl.setAlignment(Qt.AlignCenter)
        drop_icon=QLabel("⇧"); drop_icon.setAlignment(Qt.AlignCenter); drop_icon.setStyleSheet("font-size:32pt;color:#66d6c2;font-weight:700;")
        drop_title=QLabel("Drop files here to get started"); drop_title.setObjectName("section"); drop_title.setAlignment(Qt.AlignCenter)
        drop_hint=QLabel("Or browse your device. Batch conversion is supported."); drop_hint.setObjectName("muted"); drop_hint.setAlignment(Qt.AlignCenter)
        dl.addWidget(drop_icon); dl.addWidget(drop_title); dl.addWidget(drop_hint); drop.files_dropped.connect(self.add_files); ml.addWidget(drop)

        splitter=QSplitter(Qt.Horizontal); splitter.setChildrenCollapsible(False)
        left=QFrame(); left.setObjectName("panel"); ll=QVBoxLayout(left); ll.setContentsMargins(16,15,16,14)
        hdr=QHBoxLayout(); ltitle=QLabel("Conversion queue"); ltitle.setObjectName("section"); hdr.addWidget(ltitle); hdr.addStretch()
        self.btn_clear=QToolButton(); self.btn_clear.setText("Clear all"); self.btn_clear.clicked.connect(self.clear_queue); hdr.addWidget(self.btn_clear); ll.addLayout(hdr)
        self.queue=QListWidget(); self.queue.setSelectionMode(QAbstractItemView.SingleSelection); self.queue.currentItemChanged.connect(self.select_item); ll.addWidget(self.queue,1)
        bottom=QHBoxLayout(); self.progress=QProgressBar(); self.progress.setRange(0,100); self.progress.setValue(0); self.progress.setFixedWidth(110); self.progress.setTextVisible(False); bottom.addWidget(self.progress); self.progress_label=QLabel("Waiting"); self.progress_label.setObjectName("muted"); bottom.addWidget(self.progress_label); bottom.addStretch(); ll.addLayout(bottom)
        right=QFrame(); right.setObjectName("preview"); rl=QVBoxLayout(right); rl.setContentsMargins(16,15,16,14)
        rh=QHBoxLayout(); rtitle=QLabel("Markdown preview"); rtitle.setObjectName("section"); rh.addWidget(rtitle); rh.addStretch()
        self.btn_copy=QPushButton("Copy"); self.btn_copy.clicked.connect(self.copy_markdown); self.btn_save=QPushButton("Export .md"); self.btn_save.clicked.connect(self.export_current); rh.addWidget(self.btn_copy); rh.addWidget(self.btn_save); rl.addLayout(rh)
        self.preview=QTextEdit(); self.preview.setReadOnly(True); self.preview.setPlaceholderText("Your converted Markdown will appear here. Select a file from the queue to inspect its output."); rl.addWidget(self.preview,1)
        splitter.addWidget(left); splitter.addWidget(right); splitter.setSizes([400,650]); ml.addWidget(splitter,1)

        actions=QHBoxLayout(); self.keep_names=QCheckBox("Keep original file names"); self.keep_names.setChecked(True); self.keep_names.setToolTip("Export each output using the source file name with a .md extension.")
        self.btn_convert=QPushButton("Convert queue  →"); self.btn_convert.setObjectName("primary"); self.btn_convert.clicked.connect(self.convert_queue)
        actions.addWidget(self.keep_names); actions.addStretch(); actions.addWidget(self.btn_convert); ml.addLayout(actions)

        self.nav_convert.clicked.connect(lambda: self.switch_nav(False)); self.nav_history.clicked.connect(lambda: self.switch_nav(True))

    def _stat_card(self, value, label):
        f=QFrame(); f.setObjectName("panel"); l=QVBoxLayout(f); l.setContentsMargins(16,11,16,11); v=QLabel(value); v.setObjectName("stat"); t=QLabel(label); t.setObjectName("eyebrow"); l.addWidget(v); l.addWidget(t); f.value_label=v; return f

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
        self.files.clear(); self.queue.clear(); self.preview.clear(); self.current_path=None; self.progress.setValue(0); self.progress_label.setText("Waiting"); self._refresh_stats()

    def select_item(self, current, previous=None):
        if not current: return
        p=current.data(Qt.UserRole); self.current_path=p; data=self.files.get(p,{})
        if data.get('markdown') is not None: self.preview.setPlainText(data['markdown'])
        elif data.get('error'): self.preview.setPlainText("# Conversion failed\n\n"+data['error'])
        else: self.preview.setPlainText(f"# {Path(p).name}\n\nThis file is queued and ready to convert.")

    def convert_queue(self):
        pending=[p for p,d in self.files.items() if d['markdown'] is None and not d['error']]
        if not pending:
            QMessageBox.information(self,"Nothing to convert","Add files or clear failed items before converting."); return
        self.btn_convert.setEnabled(False); self.btn_add.setEnabled(False); self.progress.setRange(0,len(pending)); self.progress.setValue(0)
        self._convert_next(pending,0)

    def _convert_next(self, pending, idx):
        if idx>=len(pending):
            self.btn_convert.setEnabled(True); self.btn_add.setEnabled(True); self.progress.setRange(0,100); self.progress.setValue(100); self.progress_label.setText("Complete"); self._refresh_stats(); self.statusBar().showMessage("Queue processing finished."); return
        p=pending[idx]; self.progress_label.setText(f"Converting {idx+1} of {len(pending)}")
        self.thread=QThread(); self.worker=ConverterWorker(p); self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(lambda source, md, i=idx: self._on_success(source,md,pending,i))
        self.worker.failed.connect(lambda source, err, i=idx: self._on_failure(source,err,pending,i))
        self.worker.finished.connect(self.thread.quit); self.worker.failed.connect(self.thread.quit)
        self.thread.finished.connect(self.worker.deleteLater); self.thread.finished.connect(self.thread.deleteLater)
        self.thread.start()

    def _update_queue_item(self,p,status):
        for i in range(self.queue.count()):
            it=self.queue.item(i)
            if it.data(Qt.UserRole)==p:
                it.setText(f"{'✓' if status=='Converted' else '!' if status=='Failed' else '◻'}   {Path(p).name}\n      {self._human_size(self.files[p]['size'])}  ·  {status}"); break

    def _on_success(self,p,md,pending,idx):
        self.files[p]['markdown']=md; self._update_queue_item(p,"Converted"); self.progress.setValue(idx+1); self._refresh_stats()
        if self.current_path==p: self.preview.setPlainText(md)
        self._convert_next(pending,idx+1)

    def _on_failure(self,p,err,pending,idx):
        self.files[p]['error']=err; self._update_queue_item(p,"Failed"); self.progress.setValue(idx+1)
        if self.current_path==p: self.preview.setPlainText("# Conversion failed\n\n"+err)
        self._convert_next(pending,idx+1)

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