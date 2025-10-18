"""
Обновленная RAG система с модульной архитектурой для V.L.A.D. GPT
Совместима с текущей версией проекта
"""
import os
import asyncio
import glob
import requests
import json
from typing import List, Dict, Any
import numpy as np
import time
import re

from concurrent.futures import ThreadPoolExecutor
from config.system_config import system_config
from config.model_config import model_config
from core.module_manager import module_manager
from modules.caching.embedding_cache import EmbeddingCache
from modules.chunking.smart_chunker import SmartChunker
from utils.helpers import clean_text, validate_documents, get_file_extension, assess_text_quality

class UpdatedSimpleRAG:
    def __init__(self, documents_path: str = None):
        self.documents_path = documents_path or system_config.DOCUMENTS_PATH
        self.ollama_url = model_config.OLLAMA_URL
        self.model = None
        self.embeddings = None
        self.chunks = None
        self.embedding_model = None
        
        # Инициализация модулей
        self._setup_modules()
    
    def _setup_modules(self):
        """Настройка и регистрация модулей"""
        # Модуль кэширования
        cache_module = EmbeddingCache()
        module_manager.register_module("embedding_cache", cache_module)
        
        # Модуль чанкования
        chunker_config = {
            'chunk_size': system_config.CHUNK_SIZE,
            'overlap': system_config.CHUNK_OVERLAP,
            'min_chunk_length': system_config.MIN_CHUNK_LENGTH,
            'split_by_sentences': True,
            'respect_paragraphs': True
        }
        chunker_module = SmartChunker(chunker_config)
        module_manager.register_module("smart_chunker", chunker_module)
        
        # Инициализация всех модулей
        module_manager.initialize_all()
    
    def load_documents(self) -> List[Dict]:
        """Загрузка документов всех поддерживаемых форматов с улучшенной обработкой PDF"""
        documents = []
        
        if not os.path.exists(self.documents_path):
            print(f"❌ Ошибка: Папка {self.documents_path} не существует!")
            return documents
        
        # Создаем папку если нет документов
        if not os.listdir(self.documents_path):
            print(f"📭 Папка {self.documents_path} пуста. Добавьте документы в формате TXT, PDF или DOCX.")
            return documents
        
        # Поддерживаемые форматы
        supported_formats = ['*.txt', '*.pdf', '*.docx']
        file_count = 0
        
        for file_format in supported_formats:
            for file_path in glob.glob(os.path.join(self.documents_path, file_format)):
                try:
                    content = ""
                    filename = os.path.basename(file_path)
                    file_extension = get_file_extension(filename)
                    
                    print(f"📄 Обработка файла: {filename}")
                    
                    if file_extension == '.txt':
                        content = self.extract_text_from_txt(file_path)
                    
                    elif file_extension == '.pdf':
                        content = self.extract_text_from_pdf_improved(file_path)
                    
                    elif file_extension == '.docx':
                        content = self.extract_text_from_docx(file_path)
                    
                    # Очистка текста
                    content = clean_text(content)
                    
                    # Проверка качества извлеченного текста
                    quality_score = assess_text_quality(content)
                    
                    if len(content) > 50 and quality_score > 0.3:
                        documents.append({
                            'content': content,
                            'source': filename,
                            'file_path': file_path,
                            'quality_score': quality_score
                        })
                        print(f"✅ Успешно загружен: {filename} ({len(content)} символов, качество: {quality_score:.2f})")
                        file_count += 1
                    else:
                        print(f"⚠️ Пропущен (мало контента или низкое качество): {filename} (символов: {len(content)}, качество: {quality_score:.2f})")
                        
                except Exception as e:
                    print(f"❌ Ошибка загрузки {file_path}: {e}")
        
        print(f"📊 Всего загружено документов: {file_count}")
        return validate_documents(documents)
    
    def extract_text_from_txt(self, file_path: str) -> str:
        """Извлечение текста из TXT с разными кодировками"""
        encodings = ['utf-8', 'cp1251', 'windows-1251', 'iso-8859-1']
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read().strip()
                if content:
                    return content
            except UnicodeDecodeError:
                continue
        
        # Если все кодировки не подошли, пробуем бинарный режим
        try:
            with open(file_path, 'rb') as f:
                raw_content = f.read()
                return raw_content.decode('utf-8', errors='ignore')
        except:
            return ""
    
    def extract_text_from_pdf_improved(self, file_path: str) -> str:
        """Улучшенное извлечение текста из PDF с использованием нескольких методов"""
        content = ""
        
        # Метод 1: Попробуем PyPDF2
        try:
            import PyPDF2
            pdf_reader = PyPDF2.PdfReader(file_path)
            temp_content = ""
            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                text = page.extract_text()
                if text:
                    temp_content += text + "\n"
            
            # Проверяем качество извлечения PyPDF2
            if assess_text_quality(temp_content) > 0.4:
                content = temp_content
                print(f"   📄 PyPDF2: извлечено {len(temp_content)} символов")
        except Exception as e:
            print(f"   ⚠️ PyPDF2 не сработал: {e}")
        
        # Метод 2: Если PyPDF2 не сработал, пробуем pdfplumber (более надежный)
        if len(content) < 100:
            try:
                import pdfplumber
                with pdfplumber.open(file_path) as pdf:
                    temp_content = ""
                    for page in pdf.pages:
                        text = page.extract_text()
                        if text:
                            temp_content += text + "\n"
                    
                    if assess_text_quality(temp_content) > 0.4:
                        content = temp_content
                        print(f"   📄 pdfplumber: извлечено {len(temp_content)} символов")
            except ImportError:
                print("   ℹ️ pdfplumber не установлен. Установите: pip install pdfplumber")
            except Exception as e:
                print(f"   ⚠️ pdfplumber не сработал: {e}")
        
        # Метод 3: Если все еще мало текста, пробуем pymupdf (fitz)
        if len(content) < 100:
            try:
                import fitz  # pymupdf
                doc = fitz.open(file_path)
                temp_content = ""
                for page_num in range(len(doc)):
                    page = doc[page_num]
                    text = page.get_text()
                    if text:
                        temp_content += text + "\n"
                
                if assess_text_quality(temp_content) > 0.4:
                    content = temp_content
                    print(f"   📄 pymupdf: извлечено {len(temp_content)} символов")
                doc.close()
            except ImportError:
                print("   ℹ️ pymupdf не установлен. Установите: pip install pymupdf")
            except Exception as e:
                print(f"   ⚠️ pymupdf не сработал: {e}")
        
        return content
    
    def extract_text_from_docx(self, file_path: str) -> str:
        """Извлечение текста из DOCX"""
        try:
            from docx import Document
            doc = Document(file_path)
            content = '\n'.join([paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()])
            return content
        except Exception as e:
            print(f"Ошибка чтения DOCX {file_path}: {e}")
            return ""
    
    def chunk_text(self, documents: List[Dict]) -> List[Dict]:
        """Разбиение на чанки с использованием модуля чанкования"""
        chunker = module_manager.get_module("smart_chunker")
        if chunker and chunker.is_initialized():
            chunks = chunker.process(documents)
            stats = chunker.get_chunking_stats(chunks)
            print(f"🧩 Умное чанкование: {stats['total_chunks']} чанков, средний размер: {stats['avg_word_count']:.1f} слов")
            return chunks
        else:
            # Фолбэк на старый метод для совместимости
            print("⚠️ Используется стандартное чанкование (модуль недоступен)")
            return self._legacy_chunking(documents)
    
    def _legacy_chunking(self, documents: List[Dict]) -> List[Dict]:
        """Совместимость со старым методом чанкования"""
        chunks = []
        chunk_size = system_config.CHUNK_SIZE
        overlap = system_config.CHUNK_OVERLAP
        
        for doc in documents:
            text = doc['content']
            source = doc['source']
            
            if not text:
                continue
            
            # Разбиваем на более мелкие части
            paragraphs = re.split(r'\n\s*\n', text)
            all_sentences = []
            
            for paragraph in paragraphs:
                if len(paragraph.strip()) > 0:
                    sentences = re.split(r'[.!?]+', paragraph)
                    sentences = [s.strip() for s in sentences if len(s.strip()) > 5]
                    all_sentences.extend(sentences)
            
            if not all_sentences:
                # Если не удалось разбить на предложения, разбиваем по словам
                words = text.split()
                chunk_count = 0
                for i in range(0, len(words), chunk_size - overlap):
                    chunk_words = words[i:i + chunk_size]
                    if len(chunk_words) >= 20:
                        chunk_text = ' '.join(chunk_words)
                        chunks.append({
                            'content': chunk_text,
                            'source': f"{source}_chunk_{chunk_count+1}",
                            'original_source': source
                        })
                        chunk_count += 1
                continue
            
            print(f"Обработка документа '{source}': {len(all_sentences)} предложений")
            
            # Собираем чанки из предложений
            current_chunk = []
            current_length = 0
            chunk_count = 0
            
            for sentence in all_sentences:
                sentence_words = sentence.split()
                sentence_length = len(sentence_words)
                
                if sentence_length > 100:
                    parts = [sentence_words[i:i+80] for i in range(0, len(sentence_words), 60)]
                    for part in parts:
                        part_text = ' '.join(part)
                        part_length = len(part)
                        
                        if current_length + part_length <= chunk_size:
                            current_chunk.append(part_text)
                            current_length += part_length
                        else:
                            if current_chunk and current_length >= 15:
                                chunk_text = ' '.join(current_chunk)
                                chunks.append({
                                    'content': chunk_text,
                                    'source': f"{source}_chunk_{chunk_count+1}",
                                    'original_source': source
                                })
                                chunk_count += 1
                            
                            overlap_size = min(2, len(current_chunk))
                            current_chunk = current_chunk[-overlap_size:] + [part_text] if overlap_size > 0 else [part_text]
                            current_length = len(' '.join(current_chunk).split())
                else:
                    if current_length + sentence_length <= chunk_size:
                        current_chunk.append(sentence)
                        current_length += sentence_length
                    else:
                        if current_chunk and current_length >= 15:
                            chunk_text = ' '.join(current_chunk)
                            chunks.append({
                                'content': chunk_text,
                                'source': f"{source}_chunk_{chunk_count+1}",
                                'original_source': source
                            })
                            chunk_count += 1
                        
                        overlap_size = min(2, len(current_chunk))
                        current_chunk = current_chunk[-overlap_size:] + [sentence] if overlap_size > 0 else [sentence]
                        current_length = len(' '.join(current_chunk).split())
            
            if current_chunk and current_length >= 10:
                chunk_text = ' '.join(current_chunk)
                chunks.append({
                    'content': chunk_text,
                    'source': f"{source}_chunk_{chunk_count+1}",
                    'original_source': source
                })
                chunk_count += 1
            
            print(f"Создано чанков для {source}: {chunk_count}")
        
        print(f"Всего создано чанков: {len(chunks)}")
        return chunks
    
    def create_embeddings(self, chunks: List[Dict]):
        """Создание эмбеддингов с использованием кэширования"""
        try:
            from sentence_transformers import SentenceTransformer
            
            if not chunks:
                raise ValueError("Нет чанков для создания эмбеддингов!")
            
            # Попытка загрузки из кэша
            cache_module = module_manager.get_module("embedding_cache")
            if cache_module and cache_module.is_initialized():
                cached_data = cache_module.process(chunks)
                if cached_data:
                    self.embeddings = cached_data['embeddings']
                    self.chunks = cached_data['chunks']
                    self.embedding_model = SentenceTransformer(model_config.EMBEDDING_MODEL)

                    print(f"✅ Загружены эмбеддинги из кэша: {len(self.embeddings)} векторов")
                    return
            
            print(f"🧮 Загрузка модели для эмбеддингов...")
            self.embedding_model = SentenceTransformer(model_config.EMBEDDING_MODEL)
            
            print(f"🧮 Создание эмбеддингов для {len(chunks)} чанков...")
            texts = [chunk['content'] for chunk in chunks]
            
            self.embeddings = self.embedding_model.encode(
                texts, 
                batch_size=model_config.EMBEDDING_BATCH_SIZE, 
                show_progress_bar=True
            )
            self.chunks = chunks
            
            # Сохранение в кэш
            if cache_module and cache_module.is_initialized():
                cache_module.process(chunks, self.embeddings)
            
            print(f"✅ Эмбеддинги созданы: {len(self.embeddings)} векторов")
            
        except Exception as e:
            print(f"❌ Ошибка создания эмбеддингов: {e}")
            raise

    # Сохраняем существующие методы поиска для совместимости
    def expand_query_with_synonyms(self, query: str) -> List[str]:
        """Генерация вариантов запроса"""
        base_variants = [query.lower()]
        
        simple_synonyms = {
            'фигма': 'figma',
            'гит': 'git', 
            'нода': 'node',
            'джаваскрипт': 'javascript',
        }
        
        words = query.lower().split()
        for i, word in enumerate(words):
            if word in simple_synonyms:
                new_words = words.copy()
                new_words[i] = simple_synonyms[word]
                base_variants.append(' '.join(new_words))
        
        if len(query.split()) <= 5 and model_config.ENABLE_QUERY_EXPANSION:
            try:
                prompt = f"""Придумай 2-3 варианта следующего запроса, которые могут встречаться в технических документах. Только варианты, без объяснений.

Запрос: "{query}"

Варианты:"""
                
                data = {
                    "model": model_config.DEFAULT_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,
                        "num_predict": 100
                    }
                }
                
                response = requests.post(self.ollama_url, json=data, timeout=15)
                if response.status_code == 200:
                    result = response.json()
                    model_variants = result.get("response", "").strip()
                    
                    for line in model_variants.split('\n'):
                        line = line.strip()
                        if line and not line.startswith('Варианты:') and len(line) > 5:
                            clean_variant = re.sub(r'^[\d\-•\.]\s*', '', line)
                            if clean_variant and clean_variant != query:
                                base_variants.append(clean_variant.lower())
                                
            except Exception as e:
                print(f"⚠️ Не удалось расширить запрос моделью: {e}")
        
        unique_variants = []
        seen = set()
        for variant in base_variants:
            if variant not in seen and len(variant) > 2:
                unique_variants.append(variant)
                seen.add(variant)
        
        return unique_variants[:4]

    def semantic_context_boost(self, query: str, base_similarities: np.array) -> np.array:
        """Семантический бустинг"""
        if not model_config.ENABLE_SEMANTIC_BOOST:
            return np.zeros_like(base_similarities)
            
        boost_values = np.zeros_like(base_similarities)
        
        query_lower = query.lower()
        is_technical = any(word in query_lower for word in ['как', 'сделать', 'настроить', 'использовать', 'работает'])
        is_conceptual = any(word in query_lower for word in ['что', 'зачем', 'почему', 'означает', 'определение'])
        
        for idx, chunk in enumerate(self.chunks):
            chunk_text = chunk['content'].lower()
            boost = 0.0
            
            if is_technical and any(word in chunk_text for word in ['инструкция', 'шаг', 'настройка', 'пример', 'код']):
                boost += 0.2
                
            if is_conceptual and any(word in chunk_text for word in ['определение', 'понятие', 'это', 'означает', 'представляет']):
                boost += 0.2
                
            if len(chunk_text.split()) > 50:
                boost += 0.1
                
            boost_values[idx] = boost
        
        return boost_values
    
    def search_similar(self, query: str, top_k: int = None) -> List[Dict]:
        """Умный поиск"""
        if top_k is None:
            top_k = system_config.SEARCH_TOP_K
            
        if self.embedding_model is None or self.embeddings is None:
            raise ValueError("Сначала создайте эмбеддинги!")
        
        start_time = time.time()
        
        expanded_queries = self.expand_query_with_synonyms(query)
        print(f"🔍 Оригинальный запрос: '{query}'")
        print(f"🔍 Расширенные варианты: {expanded_queries}")
        
        query_embeddings = []
        for q in expanded_queries:
            emb = self.embedding_model.encode([q])[0]
            query_embeddings.append(emb)
        
        combined_embedding = np.mean(query_embeddings, axis=0)
        
        query_norm = np.linalg.norm(combined_embedding)
        embeddings_norm = np.linalg.norm(self.embeddings, axis=1)
        
        dot_products = np.dot(self.embeddings, combined_embedding)
        valid_mask = (embeddings_norm > 0) & (query_norm > 0)
        
        similarities = np.zeros(len(self.embeddings))
        similarities[valid_mask] = dot_products[valid_mask] / (embeddings_norm[valid_mask] * query_norm)
        
        semantic_boost = self.semantic_context_boost(query, similarities)
        similarities = np.maximum(similarities, semantic_boost)
        
        top_k_extended = min(top_k * 3, len(similarities))
        top_indices = np.argpartition(similarities, -top_k_extended)[-top_k_extended:]
        top_indices = top_indices[np.argsort(similarities[top_indices])[::-1]]
        
        results = []
        used_sources = set()
        source_count = {}
        content_diversity = set()
        
        for idx in top_indices:
            if len(results) >= top_k:
                break
                
            score = float(similarities[idx])
            chunk_content = self.chunks[idx]['content']
            original_source = self.chunks[idx].get('original_source', self.chunks[idx]['source'].split('_chunk_')[0])
            
            content_hash = hash(chunk_content[:100])
            if content_hash in content_diversity:
                continue
                
            current_count = source_count.get(original_source, 0)
            should_include = (
                current_count < 2 or 
                score > 0.4 or
                len(used_sources) < 2
            )
            
            if should_include:
                results.append({
                    'content': chunk_content,
                    'source': self.chunks[idx]['source'],
                    'original_source': original_source,
                    'score': score
                })
                source_count[original_source] = current_count + 1
                used_sources.add(original_source)
                content_diversity.add(content_hash)
        
        results.sort(key=lambda x: x['score'], reverse=True)
        
        search_time = time.time() - start_time
        print(f"🔍 Умный поиск завершен за {search_time:.2f} сек")
        print(f"📚 Найдено: {len(results)} чанков из {len(used_sources)} документов")
        
        return results
    
    def ask_ollama(self, question: str, context: str) -> str:
        """Запрос к модели"""
        prompt = f"""Ты - интеллектуальный ассистент, который объединяет информацию из документов со своими знаниями.

КОНТЕКСТ ИЗ ДОКУМЕНТОВ:
{context}

ВОПРОС ПОЛЬЗОВАТЕЛЯ: {question}

ТВОЯ ЗАДАЧА:
1. ПРОАНАЛИЗИРУЙ контекст из документов - это твоя база знаний
2. ОБЪЕДИНИ информацию из документов со своими знаниями
3. ПОНИМАЙ синонимы и контекст (figma/фигма, git/гит и т.д.)
4. ДАЙ максимально полезный и полный ответ

ПРИНЦИПЫ РАБОТЫ:
- Если в документах есть ответ - используй его как основу
- Если информации мало - дополни своими знаниями  
- Если информации нет - ответь на основе своих знаний
- Всегда учитывай контекст и синонимы
- Будь точным, но полезным

ОТВЕЧАЙ на русском языке, если не указано иное.

ПОЛЕЗНЫЙ ОТВЕТ:"""
        
        data = {
            "model": model_config.DEFAULT_MODEL, 
            "prompt": prompt,
            "stream": False,
            "options": model_config.get_generation_options()
        }
        
        try:
            response = requests.post(self.ollama_url, json=data, timeout=model_config.TIMEOUT)
            if response.status_code == 200:
                result = response.json()
                response_text = result.get("response", "").strip()
                
                if not response_text or len(response_text) < 10:
                    return "Нужно больше контекста для ответа. Попробуйте уточнить вопрос."
                
                return response_text
            else:
                return f"Ошибка подключения к Ollama (код {response.status_code})"
        except requests.exceptions.Timeout:
            return "Запрос занял слишком много времени. Попробуйте переформулировать вопрос."
        except Exception as e:
            return f"Ошибка: {str(e)}"
    
    def ask(self, question: str) -> Dict:
        """Основной метод"""
        start_time = time.time()
        
        try:
            print("🔍 Поиск релевантной информации...")
            similar_chunks = self.search_similar(question, top_k=system_config.SEARCH_TOP_K)
            
            if not similar_chunks:
                return {
                    'question': question,
                    'answer': "В документах не найдено релевантной информации для ответа на этот вопрос.",
                    'sources': [],
                    'search_time': time.time() - start_time
                }
            
            context_parts = []
            total_length = 0
            max_context_length = model_config.MAX_CONTEXT_LENGTH
            
            for chunk in similar_chunks:
                chunk_text = f"[{chunk['source']}]: {chunk['content']}"
                if total_length + len(chunk_text) <= max_context_length:
                    context_parts.append(chunk_text)
                    total_length += len(chunk_text)
                else:
                    available_space = max_context_length - total_length
                    if available_space > 100:
                        shortened_text = chunk_text[:available_space-50] + "..."
                        context_parts.append(shortened_text)
                    break
            
            context = "\n\n".join(context_parts)
            
            print(f"📝 Генерация ответа на основе {len(context_parts)} чанков из {len(set(chunk['original_source'] for chunk in similar_chunks))} документов...")
            answer_start = time.time()
            answer = self.ask_ollama(question, context)
            answer_time = time.time() - answer_start
            
            total_time = time.time() - start_time
            
            print(f"✅ Ответ получен за {total_time:.1f} сек (поиск: {total_time-answer_time:.1f}с, генерация: {answer_time:.1f}с)")
            
            return {
                'question': question,
                'answer': answer,
                'sources': similar_chunks[:5],
                'search_time': total_time
            }
            
        except Exception as e:
            error_time = time.time() - start_time
            print(f"❌ Ошибка за {error_time:.1f} сек: {str(e)}")
            return {
                'question': question,
                'answer': f"Ошибка при обработке запроса: {str(e)}",
                'sources': [],
                'search_time': error_time
            }

    async def ask_async(self, question: str) -> Dict:
        """Асинхронная версия метода ask с использованием ThreadPoolExecutor"""
        import asyncio
        from concurrent.futures import ThreadPoolExecutor

        start_time = time.time()

        try:
            print("🔍 Асинхронный поиск релевантной информации...")

            # Запускаем синхронные операции в отдельном потоке
            loop = asyncio.get_event_loop()
            with ThreadPoolExecutor() as executor:
                # Выполняем поиск в отдельном потоке
                similar_chunks = await loop.run_in_executor(
                    executor,
                    lambda: self.search_similar(question, top_k=system_config.SEARCH_TOP_K)
                )

            if not similar_chunks:
                return {
                    'question': question,
                    'answer': "В документах не найдено релевантной информации для ответа на этот вопрос.",
                    'sources': [],
                    'search_time': time.time() - start_time
                }

            context_parts = []
            total_length = 0
            max_context_length = model_config.MAX_CONTEXT_LENGTH

            for chunk in similar_chunks:
                chunk_text = f"[{chunk['source']}]: {chunk['content']}"
                if total_length + len(chunk_text) <= max_context_length:
                    context_parts.append(chunk_text)
                    total_length += len(chunk_text)
                else:
                    available_space = max_context_length - total_length
                    if available_space > 100:
                        shortened_text = chunk_text[:available_space - 50] + "..."
                        context_parts.append(shortened_text)
                    break

            context = "\n\n".join(context_parts)

            print(f"📝 Асинхронная генерация ответа на основе {len(context_parts)} чанков...")
            answer_start = time.time()

            # Асинхронный запрос к Ollama через ThreadPoolExecutor
            with ThreadPoolExecutor() as executor:
                answer = await loop.run_in_executor(
                    executor,
                    lambda: self.ask_ollama(question, context)
                )

            answer_time = time.time() - answer_start
            total_time = time.time() - start_time

            print(f"✅ Асинхронный ответ получен за {total_time:.1f} сек")

            return {
                'question': question,
                'answer': answer,
                'sources': similar_chunks[:5],
                'search_time': total_time
            }

        except Exception as e:
            error_time = time.time() - start_time
            print(f"❌ Ошибка в асинхронном режиме за {error_time:.1f} сек: {str(e)}")
            return {
                'question': question,
                'answer': f"Ошибка при обработке запроса: {str(e)}",
                'sources': [],
                'search_time': error_time
            }
    
    def setup(self) -> bool:
        """Настройка системы"""
        try:
            print("📂 Загрузка документов...")
            documents = self.load_documents()
            
            if not documents:
                print("❌ Ошибка: Нет документов для обработки!")
                print(f"   Поместите файлы в папку: {self.documents_path}")
                return False
            
            print("✂️ Разбиение на чанки...")
            chunks = self.chunk_text(documents)
            
            if not chunks:
                print("❌ Ошибка: Не удалось создать чанки из документов")
                return False
            
            print(f"📊 Создано {len(chunks)} чанков для {len(documents)} документов")
            
            print("🧮 Создание эмбеддингов...")
            self.create_embeddings(chunks)
            
            print("🔍 Проверка подключения к Ollama...")
            try:
                test_response = requests.post(self.ollama_url, json={"model": model_config.DEFAULT_MODEL, "prompt": "test", "stream": False}, timeout=10)
                if test_response.status_code == 200:
                    print("✅ Ollama доступен")
                else:
                    print("⚠️ Ollama отвечает с ошибкой")
            except:
                print("❌ Ollama недоступен. Убедитесь что сервер запущен.")
            
            print("🎉 Система готова к работе!")
            print(f"   📁 Документов: {len(documents)}")
            print(f"   🔢 Чанков: {len(chunks)}")
            print(f"   📊 В среднем: {len(chunks)/len(documents):.1f} чанков на документ")
            
            # Показываем информацию о модулях
            self.show_modules_info()
            
            return True
            
        except Exception as e:
            print(f"❌ Критическая ошибка при настройке: {str(e)}")
            return False
    
    def show_modules_info(self):
        """Показывает информацию о загруженных модулях"""
        modules_status = module_manager.get_all_modules_status()
        print("🔧 Информация о модулях:")
        for module_name, status in modules_status.items():
            status_icon = "✅" if status['initialized'] else "❌"
            print(f"   {status_icon} {module_name}: {'Инициализирован' if status['initialized'] else 'Не инициализирован'}")
    
    def get_system_info(self) -> Dict[str, Any]:
        """Получение информации о системе и модулях"""
        cache_module = module_manager.get_module("embedding_cache")
        chunker_module = module_manager.get_module("smart_chunker")
        
        info = {
            "documents_loaded": len(self.chunks) if self.chunks else 0,
            "embeddings_created": len(self.embeddings) if self.embeddings is not None else 0,
            "embedding_model": "Загружена" if self.embedding_model else "Не загружена",
            "modules_status": module_manager.get_all_modules_status(),
            "modules_health": module_manager.get_health_status()
        }
        
        if cache_module:
            info["cache_stats"] = cache_module.get_cache_stats()
        
        if chunker_module and self.chunks:
            info["chunking_stats"] = chunker_module.get_chunking_stats(self.chunks)
        
        return info
    
    def clear_cache(self) -> bool:
        """Очистка кэша эмбеддингов"""
        cache_module = module_manager.get_module("embedding_cache")
        if cache_module and cache_module.is_initialized():
            return cache_module.clear_cache()
        return False