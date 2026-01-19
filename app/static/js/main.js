// main.js - Funcionalidad principal del frontend

class CSVCleanerApp {
    constructor() {
        this.currentFile = null;
        this.currentData = null;
        this.charts = [];
    }

    // Subir archivo
    async uploadFile(file) {
        const formData = new FormData();
        formData.append('file', file);

        try {
            showLoading('Cargando archivo...');
            
            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();
            
            if (result.success) {
                this.currentFile = result.filename;
                this.showSuccess('Archivo cargado exitosamente');
                this.analyzeFile();
            } else {
                this.showError(result.error || 'Error al cargar el archivo');
            }
        } catch (error) {
            this.showError('Error de conexión: ' + error.message);
        } finally {
            hideLoading();
        }
    }

    // Analizar archivo
    async analyzeFile() {
        try {
            showLoading('Analizando datos...');
            
            const response = await fetch('/api/analyze', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });

            const result = await response.json();
            
            if (result.success) {
                this.currentData = result.analysis;
                this.displayAnalysis(result.analysis);
                this.displayVisualizations(result.visualizations);
            } else {
                this.showError(result.error || 'Error al analizar el archivo');
            }
        } catch (error) {
            this.showError('Error de conexión: ' + error.message);
        } finally {
            hideLoading();
        }
    }

    // Limpiar datos
    async cleanData(options) {
        try {
            showLoading('Limpiando datos...');
            
            const response = await fetch('/api/clean', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(options)
            });

            const result = await response.json();
            
            if (result.success) {
                this.showSuccess('Datos limpiados exitosamente');
                this.displayCleaningResults(result);
            } else {
                this.showError(result.error || 'Error al limpiar los datos');
            }
        } catch (error) {
            this.showError('Error de conexión: ' + error.message);
        } finally {
            hideLoading();
        }
    }

    // Mostrar análisis
    displayAnalysis(analysis) {
        const container = document.getElementById('analysis-container');
        if (!container) return;

        container.innerHTML = `
            <div class="card">
                <div class="card-header">
                    <h5 class="card-title mb-0">
                        <i class="bi bi-clipboard-data me-2"></i>
                        Análisis del Archivo
                    </h5>
                </div>
                <div class="card-body">
                    <div class="row">
                        <div class="col-md-3">
                            <div class="card bg-light mb-3">
                                <div class="card-body text-center">
                                    <h6 class="card-subtitle mb-2">Filas</h6>
                                    <h3 class="card-title">${analysis.shape[0]}</h3>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-3">
                            <div class="card bg-light mb-3">
                                <div class="card-body text-center">
                                    <h6 class="card-subtitle mb-2">Columnas</h6>
                                    <h3 class="card-title">${analysis.shape[1]}</h3>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-3">
                            <div class="card bg-light mb-3">
                                <div class="card-body text-center">
                                    <h6 class="card-subtitle mb-2">Valores Nulos</h6>
                                    <h3 class="card-title">${analysis.missing_values_total || 0}</h3>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-3">
                            <div class="card bg-light mb-3">
                                <div class="card-body text-center">
                                    <h6 class="card-subtitle mb-2">Duplicados</h6>
                                    <h3 class="card-title">${analysis.duplicates}</h3>
                                </div>
                            </div>
                        </div>
                    </div>

                    <h6 class="mt-4">Columnas:</h6>
                    <div class="table-responsive">
                        <table class="table table-sm">
                            <thead>
                                <tr>
                                    <th>Columna</th>
                                    <th>Tipo</th>
                                    <th>Valores Nulos</th>
                                    <th>Valores Únicos</th>
                                </tr>
                            </thead>
                            <tbody>
                                ${analysis.columns.map(col => `
                                    <tr>
                                        <td>${col}</td>
                                        <td><span class="badge bg-secondary">${analysis.dtypes[col]}</span></td>
                                        <td>${analysis.missing_values[col] || 0}</td>
                                        <td>${analysis.unique_values ? analysis.unique_values[col] || '-' : '-'}</td>
                                    </tr>
                                `).join('')}
                            </tbody>
                        </table>
                    </div>

                    <h6 class="mt-4">Vista Previa:</h6>
                    <div class="table-responsive">
                        <table class="table table-sm table-hover">
                            <thead>
                                <tr>
                                    ${analysis.columns.map(col => `<th>${col}</th>`).join('')}
                                </tr>
                            </thead>
                            <tbody>
                                ${analysis.sample_rows.map(row => `
                                    <tr>
                                        ${analysis.columns.map(col => `<td>${row[col] || ''}</td>`).join('')}
                                    </tr>
                                `).join('')}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        `;
    }

    // Mostrar visualizaciones
    displayVisualizations(visualizations) {
        const container = document.getElementById('visualization-container');
        if (!container) return;

        container.innerHTML = '<h5 class="mb-3">Visualizaciones</h5>';
        
        visualizations.forEach((viz, index) => {
            const vizDiv = document.createElement('div');
            vizDiv.id = `chart-${index}`;
            vizDiv.className = 'mb-4';
            container.appendChild(vizDiv);

            try {
                const chartData = JSON.parse(viz.chart);
                Plotly.newPlot(`chart-${index}`, chartData.data, chartData.layout);
                this.charts.push(vizDiv.id);
            } catch (error) {
                console.error('Error al renderizar gráfico:', error);
            }
        });
    }

    // Mostrar resultados de limpieza
    displayCleaningResults(results) {
        const container = document.getElementById('cleaning-results');
        if (!container) return;

        container.innerHTML = `
            <div class="card">
                <div class="card-header bg-success text-white">
                    <h5 class="card-title mb-0">
                        <i class="bi bi-check-circle me-2"></i>
                        Resultados de Limpieza
                    </h5>
                </div>
                <div class="card-body">
                    <div class="alert alert-success">
                        <h6><i class="bi bi-download me-2"></i>Archivo Limpio Generado</h6>
                        <p>Archivo: <strong>${results.cleaned_file}</strong></p>
                        <a href="/api/download/${results.cleaned_file}" class="btn btn-success btn-sm">
                            <i class="bi bi-download me-1"></i> Descargar
                        </a>
                    </div>

                    <h6>Transformaciones Aplicadas:</h6>
                    <ul class="list-group mb-3">
                        ${results.cleaning_log.map(log => `
                            <li class="list-group-item">
                                <i class="bi bi-check text-success me-2"></i>
                                ${log}
                            </li>
                        `).join('')}
                    </ul>

                    <h6>Comparación:</h6>
                    <div class="table-responsive">
                        <table class="table table-sm">
                            <thead>
                                <tr>
                                    <th>Métrica</th>
                                    <th>Antes</th>
                                    <th>Después</th>
                                    <th>Mejora</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr>
                                    <td>Filas</td>
                                    <td>${this.currentData.shape[0]}</td>
                                    <td>${results.analysis.shape[0]}</td>
                                    <td>${this.currentData.shape[0] - results.analysis.shape[0]}</td>
                                </tr>
                                <tr>
                                    <td>Valores Nulos</td>
                                    <td>${this.currentData.missing_values_total || 0}</td>
                                    <td>${Object.values(results.analysis.missing_values).reduce((a, b) => a + b, 0)}</td>
                                    <td class="text-success">-${(this.currentData.missing_values_total || 0) - Object.values(results.analysis.missing_values).reduce((a, b) => a + b, 0)}</td>
                                </tr>
                                <tr>
                                    <td>Duplicados</td>
                                    <td>${this.currentData.duplicates}</td>
                                    <td>${results.analysis.duplicates}</td>
                                    <td class="text-success">-${this.currentData.duplicates - results.analysis.duplicates}</td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        `;
    }

    // Mostrar éxito
    showSuccess(message) {
        this.showNotification(message, 'success');
    }

    // Mostrar error
    showError(message) {
        this.showNotification(message, 'danger');
    }

    // Mostrar notificación
    showNotification(message, type) {
        const alert = document.createElement('div');
        alert.className = `alert alert-${type} alert-dismissible fade show`;
        alert.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        const container = document.getElementById('notifications') || document.body;
        container.prepend(alert);
        
        setTimeout(() => {
            alert.remove();
        }, 5000);
    }
}

// Funciones auxiliares
function showLoading(message = 'Cargando...') {
    let loadingEl = document.getElementById('loading-overlay');
    
    if (!loadingEl) {
        loadingEl = document.createElement('div');
        loadingEl.id = 'loading-overlay';
        loadingEl.className = 'loading-overlay';
        loadingEl.innerHTML = `
            <div class="spinner-border text-primary" role="status">
                <span class="visually-hidden">Cargando...</span>
            </div>
            <p class="mt-2">${message}</p>
        `;
        document.body.appendChild(loadingEl);
    }
    
    loadingEl.style.display = 'flex';
}

function hideLoading() {
    const loadingEl = document.getElementById('loading-overlay');
    if (loadingEl) {
        loadingEl.style.display = 'none';
    }
}

// Inicializar aplicación
const app = new CSVCleanerApp();

// Event Listeners
document.addEventListener('DOMContentLoaded', function() {
    // Drag and drop para subida de archivos
    const dropZone = document.getElementById('drop-zone');
    if (dropZone) {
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
            
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                app.uploadFile(files[0]);
            }
        });
    }

    // Subida de archivo por input
    const fileInput = document.getElementById('file-input');
    if (fileInput) {
        fileInput.addEventListener('change', (e) => {
            const files = e.target.files;
            if (files.length > 0) {
                app.uploadFile(files[0]);
            }
        });
    }

    // Botón de limpiar datos
    const cleanBtn = document.getElementById('clean-btn');
    if (cleanBtn) {
        cleanBtn.addEventListener('click', () => {
            const options = {
                clean_column_names: document.getElementById('clean-names').checked,
                trim_strings: document.getElementById('trim-strings').checked,
                remove_duplicates: document.getElementById('remove-duplicates').checked,
                fill_strategy: document.getElementById('fill-strategy').value,
                remove_empty_rows: document.getElementById('remove-empty').checked,
                standardize_dates: document.getElementById('standardize-dates').checked
            };
            
            app.cleanData(options);
        });
    }
});