"""
Módulo de procesamiento de datos para CSV Cleaner
Contiene las funciones principales de limpieza y transformación
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Tuple, Any, Optional
import re
import unicodedata


class DataCleaner:
    """Clase principal para limpieza de datos"""
    
    def __init__(self):
        self.stats = {}
    
    def clean_column_names(self, df: pd.DataFrame, lowercase: bool = True) -> pd.DataFrame:
        """
        Limpiar nombres de columnas
        
        Args:
            df: DataFrame a limpiar
            lowercase: Convertir a minúsculas
        
        Returns:
            DataFrame con nombres de columnas limpios
        """
        df = df.copy()
        
        # Crear mapeo de nombres antiguos a nuevos
        name_mapping = {}
        for col in df.columns:
            original = str(col)
            
            # 1. Convertir a string si no lo es
            new_name = str(original)
            
            # 2. Eliminar espacios al inicio/fin
            new_name = new_name.strip()
            
            # 3. Reemplazar espacios múltiples por uno solo
            new_name = re.sub(r'\s+', ' ', new_name)
            
            # 4. Reemplazar caracteres especiales
            new_name = re.sub(r'[^\w\s]', '_', new_name)
            
            # 5. Convertir a minúsculas si se solicita
            if lowercase:
                new_name = new_name.lower()
            
            # 6. Reemplazar espacios por underscores
            new_name = new_name.replace(' ', '_')
            
            # 7. Eliminar underscores múltiples
            new_name = re.sub(r'_+', '_', new_name)
            
            # 8. Eliminar underscores al inicio/fin
            new_name = new_name.strip('_')
            
            # 9. Si el nombre queda vacío, usar nombre genérico
            if not new_name:
                new_name = f'column_{df.columns.get_loc(col)}'
            
            name_mapping[original] = new_name
        
        # Renombrar columnas
        df.rename(columns=name_mapping, inplace=True)
        
        # Registrar cambios
        changed = len([k for k, v in name_mapping.items() if k != v])
        if changed > 0:
            self.stats['columns_renamed'] = changed
        
        return df
    
    def trim_strings(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Eliminar espacios en blanco al inicio y fin de strings
        
        Args:
            df: DataFrame a procesar
        
        Returns:
            DataFrame con strings recortados
        """
        df = df.copy()
        
        # Identificar columnas de tipo string
        string_columns = df.select_dtypes(include=['object']).columns
        
        trim_count = 0
        
        for col in string_columns:
            # Guardar valores originales
            original = df[col].copy()
            
            # Aplicar trim
            df[col] = df[col].astype(str).str.strip()
            
            # Contar cambios
            changed = (original != df[col]).sum()
            trim_count += changed
        
        if trim_count > 0:
            self.stats['strings_trimmed'] = trim_count
        
        return df
    
    def fix_encoding(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Corregir problemas de encoding en strings
        
        Args:
            df: DataFrame a procesar
        
        Returns:
            DataFrame con encoding corregido
        """
        df = df.copy()
        
        # Identificar columnas de tipo string
        string_columns = df.select_dtypes(include=['object']).columns
        
        for col in string_columns:
            try:
                # Intentar normalizar caracteres Unicode
                df[col] = df[col].apply(
                    lambda x: unicodedata.normalize('NFKD', str(x))
                    if pd.notnull(x) else x
                )
                
                # Reemplazar caracteres problemáticos comunes
                replacements = {
                    'Ã¡': 'á', 'Ã©': 'é', 'Ã­': 'í', 'Ã³': 'ó', 'Ãº': 'ú',
                    'Ã±': 'ñ', 'Ã': 'Á', 'Ã‰': 'É', 'Ã': 'Í', 'Ã“': 'Ó',
                    'Ãš': 'Ú', 'Ã‘': 'Ñ',
                    'â€™': "'", 'â€œ': '"', 'â€': '"',
                    'Ã€': 'À', 'Ãˆ': 'È', 'ÃŒ': 'Ì', 'Ã’': 'Ò', 'Ã™': 'Ù'
                }
                
                for wrong, correct in replacements.items():
                    df[col] = df[col].str.replace(wrong, correct, regex=False)
                    
            except Exception as e:
                # Si hay error, mantener la columna original
                print(f"⚠️  Error corrigiendo encoding en columna {col}: {e}")
                continue
        
        return df
    
    def remove_duplicates(self, df: pd.DataFrame, 
                         subset: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Eliminar filas duplicadas
        
        Args:
            df: DataFrame a procesar
            subset: Subconjunto de columnas para verificar duplicados
        
        Returns:
            Dict con DataFrame procesado y estadísticas
        """
        df = df.copy()
        
        # Contar duplicados antes
        duplicates_before = df.duplicated(subset=subset, keep='first').sum()
        
        # Eliminar duplicados
        df_cleaned = df.drop_duplicates(subset=subset, keep='first')
        
        # Contar duplicados después
        duplicates_after = df_cleaned.duplicated(subset=subset, keep='first').sum()
        
        # Calcular eliminados
        removed = duplicates_before
        
        # Registrar estadísticas
        self.stats['duplicates_removed'] = removed
        
        return {
            'df': df_cleaned,
            'count': removed,
            'percentage': (removed / len(df)) * 100 if len(df) > 0 else 0
        }
    
    def fill_missing_values(self, df: pd.DataFrame, 
                           strategy: str = 'mean') -> Dict[str, Any]:
        """
        Rellenar valores faltantes usando diferentes estrategias
        
        Args:
            df: DataFrame a procesar
            strategy: Estrategia de relleno ('mean', 'median', 'mode', 'zero', etc.)
        
        Returns:
            Dict con DataFrame procesado y estadísticas
        """
        df = df.copy()
        fill_stats = {}
        
        for col in df.columns:
            # Contar valores nulos antes
            nulls_before = df[col].isnull().sum()
            
            if nulls_before == 0:
                continue
            
            # Aplicar estrategia según tipo de columna
            if df[col].dtype in ['int64', 'float64']:
                # Columnas numéricas
                if strategy == 'mean':
                    fill_value = df[col].mean()
                elif strategy == 'median':
                    fill_value = df[col].median()
                elif strategy == 'mode':
                    fill_value = df[col].mode()[0] if not df[col].mode().empty else 0
                elif strategy == 'zero':
                    fill_value = 0
                elif strategy == 'forward':
                    df[col] = df[col].ffill()
                    continue
                elif strategy == 'backward':
                    df[col] = df[col].bfill()
                    continue
                else:
                    continue
                
                df[col].fillna(fill_value, inplace=True)
                
            elif df[col].dtype == 'object':
                # Columnas de texto
                if strategy == 'mode':
                    fill_value = df[col].mode()[0] if not df[col].mode().empty else ''
                elif strategy == 'empty':
                    fill_value = ''
                elif strategy == 'forward':
                    df[col] = df[col].ffill()
                    continue
                elif strategy == 'backward':
                    df[col] = df[col].bfill()
                    continue
                else:
                    continue
                
                df[col].fillna(fill_value, inplace=True)
            
            # Contar valores nulos después
            nulls_after = df[col].isnull().sum()
            filled = nulls_before - nulls_after
            
            if filled > 0:
                fill_stats[col] = filled
        
        total_filled = sum(fill_stats.values())
        
        # Registrar estadísticas
        if total_filled > 0:
            self.stats['missing_values_filled'] = {
                'total': total_filled,
                'by_column': fill_stats,
                'strategy': strategy
            }
        
        return {
            'df': df,
            'count': total_filled,
            'by_column': fill_stats
        }
    
    def remove_empty_rows(self, df: pd.DataFrame, 
                         threshold: float = 1.0) -> Dict[str, Any]:
        """
        Eliminar filas con muchos valores vacíos
        
        Args:
            df: DataFrame a procesar
            threshold: Porcentaje de valores no nulos requerido (0-1)
        
        Returns:
            Dict con DataFrame procesado y estadísticas
        """
        df = df.copy()
        
        # Calcular filas a eliminar
        rows_before = len(df)
        
        # Filtrar filas con suficiente datos
        non_null_threshold = len(df.columns) * threshold
        df_cleaned = df.dropna(thresh=non_null_threshold)
        
        rows_after = len(df_cleaned)
        removed = rows_before - rows_after
        
        # Registrar estadísticas
        if removed > 0:
            self.stats['empty_rows_removed'] = removed
        
        return {
            'df': df_cleaned,
            'count': removed,
            'percentage': (removed / rows_before) * 100 if rows_before > 0 else 0
        }
    
    def standardize_dates(self, df: pd.DataFrame) -> List[str]:
        """
        Estandarizar formatos de fecha en el DataFrame
        
        Args:
            df: DataFrame a procesar
        
        Returns:
            Lista de columnas de fecha estandarizadas
        """
        df = df.copy()
        date_columns = []
        
        # Patrones comunes de fecha
        date_patterns = [
            r'\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
            r'\d{2}/\d{2}/\d{4}',  # MM/DD/YYYY
            r'\d{2}-\d{2}-\d{4}',  # DD-MM-YYYY
            r'\d{2}\.\d{2}\.\d{4}', # DD.MM.YYYY
            r'\d{4}/\d{2}/\d{2}',  # YYYY/MM/DD
        ]
        
        for col in df.columns:
            # Verificar si la columna podría contener fechas
            sample = df[col].dropna().head(100)
            
            if len(sample) == 0:
                continue
            
            # Verificar patrones de fecha en la muestra
            date_like = False
            for pattern in date_patterns:
                matches = sample.astype(str).str.match(pattern)
                if matches.any():
                    date_like = True
                    break
            
            if date_like:
                try:
                    # Intentar convertir a datetime
                    df[col] = pd.to_datetime(df[col], errors='coerce', dayfirst=True)
                    
                    # Si la conversión tuvo éxito, formatear consistentemente
                    df[col] = df[col].dt.strftime('%Y-%m-%d')
                    
                    date_columns.append(col)
                    
                except Exception as e:
                    # Si falla, dejar la columna como está
                    print(f"⚠️  Error estandarizando fecha en columna {col}: {e}")
                    continue
        
        # Registrar estadísticas
        if date_columns:
            self.stats['date_columns_standardized'] = date_columns
        
        return date_columns
    
    def detect_outliers(self, df: pd.DataFrame, 
                       method: str = 'iqr',
                       threshold: float = 1.5) -> Dict[str, Any]:
        """
        Detectar outliers en columnas numéricas
        
        Args:
            df: DataFrame a procesar
            method: Método de detección ('iqr' o 'zscore')
            threshold: Umbral para detección
        
        Returns:
            Dict con outliers detectados
        """
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        outliers = {}
        
        for col in numeric_cols:
            data = df[col].dropna()
            
            if len(data) < 2:
                continue
            
            if method == 'iqr':
                # Método IQR
                Q1 = data.quantile(0.25)
                Q3 = data.quantile(0.75)
                IQR = Q3 - Q1
                
                lower_bound = Q1 - threshold * IQR
                upper_bound = Q3 + threshold * IQR
                
                outlier_mask = (data < lower_bound) | (data > upper_bound)
                
            elif method == 'zscore':
                # Método Z-Score
                mean = data.mean()
                std = data.std()
                
                if std == 0:
                    continue
                
                z_scores = np.abs((data - mean) / std)
                outlier_mask = z_scores > threshold
            
            else:
                continue
            
            outlier_count = outlier_mask.sum()
            if outlier_count > 0:
                outliers[col] = {
                    'count': outlier_count,
                    'percentage': (outlier_count / len(data)) * 100,
                    'indices': data[outlier_mask].index.tolist()
                }
        
        # Registrar estadísticas
        if outliers:
            self.stats['outliers_detected'] = outliers
        
        return outliers
    
    def get_cleaning_stats(self) -> Dict[str, Any]:
        """Obtener estadísticas de limpieza acumuladas"""
        return self.stats.copy()
    
    def reset_stats(self):
        """Reiniciar estadísticas de limpieza"""
        self.stats = {}