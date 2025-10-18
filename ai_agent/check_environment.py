# C:/ai_agent/check_environment.py
import sys
import subprocess
import requests

def check_all():
    print("🔍 Проверка окружения...")
    
    # Python версия
    print(f"🐍 Python: {sys.version}")
    
    # Ollama
    try:
        result = subprocess.run(['ollama', 'list'], capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Ollama: работает")
            print(f"📋 Модели:\n{result.stdout}")
        else:
            print("❌ Ollama: не запущена")
    except:
        print("❌ Ollama: не установлена")
    
    # Зависимости Python
    try:
        import sentence_transformers
        print("✅ sentence-transformers: OK")
    except ImportError:
        print("❌ sentence-transformers: не установлен")
    
    try:
        import PyPDF2
        print("✅ PyPDF2: OK")
    except ImportError:
        print("❌ PyPDF2: не установлен")

if __name__ == "__main__":
    check_all()