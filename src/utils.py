"""
Módulo de utilidades para CSV Cleaner
Funciones auxiliares y helpers
"""

import os
import sys
from typing import Any, Dict, List, Optional
from datetime import datetime
import json
import csv


def format_file_size(size_bytes: int) -> str:
    """Formatear tamaño de archivo en unidades legibles"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"


def print_colored(text: str, color: str, bold: bool = False, end: str = '\n'):
    """Imprimir texto coloreado en terminal"""
    colors = {
        'black': '30',
        'red': '31',
        'green': '32',
        'yellow': '33',
        'blue': '34',
        'magenta': '35',
        'cyan': '36',
        'white': '37',
        'reset': '0'
    }
    
    if color not in colors:
        color = 'reset'
    
    code = colors[color]
    if bold:
        code = '1;' + code
    
    print(f"\033[{code}m{text}\033[0m", end=end)


class ProgressBar:
    """Barra de progreso para operaciones largas"""
    
    def __init__(self, total: int, description: str = "Procesando"):
        self.total = total
        self.description = description
        self.current = 0
        self.width = 50
        self.start_time = datetime.now()
    
    def update(self, n: int = 1):
        """Actualizar progreso"""
        self.current += n
        self._display()
    
    def _display(self):
        """Mostrar barra de progreso"""
        progress = min(self.current / self.total, 1.0)
        bar_width = int(self.width * progress)
        bar = '█' * bar_width + '░' * (self.width - bar_width)
        
        elapsed = (datetime.now() - self.start_time).total_seconds()
        if progress > 0:
            estimated_total = elapsed / progress
            remaining = estimated_total - elapsed
            time_str = f"{int(elapsed)}s/{int(estimated_total)}s"
        else:
            time_str = "--:--/--:--"
        
        percent = progress * 100
        
        sys.stdout.write(
            f"\r{self.description}: [{bar}] {percent:5.1f}% "
            f"({self.current}/{self.total}) {time_str}"
        )
        sys.stdout.flush()
        
        if self.current >= self.total:
            print()
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        if self.current < self.total:
            self.update(self.total - self.current)


def export_report(data: Dict[str, Any], output_file: str, format: str = 'json'):
    """Exportar reporte en diferentes formatos"""
    try:
        if format == 'json':
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        
        elif format == 'csv':
            # Para reportes simples con estructura tabular
            with open(output_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                # Escribir encabezados y datos según estructura
                pass
        
        elif format == 'txt':
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(f"Reporte generado: {datetime.now()}\n")
                f.write("=" * 50 + "\n")
                # Escribir datos formateados
                pass
        
        return True
    except Exception as e:
        print_colored(f"❌ Error exportando reporte: {e}", "red")
        return False


def detect_delimiter(file_path: str, sample_size: int = 1024) -> str:
    """Detectar delimitador de archivo CSV"""
    delimiters = [',', ';', '\t', '|', ' ']
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            sample = f.read(sample_size)
        
        # Contar ocurrencias de cada delimitador
        counts = {}
        for delim in delimiters:
            counts[delim] = sample.count(delim)
        
        # Elegir el delimitador más común
        best_delim = max(counts, key=counts.get)
        
        # Si no hay delimitadores claros, usar coma por defecto
        if counts[best_delim] == 0:
            return ','
        
        return best_delim
    except:
        return ','  # Delimitador por defecto


def safe_filename(filename: str) -> str:
    """Convertir nombre de archivo a versión segura"""
    # Caracteres no permitidos en nombres de archivo
    illegal_chars = r'[<>:"/\\|?*]'
    import re
    safe = re.sub(illegal_chars, '_', filename)
    
    # Limitar longitud
    if len(safe) > 255:
        name, ext = os.path.splitext(safe)
        safe = name[:250 - len(ext)] + ext
    
    return safe


def ensure_directory(path: str) -> bool:
    """Asegurar que existe un directorio"""
    try:
        os.makedirs(path, exist_ok=True)
        return True
    except Exception as e:
        print_colored(f"❌ Error creando directorio {path}: {e}", "red")
        return False


def get_file_info(file_path: str) -> Dict[str, Any]:
    """Obtener información detallada de un archivo"""
    try:
        stat = os.stat(file_path)
        return {
            'path': file_path,
            'size': stat.st_size,
            'size_formatted': format_file_size(stat.st_size),
            'created': datetime.fromtimestamp(stat.st_ctime),
            'modified': datetime.fromtimestamp(stat.st_mtime),
            'is_file': os.path.isfile(file_path),
            'is_dir': os.path.isdir(file_path)
        }
    except Exception as e:
        return {
            'path': file_path,
            'error': str(e)
        }