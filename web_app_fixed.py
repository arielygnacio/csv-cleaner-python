import os
import sys
from flask import Flask, render_template, request, jsonify, send_file, send_from_directory
import pandas as pd
import tempfile
import traceback

# Añade el directorio src al path si necesitas tus módulos
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

# IMPORTANTE: Configura Flask con la carpeta correcta
app = Flask(__name__,
    static_folder='static',  # Esto seguirá buscando en ./static/
    template_folder='app/templates'  # ¡Aquí está el cambio!
)

# Configuración
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB
app.config['UPLOAD_FOLDER'] = tempfile.gettempdir()
app.config['SECRET_KEY'] = 'dev-key-123'

# Verifica que las carpetas existan
def check_folders():
    template_path = app.template_folder
    static_path = app.static_folder
    
    if not os.path.exists(template_path):
        print(f"⚠️  Advertencia: No se encuentra la carpeta de templates: {template_path}")
        # Intentar crear la estructura
        os.makedirs(os.path.dirname(template_path), exist_ok=True)
        os.makedirs(template_path, exist_ok=True)
        print(f"✓ Carpeta de templates creada: {template_path}")
    
    if not os.path.exists(static_path):
        print(f"⚠️  Advertencia: No se encuentra la carpeta static: {static_path}")
        os.makedirs(static_path, exist_ok=True)
        print(f"✓ Carpeta static creada: {static_path}")

@app.route('/')
def index():
    """Página principal"""
    return render_template('index.html')  # Buscará en app/templates/index.html

@app.route('/upload', methods=['POST'])
def upload_file():
    """Procesa archivo CSV"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No se envió ningún archivo'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No se seleccionó ningún archivo'}), 400
        
        if not file.filename.endswith('.csv'):
            return jsonify({'error': 'Solo se permiten archivos CSV'}), 400
        
        # Leer CSV
        df = pd.read_csv(file)
        initial_rows = len(df)
        
        # Limpieza básica
        df_cleaned = df.drop_duplicates().dropna(how='all').reset_index(drop=True)
        final_rows = len(df_cleaned)
        
        # Guardar archivo temporal
        import uuid
        filename = f"cleaned_{uuid.uuid4().hex[:8]}_{file.filename}"
        temp_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        df_cleaned.to_csv(temp_path, index=False)
        
        return jsonify({
            'success': True,
            'message': f'✅ Archivo procesado exitosamente<br>Filas originales: {initial_rows}<br>Filas después de limpieza: {final_rows}<br>Filas eliminadas: {initial_rows - final_rows}',
            'download_url': f'/download/{filename}',
            'filename': filename
        })
        
    except pd.errors.EmptyDataError:
        return jsonify({'error': 'El archivo CSV está vacío'}), 400
    except pd.errors.ParserError:
        return jsonify({'error': 'Error al parsear el archivo CSV. Verifica el formato.'}), 400
    except Exception as e:
        print(f"Error: {traceback.format_exc()}")
        return jsonify({'error': f'Error interno: {str(e)}'}), 500

@app.route('/download/<filename>')
def download_file(filename):
    """Descarga el archivo procesado"""
    try:
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if os.path.exists(file_path):
            return send_file(
                file_path,
                as_attachment=True,
                download_name=filename,
                mimetype='text/csv'
            )
        else:
            return jsonify({'error': 'Archivo no encontrado'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats', methods=['POST'])
def get_stats():
    """Obtiene estadísticas del CSV"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No se subió ningún archivo'}), 400
        
        file = request.files['file']
        df = pd.read_csv(file)
        
        stats = {
            'rows': int(len(df)),
            'columns': int(len(df.columns)),
            'columns_list': df.columns.tolist(),
            'missing_values': df.isnull().sum().to_dict(),
            'dtypes': df.dtypes.astype(str).to_dict(),
            'sample': df.head(5).to_dict('records')
        }
        
        return jsonify(stats)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Ruta para archivos estáticos
@app.route('/static/<path:filename>')
def static_files(filename):
    return send_from_directory(app.static_folder, filename)

if __name__ == '__main__':
    # Verificar carpetas
    check_folders()
    
    print('=' * 70)
    print('🚀 CSV CLEANER WEB - SERVIDOR INICIADO')
    print('=' * 70)
    print(f'📁 Carpeta de templates: {os.path.abspath(app.template_folder)}')
    print(f'🎨 Carpeta static: {os.path.abspath(app.static_folder)}')
    print(f'💾 Carpeta de uploads: {app.config["UPLOAD_FOLDER"]}')
    print('🌐 Accede a: http://localhost:5000')
    print('=' * 70)
    
    # Iniciar servidor
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True,
        threaded=True
    )