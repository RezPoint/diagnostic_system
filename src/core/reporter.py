#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Модуль генерации отчётов
"""
import os
import sys
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import logging

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from config import PATHS

class SystemReporter:
    """Класс для создания отчётов в PDF"""
    
    def __init__(self):
        self.reports_dir = PATHS['reports']
        if not os.path.exists(self.reports_dir):
            os.makedirs(self.reports_dir)
            
        # Настройка шрифта с поддержкой кириллицы
        self.font_name = 'Helvetica'
        font_path = "C:\\Windows\\Fonts\\arial.ttf"
        font_bold_path = "C:\\Windows\\Fonts\\arialbd.ttf"
        
        try:
            if os.path.exists(font_path):
                pdfmetrics.registerFont(TTFont('Arial', font_path))
                self.font_name = 'Arial'
            if os.path.exists(font_bold_path):
                pdfmetrics.registerFont(TTFont('Arial-Bold', font_bold_path))
                self.font_bold_name = 'Arial-Bold'
            else:
                self.font_bold_name = self.font_name
        except Exception as e:
            logging.error(f"Не удалось загрузить шрифт с поддержкой кириллицы: {str(e)}")
            self.font_bold_name = self.font_name
            
    def generate_pdf_report(self, system_info, analysis_results):
        """Генерация PDF отчёта"""
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = os.path.join(self.reports_dir, f"Diagnostic_Report_{timestamp}.pdf")
        
        c = canvas.Canvas(filename, pagesize=A4)
        width, height = A4
        y_pos = height - 50
        
        # Заголовок
        c.setFont(self.font_bold_name, 18)
        c.drawString(50, y_pos, "Отчёт о диагностике системы (PC Diagnostic System)")
        y_pos -= 30
        
        # Информация об ОС
        c.setFont(self.font_bold_name, 14)
        c.drawString(50, y_pos, "Информация об ОС:")
        y_pos -= 20
        c.setFont(self.font_name, 12)
        os_info = system_info.get('os', {})
        c.drawString(70, y_pos, f"ОС: {os_info.get('system')} {os_info.get('release')} ({os_info.get('version')})")
        y_pos -= 20
        c.drawString(70, y_pos, f"Архитектура: {os_info.get('machine')}")
        y_pos -= 30
        
        # Процессор
        c.setFont(self.font_bold_name, 14)
        c.drawString(50, y_pos, "Процессор (CPU):")
        y_pos -= 20
        c.setFont(self.font_name, 12)
        cpu = system_info.get('cpu', {})
        c.drawString(70, y_pos, f"Модель: {cpu.get('processor')}")
        y_pos -= 20
        c.drawString(70, y_pos, f"Ядра (Физ/Лог): {cpu.get('cpu_count_physical')} / {cpu.get('cpu_count_logical')}")
        y_pos -= 20
        c.drawString(70, y_pos, f"Загрузка: {cpu.get('cpu_percent', 0):.1f}%")
        y_pos -= 20
        temp = cpu.get('cpu_temp')
        temp_str = f"{temp:.1f}°C" if temp is not None else "Н/Д"
        c.drawString(70, y_pos, f"Температура: {temp_str}")
        y_pos -= 30
        
        # Оперативная память
        c.setFont(self.font_bold_name, 14)
        c.drawString(50, y_pos, "Оперативная память (RAM):")
        y_pos -= 20
        c.setFont(self.font_name, 12)
        mem = system_info.get('memory', {})
        total_gb = mem.get('total', 0) / (1024**3)
        used_gb = mem.get('used', 0) / (1024**3)
        c.drawString(70, y_pos, f"Использование: {used_gb:.1f} ГБ / {total_gb:.1f} ГБ ({mem.get('percent', 0):.1f}%)")
        y_pos -= 30
        
        # Диски
        c.setFont(self.font_bold_name, 14)
        c.drawString(50, y_pos, "Накопители (Диски):")
        y_pos -= 20
        c.setFont(self.font_name, 12)
        disks = system_info.get('disk', [])
        for disk in disks:
            if y_pos < 100:
                c.showPage()
                y_pos = height - 50
            total = disk.get('total', 0) / (1024**3)
            used = disk.get('used', 0) / (1024**3)
            free = disk.get('free', 0) / (1024**3)
            c.drawString(70, y_pos, f"Диск {disk.get('mountpoint')} ({disk.get('fstype')}): "
                                    f"Занято {used:.1f} ГБ из {total:.1f} ГБ ({disk.get('percent', 0):.1f}%)")
            y_pos -= 20
        y_pos -= 10
        
        # Результаты Анализа
        if y_pos < 200:
            c.showPage()
            y_pos = height - 50
            
        c.setFont(self.font_bold_name, 16)
        c.drawString(50, y_pos, "Результаты диагностики и рекомендации:")
        y_pos -= 30
        
        c.setFont(self.font_name, 12)
        problems = analysis_results.get('problems', [])
        if not problems:
            c.drawString(70, y_pos, "- Проблем не обнаружено. Система работает стабильно.")
            y_pos -= 20
        else:
            for p in problems:
                if y_pos < 100:
                    c.showPage()
                    y_pos = height - 50
                issue_text = f"[{p['severity'].upper()}] {p['component']}: {p['issue']}"
                rec_text = f"Рекомендация: {p['recommendation']}"
                
                if p['severity'] == 'critical':
                    c.setFillColorRGB(0.8, 0, 0)
                elif p['severity'] == 'warning':
                    c.setFillColorRGB(0.8, 0.4, 0)
                    
                c.drawString(70, y_pos, issue_text)
                c.setFillColorRGB(0, 0, 0)
                y_pos -= 15
                c.drawString(90, y_pos, rec_text)
                y_pos -= 25
                
        c.save()
        return filename
