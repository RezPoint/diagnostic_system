#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Конфигурация системы диагностики
"""

# Версия приложения
APP_VERSION = "1.0.0"
APP_NAME = "PC Diagnostic System"

# Пороговые значения
THRESHOLDS = {
    'cpu_temp_critical': 85,
    'cpu_temp_warning': 70,
    'gpu_temp_critical': 90,
    'gpu_temp_warning': 75,
    'memory_usage_critical': 90,
    'memory_usage_warning': 80,
    'disk_usage_critical': 95,
    'disk_usage_warning': 85
}

# Интервалы обновления (в миллисекундах)
UPDATE_INTERVALS = {
    'monitoring': 2000,  # 2 секунды для большей плавности
    'full_scan': 300000  # 5 минут
}

# Пути
PATHS = {
    'database': 'data/database.db',
    'reports': 'reports/',
    'logs': 'logs/'
}

# Настройки интерфейса
UI_SETTINGS = {
    'default_width': 1100,
    'default_height': 750,
    'font_family': 'Segoe UI',
    'font_size': 10
}
