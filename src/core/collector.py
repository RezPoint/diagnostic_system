#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Модуль сбора информации о системе
"""

import psutil
import platform
import socket
from datetime import datetime
import wmi
import pythoncom

class SystemCollector:
    """Класс для сбора информации о системе"""
    
    def __init__(self):
        self.system_info = {}
        # Инициализация WMI для Windows
        try:
            self.wmi_conn = wmi.WMI()
        except Exception:
            self.wmi_conn = None
            
        try:
            # Инициализация счётчиков psutil
            psutil.cpu_percent(interval=None)
        except:
            pass
    
    def get_cpu_info(self):
        """Получение информации о процессоре"""
        cpu_info = {
            'processor': platform.processor(),
            'cpu_count_physical': psutil.cpu_count(logical=False),
            'cpu_count_logical': psutil.cpu_count(logical=True),
            # Небольшой интервал гарантирует получение актуальной нагрузки без 0.0%
            'cpu_percent': psutil.cpu_percent(interval=0.1),
        }
        
        freq = psutil.cpu_freq()
        if freq:
            cpu_info['cpu_freq'] = freq._asdict()
            
        # Температура процессора часто недоступна без прав админа в Windows
        # Попробуем через WMI
        temp = None
        if self.wmi_conn:
            try:
                # MSFT_Sensor или Win32_TemperatureProbe (часто не поддерживается)
                # MSAcpi_ThermalZoneTemperature требует пространства имен root\wmi
                wmi_wmi = wmi.WMI(namespace="root\\wmi")
                zones = wmi_wmi.MSAcpi_ThermalZoneTemperature()
                if zones:
                    temp = (zones[0].CurrentTemperature / 10.0) - 273.15
            except Exception:
                pass
                
        # Fallback на psutil
        if temp is None:
            temp = self._get_cpu_temperature()
            
        cpu_info['cpu_temp'] = temp
        return cpu_info
    
    def get_memory_info(self):
        """Получение информации об оперативной памяти"""
        memory = psutil.virtual_memory()
        memory_info = {
            'total': memory.total,
            'available': memory.available,
            'used': memory.used,
            'percent': memory.percent,
            'free': memory.free
        }
        return memory_info
    
    def get_disk_info(self):
        """Получение информации о дисках"""
        disks = []
        for partition in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                disk_info = {
                    'device': partition.device,
                    'mountpoint': partition.mountpoint,
                    'fstype': partition.fstype,
                    'total': usage.total,
                    'used': usage.used,
                    'free': usage.free,
                    'percent': usage.percent
                }
                disks.append(disk_info)
            except PermissionError:
                continue
        return disks
    
    def get_gpu_info(self):
        """Получение информации о видеокарте"""
        gpu_info_list = []
        
        # Попытка напрямую через nvidia-smi (работает лучше старого GPUtil)
        try:
            import subprocess
            output = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=name,utilization.gpu,memory.total,memory.used,memory.free,temperature.gpu", "--format=csv,noheader,nounits"],
                encoding="utf-8",
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            for line in output.strip().split('\n'):
                parts = [p.strip() for p in line.split(',')]
                if len(parts) >= 6:
                    name, load, mem_tot, mem_used, mem_free, temp = parts
                    gpu_info_list.append({
                        'name': name,
                        'load': float(load) if load != '[Not Supported]' else 0.0,
                        'memory_total': float(mem_tot),
                        'memory_used': float(mem_used),
                        'memory_free': float(mem_free),
                        'temperature': float(temp) if temp != '[Not Supported]' else None
                    })
        except Exception:
            pass
            
        # Fallback to WMI if nvidia-smi fails (e.g. AMD, Intel, or not installed)
        if not gpu_info_list:
            try:
                pythoncom.CoInitialize()
                local_wmi = wmi.WMI()
                
                # Получаем базовую инфу об адаптерах
                for v in local_wmi.Win32_VideoController():
                    name = v.Name
                    ram = v.AdapterRAM
                    ram_mb = int(ram) / (1024**2) if ram else 0
                    
                    # Пытаемся получить использование памяти (это обычно работает быстро)
                    mem_used_mb = 0
                    gpu_load = 0.0
                    try:
                        # Суммарное использование по всем адаптерам (упрощенно)
                        mem_counters = local_wmi.query("SELECT DedicatedUsage, SharedUsage FROM Win32_PerfFormattedData_GPUPerformanceCounters_GPUAdapterMemory")
                        if mem_counters:
                            total_bytes = sum([int(m.DedicatedUsage) + int(m.SharedUsage) for m in mem_counters])
                            mem_used_mb = total_bytes / (1024**2)
                            
                        # Попытка №2 для нагрузки: только для текущего адаптера или суммарно
                        # Мы ищем максимальную нагрузку среди всех движков (3D, Video и т.д.)
                        load_counters = local_wmi.query("SELECT UtilizationPercentage FROM Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine WHERE UtilizationPercentage > 0")
                        if load_counters:
                            gpu_load = float(max([int(c.UtilizationPercentage) for c in load_counters] + [0]))
                    except:
                        pass

                    # Для интегрированных видеокарт Intel/AMD температура совпадает с CPU
                    temp = None
                    is_integrated = any(x in name for x in ["Intel", "AMD", "Graphics", "Basic Display"])
                    if is_integrated:
                        temp = self._get_cpu_temperature()

                    gpu_info_list.append({
                        'name': name,
                        'load': gpu_load,
                        'memory_total': ram_mb, 
                        'memory_used': mem_used_mb,
                        'memory_free': max(0, ram_mb - mem_used_mb),
                        'temperature': temp
                    })
            except Exception:
                pass
            finally:
                try:
                    pythoncom.CoUninitialize()
                except:
                    pass
                
        if not gpu_info_list:
            gpu_info_list.append({'error': 'GPU данные недоступны'})
            
        return gpu_info_list
    
    def get_network_info(self):
        """Получение информации о сети"""
        network_info = {
            'hostname': socket.gethostname(),
            'interfaces': {}
        }
        for iface, addrs in psutil.net_if_addrs().items():
            network_info['interfaces'][iface] = []
            for addr in addrs:
                network_info['interfaces'][iface].append({
                    'family': str(addr.family.name if hasattr(addr.family, 'name') else addr.family),
                    'address': addr.address,
                    'netmask': addr.netmask
                })
        return network_info
    
    def get_os_info(self):
        """Получение информации об ОС"""
        os_info = {
            'system': platform.system(),
            'release': platform.release(),
            'version': platform.version(),
            'machine': platform.machine(),
            'processor': platform.processor(),
            'python_version': platform.python_version()
        }
        return os_info
    
    def _get_cpu_temperature(self):
        """Получение температуры процессора"""
        # Попытка 1: через WMI Win32_PerfFormattedData_Counters_ThermalZoneInformation (не требует прав Админа)
        try:
            pythoncom.CoInitialize()
            local_wmi = wmi.WMI()
            zones = local_wmi.Win32_PerfFormattedData_Counters_ThermalZoneInformation()
            if zones:
                for zone in zones:
                    if hasattr(zone, 'Temperature'):
                        try:
                            temp_k = float(zone.Temperature)
                            if temp_k > 0:
                                # Температура возвращается в Кельвинах (например 337 -> ~64 C)
                                return temp_k - 273.15
                        except (ValueError, TypeError):
                            continue
        except Exception:
            pass
        finally:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass
                
        # Попытка 2: через psutil
        try:
            temps = psutil.sensors_temperatures()
            if temps:
                for name, entries in temps.items():
                    for entry in entries:
                        if 'cpu' in entry.label.lower() or 'core' in entry.label.lower():
                            return entry.current
            return None
        except Exception:
            return None
    
    def collect_all(self):
        """Сбор всей информации о системе"""
        self.system_info = {
            'timestamp': datetime.now().isoformat(),
            'os': self.get_os_info(),
            'cpu': self.get_cpu_info(),
            'memory': self.get_memory_info(),
            'disk': self.get_disk_info(),
            'gpu': self.get_gpu_info(),
            'network': self.get_network_info()
        }
        return self.system_info
