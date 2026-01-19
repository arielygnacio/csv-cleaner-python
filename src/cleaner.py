#!/usr/bin/env python3
"""
CSV Cleaner - Herramienta profesional de limpieza de datos
Automatiza la limpieza de archivos CSV con múltiples opciones
"""

import argparse
import sys
import os
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import json

# Importar módulos internos
from src.processors import DataCleaner
from src.validators import DataValidator
from src.utils import (
    format_file_size,
    print_colored,
    ProgressBar,
    export_report
)


class CSVCleanerCLI:
    """Interfaz de línea de comandos para CSV Cleaner"""
    
    def __init__(self):
        self.cleaner = DataCleaner()
        self.validator = DataValidator()
        self.stats = {}
        
    def parse_arguments(self) -> argparse.Namespace:
        """Configurar y parsear argumentos de línea de comandos"""
        parser = argparse.ArgumentParser(
            description='📊 CSV Cleaner - Herramienta profesional de limpieza de datos',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Ejemplos de uso:
  python cleaner.py data.csv                           # Limpiar y mostrar resumen
  python cleaner.py data.csv -o cleaned.csv           # Guardar resultado
  python cleaner.py data.csv --remove-duplicates      # Eliminar duplicados
  python cleaner.py *.csv -o cleaned/ --batch         # Procesar múltiples archivos
  python cleaner.py data.csv --fill-strategy mean     # Rellenar nulos con media
            """
        )
        
        # Argumentos principales
        parser.add_argument(
            'input_files',
            nargs='+',
            help='Archivo(s) CSV de entrada (puede usar wildcards: *.csv)'
        )
        
        parser.add_argument(
            '-o', '--output',
            help='Archivo de salida o directorio para modo batch'
        )
        
        parser.add_argument(
            '-b', '--batch',
            action='store_true',
            help='Modo batch para procesar múltiples archivos'
        )
        
        # Opciones de limpieza
        cleaning_group = parser.add_argument_group('Opciones de limpieza')
        
        cleaning_group.add_argument(
            '--remove-duplicates',
            action='store_true',
            help='Eliminar filas duplicadas'
        )
        
        cleaning_group.add_argument(
            '--remove-empty',
            action='store_true',
            help='Eliminar filas completamente vacías'
        )
        
        cleaning_group.add_argument(
            '--fill-missing',
            choices=['none', 'mean', 'median', 'mode', 'zero', 'forward', 'backward'],
            default='none',
            help='Estrategia para rellenar valores faltantes'
        )
        
        cleaning_group.add_argument(
            '--standardize-dates',
            action='store_true',
            help='Estandarizar formatos de fecha'
        )
        
        cleaning_group.add_argument(
            '--fix-encoding',
            action='store_true',
            help='Corregir problemas de encoding (UTF-8)'
        )
        
        cleaning_group.add_argument(
            '--trim-strings',
            action='store_true',
            help='Eliminar espacios en blanco al inicio/fin de strings'
        )
        
        cleaning_group.add_argument(
            '--lowercase-columns',
            action='store_true',
            help='Convertir nombres de columnas a minúsculas'
        )
        
        # Opciones de filtrado
        filter_group = parser.add_argument_group('Opciones de filtrado')
        
        filter_group.add_argument(
            '--min-rows',
            type=int,
            help='Mínimo número de filas requerido'
        )
        
        filter_group.add_argument(
            '--max-rows',
            type=int,
            help='Máximo número de filas permitido'
        )
        
        filter_group.add_argument(
            '--required-columns',
            nargs='+',
            help='Columnas requeridas (separadas por espacios)'
        )
        
        # Opciones de salida
        output_group = parser.add_argument_group('Opciones de salida')
        
        output_group.add_argument(
            '--format',
            choices=['csv', 'excel', 'json', 'parquet'],
            default='csv',
            help='Formato de archivo de salida'
        )
        
        output_group.add_argument(
            '--report',
            action='store_true',
            help='Generar reporte detallado de limpieza'
        )
        
        output_group.add_argument(
            '--verbose', '-v',
            action='count',
            default=0,
            help='Nivel de verbosidad (puede usarse múltiples veces: -vv)'
        )
        
        output_group.add_argument(
            '--quiet', '-q',
            action='store_true',
            help='Modo silencioso (solo errores)'
        )
        
        # Opciones avanzadas
        advanced_group = parser.add_argument_group('Opciones avanzadas')
        
        advanced_group.add_argument(
            '--encoding',
            default='utf-8',
            help='Encoding del archivo de entrada (default: utf-8)'
        )
        
        advanced_group.add_argument(
            '--delimiter',
            default=',',
            help='Delimitador del CSV (default: ,)'
        )
        
        advanced_group.add_argument(
            '--config',
            help='Archivo de configuración JSON'
        )
        
        return parser.parse_args()
    
    def load_config(self, config_file: str) -> Dict:
        """Cargar configuración desde archivo JSON"""
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print_colored(f"❌ Error cargando configuración: {e}", "red")
            return {}
    
    def validate_input_file(self, file_path: str) -> Tuple[bool, str]:
        """Validar archivo de entrada"""
        path = Path(file_path)
        
        if not path.exists():
            return False, f"Archivo no encontrado: {file_path}"
        
        if not path.is_file():
            return False, f"No es un archivo: {file_path}"
        
        if path.suffix.lower() not in ['.csv', '.tsv', '.txt']:
            return False, f"Extensión no soportada: {path.suffix}"
        
        if path.stat().st_size == 0:
            return False, f"Archivo vacío: {file_path}"
        
        return True, "OK"
    
    def process_single_file(self, input_file: str, args: argparse.Namespace, 
                          output_path: Optional[str] = None) -> bool:
        """Procesar un solo archivo CSV"""
        try:
            # Validar archivo
            is_valid, message = self.validate_input_file(input_file)
            if not is_valid:
                print_colored(f"❌ {message}", "red")
                return False
            
            if args.verbose >= 1:
                print_colored(f"📁 Procesando: {input_file}", "cyan")
            
            # Cargar datos
            df = pd.read_csv(
                input_file,
                encoding=args.encoding,
                delimiter=args.delimiter,
                on_bad_lines='warn' if args.verbose >= 2 else 'skip'
            )
            
            original_rows = len(df)
            original_columns = len(df.columns)
            original_size = os.path.getsize(input_file)
            
            if args.verbose >= 2:
                print_colored(f"   📊 Cargado: {original_rows} filas × {original_columns} columnas", "blue")
            
            # Aplicar transformaciones
            transformations = []
            
            # 1. Limpieza básica
            df = self.cleaner.clean_column_names(df, args.lowercase_columns)
            if args.trim_strings:
                df = self.cleaner.trim_strings(df)
                transformations.append("Trim strings")
            
            if args.fix_encoding:
                df = self.cleaner.fix_encoding(df)
                transformations.append("Fix encoding")
            
            # 2. Manejo de duplicados
            if args.remove_duplicates:
                duplicates_removed = self.cleaner.remove_duplicates(df)
                df = duplicates_removed['df']
                if duplicates_removed['count'] > 0:
                    transformations.append(f"Remove {duplicates_removed['count']} duplicates")
            
            # 3. Manejo de valores nulos
            if args.fill_missing != 'none':
                filled = self.cleaner.fill_missing_values(df, args.fill_missing)
                df = filled['df']
                if filled['count'] > 0:
                    transformations.append(f"Fill {filled['count']} missing values")
            
            if args.remove_empty:
                empty_removed = self.cleaner.remove_empty_rows(df)
                df = empty_removed['df']
                if empty_removed['count'] > 0:
                    transformations.append(f"Remove {empty_removed['count']} empty rows")
            
            # 4. Estandarización de fechas
            if args.standardize_dates:
                date_cols = self.cleaner.standardize_dates(df)
                if date_cols:
                    transformations.append(f"Standardize dates in {len(date_cols)} columns")
            
            # 5. Validaciones
            validation_results = self.validator.validate_dataframe(df)
            
            # Determinar archivo de salida
            if output_path:
                output_file = output_path
            elif args.output:
                if args.batch:
                    # En modo batch, crear nombre basado en input
                    input_name = Path(input_file).stem
                    output_file = Path(args.output) / f"{input_name}_cleaned.{args.format}"
                else:
                    output_file = args.output
            else:
                # Si no hay output, usar nombre derivado del input
                input_path = Path(input_file)
                output_file = input_path.parent / f"{input_path.stem}_cleaned.{args.format}"
            
            # Asegurar que el directorio de salida exista
            output_path_obj = Path(output_file)
            output_path_obj.parent.mkdir(parents=True, exist_ok=True)
            
            # Guardar archivo limpio
            if args.format == 'csv':
                df.to_csv(output_file, index=False, encoding='utf-8')
            elif args.format == 'excel':
                df.to_excel(output_file, index=False)
            elif args.format == 'json':
                df.to_json(output_file, orient='records', indent=2)
            elif args.format == 'parquet':
                df.to_parquet(output_file, index=False)
            
            # Calcular estadísticas
            cleaned_rows = len(df)
            cleaned_columns = len(df.columns)
            cleaned_size = os.path.getsize(output_file)
            
            # Mostrar resumen
            self.print_cleaning_summary(
                input_file=input_file,
                output_file=output_file,
                original_stats={
                    'rows': original_rows,
                    'columns': original_columns,
                    'size': original_size
                },
                cleaned_stats={
                    'rows': cleaned_rows,
                    'columns': cleaned_columns,
                    'size': cleaned_size
                },
                transformations=transformations,
                validation=validation_results,
                verbose=args.verbose
            )
            
            # Generar reporte si se solicita
            if args.report:
                report_file = Path(output_file).with_suffix('.report.json')
                self.generate_report(
                    input_file=input_file,
                    output_file=output_file,
                    original_stats={
                        'rows': original_rows,
                        'columns': original_columns,
                        'size': original_size
                    },
                    cleaned_stats={
                        'rows': cleaned_rows,
                        'columns': cleaned_columns,
                        'size': cleaned_size
                    },
                    transformations=transformations,
                    validation=validation_results,
                    report_file=report_file
                )
            
            return True
            
        except Exception as e:
            print_colored(f"❌ Error procesando {input_file}: {str(e)}", "red")
            if args.verbose >= 2:
                import traceback
                traceback.print_exc()
            return False
    
    def process_batch(self, input_files: List[str], args: argparse.Namespace) -> bool:
        """Procesar múltiples archivos en modo batch"""
        success_count = 0
        total_count = len(input_files)
        
        print_colored(f"🚀 Iniciando procesamiento batch de {total_count} archivos", "green")
        
        for i, input_file in enumerate(input_files, 1):
            print_colored(f"\n[{i}/{total_count}]", "yellow", end=" ")
            
            success = self.process_single_file(
                input_file=input_file,
                args=args,
                output_path=args.output
            )
            
            if success:
                success_count += 1
        
        # Resumen del batch
        print_colored(f"\n{'='*50}", "cyan")
        print_colored("📋 RESUMEN DEL PROCESAMIENTO BATCH", "cyan", bold=True)
        print_colored(f"{'='*50}", "cyan")
        print_colored(f"✅ Procesados exitosamente: {success_count}/{total_count}", 
                     "green" if success_count == total_count else "yellow")
        
        if success_count < total_count:
            print_colored(f"❌ Fallados: {total_count - success_count}", "red")
        
        return success_count > 0
    
    def print_cleaning_summary(self, input_file: str, output_file: str, 
                             original_stats: Dict, cleaned_stats: Dict,
                             transformations: List[str], validation: Dict,
                             verbose: int = 0):
        """Mostrar resumen de la limpieza"""
        print_colored("\n" + "="*60, "green")
        print_colored("📊 RESUMEN DE LIMPIEZA", "green", bold=True)
        print_colored("="*60, "green")
        
        # Estadísticas básicas
        print_colored(f"📁 Archivo de entrada:  {Path(input_file).name}", "cyan")
        print_colored(f"💾 Archivo de salida:   {Path(output_file).name}", "cyan")
        print_colored(f"📦 Formato de salida:   {Path(output_file).suffix[1:].upper()}", "cyan")
        
        print_colored("\n📈 ESTADÍSTICAS:", "yellow", bold=True)
        print(f"  Filas:      {original_stats['rows']:>6} → {cleaned_stats['rows']:>6} "
              f"({self._get_change_str(original_stats['rows'], cleaned_stats['rows'])})")
        print(f"  Columnas:   {original_stats['columns']:>6} → {cleaned_stats['columns']:>6}")
        print(f"  Tamaño:     {format_file_size(original_stats['size']):>6} → "
              f"{format_file_size(cleaned_stats['size']):>6}")
        
        # Transformaciones aplicadas
        if transformations:
            print_colored("\n🔧 TRANSFORMACIONES APLICADAS:", "yellow", bold=True)
            for transform in transformations:
                print(f"  ✓ {transform}")
        
        # Resultados de validación
        if validation.get('issues'):
            print_colored("\n⚠️  PROBLEMAS DETECTADOS:", "red", bold=True)
            for issue in validation['issues']:
                print(f"  • {issue}")
        else:
            print_colored("\n✅ TODAS LAS VALIDACIONES PASARON", "green", bold=True)
        
        print_colored("="*60 + "\n", "green")
    
    def _get_change_str(self, original: int, cleaned: int) -> str:
        """Obtener string de cambio porcentual"""
        if original == 0:
            return "N/A"
        change = ((cleaned - original) / original) * 100
        color = "green" if change <= 0 else "red"  # Reducción es buena
        sign = "+" if change > 0 else ""
        return f"[{sign}{change:+.1f}%]"
    
    def generate_report(self, input_file: str, output_file: str,
                       original_stats: Dict, cleaned_stats: Dict,
                       transformations: List[str], validation: Dict,
                       report_file: Path):
        """Generar reporte JSON detallado"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "input_file": input_file,
            "output_file": str(output_file),
            "processing_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "original_stats": original_stats,
            "cleaned_stats": cleaned_stats,
            "transformations_applied": transformations,
            "validation_results": validation,
            "summary": {
                "rows_removed": original_stats['rows'] - cleaned_stats['rows'],
                "size_reduction_percent": (
                    (original_stats['size'] - cleaned_stats['size']) / 
                    original_stats['size'] * 100
                ) if original_stats['size'] > 0 else 0,
                "data_quality_score": self._calculate_quality_score(validation)
            }
        }
        
        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
            print_colored(f"📄 Reporte guardado: {report_file}", "cyan")
        except Exception as e:
            print_colored(f"❌ Error guardando reporte: {e}", "red")
    
    def _calculate_quality_score(self, validation: Dict) -> float:
        """Calcular puntuación de calidad de datos"""
        total_checks = len(validation.get('checks', []))
        passed_checks = len([c for c in validation.get('checks', []) 
                           if c.get('passed', False)])
        
        if total_checks == 0:
            return 100.0
        
        return (passed_checks / total_checks) * 100
    
    def run(self):
        """Ejecutar la aplicación CLI"""
        # Parsear argumentos
        args = self.parse_arguments()
        
        # Cargar configuración si se proporciona
        config = {}
        if args.config:
            config = self.load_config(args.config)
            # Aplicar configuración a args si es necesario
        
        # Configurar nivel de verbosidad
        if args.quiet:
            args.verbose = -1
        
        # Banner
        if args.verbose >= 0:
            print_colored("\n" + "="*60, "cyan", bold=True)
            print_colored("🧪 CSV CLEANER - HERRAMIENTA PROFESIONAL DE LIMPIEZA", "cyan", bold=True)
            print_colored("="*60, "cyan", bold=True)
        
        # Expandir wildcards en archivos de entrada
        import glob
        expanded_files = []
        for pattern in args.input_files:
            matched_files = glob.glob(pattern, recursive=True)
            if matched_files:
                expanded_files.extend(matched_files)
            else:
                # Si no hay match, usar el pattern como archivo
                expanded_files.append(pattern)
        
        # Eliminar duplicados
        input_files = list(dict.fromkeys(expanded_files))
        
        if args.verbose >= 1:
            print_colored(f"📁 Archivos a procesar: {len(input_files)}", "blue")
        
        # Procesar archivos
        success = False
        
        if args.batch or len(input_files) > 1:
            success = self.process_batch(input_files, args)
        else:
            success = self.process_single_file(input_files[0], args)
        
        # Mensaje final
        if success and args.verbose >= 0:
            print_colored("\n🎉 ¡Limpieza completada exitosamente!", "green", bold=True)
        elif not success and args.verbose >= 0:
            print_colored("\n❌ Hubo errores durante el procesamiento", "red", bold=True)
        
        sys.exit(0 if success else 1)


def main():
    """Punto de entrada principal"""
    try:
        cli = CSVCleanerCLI()
        cli.run()
    except KeyboardInterrupt:
        print_colored("\n\n⏹️  Proceso interrumpido por el usuario", "yellow")
        sys.exit(130)
    except Exception as e:
        print_colored(f"\n❌ Error crítico: {str(e)}", "red", bold=True)
        if __debug__:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()