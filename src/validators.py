"""
Módulo de validación de datos para CSV Cleaner
Contiene funciones para validar la calidad de los datos
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Any, Set
import re


class DataValidator:
    """Clase para validar calidad de datos"""
    
    def __init__(self):
        self.issues = []
        self.checks_performed = []
    
    def validate_dataframe(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Ejecutar todas las validaciones en un DataFrame
        
        Args:
            df: DataFrame a validar
        
        Returns:
            Dict con resultados de validación
        """
        self.issues = []
        self.checks_performed = []
        
        # Ejecutar validaciones
        self._validate_structure(df)
        self._validate_data_types(df)
        self._validate_numeric_ranges(df)
        self._validate_categorical_values(df)
        self._validate_date_formats(df)
        self._validate_email_formats(df)
        self._validate_url_formats(df)
        self._validate_phone_numbers(df)
        self._validate_constraints(df)
        
        return {
            'issues': self.issues.copy(),
            'checks': self.checks_performed.copy(),
            'summary': self._generate_validation_summary(df)
        }
    
    def _validate_structure(self, df: pd.DataFrame):
        """Validar estructura básica del DataFrame"""
        check_id = 'structure'
        
        issues = []
        
        # 1. Verificar si el DataFrame está vacío
        if df.empty:
            issues.append("DataFrame vacío")
        
        # 2. Verificar nombres de columnas
        invalid_chars = re.compile(r'[^\w\s]')
        for col in df.columns:
            col_str = str(col)
            if invalid_chars.search(col_str):
                issues.append(f"Columna '{col}' tiene caracteres inválidos")
        
        # 3. Verificar duplicados en nombres de columnas
        duplicates = df.columns[df.columns.duplicated()].tolist()
        if duplicates:
            issues.append(f"Nombres de columnas duplicados: {duplicates}")
        
        # Registrar check
        self.checks_performed.append({
            'id': check_id,
            'name': 'Validación de estructura',
            'passed': len(issues) == 0,
            'issues': issues
        })
        
        self.issues.extend(issues)
    
    def _validate_data_types(self, df: pd.DataFrame):
        """Validar tipos de datos en cada columna"""
        check_id = 'data_types'
        
        issues = []
        
        for col in df.columns:
            # Intentar inferir tipo esperado
            non_null = df[col].dropna()
            
            if len(non_null) == 0:
                continue
            
            # Verificar consistencia de tipo
            inferred_type = self._infer_column_type(non_null)
            actual_type = str(df[col].dtype)
            
            # Para columnas mixtas, verificar si hay tipos inconsistentes
            if df[col].dtype == 'object':
                # Verificar si realmente debería ser numérico
                try:
                    pd.to_numeric(df[col], errors='raise')
                    issues.append(f"Columna '{col}': tipo object pero contiene valores numéricos")
                except:
                    pass
        
        self.checks_performed.append({
            'id': check_id,
            'name': 'Validación de tipos de datos',
            'passed': len(issues) == 0,
            'issues': issues
        })
        
        self.issues.extend(issues)
    
    def _validate_numeric_ranges(self, df: pd.DataFrame):
        """Validar rangos de valores numéricos"""
        check_id = 'numeric_ranges'
        
        issues = []
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols:
            data = df[col].dropna()
            
            if len(data) == 0:
                continue
            
            # Verificar valores extremos
            min_val = data.min()
            max_val = data.max()
            
            # Verificar si hay valores que podrían ser errores
            # (ej: edad > 150, precio negativo)
            if 'age' in col.lower() and max_val > 150:
                issues.append(f"Columna '{col}': valor máximo de edad ({max_val}) parece incorrecto")
            
            if ('price' in col.lower() or 'cost' in col.lower()) and min_val < 0:
                issues.append(f"Columna '{col}': valores negativos encontrados")
            
            # Verificar desviación estándar muy alta
            std_dev = data.std()
            mean_val = data.mean()
            
            if mean_val != 0 and std_dev / mean_val > 10:
                issues.append(f"Columna '{col}': alta variabilidad en valores")
        
        self.checks_performed.append({
            'id': check_id,
            'name': 'Validación de rangos numéricos',
            'passed': len(issues) == 0,
            'issues': issues
        })
        
        self.issues.extend(issues)
    
    def _validate_categorical_values(self, df: pd.DataFrame):
        """Validar valores categóricos"""
        check_id = 'categorical_values'
        
        issues = []
        
        # Columnas con pocos valores únicos (posiblemente categóricas)
        for col in df.columns:
            if df[col].dtype == 'object':
                unique_count = df[col].nunique()
                total_count = len(df[col].dropna())
                
                if total_count == 0:
                    continue
                
                # Si es categórica, verificar valores inesperados
                if unique_count < 20:  # Umbral para considerar categórica
                    # Verificar si hay valores que parecen errores tipográficos
                    values = df[col].astype(str).str.lower().unique()
                    
                    # Agrupar valores similares
                    similar_groups = self._find_similar_strings(values)
                    
                    for group in similar_groups:
                        if len(group) > 1:
                            issues.append(
                                f"Columna '{col}': valores similares que podrían ser el mismo: {group}"
                            )
        
        self.checks_performed.append({
            'id': check_id,
            'name': 'Validación de valores categóricos',
            'passed': len(issues) == 0,
            'issues': issues
        })
        
        self.issues.extend(issues)
    
    def _validate_date_formats(self, df: pd.DataFrame):
        """Validar formatos de fecha"""
        check_id = 'date_formats'
        
        issues = []
        
        date_patterns = [
            (r'\d{4}-\d{2}-\d{2}', 'YYYY-MM-DD'),
            (r'\d{2}/\d{2}/\d{4}', 'MM/DD/YYYY'),
            (r'\d{2}-\d{2}-\d{4}', 'DD-MM-YYYY'),
            (r'\d{4}/\d{2}/\d{2}', 'YYYY/MM/DD'),
        ]
        
        for col in df.columns:
            if df[col].dtype == 'object':
                sample = df[col].dropna().head(50)
                
                if len(sample) == 0:
                    continue
                
                # Verificar si parece columna de fecha
                date_like = False
                detected_formats = set()
                
                for value in sample:
                    value_str = str(value)
                    for pattern, format_name in date_patterns:
                        if re.fullmatch(pattern, value_str):
                            date_like = True
                            detected_formats.add(format_name)
                            break
                
                if date_like and len(detected_formats) > 1:
                    issues.append(
                        f"Columna '{col}': múltiples formatos de fecha detectados: {detected_formats}"
                    )
        
        self.checks_performed.append({
            'id': check_id,
            'name': 'Validación de formatos de fecha',
            'passed': len(issues) == 0,
            'issues': issues
        })
        
        self.issues.extend(issues)
    
    def _validate_email_formats(self, df: pd.DataFrame):
        """Validar formatos de email"""
        check_id = 'email_formats'
        
        issues = []
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        for col in df.columns:
            col_lower = str(col).lower()
            if 'email' in col_lower or 'mail' in col_lower:
                emails = df[col].dropna()
                
                for idx, email in emails.items():
                    if not re.match(email_pattern, str(email)):
                        issues.append(
                            f"Columna '{col}': email inválido en fila {idx}: '{email}'"
                        )
        
        self.checks_performed.append({
            'id': check_id,
            'name': 'Validación de formatos de email',
            'passed': len(issues) == 0,
            'issues': issues
        })
        
        self.issues.extend(issues)
    
    def _validate_url_formats(self, df: pd.DataFrame):
        """Validar formatos de URL"""
        check_id = 'url_formats'
        
        issues = []
        url_pattern = r'^(https?://)?([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})(/.*)?$'
        
        for col in df.columns:
            col_lower = str(col).lower()
            if 'url' in col_lower or 'link' in col_lower or 'website' in col_lower:
                urls = df[col].dropna()
                
                for idx, url in urls.items():
                    if not re.match(url_pattern, str(url)):
                        issues.append(
                            f"Columna '{col}': URL inválido en fila {idx}: '{url}'"
                        )
        
        self.checks_performed.append({
            'id': check_id,
            'name': 'Validación de formatos de URL',
            'passed': len(issues) == 0,
            'issues': issues
        })
        
        self.issues.extend(issues)
    
    def _validate_phone_numbers(self, df: pd.DataFrame):
        """Validar formatos de teléfono"""
        check_id = 'phone_numbers'
        
        issues = []
        
        for col in df.columns:
            col_lower = str(col).lower()
            if any(word in col_lower for word in ['phone', 'tel', 'mobile', 'cell']):
                phones = df[col].dropna()
                
                for idx, phone in phones.items():
                    phone_str = str(phone)
                    # Eliminar caracteres no numéricos
                    digits = re.sub(r'\D', '', phone_str)
                    
                    if len(digits) < 7 or len(digits) > 15:
                        issues.append(
                            f"Columna '{col}': número de teléfono inválido en fila {idx}: '{phone}'"
                        )
        
        self.checks_performed.append({
            'id': check_id,
            'name': 'Validación de números de teléfono',
            'passed': len(issues) == 0,
            'issues': issues
        })
        
        self.issues.extend(issues)
    
    def _validate_constraints(self, df: pd.DataFrame):
        """Validar constraints de negocio"""
        check_id = 'business_constraints'
        
        issues = []
        
        # Ejemplos de validaciones específicas
        for col in df.columns:
            col_lower = str(col).lower()
            
            # Validaciones para columnas específicas
            if 'age' in col_lower:
                # Edad debe estar entre 0 y 120
                invalid_ages = df[(df[col] < 0) | (df[col] > 120)][col]
                if not invalid_ages.empty:
                    issues.append(
                        f"Columna '{col}': {len(invalid_ages)} valores fuera del rango 0-120"
                    )
            
            elif any(word in col_lower for word in ['price', 'cost', 'amount']):
                # Precios no deben ser negativos
                negative_prices = df[df[col] < 0][col]
                if not negative_prices.empty:
                    issues.append(
                        f"Columna '{col}': {len(negative_prices)} valores negativos"
                    )
            
            elif 'email' in col_lower:
                # Emails deben ser únicos
                duplicate_emails = df[df.duplicated(subset=[col], keep=False)][col]
                if not duplicate_emails.empty:
                    issues.append(
                        f"Columna '{col}': {len(duplicate_emails.unique())} emails duplicados"
                    )
        
        self.checks_performed.append({
            'id': check_id,
            'name': 'Validación de constraints de negocio',
            'passed': len(issues) == 0,
            'issues': issues
        })
        
        self.issues.extend(issues)
    
    def _infer_column_type(self, series: pd.Series) -> str:
        """Inferir tipo de dato de una serie"""
        # Intentar convertir a numérico
        try:
            pd.to_numeric(series, errors='raise')
            return 'numeric'
        except:
            pass
        
        # Intentar convertir a fecha
        try:
            pd.to_datetime(series, errors='raise')
            return 'datetime'
        except:
            pass
        
        # Por defecto, string
        return 'string'
    
    def _find_similar_strings(self, strings: List[str], 
                             threshold: float = 0.8) -> List[List[str]]:
        """Encontrar strings similares usando distancia de Levenshtein"""
        from difflib import SequenceMatcher
        
        groups = []
        processed = set()
        
        for i, s1 in enumerate(strings):
            if s1 in processed:
                continue
            
            similar = [s1]
            
            for j, s2 in enumerate(strings[i+1:], i+1):
                if s2 in processed:
                    continue
                
                # Calcular similitud
                similarity = SequenceMatcher(None, s1, s2).ratio()
                
                if similarity >= threshold:
                    similar.append(s2)
                    processed.add(s2)
            
            if len(similar) > 1:
                groups.append(similar)
            
            processed.add(s1)
        
        return groups
    
    def _generate_validation_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Generar resumen de validación"""
        total_checks = len(self.checks_performed)
        passed_checks = len([c for c in self.checks_performed if c['passed']])
        
        return {
            'total_checks': total_checks,
            'passed_checks': passed_checks,
            'failed_checks': total_checks - passed_checks,
            'success_rate': (passed_checks / total_checks * 100) if total_checks > 0 else 100,
            'total_issues': len(self.issues),
            'data_quality_score': self._calculate_quality_score()
        }
    
    def _calculate_quality_score(self) -> float:
        """Calcular puntuación de calidad de datos"""
        if not self.checks_performed:
            return 100.0
        
        # Peso diferente para cada tipo de check
        weights = {
            'structure': 30,
            'data_types': 20,
            'numeric_ranges': 15,
            'categorical_values': 10,
            'date_formats': 10,
            'email_formats': 5,
            'url_formats': 5,
            'phone_numbers': 5
        }
        
        total_weight = 0
        weighted_score = 0
        
        for check in self.checks_performed:
            weight = weights.get(check['id'], 10)
            score = 100 if check['passed'] else 0
            
            total_weight += weight
            weighted_score += score * weight
        
        return weighted_score / total_weight if total_weight > 0 else 100