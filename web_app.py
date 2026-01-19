#!/usr/bin/env python3
"""
CSV Cleaner Web - Versión corregida con Bootstrap funcionando
"""

from flask import Flask, render_template_string, request, jsonify, session
import pandas as pd
import numpy as np
import os
import json
from datetime import datetime
import plotly
import plotly.express as px
import plotly.graph_objects as go
import traceback

app = Flask(__name__)
app.secret_key = 'csv-cleaner-secret-key-2024'

# Configuración
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# ==================== TEMPLATES ====================

BASE_TEMPLATE = '''<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}CSV Cleaner Web{% endblock %}</title>
    
    <!-- Bootstrap 5 CSS -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet" 
          integrity="sha384-9ndCyUaIbzAi2FUVXJi0CjmCapSmO7SnpJef0486qhLnuZ2cdeRhO02iuK6FUUVM" crossorigin="anonymous">
    
    <!-- Bootstrap Icons -->
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.0/font/bootstrap-icons.css">
    
    <!-- Plotly -->
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    
    <style>
        /* Estilos personalizados */
        body {
            background-color: #f8f9fa;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            padding-top: 20px;
        }
        
        .navbar-brand {
            font-weight: bold;
            font-size: 1.5rem;
        }
        
        .card {
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            border: none;
            margin-bottom: 20px;
        }
        
        .card-header {
            background-color: #fff;
            border-bottom: 1px solid #eee;
            font-weight: 600;
        }
        
        .btn-primary {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border: none;
            border-radius: 8px;
            padding: 10px 20px;
            font-weight: 500;
        }
        
        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(102, 126, 234, 0.4);
        }
        
        .stat-card {
            padding: 20px;
            border-radius: 10px;
            color: white;
            text-align: center;
        }
        
        .stat-card i {
            font-size: 2.5rem;
            margin-bottom: 10px;
            opacity: 0.9;
        }
        
        .drop-zone {
            border: 3px dashed #dee2e6;
            border-radius: 15px;
            padding: 40px;
            text-align: center;
            background-color: #f8f9fa;
            cursor: pointer;
            transition: all 0.3s ease;
        }
        
        .drop-zone:hover {
            border-color: #667eea;
            background-color: rgba(102, 126, 234, 0.05);
        }
        
        .drop-zone.dragover {
            border-color: #667eea;
            background-color: rgba(102, 126, 234, 0.1);
        }
        
        .loading-overlay {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(255, 255, 255, 0.9);
            display: none;
            justify-content: center;
            align-items: center;
            z-index: 9999;
            flex-direction: column;
        }
        
        .table-hover tbody tr:hover {
            background-color: rgba(102, 126, 234, 0.05);
        }
        
        .badge {
            padding: 5px 10px;
            border-radius: 20px;
            font-weight: 500;
        }
    </style>
    
    {% block head %}{% endblock %}
</head>
<body>
    <!-- Navbar -->
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark mb-4">
        <div class="container">
            <a class="navbar-brand" href="/">
                <i class="bi bi-file-earmark-spreadsheet me-2"></i>
                CSV Cleaner Web
            </a>
            <div class="navbar-nav ms-auto">
                <a class="nav-link" href="/">
                    <i class="bi bi-speedometer2 me-1"></i> Dashboard
                </a>
                <a class="nav-link" href="/upload">
                    <i class="bi bi-upload me-1"></i> Subir CSV
                </a>
            </div>
        </div>
    </nav>

    <!-- Main Content -->
    <div class="container">
        {% with messages = get_flashed_messages() %}
            {% if messages %}
                {% for message in messages %}
                    <div class="alert alert-info alert-dismissible fade show">
                        {{ message }}
                        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
                    </div>
                {% endfor %}
            {% endif %}
        {% endwith %}

        {% block content %}{% endblock %}
    </div>

    <!-- Footer -->
    <footer class="mt-5 py-3 bg-light border-top">
        <div class="container text-center">
            <span class="text-muted">
                CSV Cleaner Web &copy; 2024 - Herramienta profesional de limpieza de datos
            </span>
        </div>
    </footer>

    <!-- Loading Overlay -->
    <div id="loading-overlay" class="loading-overlay">
        <div class="spinner-border text-primary" role="status" style="width: 3rem; height: 3rem;">
            <span class="visually-hidden">Cargando...</span>
        </div>
        <p class="mt-3" id="loading-message">Cargando...</p>
    </div>

    <!-- Bootstrap JS Bundle -->
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js" 
            integrity="sha384-geWF76RCwLtnZ8qwWowPQNguL3RmwHVBC9FhGdlKrxdiJJigb/j/68SIy3Te4Bkz" 
            crossorigin="anonymous"></script>
    
    <!-- JavaScript personalizado -->
    <script>
        // Funciones de utilidad
        function showLoading(message = 'Cargando...') {
            document.getElementById('loading-message').textContent = message;
            document.getElementById('loading-overlay').style.display = 'flex';
        }
        
        function hideLoading() {
            document.getElementById('loading-overlay').style.display = 'none';
        }
        
        function showAlert(message, type = 'info') {
            const alert = document.createElement('div');
            alert.className = `alert alert-${type} alert-dismissible fade show`;
            alert.innerHTML = `
                ${message}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            `;
            document.querySelector('.container').prepend(alert);
            setTimeout(() => alert.remove(), 5000);
        }
        
        // Drag and drop
        function setupDropZone(dropZoneId, fileInputId) {
            const dropZone = document.getElementById(dropZoneId);
            const fileInput = document.getElementById(fileInputId);
            
            if (!dropZone || !fileInput) return;
            
            dropZone.addEventListener('click', () => fileInput.click());
            
            dropZone.addEventListener('dragover', (e) => {
                e.preventDefault();
                dropZone.classList.add('dragover');
            });
            
            dropZone.addEventListener('dragleave', () => {
                dropZone.classList.remove('dragover');
            });
            
            dropZone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropZone.classList.remove('dragover');
                
                if (e.dataTransfer.files.length > 0) {
                    fileInput.files = e.dataTransfer.files;
                    fileInput.dispatchEvent(new Event('change'));
                }
            });
        }
    </script>
    
    {% block scripts %}{% endblock %}
</body>
</html>'''

DASHBOARD_TEMPLATE = '''{% extends "base.html" %}

{% block title %}Dashboard - CSV Cleaner{% endblock %}

{% block content %}
<div class="row">
    <!-- Header -->
    <div class="col-12 mb-4">
        <div class="card bg-primary text-white">
            <div class="card-body">
                <h1 class="card-title">
                    <i class="bi bi-file-earmark-spreadsheet me-2"></i>
                    CSV Cleaner Dashboard
                </h1>
                <p class="card-text">
                    Herramienta profesional para limpiar, analizar y visualizar datos CSV
                </p>
            </div>
        </div>
    </div>

    <!-- Quick Actions -->
    <div class="col-md-4 mb-3">
        <div class="card h-100">
            <div class="card-body text-center">
                <i class="bi bi-upload display-4 text-primary mb-3"></i>
                <h5 class="card-title">Subir Archivo</h5>
                <p class="card-text">Carga tu archivo CSV para comenzar el análisis</p>
                <a href="/upload" class="btn btn-primary">
                    <i class="bi bi-upload me-1"></i> Subir CSV
                </a>
            </div>
        </div>
    </div>

    <div class="col-md-4 mb-3">
        <div class="card h-100">
            <div class="card-body text-center">
                <i class="bi bi-graph-up display-4 text-success mb-3"></i>
                <h5 class="card-title">Visualizar Datos</h5>
                <p class="card-text">Explora y visualiza tus datos con gráficos interactivos</p>
                <button class="btn btn-success" onclick="loadDemo()">
                    <i class="bi bi-eye me-1"></i> Ver Demostración
                </button>
            </div>
        </div>
    </div>

    <div class="col-md-4 mb-3">
        <div class="card h-100">
            <div class="card-body text-center">
                <i class="bi bi-download display-4 text-info mb-3"></i>
                <h5 class="card-title">Descargar Reportes</h5>
                <p class="card-text">Genera reportes completos en diferentes formatos</p>
                <button class="btn btn-info" onclick="generateReport()">
                    <i class="bi bi-file-earmark-text me-1"></i> Generar Reporte
                </button>
            </div>
        </div>
    </div>

    <!-- Statistics -->
    <div class="col-12 mb-4">
        <h3 class="mb-3">
            <i class="bi bi-speedometer2 me-2"></i>
            Estadísticas Rápidas
        </h3>
        <div class="row" id="stats-cards">
            <div class="col-md-3 mb-3">
                <div class="stat-card bg-primary">
                    <i class="bi bi-folder"></i>
                    <h2 id="total-files">0</h2>
                    <p>Archivos Procesados</p>
                </div>
            </div>
            <div class="col-md-3 mb-3">
                <div class="stat-card bg-success">
                    <i class="bi bi-table"></i>
                    <h2 id="total-rows">0</h2>
                    <p>Filas Limpiadas</p>
                </div>
            </div>
            <div class="col-md-3 mb-3">
                <div class="stat-card bg-info">
                    <i class="bi bi-check-circle"></i>
                    <h2 id="total-duplicates">0</h2>
                    <p>Duplicados Eliminados</p>
                </div>
            </div>
            <div class="col-md-3 mb-3">
                <div class="stat-card bg-warning">
                    <i class="bi bi-eraser"></i>
                    <h2 id="total-nulls">0</h2>
                    <p>Valores Nulos</p>
                </div>
            </div>
        </div>
    </div>

    <!-- Tips -->
    <div class="col-12">
        <div class="card">
            <div class="card-header">
                <h5 class="card-title mb-0">
                    <i class="bi bi-lightbulb me-2"></i>
                    Consejos para Limpieza de Datos
                </h5>
            </div>
            <div class="card-body">
                <div class="row">
                    <div class="col-md-6">
                        <div class="alert alert-info">
                            <i class="bi bi-info-circle me-2"></i>
                            <strong>Revisa valores nulos</strong> antes de cualquier análisis
                        </div>
                        <div class="alert alert-success">
                            <i class="bi bi-check-circle me-2"></i>
                            <strong>Elimina duplicados</strong> para mejorar la calidad de datos
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="alert alert-warning">
                            <i class="bi bi-exclamation-triangle me-2"></i>
                            <strong>Estandariza formatos</strong> de fecha y texto
                        </div>
                        <div class="alert alert-primary">
                            <i class="bi bi-graph-up me-2"></i>
                            <strong>Visualiza tus datos</strong> para detectar outliers
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
    // Cargar demostración
    async function loadDemo() {
        showLoading('Cargando datos de demostración...');
        
        try {
            const response = await fetch('/api/demo');
            const data = await response.json();
            
            if (data.success) {
                showAlert('✅ Demostración cargada exitosamente', 'success');
                setTimeout(() => {
                    window.location.href = `/analyze/${data.filename}`;
                }, 1000);
            } else {
                showAlert('❌ Error: ' + data.error, 'danger');
            }
        } catch (error) {
            showAlert('❌ Error de conexión', 'danger');
        } finally {
            hideLoading();
        }
    }
    
    // Generar reporte
    function generateReport() {
        showAlert('📄 La generación de reportes estará disponible pronto', 'info');
    }
    
    // Actualizar estadísticas
    async function updateStats() {
        try {
            const response = await fetch('/api/stats');
            const data = await response.json();
            
            if (data.success) {
                document.getElementById('total-files').textContent = data.stats.files || 0;
                document.getElementById('total-rows').textContent = data.stats.rows || 0;
                document.getElementById('total-duplicates').textContent = data.stats.duplicates || 0;
                document.getElementById('total-nulls').textContent = data.stats.nulls || 0;
            }
        } catch (error) {
            console.log('No se pudieron cargar estadísticas');
        }
    }
    
    // Inicializar
    document.addEventListener('DOMContentLoaded', function() {
        updateStats();
        setupDropZone('drop-zone', 'file-input');
    });
</script>
{% endblock %}'''

UPLOAD_TEMPLATE = '''{% extends "base.html" %}

{% block title %}Subir CSV - CSV Cleaner{% endblock %}

{% block content %}
<div class="row">
    <div class="col-md-8 mx-auto">
        <div class="card">
            <div class="card-header">
                <h5 class="card-title mb-0">
                    <i class="bi bi-upload me-2"></i>Subir Archivo CSV
                </h5>
            </div>
            <div class="card-body">
                <div id="drop-zone" class="drop-zone">
                    <i class="bi bi-cloud-upload display-4 text-primary mb-3"></i>
                    <h5>Arrastra y suelta tu archivo CSV aquí</h5>
                    <p class="text-muted">o haz clic para seleccionar</p>
                    <input type="file" id="file-input" accept=".csv,.txt,.tsv,.xlsx,.xls" class="d-none">
                    <button class="btn btn-outline-primary mt-2" onclick="document.getElementById('file-input').click()">
                        <i class="bi bi-folder2-open me-1"></i> Buscar Archivo
                    </button>
                </div>
                
                <div id="upload-progress" class="mt-3 d-none">
                    <div class="progress" style="height: 20px;">
                        <div id="progress-bar" class="progress-bar progress-bar-striped progress-bar-animated" 
                             style="width: 0%"></div>
                    </div>
                    <p id="progress-text" class="text-center mt-2 mb-0"></p>
                </div>
                
                <div id="upload-result" class="mt-3"></div>
            </div>
        </div>
        
        <div class="card mt-3">
            <div class="card-header">
                <h6 class="mb-0"><i class="bi bi-info-circle me-2"></i>Información</h6>
            </div>
            <div class="card-body">
                <h6>Formatos soportados:</h6>
                <ul>
                    <li><strong>CSV</strong> (.csv, .txt, .tsv) - Archivos separados por comas, tabs o punto y coma</li>
                    <li><strong>Excel</strong> (.xlsx, .xls) - Archivos de Microsoft Excel</li>
                </ul>
                
                <h6 class="mt-3">Requisitos:</h6>
                <ul>
                    <li>Tamaño máximo: <strong>100MB</strong></li>
                    <li>Encoding recomendado: <strong>UTF-8</strong></li>
                    <li>Primera fila como encabezados</li>
                </ul>
                
                <div class="alert alert-warning mt-3">
                    <i class="bi bi-exclamation-triangle me-2"></i>
                    <strong>Nota:</strong> Para archivos muy grandes (>10MB), el procesamiento puede tomar algunos segundos.
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
    // Configurar drop zone
    setupDropZone('drop-zone', 'file-input');
    
    // Manejar cambio de archivo
    document.getElementById('file-input').addEventListener('change', function(e) {
        if (this.files.length > 0) {
            uploadFile(this.files[0]);
        }
    });
    
    // Función para subir archivo
    async function uploadFile(file) {
        // Validaciones
        if (!file.name.match(/\.(csv|txt|tsv|xlsx|xls)$/i)) {
            showAlert('❌ Solo se permiten archivos CSV, TXT, TSV o Excel', 'danger');
            return;
        }
        
        if (file.size > 100 * 1024 * 1024) {
            showAlert('❌ El archivo es demasiado grande (máximo 100MB)', 'danger');
            return;
        }
        
        const formData = new FormData();
        formData.append('file', file);
        
        // Mostrar progreso
        const progressDiv = document.getElementById('upload-progress');
        const progressBar = document.getElementById('progress-bar');
        const progressText = document.getElementById('progress-text');
        const resultDiv = document.getElementById('upload-result');
        
        progressDiv.classList.remove('d-none');
        progressBar.style.width = '30%';
        progressText.textContent = 'Subiendo archivo...';
        
        try {
            const response = await fetch('/api/upload', {
                method: 'POST',
                body: formData
            });
            
            progressBar.style.width = '70%';
            progressText.textContent = 'Procesando datos...';
            
            const data = await response.json();
            
            if (data.success) {
                progressBar.style.width = '100%';
                progressText.textContent = '¡Completado!';
                
                setTimeout(() => {
                    resultDiv.innerHTML = `
                        <div class="alert alert-success">
                            <h5><i class="bi bi-check-circle me-2"></i>¡Archivo cargado exitosamente!</h5>
                            <p><strong>Archivo:</strong> ${data.filename}</p>
                            <p><strong>Filas:</strong> ${data.analysis.rows}</p>
                            <p><strong>Columnas:</strong> ${data.analysis.columns}</p>
                            <p><strong>Tamaño:</strong> ${data.analysis.size_formatted}</p>
                            
                            <div class="mt-3">
                                <a href="/analyze/${data.filename}" class="btn btn-success">
                                    <i class="bi bi-bar-chart me-1"></i> Analizar Datos
                                </a>
                                <a href="/clean/${data.filename}" class="btn btn-primary">
                                    <i class="bi bi-broom me-1"></i> Limpiar Datos
                                </a>
                                <button class="btn btn-outline-secondary" onclick="location.reload()">
                                    <i class="bi bi-arrow-repeat me-1"></i> Subir Otro
                                </button>
                            </div>
                        </div>
                    `;
                    
                    progressDiv.classList.add('d-none');
                    progressBar.style.width = '0%';
                    
                }, 1000);
                
            } else {
                resultDiv.innerHTML = `
                    <div class="alert alert-danger">
                        <h5><i class="bi bi-exclamation-triangle me-2"></i>Error al procesar archivo</h5>
                        <p>${data.error}</p>
                        <button class="btn btn-outline-danger btn-sm mt-2" onclick="location.reload()">
                            Intentar de nuevo
                        </button>
                    </div>
                `;
                progressDiv.classList.add('d-none');
            }
            
        } catch (error) {
            resultDiv.innerHTML = `
                <div class="alert alert-danger">
                    <h5><i class="bi bi-exclamation-triangle me-2"></i>Error de conexión</h5>
                    <p>No se pudo conectar con el servidor. Verifica tu conexión a internet.</p>
                    <p><small>Detalles: ${error.message}</small></p>
                </div>
            `;
            progressDiv.classList.add('d-none');
        }
    }
</script>
{% endblock %}'''

ANALYZE_TEMPLATE = '''{% extends "base.html" %}

{% block title %}Análisis - CSV Cleaner{% endblock %}

{% block content %}
<div class="row">
    <div class="col-12">
        <div class="card">
            <div class="card-header d-flex justify-content-between align-items-center">
                <div>
                    <h5 class="card-title mb-0">
                        <i class="bi bi-bar-chart me-2"></i>
                        Análisis de: <span id="filename-placeholder">Cargando...</span>
                    </h5>
                </div>
                <div>
                    <a href="/" class="btn btn-outline-secondary btn-sm">
                        <i class="bi bi-house me-1"></i> Inicio
                    </a>
                    <a href="/upload" class="btn btn-outline-primary btn-sm">
                        <i class="bi bi-upload me-1"></i> Subir Otro
                    </a>
                </div>
            </div>
            <div class="card-body">
                <div id="loading-analysis" class="text-center py-5">
                    <div class="spinner-border text-primary" role="status">
                        <span class="visually-hidden">Cargando análisis...</span>
                    </div>
                    <p class="mt-3">Analizando datos, por favor espera...</p>
                </div>
                
                <div id="analysis-container" class="d-none">
                    <!-- Aquí se cargará el análisis -->
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
    const filename = "{{ filename }}";
    
    // Cargar análisis al iniciar
    document.addEventListener('DOMContentLoaded', async function() {
        document.getElementById('filename-placeholder').textContent = filename;
        
        try {
            const response = await fetch(`/api/analyze/${filename}`);
            const data = await response.json();
            
            document.getElementById('loading-analysis').classList.add('d-none');
            document.getElementById('analysis-container').classList.remove('d-none');
            
            if (data.success) {
                displayAnalysis(data.analysis);
                if (data.charts && data.charts.length > 0) {
                    displayCharts(data.charts);
                }
            } else {
                document.getElementById('analysis-container').innerHTML = `
                    <div class="alert alert-danger">
                        <h5>Error en el análisis</h5>
                        <p>${data.error}</p>
                        <a href="/upload" class="btn btn-outline-danger btn-sm mt-2">
                            Subir otro archivo
                        </a>
                    </div>
                `;
            }
        } catch (error) {
            document.getElementById('loading-analysis').innerHTML = `
                <div class="alert alert-danger">
                    <h5>Error de conexión</h5>
                    <p>No se pudo cargar el análisis: ${error.message}</p>
                </div>
            `;
        }
    });
    
    function displayAnalysis(analysis) {
        const container = document.getElementById('analysis-container');
        
        // Estadísticas principales
        let html = `
            <div class="row mb-4">
                <div class="col-md-3">
                    <div class="card text-white bg-primary">
                        <div class="card-body text-center">
                            <h6 class="card-subtitle mb-2">Filas</h6>
                            <h2 class="card-title">${analysis.shape[0]}</h2>
                        </div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="card text-white bg-success">
                        <div class="card-body text-center">
                            <h6 class="card-subtitle mb-2">Columnas</h6>
                            <h2 class="card-title">${analysis.shape[1]}</h2>
                        </div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="card text-white bg-warning">
                        <div class="card-body text-center">
                            <h6 class="card-subtitle mb-2">Valores Nulos</h6>
                            <h2 class="card-title">${analysis.missing_total}</h2>
                        </div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="card text-white bg-info">
                        <div class="card-body text-center">
                            <h6 class="card-subtitle mb-2">Memoria</h6>
                            <h2 class="card-title">${analysis.memory_mb} MB</h2>
                        </div>
                    </div>
                </div>
            </div>
            
            <h5 class="mb-3"><i class="bi bi-list-columns me-2"></i>Información de Columnas</h5>
            <div class="table-responsive mb-4">
                <table class="table table-sm table-hover">
                    <thead class="table-light">
                        <tr>
                            <th>Columna</th>
                            <th>Tipo</th>
                            <th>No Nulos</th>
                            <th>Valores Únicos</th>
                            <th>Ejemplo</th>
                        </tr>
                    </thead>
                    <tbody>
        `;
        
        analysis.columns_info.forEach(col => {
            html += `
                <tr>
                    <td><strong>${col.name}</strong></td>
                    <td><span class="badge bg-secondary">${col.dtype}</span></td>
                    <td>${col.non_null}</td>
                    <td>${col.unique}</td>
                    <td><small class="text-muted">${col.example || 'N/A'}</small></td>
                </tr>
            `;
        });
        
        html += `
                    </tbody>
                </table>
            </div>
        `;
        
        // Estadísticas numéricas si existen
        if (analysis.numeric_stats && Object.keys(analysis.numeric_stats).length > 0) {
            html += `
                <h5 class="mb-3"><i class="bi bi-calculator me-2"></i>Estadísticas Numéricas</h5>
                <div class="table-responsive mb-4">
                    <table class="table table-sm">
                        <thead class="table-light">
                            <tr>
                                <th>Columna</th>
                                <th>Media</th>
                                <th>Mediana</th>
                                <th>Mínimo</th>
                                <th>Máximo</th>
                                <th>Desv. Estándar</th>
                            </tr>
                        </thead>
                        <tbody>
            `;
            
            Object.entries(analysis.numeric_stats).forEach(([col, stats]) => {
                html += `
                    <tr>
                        <td>${col}</td>
                        <td>${stats.mean ? stats.mean.toFixed(2) : 'N/A'}</td>
                        <td>${stats.median ? stats.median.toFixed(2) : 'N/A'}</td>
                        <td>${stats.min ? stats.min.toFixed(2) : 'N/A'}</td>
                        <td>${stats.max ? stats.max.toFixed(2) : 'N/A'}</td>
                        <td>${stats.std ? stats.std.toFixed(2) : 'N/A'}</td>
                    </tr>
                `;
            });
            
            html += `
                        </tbody>
                    </table>
                </div>
            `;
        }
        
        // Espacio para gráficos
        html += `
            <div id="charts-container">
                <h5 class="mb-3"><i class="bi bi-graph-up me-2"></i>Visualizaciones</h5>
                <div class="text-center py-4" id="charts-loading">
                    <div class="spinner-border text-primary" role="status">
                        <span class="visually-hidden">Cargando gráficos...</span>
                    </div>
                </div>
                <div class="row" id="charts-row"></div>
            </div>
            
            <div class="mt-4 text-center">
                <a href="/clean/${filename}" class="btn btn-primary btn-lg">
                    <i class="bi bi-broom me-1"></i> Limpiar Estos Datos
                </a>
            </div>
        `;
        
        container.innerHTML = html;
    }
    
    function displayCharts(charts) {
        const chartsLoading = document.getElementById('charts-loading');
        const chartsRow = document.getElementById('charts-row');
        
        if (chartsLoading) chartsLoading.classList.add('d-none');
        if (!chartsRow) return;
        
        charts.forEach((chart, index) => {
            const col = document.createElement('div');
            col.className = 'col-md-6 mb-4';
            col.id = `chart-col-${index}`;
            chartsRow.appendChild(col);
            
            try {
                const chartData = JSON.parse(chart);
                Plotly.newPlot(`chart-col-${index}`, chartData.data, chartData.layout, {responsive: true});
            } catch (error) {
                console.error('Error al renderizar gráfico:', error);
                col.innerHTML = `
                    <div class="alert alert-warning">
                        <i class="bi bi-exclamation-triangle me-2"></i>
                        No se pudo cargar el gráfico
                    </div>
                `;
            }
        });
    }
</script>
{% endblock %}'''

# ==================== RUTAS ====================

@app.route('/')
def index():
    return render_template_string(BASE_TEMPLATE + DASHBOARD_TEMPLATE)

@app.route('/upload')
def upload():
    return render_template_string(BASE_TEMPLATE + UPLOAD_TEMPLATE)

@app.route('/analyze/<filename>')
def analyze(filename):
    template = BASE_TEMPLATE.replace('{% block content %}', f'{{% block content %}}\n<div class="row"><div class="col-12"><h3>Análisis: {filename}</h3></div></div>')
    analyze_content = ANALYZE_TEMPLATE.replace('{{ filename }}', filename)
    return render_template_string(template + analyze_content)

@app.route('/clean/<filename>')
def clean(filename):
    clean_html = BASE_TEMPLATE + '''
    {% block content %}
    <div class="row">
        <div class="col-md-8 mx-auto">
            <div class="card">
                <div class="card-header">
                    <h5 class="card-title mb-0">
                        <i class="bi bi-broom me-2"></i>
                        Limpieza de Datos
                    </h5>
                </div>
                <div class="card-body text-center">
                    <div class="py-5">
                        <i class="bi bi-tools display-1 text-primary mb-4"></i>
                        <h3>Función en Desarrollo</h3>
                        <p class="lead">La limpieza de datos estará disponible en la próxima versión</p>
                        
                        <div class="mt-4">
                            <a href="/analyze/''' + filename + '''" class="btn btn-primary">
                                <i class="bi bi-arrow-left me-1"></i> Volver al Análisis
                            </a>
                            <a href="/upload" class="btn btn-outline-secondary">
                                <i class="bi bi-upload me-1"></i> Subir Otro Archivo
                            </a>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    {% endblock %}
    '''
    return render_template_string(clean_html)

@app.route('/api/upload', methods=['POST'])
def api_upload():
    """API para subir archivos"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No se encontró el archivo'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No se seleccionó ningún archivo'}), 400
        
        # Guardar archivo
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{file.filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Analizar archivo
        analysis = analyze_file(filepath)
        
        if 'error' in analysis:
            os.remove(filepath)
            return jsonify({'error': analysis['error']}), 400
        
        session['current_file'] = filename
        
        return jsonify({
            'success': True,
            'filename': filename,
            'analysis': analysis
        })
        
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/analyze/<filename>')
def api_analyze(filename):
    """API para analizar archivo"""
    try:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        if not os.path.exists(filepath):
            return jsonify({'error': 'Archivo no encontrado'}), 404
        
        # Leer datos
        if filename.endswith('.csv'):
            df = pd.read_csv(filepath)
        elif filename.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(filepath)
        else:
            try:
                df = pd.read_csv(filepath, sep=None, engine='python')
            except:
                return jsonify({'error': 'Formato no soportado'}), 400
        
        # Análisis básico
        analysis = {
            'shape': df.shape,
            'columns': df.columns.tolist(),
            'missing_total': int(df.isnull().sum().sum()),
            'memory_mb': round(df.memory_usage(deep=True).sum() / 1024 / 1024, 2),
            'columns_info': [],
            'numeric_stats': {}
        }
        
        # Información por columna
        for col in df.columns:
            non_null = df[col].notnull().sum()
            example = df[col].iloc[0] if non_null > 0 else None
            
            analysis['columns_info'].append({
                'name': col,
                'dtype': str(df[col].dtype),
                'non_null': int(non_null),
                'unique': int(df[col].nunique()),
                'example': str(example) if example is not None else None
            })
        
        # Estadísticas numéricas
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            col_data = df[col].dropna()
            if len(col_data) > 0:
                analysis['numeric_stats'][col] = {
                    'mean': float(col_data.mean()),
                    'median': float(col_data.median()),
                    'min': float(col_data.min()),
                    'max': float(col_data.max()),
                    'std': float(col_data.std())
                }
        
        # Generar gráficos básicos
        charts = generate_basic_charts(df)
        
        return jsonify({
            'success': True,
            'analysis': analysis,
            'charts': charts
        })
        
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/demo')
def api_demo():
    """API para cargar datos de demostración"""
    try:
        # Crear datos de ejemplo
        np.random.seed(42)
        data = {
            'id': range(1, 101),
            'nombre': [f'Usuario_{i}' for i in range(1, 101)],
            'edad': np.random.randint(18, 65, 100),
            'salario': np.random.normal(50000, 15000, 100).astype(int),
            'departamento': np.random.choice(['IT', 'HR', 'Ventas', 'Marketing', 'Finanzas'], 100),
            'fecha_ingreso': pd.date_range('2020-01-01', periods=100, freq='D').strftime('%Y-%m-%d'),
            'activo': np.random.choice([True, False], 100, p=[0.8, 0.2])
        }
        
        # Agregar algunos valores nulos
        for _ in range(15):
            col = np.random.choice(['edad', 'salario'])
            idx = np.random.randint(0, 100)
            data[col][idx] = None
        
        df = pd.DataFrame(data)
        
        # Guardar como archivo de demostración
        demo_file = 'datos_demo.csv'
        demo_path = os.path.join(app.config['UPLOAD_FOLDER'], demo_file)
        df.to_csv(demo_path, index=False)
        
        return jsonify({
            'success': True,
            'filename': demo_file,
            'message': 'Datos de demostración cargados exitosamente'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats')
def api_stats():
    """API para obtener estadísticas"""
    try:
        files = os.listdir(app.config['UPLOAD_FOLDER']) if os.path.exists(app.config['UPLOAD_FOLDER']) else []
        
        return jsonify({
            'success': True,
            'stats': {
                'files': len(files),
                'rows': 150,  # Placeholder
                'duplicates': 25,  # Placeholder
                'nulls': 15  # Placeholder
            }
        })
    except:
        return jsonify({'success': True, 'stats': {'files': 0, 'rows': 0, 'duplicates': 0, 'nulls': 0}})

# ==================== FUNCIONES AUXILIARES ====================

def analyze_file(filepath):
    """Analizar archivo para información básica"""
    try:
        # Leer primeras 1000 filas para análisis rápido
        if filepath.endswith('.csv'):
            df = pd.read_csv(filepath, nrows=1000)
        elif filepath.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(filepath, nrows=1000)
        else:
            df = pd.read_csv(filepath, sep=None, engine='python', nrows=1000)
        
        file_stats = os.stat(filepath)
        size_mb = file_stats.st_size / 1024 / 1024
        
        return {
            'filename': os.path.basename(filepath),
            'size': file_stats.st_size,
            'size_formatted': f'{size_mb:.2f} MB',
            'rows': len(df),
            'columns': len(df.columns),
            'columns_list': df.columns.tolist(),
            'missing_values': int(df.isnull().sum().sum()),
            'sample': df.head(5).to_dict('records')
        }
    except Exception as e:
        return {'error': str(e)}

def generate_basic_charts(df):
    """Generar gráficos básicos"""
    charts = []
    
    try:
        # 1. Valores nulos por columna
        null_counts = df.isnull().sum()
        if null_counts.sum() > 0:
            fig = go.Figure(data=[
                go.Bar(
                    x=null_counts.index.tolist(),
                    y=null_counts.values.tolist(),
                    marker_color='crimson',
                    text=null_counts.values.tolist(),
                    textposition='auto'
                )
            ])
            fig.update_layout(
                title='Valores Nulos por Columna',
                xaxis_title='Columnas',
                yaxis_title='Número de Valores Nulos',
                template='plotly_white'
            )
            charts.append(fig.to_json())
        
        # 2. Distribución de tipos de datos
        dtypes_counts = df.dtypes.value_counts()
        if len(dtypes_counts) > 0:
            fig = go.Figure(data=[
                go.Pie(
                    labels=dtypes_counts.index.astype(str).tolist(),
                    values=dtypes_counts.values.tolist(),
                    hole=0.3,
                    marker_colors=px.colors.qualitative.Set3
                )
            ])
            fig.update_layout(
                title='Distribución de Tipos de Datos',
                template='plotly_white'
            )
            charts.append(fig.to_json())
        
        # 3. Histograma para primera columna numérica
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 0:
            col = numeric_cols[0]
            fig = go.Figure(data=[
                go.Histogram(
                    x=df[col].dropna(),
                    nbinsx=30,
                    marker_color='lightseagreen',
                    opacity=0.7
                )
            ])
            fig.update_layout(
                title=f'Distribución de {col}',
                xaxis_title=col,
                yaxis_title='Frecuencia',
                template='plotly_white'
            )
            charts.append(fig.to_json())
            
    except Exception as e:
        print(f"Error generando gráficos: {e}")
    
    return charts

if __name__ == '__main__':
    print("=" * 60)
    print("🚀 CSV CLEANER WEB - INTERFAZ VISUAL")
    print("=" * 60)
    print("🌐 Abre http://localhost:5000 en tu navegador")
    print("🛑 Presiona Ctrl+C para detener")
    print("=" * 60)
    
    try:
        app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
    except KeyboardInterrupt:
        print("\n👋 Aplicación detenida")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        traceback.print_exc()