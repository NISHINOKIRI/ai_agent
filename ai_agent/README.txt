ЛОКАЛЬНЫЙ AI АГЕНТ - ИНСТРУКЦИЯ

ТРЕБОВАНИЯ:
- Python 3.8+ (с галочкой "Add Python to PATH")
- Ollama (с сайта https://ollama.com/download)

БЫСТРЫЙ ЗАПУСК:
1. Установите Python и Ollama
2. Запустите setup.bat
3. Готово!

РУЧНАЯ УСТАНОВКА:
1. Установите зависимости:
   pip install -r requirements.txt
   
2. Скачайте модели Ollama:
   ollama pull mistral:7b
   ollama pull llama3.2:3b
   
3. Запустите:
   python main.py

ПАПКА documents/ - для ваших .txt, .pdf, .docx файлов

ПРИМЕЧАНИЯ:
- Основная модель: mistral:7b (уже настроена в коде)
- Резервная модель: llama3.2:3b
- Ollama должна быть запущена (через приложение или 'ollama serve')
- Если при переносе возникнут проблемы - просто запустите check_environment.py для диагностики