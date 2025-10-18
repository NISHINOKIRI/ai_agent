@echo off
echo Setting up AI agent...
echo.

echo 1. Checking Python...
python --version
if errorlevel 1 (
    echo Error: Python is not installed! Install Python 3.8+
    echo Download from: https://www.python.org/downloads/
    pause
    exit
)

echo 2. Installing dependencies...
pip install requests sentence-transformers numpy PyPDF2 python-docx pdfplumber pymupdf aiohttp tqdm

echo 3. Checking Ollama...
ollama --version
if errorlevel 1 (
    echo Error: Ollama is not installed! Download from https://ollama.ai/download
    pause
    exit
)

echo 4. Downloading models...
echo Downloading mistral:7b (main model)...
ollama pull mistral:7b
echo Downloading llama3.2:3b (backup model)...
ollama pull llama3.2:3b

echo.
echo Installation completed!
echo Starting system...
python main.py
pause