#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Модуль анализа проблем системы
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from config import THRESHOLDS

class SystemAnalyzer:
    """Класс для анализа проблем системы"""
    
    def __init__(self):
        self.problems = []
        self.recommendations = []
    
    def analyze_cpu(self, cpu_info):
        """Анализ процессора"""
        problems = []
        
        # Проверка температуры
        temp = cpu_info.get('cpu_temp')
        if temp is not None:
            if temp >= THRESHOLDS['cpu_temp_critical']:
                problems.append({
                    'component': 'Процессор',
                    'issue': f'Критическая температура: {temp:.1f}°C',
                    'severity': 'critical',
                    'recommendation': 'Немедленно проверьте систему охлаждения. '
                                      'Очистите от пыли, замените термопасту.'
                })
            elif temp >= THRESHOLDS['cpu_temp_warning']:
                problems.append({
                    'component': 'Процессор',
                    'issue': f'Повышенная температура: {temp:.1f}°C',
                    'severity': 'warning',
                    'recommendation': 'Рекомендуется проверить систему охлаждения.'
                })
        
        # Проверка загрузки
        cpu_percent = cpu_info.get('cpu_percent', 0)
        if cpu_percent >= 90:
            problems.append({
                'component': 'Процессор',
                'issue': f'Высокая загрузка: {cpu_percent:.1f}%',
                'severity': 'warning',
                'recommendation': 'Проверьте запущенные процессы. '
                                  'Возможно наличие ресурсоемкого или вредоносного ПО.'
            })
        
        return problems
    
    def analyze_memory(self, memory_info):
        """Анализ оперативной памяти"""
        problems = []
        
        usage = memory_info.get('percent', 0)
        if usage >= THRESHOLDS['memory_usage_critical']:
            problems.append({
                'component': 'Оперативная память',
                'issue': f'Критическое использование: {usage:.1f}%',
                'severity': 'critical',
                'recommendation': 'Закройте ненужные программы. '
                                  'Рассмотрите увеличение объёма RAM.'
            })
        elif usage >= THRESHOLDS['memory_usage_warning']:
            problems.append({
                'component': 'Оперативная память',
                'issue': f'Высокое использование: {usage:.1f}%',
                'severity': 'warning',
                'recommendation': 'Проверьте запущенные приложения.'
            })
        
        return problems
    
    def analyze_disk(self, disk_info):
        """Анализ дисков"""
        problems = []
        
        for disk in disk_info:
            usage = disk.get('percent', 0)
            if usage >= THRESHOLDS['disk_usage_critical']:
                problems.append({
                    'component': f"Диск {disk.get('mountpoint', 'Unknown')}",
                    'issue': f'Критическое заполнение: {usage:.1f}%',
                    'severity': 'critical',
                    'recommendation': 'Срочно освободите место на диске. Удалите временные файлы.'
                })
            elif usage >= THRESHOLDS['disk_usage_warning']:
                problems.append({
                    'component': f"Диск {disk.get('mountpoint', 'Unknown')}",
                    'issue': f'Высокое заполнение: {usage:.1f}%',
                    'severity': 'warning',
                    'recommendation': 'Рекомендуется очистить диск.'
                })
        
        return problems
    
    def analyze_gpu(self, gpu_info):
        """Анализ видеокарты"""
        problems = []
        
        for gpu in gpu_info:
            if 'error' in gpu:
                continue
            
            temp = gpu.get('temperature')
            if temp:
                if temp >= THRESHOLDS['gpu_temp_critical']:
                    problems.append({
                        'component': f"Видеокарта {gpu.get('name', 'Unknown')}",
                        'issue': f'Критическая температура: {temp}°C',
                        'severity': 'critical',
                        'recommendation': 'Проверьте систему охлаждения видеокарты.'
                    })
                elif temp >= THRESHOLDS['gpu_temp_warning']:
                    problems.append({
                        'component': f"Видеокарта {gpu.get('name', 'Unknown')}",
                        'issue': f'Повышенная температура: {temp}°C',
                        'severity': 'warning',
                        'recommendation': 'Мониторьте температуру при нагрузке.'
                    })
        
        return problems
    
    def analyze_all(self, system_info):
        """Полный анализ системы"""
        self.problems = []
        self.recommendations = []
        
        if 'cpu' in system_info:
            self.problems.extend(self.analyze_cpu(system_info['cpu']))
        
        if 'memory' in system_info:
            self.problems.extend(self.analyze_memory(system_info['memory']))
        
        if 'disk' in system_info:
            self.problems.extend(self.analyze_disk(system_info['disk']))
        
        if 'gpu' in system_info:
            self.problems.extend(self.analyze_gpu(system_info['gpu']))
        
        self._generate_recommendations()
        
        # Определяем общий статус
        status = 'ok'
        if any(p['severity'] == 'critical' for p in self.problems):
            status = 'critical'
        elif self.problems:
            status = 'warning'
            
        return {
            'problems': self.problems,
            'recommendations': self.recommendations,
            'status': status
        }
    
    def _generate_recommendations(self):
        """Генерация общих рекомендаций"""
        if not self.problems:
            self.recommendations.append(
                'Система работает в стабильном режиме. '
                'Рекомендуется проводить периодическую диагностику.'
            )
        else:
            critical_count = sum(1 for p in self.problems if p['severity'] == 'critical')
            if critical_count > 0:
                self.recommendations.append(
                    f'ВНИМАНИЕ: Обнаружено {critical_count} критических проблем(ы)! '
                    'Требуется немедленное вмешательство для предотвращения сбоя оборудования.'
                )
            self.recommendations.append('Пожалуйста, ознакомьтесь с деталями ниже и выполните предложенные действия.')
