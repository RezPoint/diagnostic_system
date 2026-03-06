#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Главное окно приложения"""

import sys
import os
import time

from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QPushButton, QTabWidget, QProgressBar,
                             QGroupBox, QGridLayout, QStatusBar, QMessageBox,
                             QScrollArea, QFrame, QSizePolicy, QTextEdit)
from PyQt5.QtCore import QTimer, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from src.core.collector import SystemCollector
from src.core.analyzer import SystemAnalyzer
from src.core.reporter import SystemReporter
from src.utils.logger import setup_logger
from config import UI_SETTINGS, UPDATE_INTERVALS

logger = setup_logger()

class DataCollectorThread(QThread):
    """Поток для асинхронного сбора данных без фризов UI"""
    data_collected = pyqtSignal(dict)
    
    def __init__(self):
        super().__init__()
        self.collector = SystemCollector()
        self.is_running = True
        
    def run(self):
        while self.is_running:
            try:
                system_info = self.collector.collect_all()
                self.data_collected.emit(system_info)
            except Exception as e:
                logger.error(f"Ошибка при сборе данных: {e}")
            time.sleep(UPDATE_INTERVALS['monitoring'] / 1000.0)
            
    def stop(self):
        self.is_running = False
        self.wait()

class MainWindow(QMainWindow):
    """Главное окно системы диагностики"""
    
    def __init__(self):
        super().__init__()
        self.analyzer = SystemAnalyzer()
        self.reporter = SystemReporter()
        self.system_info = {}
        
        self.init_ui()
        self.start_collector()
        
    def init_ui(self):
        """Инициализация интерфейса"""
        self.setWindowTitle(UI_SETTINGS.get('app_name', 'PC Diagnostic System Pro'))
        self.setGeometry(100, 100, UI_SETTINGS['default_width'], UI_SETTINGS['default_height'])
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)
        
        # Header Area
        header_layout = QHBoxLayout()
        title_label = QLabel("Мониторинг Системы")
        title_font = QFont(UI_SETTINGS['font_family'], 24, QFont.Bold)
        title_label.setFont(title_font)
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        self.btn_diagnose = QPushButton("Запустить диагностику")
        self.btn_diagnose.setMinimumHeight(40)
        self.btn_diagnose.setFont(QFont(UI_SETTINGS['font_family'], 11, QFont.Bold))
        self.btn_diagnose.clicked.connect(self.run_diagnosis)
        
        self.btn_report = QPushButton("Сформировать PDF отчёт")
        self.btn_report.setMinimumHeight(40)
        self.btn_report.setFont(QFont(UI_SETTINGS['font_family'], 11))
        self.btn_report.clicked.connect(self.generate_report)
        
        header_layout.addWidget(self.btn_diagnose)
        header_layout.addWidget(self.btn_report)
        main_layout.addLayout(header_layout)
        
        # Tabs
        self.tabs = QTabWidget()
        self.tabs.setFont(QFont(UI_SETTINGS['font_family'], 11))
        main_layout.addWidget(self.tabs)
        
        self.overview_tab = self.create_overview_tab()
        self.tabs.addTab(self.overview_tab, "Обзор")
        
        self.cpu_tab = self.create_detail_tab("CPU")
        self.tabs.addTab(self.cpu_tab, "Процессор")
        
        self.memory_tab = self.create_detail_tab("RAM")
        self.tabs.addTab(self.memory_tab, "Память")
        
        self.disk_tab = self.create_detail_tab("Disk")
        self.tabs.addTab(self.disk_tab, "Диски")
        
        self.gpu_tab = self.create_detail_tab("GPU")
        self.tabs.addTab(self.gpu_tab, "Видеокарта")
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Сбор инициализационных данных...")
        
    def create_card(self, title):
        """Создание карточки для отображения данных"""
        group_box = QGroupBox(title)
        font = QFont(UI_SETTINGS['font_family'], 12, QFont.Bold)
        group_box.setFont(font)
        group_box.setStyleSheet("""
            QGroupBox {
                border: 2px solid #3d414d;
                border-radius: 8px;
                margin-top: 1.5ex;
                padding-top: 15px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 5px;
            }
        """)
        return group_box

    def create_overview_tab(self):
        """Создание вкладки обзора с карточками компонентов"""
        widget = QWidget()
        layout = QGridLayout(widget)
        layout.setSpacing(15)
        
        font_regular = QFont(UI_SETTINGS['font_family'], 11)
        font_large = QFont(UI_SETTINGS['font_family'], 18, QFont.Bold)
        
        # 1. Секция CPU
        cpu_group = self.create_card("Процессор (CPU)")
        cpu_layout = QVBoxLayout(cpu_group)
        
        self.cpu_model_lbl = QLabel("Модель: Загрузка...")
        self.cpu_model_lbl.setFont(font_regular)
        self.cpu_model_lbl.setWordWrap(True)
        cpu_layout.addWidget(self.cpu_model_lbl)
        
        cpu_metrics_layout = QHBoxLayout()
        self.cpu_temp_lbl = QLabel("Н/Д °C")
        self.cpu_temp_lbl.setFont(font_large)
        cpu_metrics_layout.addWidget(QLabel("Температура:"), 0, Qt.AlignLeft)
        cpu_metrics_layout.addWidget(self.cpu_temp_lbl, 1, Qt.AlignLeft)
        cpu_layout.addLayout(cpu_metrics_layout)
        
        self.cpu_prog_lbl = QLabel("Загрузка: 0%")
        self.cpu_prog_lbl.setFont(font_regular)
        cpu_layout.addWidget(self.cpu_prog_lbl)
        
        self.cpu_progress = QProgressBar()
        self.cpu_progress.setFixedHeight(20)
        self.cpu_progress.setTextVisible(False)
        cpu_layout.addWidget(self.cpu_progress)
        
        cpu_layout.addStretch()
        layout.addWidget(cpu_group, 0, 0)
        
        # 2. Секция RAM
        ram_group = self.create_card("Оперативная Память (RAM)")
        ram_layout = QVBoxLayout(ram_group)
        
        self.ram_usage_lbl = QLabel("Использование: Загрузка...")
        self.ram_usage_lbl.setFont(font_regular)
        ram_layout.addWidget(self.ram_usage_lbl)
        
        self.ram_total_lbl = QLabel("Всего: Загрузка...")
        self.ram_total_lbl.setFont(font_regular)
        ram_layout.addWidget(self.ram_total_lbl)
        
        ram_layout.addSpacing(10)
        self.ram_prog_lbl = QLabel("Загрузка: 0%")
        self.ram_prog_lbl.setFont(font_regular)
        ram_layout.addWidget(self.ram_prog_lbl)
        
        self.ram_progress = QProgressBar()
        self.ram_progress.setFixedHeight(20)
        self.ram_progress.setTextVisible(False)
        ram_layout.addWidget(self.ram_progress)
        
        ram_layout.addStretch()
        layout.addWidget(ram_group, 0, 1)
        
        # 3. Секция GPU
        gpu_group = self.create_card("Видеокарта (GPU)")
        gpu_layout = QVBoxLayout(gpu_group)
        
        self.gpu_model_lbl = QLabel("Загрузка...")
        self.gpu_model_lbl.setFont(font_regular)
        self.gpu_model_lbl.setWordWrap(True)
        gpu_layout.addWidget(self.gpu_model_lbl)
        
        gpu_metrics_layout = QHBoxLayout()
        self.gpu_temp_lbl = QLabel("Н/Д °C")
        self.gpu_temp_lbl.setFont(font_large)
        gpu_metrics_layout.addWidget(QLabel("Температура:"), 0, Qt.AlignLeft)
        gpu_metrics_layout.addWidget(self.gpu_temp_lbl, 1, Qt.AlignLeft)
        gpu_layout.addLayout(gpu_metrics_layout)
        
        self.gpu_prog_lbl = QLabel("Загрузка: 0%")
        self.gpu_prog_lbl.setFont(font_regular)
        gpu_layout.addWidget(self.gpu_prog_lbl)
        
        self.gpu_progress = QProgressBar()
        self.gpu_progress.setFixedHeight(20)
        self.gpu_progress.setTextVisible(False)
        gpu_layout.addWidget(self.gpu_progress)
        
        gpu_layout.addStretch()
        layout.addWidget(gpu_group, 1, 0)
        
        # 4. Секция Дисков
        disk_group = self.create_card("Накопители")
        disk_layout = QVBoxLayout(disk_group)
        
        self.disk_info_text = QTextEdit()
        self.disk_info_text.setReadOnly(True)
        self.disk_info_text.setFont(QFont(UI_SETTINGS['font_family'], 10))
        self.disk_info_text.setStyleSheet("border: none; background-color: transparent;")
        disk_layout.addWidget(self.disk_info_text)
        
        layout.addWidget(disk_group, 1, 1)
        
        return widget
        
    def create_detail_tab(self, comp_type):
        """Создание вкладок с детальной инфой"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setFont(QFont('Consolas', 11))
        layout.addWidget(text_edit)
        # Сохраним ссылки на текстовые поля для обновления
        setattr(self, f"{comp_type.lower()}_detail_text", text_edit)
        return widget

    def start_collector(self):
        """Запуск потока сбора данных"""
        self.thread = DataCollectorThread()
        self.thread.data_collected.connect(self.update_ui)
        self.thread.start()

    def update_ui(self, system_info):
        """Обновление интерфейса новыми данными"""
        self.system_info = system_info
        
        if self.status_bar.currentMessage() == "Сбор инициализационных данных...":
            self.status_bar.showMessage("Мониторинг активен", 3000)
            
        # --- CPU ---
        cpu = system_info.get('cpu', {})
        self.cpu_model_lbl.setText(f"Модель: {cpu.get('processor', 'Н/Д')}")
        cpu_pct = cpu.get('cpu_percent', 0)
        self.cpu_prog_lbl.setText(f"Загрузка: {cpu_pct:.1f}%")
        self.cpu_progress.setValue(int(cpu_pct))
        
        self._update_progress_color(self.cpu_progress, cpu_pct)
        
        temp = cpu.get('cpu_temp')
        if temp is not None:
            self.cpu_temp_lbl.setText(f"{temp:.1f} °C")
            if temp > 80:
                self.cpu_temp_lbl.setStyleSheet("color: #ff4c4c;")
            elif temp > 65:
                self.cpu_temp_lbl.setStyleSheet("color: #ffa64c;")
            else:
                self.cpu_temp_lbl.setStyleSheet("color: #4cd964;")
        
        # --- RAM ---
        mem = system_info.get('memory', {})
        total_gb = mem.get('total', 0) / (1024**3)
        used_gb = mem.get('used', 0) / (1024**3)
        mem_pct = mem.get('percent', 0)
        
        self.ram_total_lbl.setText(f"Всего: {total_gb:.1f} ГБ")
        self.ram_usage_lbl.setText(f"Использование: {used_gb:.1f} ГБ")
        self.ram_prog_lbl.setText(f"Загрузка: {mem_pct:.1f}%")
        self.ram_progress.setValue(int(mem_pct))
        self._update_progress_color(self.ram_progress, mem_pct)
        
        # --- GPU ---
        gpus = system_info.get('gpu', [])
        if gpus and 'error' not in gpus[0]:
            gpu = gpus[0]
            self.gpu_model_lbl.setText(f"Модель: {gpu.get('name', 'Н/Д')}")
            gpu_pct = gpu.get('load', 0)
            self.gpu_prog_lbl.setText(f"Загрузка: {gpu_pct:.1f}%")
            self.gpu_progress.setValue(int(gpu_pct))
            self._update_progress_color(self.gpu_progress, gpu_pct)
            
            temp = gpu.get('temperature')
            if temp:
                self.gpu_temp_lbl.setText(f"{temp:.1f} °C")
                if temp > 85:
                    self.gpu_temp_lbl.setStyleSheet("color: #ff4c4c;")
                elif temp > 70:
                    self.gpu_temp_lbl.setStyleSheet("color: #ffa64c;")
                else:
                    self.gpu_temp_lbl.setStyleSheet("color: #4cd964;")
            else:
                self.gpu_temp_lbl.setText("Н/Д °C")
                self.gpu_temp_lbl.setStyleSheet("")
        else:
            self.gpu_model_lbl.setText("Состояние GPU недоступно")
            self.gpu_progress.setValue(0)
            self.gpu_temp_lbl.setText("Н/Д")
            self.gpu_temp_lbl.setStyleSheet("")
            
        # --- Disks ---
        disks = system_info.get('disk', [])
        disk_str = ""
        for d in disks:
            tot = d.get('total',0)/(1024**3)
            used = d.get('used',0)/(1024**3)
            pct = d.get('percent',0)
            color = "#ff4c4c" if pct > 90 else ("#ffa64c" if pct > 75 else "#4cd964")
            disk_str += f"<b style='color:#aeb6bf;'>Диск {d.get('mountpoint')}</b> ({d.get('fstype')})<br>"
            disk_str += f"Использовано: {used:.1f} ГБ из {tot:.1f} ГБ (<b style='color:{color};'>{pct:.1f}%</b>)<br><br>"
        self.disk_info_text.setHtml(disk_str)
        
        # Update details tab (simple raw dumps for now)
        if hasattr(self, 'cpu_detail_text'):
            self.cpu_detail_text.setText(self._format_dict(cpu))
        if hasattr(self, 'ram_detail_text'):
            self.ram_detail_text.setText(self._format_dict(mem))
        if hasattr(self, 'disk_detail_text'):
            self.disk_detail_text.setText("\n\n".join([self._format_dict(d) for d in disks]))
        if hasattr(self, 'gpu_detail_text'):
            self.gpu_detail_text.setText("\n\n".join([self._format_dict(g) for g in gpus]))
            
    def _format_dict(self, d, indent=0):
        res = ""
        for k, v in d.items():
            if isinstance(v, dict):
                res += "  " * indent + f"{k}:\n" + self._format_dict(v, indent+1)
            else:
                res += "  " * indent + f"{k}: {v}\n"
        return res

    def _update_progress_color(self, bar, percent):
        """Цветовая индикация прогрессбара"""
        if percent > 85:
            color = "#ff4c4c" # Red
        elif percent > 70:
            color = "#ffa64c" # Orange
        else:
            color = "#3498db" # Blue
            
        bar.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid #3d414d;
                border-radius: 4px;
                background-color: #1e1e1e;
            }}
            QProgressBar::chunk {{
                background-color: {color};
                border-radius: 3px;
            }}
        """)

    def run_diagnosis(self):
        """Запуск диагностики"""
        if not self.system_info:
            QMessageBox.warning(self, "Ошибка", "Данные системы еще не собраны.")
            return
            
        self.status_bar.showMessage("Выполняется анализ...", 2000)
        results = self.analyzer.analyze_all(self.system_info)
        
        # Display Result
        if results['status'] == 'ok':
            QMessageBox.information(self, "Диагностика завершена", "Проблем не обнаружено. Система работает стабильно.")
        else:
            msg = QMessageBox(self)
            msg.setWindowTitle("Результаты Диагностики")
            msg.setIcon(QMessageBox.Warning if results['status'] == 'warning' else QMessageBox.Critical)
            msg.setText(f"Обнаружено потенциальных проблем: {len(results['problems'])}")
            
            det = ""
            for p in results['problems']:
                det += f"[{p['severity'].upper()}] {p['component']}:\n{p['issue']}\nРекомендация: {p['recommendation']}\n\n"
            msg.setDetailedText(det)
            msg.exec_()
            
    def generate_report(self):
        """Генерация PDF отчёта"""
        if not self.system_info:
            QMessageBox.warning(self, "Ошибка", "Данные системы еще не собраны.")
            return
            
        self.status_bar.showMessage("Создание отчёта...", 2000)
        try:
            results = self.analyzer.analyze_all(self.system_info)
            filepath = self.reporter.generate_pdf_report(self.system_info, results)
            
            reply = QMessageBox.question(self, "Отчёт создан", 
                                       f"PDF отчёт успешно сохранен:\n{filepath}\n\nОткрыть папку с отчётом?",
                                       QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                os.startfile(os.path.dirname(filepath))
        except Exception as e:
            logger.error(f"Ошибка при создании отчета: {e}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось создать PDF отчёт:\n{str(e)}")

    def closeEvent(self, event):
        """Корректное закрытие"""
        if hasattr(self, 'thread'):
            self.thread.stop()
        event.accept()
