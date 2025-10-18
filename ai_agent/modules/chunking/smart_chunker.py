"""
Модуль умного чанкования текста для V.L.A.D. GPT
"""
import re
from typing import List, Dict, Any
from core.base_module import BaseModule
from config.system_config import system_config

class SmartChunker(BaseModule):
    """Модуль для семантического разделения текста на чанки"""
    
    def __init__(self, config: Dict = None):
        default_config = {
            'chunk_size': system_config.CHUNK_SIZE,
            'overlap': system_config.CHUNK_OVERLAP,
            'min_chunk_length': system_config.MIN_CHUNK_LENGTH,
            'split_by_sentences': True,
            'respect_paragraphs': True,
            'preserve_structure': True
        }
        if config:
            default_config.update(config)
        super().__init__(default_config)
        
        self.stats = {
            'total_chunks_created': 0,
            'total_documents_processed': 0,
            'avg_chunks_per_doc': 0.0
        }
    
    def initialize(self) -> bool:
        """Инициализация модуля чанкования"""
        try:
            self.initialized = True
            self.logger.info(f"Модуль умного чанкования инициализирован с конфигом: {self.config}")
            return True
        except Exception as e:
            self.logger.error(f"Ошибка инициализации чанкера: {e}")
            return False
    
    def smart_chunking(self, documents: List[Dict]) -> List[Dict]:
        """Умное чанкование с учетом структуры текста"""
        chunks = []
        self.stats['total_documents_processed'] += len(documents)
        
        for doc in documents:
            text = doc['content']
            source = doc['source']
            file_path = doc.get('file_path', '')
            quality_score = doc.get('quality_score', 1.0)
            
            if not text or quality_score < 0.3:
                continue
            
            if self.config['respect_paragraphs']:
                doc_chunks = self._chunk_by_paragraphs(text, source)
            else:
                doc_chunks = self._chunk_by_sentences(text, source)
            
            # Добавляем метаданные к чанкам
            for chunk in doc_chunks:
                chunk.update({
                    'original_source': source,
                    'file_path': file_path,
                    'quality_score': quality_score,
                    'chunk_size_words': len(chunk['content'].split())
                })
            
            chunks.extend(doc_chunks)
            self.logger.debug(f"Документ '{source}': создано {len(doc_chunks)} чанков")
        
        self.stats['total_chunks_created'] += len(chunks)
        if self.stats['total_documents_processed'] > 0:
            self.stats['avg_chunks_per_doc'] = (
                self.stats['total_chunks_created'] / self.stats['total_documents_processed']
            )
        
        self.logger.info(f"Создано {len(chunks)} чанков из {len(documents)} документов")
        return chunks
    
    def _chunk_by_paragraphs(self, text: str, source: str) -> List[Dict]:
        """Чанкование по абзацам с объединением мелких"""
        # Разделяем на абзацы
        paragraphs = [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]
        chunks = []
        current_chunk = []
        current_length = 0
        
        for i, paragraph in enumerate(paragraphs):
            para_words = paragraph.split()
            para_word_count = len(para_words)
            
            # Если абзац очень большой, разбиваем его
            if para_word_count > self.config['chunk_size'] * 1.5:
                sentence_chunks = self._split_large_paragraph(paragraph, source)
                for sentence_chunk in sentence_chunks:
                    if current_length + len(sentence_chunk.split()) > self.config['chunk_size'] and current_chunk:
                        # Сохраняем текущий чанк
                        chunk_text = ' '.join(current_chunk)
                        if len(chunk_text.split()) >= self.config['min_chunk_length']:
                            chunks.append({
                                'content': chunk_text,
                                'source': f"{source}_chunk_{len(chunks)+1}",
                                'chunk_type': 'paragraph_combined'
                            })
                        current_chunk = []
                        current_length = 0
                    
                    current_chunk.append(sentence_chunk)
                    current_length += len(sentence_chunk.split())
            else:
                if current_length + para_word_count > self.config['chunk_size'] and current_chunk:
                    # Сохраняем текущий чанк
                    chunk_text = ' '.join(current_chunk)
                    if len(chunk_text.split()) >= self.config['min_chunk_length']:
                        chunks.append({
                            'content': chunk_text,
                            'source': f"{source}_chunk_{len(chunks)+1}",
                            'chunk_type': 'paragraph_combined'
                        })
                    # Сохраняем перекрытие
                    overlap_count = max(1, min(2, len(current_chunk) // 2))
                    current_chunk = current_chunk[-overlap_count:] if overlap_count > 0 else []
                    current_length = sum(len(p.split()) for p in current_chunk)
                
                current_chunk.append(paragraph)
                current_length += para_word_count
        
        # Добавляем последний чанк
        if current_chunk:
            chunk_text = ' '.join(current_chunk)
            if len(chunk_text.split()) >= self.config['min_chunk_length']:
                chunks.append({
                    'content': chunk_text,
                    'source': f"{source}_chunk_{len(chunks)+1}",
                    'chunk_type': 'paragraph_combined'
                })
        
        return chunks
    
    def _split_large_paragraph(self, paragraph: str, source: str) -> List[str]:
        """Разбивает большой абзац на более мелкие части"""
        sentences = re.split(r'[.!?]+', paragraph)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
        
        if not sentences:
            return [paragraph]
        
        parts = []
        current_part = []
        current_length = 0
        
        for sentence in sentences:
            sentence_words = sentence.split()
            sentence_length = len(sentence_words)
            
            if current_length + sentence_length > self.config['chunk_size'] and current_part:
                parts.append(' '.join(current_part))
                # Сохраняем перекрытие
                overlap_count = max(1, min(2, len(current_part) // 3))
                current_part = current_part[-overlap_count:] if overlap_count > 0 else []
                current_length = sum(len(s.split()) for s in current_part)
            
            current_part.append(sentence)
            current_length += sentence_length
        
        if current_part:
            parts.append(' '.join(current_part))
        
        return parts
    
    def _chunk_by_sentences(self, text: str, source: str) -> List[Dict]:
        """Чанкование по предложениям"""
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 5]
        
        chunks = []
        current_chunk = []
        current_length = 0
        chunk_count = 0
        
        for sentence in sentences:
            sentence_words = sentence.split()
            sentence_length = len(sentence_words)
            
            if current_length + sentence_length > self.config['chunk_size'] and current_chunk:
                chunk_text = ' '.join(current_chunk)
                if len(chunk_text.split()) >= self.config['min_chunk_length']:
                    chunks.append({
                        'content': chunk_text,
                        'source': f"{source}_chunk_{chunk_count+1}",
                        'chunk_type': 'sentence_based'
                    })
                    chunk_count += 1
                
                # Оставляем перекрытие
                overlap_count = max(1, min(3, len(current_chunk) // 3))
                current_chunk = current_chunk[-overlap_count:] if overlap_count > 0 else []
                current_length = sum(len(s.split()) for s in current_chunk)
            
            current_chunk.append(sentence)
            current_length += sentence_length
        
        # Добавляем последний чанк
        if current_chunk:
            chunk_text = ' '.join(current_chunk)
            if len(chunk_text.split()) >= self.config['min_chunk_length']:
                chunks.append({
                    'content': chunk_text,
                    'source': f"{source}_chunk_{chunk_count+1}",
                    'chunk_type': 'sentence_based'
                })
        
        return chunks
    
    def process(self, documents: List[Dict]) -> List[Dict]:
        """Основной метод обработки - чанкование документов"""
        if not self.initialized:
            self.logger.error("Модуль чанкования не инициализирован")
            return []
        
        return self.smart_chunking(documents)
    
    def get_chunking_stats(self, chunks: List[Dict] = None) -> Dict[str, Any]:
        """Статистика по чанкам"""
        if chunks is None:
            chunks = []
        
        if not chunks:
            return {
                "total_chunks": 0,
                "avg_word_count": 0,
                "chunk_types": {},
                "module_stats": self.stats
            }
        
        lengths = [chunk.get('chunk_size_words', len(chunk['content'].split())) for chunk in chunks]
        chunk_types = {}
        quality_scores = []
        
        for chunk in chunks:
            chunk_type = chunk.get('chunk_type', 'unknown')
            chunk_types[chunk_type] = chunk_types.get(chunk_type, 0) + 1
            quality_scores.append(chunk.get('quality_score', 1.0))
        
        stats = {
            "total_chunks": len(chunks),
            "avg_word_count": sum(lengths) / len(lengths) if lengths else 0,
            "min_word_count": min(lengths) if lengths else 0,
            "max_word_count": max(lengths) if lengths else 0,
            "chunk_types": chunk_types,
            "avg_quality_score": sum(quality_scores) / len(quality_scores) if quality_scores else 0,
            "module_stats": self.stats
        }
        
        return stats
    
    def health_check(self) -> Dict[str, Any]:
        """Проверка здоровья модуля чанкования"""
        base_health = super().health_check()
        base_health.update({
            "chunks_created": self.stats['total_chunks_created'],
            "documents_processed": self.stats['total_documents_processed'],
            "avg_chunks_per_doc": round(self.stats['avg_chunks_per_doc'], 2)
        })
        
        return base_health