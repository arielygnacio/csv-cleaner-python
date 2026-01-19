#!/usr/bin/env python3
"""
Script para ejecutar la aplicación web CSV Cleaner
"""

import subprocess
import sys
import os

def check_dependencies():
    """Verificar dependencias instaladas"""
    required = ['flask', 'pandas', 'plotly']
    missing = []
    
    for package in required:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing.append(package)
    
    return missing

def install_dependencies():
    """Instalar dependencias faltantes"""
    print("🔧 Instalando dependencias...")
    
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements-web.txt"])
        print("✅ Dependencias instaladas exitosamente")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error instalando dependencias: {e}")
        return False

def run_web_app():
    """Ejecutar la aplicación web"""
    print("🚀 Iniciando CSV Cleaner Web...")
    print("🌐 Abre http://localhost:5000 en tu navegador")
    print("🛑 Presiona Ctrl+C para detener")
    
    try:
        from web_app import app
        app.run(debug=True, host='0.0.0.0', port=5000)
    except KeyboardInterrupt:
        print("\n👋 Aplicación detenida")
    except Exception as e:
        print(f"❌ Error: {e}")

def main():
    """Función principal"""
    print("=" * 50)
    print("🧪 CSV CLEANER WEB - INTERFAZ VISUAL")
    print("=" * 50)
    
    # Verificar dependencias
    missing = check_dependencies()
    
    if missing:
        print(f"⚠️  Dependencias faltantes: {', '.join(missing)}")
        install = input("¿Instalar automáticamente? (s/n): ").lower()
        
        if install == 's':
            if not install_dependencies():
                sys.exit(1)
        else:
            print("❌ No se pueden ejecutar sin las dependencias")
            sys.exit(1)
    
    # Verificar estructura
    required_folders = ['app/templates', 'app/static/css', 'app/static/js']
    for folder in required_folders:
        if not os.path.exists(folder):
            os.makedirs(folder, exist_ok=True)
    
    # Ejecutar aplicación
    run_web_app()

if __name__ == "__main__":
    main()