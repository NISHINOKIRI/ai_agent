"""
Обновленный главный файл с поддержкой модульной архитектуры для V.L.A.D. GPT
Совместим с текущим интерфейсом
"""
import os
import sys
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
from datetime import datetime
import asyncio
import threading
import subprocess
import json

# Добавляем путь для импорта новых модулей
sys.path.append(os.path.dirname(__file__))

from rag_system import UpdatedSimpleRAG
from config.system_config import system_config
from utils.helpers import setup_logging, create_directory_structure

class ModernAIAgentUI:
    def __init__(self, root):
        self.root = root
        self.root.title("V.L.A.D. GPT - Модульная RAG система")
        
        # Устанавливаем фиксированный размер окна
        self.root.geometry("1200x800")
        self.root.minsize(1000, 650)
        
        # Устанавливаем иконку
        self.set_icon()
        
        # Создаем структуру директорий
        create_directory_structure()
        
        # Настройка логирования
        setup_logging()
        
        self.rag = None
        self.chat_history = []
        self.is_processing = False
        
        # Настройка горячих клавиш
        self.setup_bindings()
        self.setup_ui()
        
        # Центрируем окно после создания всех элементов
        self.root.after(100, self.center_window)
        self.root.after(200, self.initialize_system)
        
    def set_icon(self):
        """Пытается установить иконку приложения"""
        try:
            self.root.iconbitmap("ai_agent.ico")
        except:
            pass
    
    def setup_bindings(self):
        """Настройка горячих клавиш"""
        self.root.bind('<Control-q>', lambda e: self.exit_app())
        self.root.bind('<Control-n>', lambda e: self.clear_chat())
        self.root.bind('<Control-s>', lambda e: self.export_chat())
        self.root.bind('<Control-r>', lambda e: self.reload_system())
        self.root.bind('<Control-m>', lambda e: self.show_modules_info())
        self.root.bind('<Escape>', lambda e: self.question_entry.focus_set() if e.widget != self.question_entry else self.root.focus_set())
        
    def center_window(self):
        """Центрирует окно на экране"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def setup_ui(self):
        # Создаем современные стили
        self.setup_modern_styles()
        
        # Главный контейнер
        main_container = tk.Frame(self.root, bg='#1e1e1e')
        main_container.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # Заголовок
        self.setup_modern_header(main_container)
        
        # Основное содержимое
        content_frame = tk.Frame(main_container, bg='#2d2d2d')
        content_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Левая панель - управление и информация
        self.setup_modern_left_panel(content_frame)
        
        # Правая панель - чат
        self.setup_modern_chat_panel(content_frame)
        
        # Статус бар
        self.setup_modern_status_bar()

    def setup_modern_left_panel(self, parent):
        """Настраивает левую панель с информацией и управлением"""
        left_frame = tk.Frame(parent, bg=self.colors['card_bg'], width=300)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        left_frame.pack_propagate(False)

        # Заголовок панели
        panel_header = tk.Frame(left_frame, bg=self.colors['primary'], height=40)
        panel_header.pack(fill=tk.X)
        panel_header.pack_propagate(False)

        panel_title = tk.Label(panel_header,
                               text="⚙️ Управление системой",
                               font=('Segoe UI', 11, 'bold'),
                               fg='white',
                               bg=self.colors['primary'])
        panel_title.pack(pady=10)

        # Быстрые действия
        actions_frame = tk.Frame(left_frame, bg=self.colors['card_bg'], padx=10, pady=10)
        actions_frame.pack(fill=tk.X, pady=10)

        tk.Label(actions_frame, text="🚀 Быстрые действия",
                 font=('Segoe UI', 11, 'bold'),
                 bg=self.colors['card_bg'],
                 fg=self.colors['text_primary']).pack(anchor='w', pady=(0, 8))

        # Кнопки действий
        ttk.Button(actions_frame,
                   text="🔄 Перезагрузить систему",
                   command=self.reload_system,
                   style='Modern.Secondary.TButton').pack(fill=tk.X, pady=3)

        ttk.Button(actions_frame,
                   text="📊 Статус системы",
                   command=self.show_detailed_status,
                   style='Modern.Secondary.TButton').pack(fill=tk.X, pady=3)

        ttk.Button(actions_frame,
                   text="📚 Показать документы",
                   command=self.show_documents,
                   style='Modern.Secondary.TButton').pack(fill=tk.X, pady=3)

        ttk.Button(actions_frame,
                   text="🗑️ Очистить кэш",
                   command=self.clear_cache,
                   style='Modern.Danger.TButton').pack(fill=tk.X, pady=3)

        # === ДОБАВЛЯЕМ ПАНЕЛЬ ПРОИЗВОДИТЕЛЬНОСТИ ЗДЕСЬ ===
        # Настройки производительности
        perf_frame = tk.Frame(left_frame, bg=self.colors['card_bg'], padx=10, pady=10)
        perf_frame.pack(fill=tk.X, pady=10)

        tk.Label(perf_frame, text="⚡ Производительность",
                 font=('Segoe UI', 11, 'bold'),
                 bg=self.colors['card_bg'],
                 fg=self.colors['text_primary']).pack(anchor='w', pady=(0, 8))

        # Переключатель режима
        self.async_mode = tk.BooleanVar(value=False)
        async_toggle = ttk.Checkbutton(
            perf_frame,
            text="Асинхронный режим",
            variable=self.async_mode,
            command=self.toggle_async_mode,
            style='Modern.Secondary.TButton'
        )
        async_toggle.pack(fill=tk.X, pady=3)

        # Статистика производительности
        self.perf_stats_label = tk.Label(
            perf_frame,
            text="Режим: Синхронный\nЗапросов: 0\nСреднее время: 0.0с",
            font=('Segoe UI', 8),
            bg=self.colors['card_bg'],
            fg=self.colors['text_secondary'],
            justify=tk.LEFT
        )
        self.perf_stats_label.pack(fill=tk.X, pady=5)
        # === КОНЕЦ ПАНЕЛИ ПРОИЗВОДИТЕЛЬНОСТИ ===

        # Информация о системе
        info_frame = tk.Frame(left_frame, bg=self.colors['card_bg'], padx=10, pady=10)
        info_frame.pack(fill=tk.X, pady=10)

        tk.Label(info_frame, text="📈 Статистика системы",
                 font=('Segoe UI', 11, 'bold'),
                 bg=self.colors['card_bg'],
                 fg=self.colors['text_primary']).pack(anchor='w', pady=(0, 8))

        # Создаем labels для информации о системе
        self.system_info_labels = {}
        system_info_data = [
            ("📁 Документов:", "doc_count", "0"),
            ("🔢 Чанков:", "chunk_count", "0"),
            ("🤖 Модель:", "model_status", "❌ Не загружена"),
            ("🌐 Ollama:", "ollama_status", "❌ Не доступен"),
            ("💾 Кэш:", "cache_status", "Выключен")
        ]

        for label_text, key, default_value in system_info_data:
            row_frame = tk.Frame(info_frame, bg=self.colors['card_bg'])
            row_frame.pack(fill=tk.X, pady=2)

            tk.Label(row_frame, text=label_text,
                     font=('Segoe UI', 9),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_secondary']).pack(side=tk.LEFT)

            value_label = tk.Label(row_frame, text=default_value,
                                   font=('Segoe UI', 9, 'bold'),
                                   bg=self.colors['card_bg'],
                                   fg=self.colors['text_secondary'])
            value_label.pack(side=tk.RIGHT)

            self.system_info_labels[key] = value_label

        # Сохраняем left_frame для использования в других методах
        self.left_frame = left_frame

        return left_frame
    
    def setup_modern_styles(self):
        """Настраивает современные стили для виджетов"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Современные цвета
        self.colors = {
            'primary': '#6366f1',
            'primary_dark': '#4f46e5',
            'success': '#10b981',
            'warning': '#f59e0b',
            'error': '#ef4444',
            'dark_bg': '#1e1e1e',
            'card_bg': '#2d2d2d',
            'text_primary': '#f8fafc',
            'text_secondary': '#94a3b8',
            'border': '#374151'
        }
        
        # Стили для кнопок
        style.configure('Modern.Primary.TButton',
                       background=self.colors['primary'],
                       foreground=self.colors['text_primary'],
                       font=('Segoe UI', 10),
                       padding=(15, 8),
                       borderwidth=0,
                       focuscolor='none')
        
        style.map('Modern.Primary.TButton',
                 background=[('active', self.colors['primary_dark']),
                           ('pressed', self.colors['primary_dark'])])
        
        style.configure('Modern.Secondary.TButton',
                       background='#374151',
                       foreground=self.colors['text_primary'],
                       font=('Segoe UI', 9),
                       padding=(12, 6),
                       borderwidth=0)
        
        style.configure('Modern.Danger.TButton',
                       background=self.colors['error'],
                       foreground=self.colors['text_primary'],
                       font=('Segoe UI', 10),
                       padding=(15, 8),
                       borderwidth=0)
    
    def setup_modern_header(self, parent):
        """Настраивает современный заголовок"""
        header_frame = tk.Frame(parent, bg='#1e1e1e', height=100)
        header_frame.pack(fill=tk.X, pady=(0, 15))
        header_frame.pack_propagate(False)
        
        # Основной заголовок
        title_label = tk.Label(header_frame,
                              text="🤖 V.L.A.D. GPT",
                              font=('Segoe UI', 20, 'bold'),
                              fg=self.colors['text_primary'],
                              bg='#1e1e1e')
        title_label.pack(pady=(15, 5))
        
        # Подзаголовок
        subtitle_label = tk.Label(header_frame,
                                 text="Модульная RAG система с локальной обработкой документов | Ctrl+M - модули",
                                 font=('Segoe UI', 10),
                                 fg=self.colors['text_secondary'],
                                 bg='#1e1e1e')
        subtitle_label.pack()

    def toggle_async_mode(self):
        """Переключение между синхронным и асинхронным режимом"""
        if self.rag:
            mode = "Асинхронный" if self.async_mode.get() else "Синхронный"
            self.add_to_chat("system", f"⚡ Режим изменен на: {mode}", "success")
            self.update_perf_stats()

    # def update_perf_stats(self):
    #     """Обновление статистики производительности"""
    #     if self.rag:
    #         try:
    #             # Получаем статистику из асинхронного клиента
    #             async_client = module_manager.get_module("async_ollama")
    #             if async_client and async_client.is_initialized():
    #                 stats = async_client.get_stats()
    #                 mode = "Асинхронный" if self.async_mode.get() else "Синхронный"
    #
    #                 stats_text = (
    #                     f"Режим: {mode}\n"
    #                     f"Запросов: {stats['total_requests']}\n"
    #                     f"Успешно: {stats['successful_requests']}\n"
    #                     f"Ошибок: {stats['failed_requests']}\n"
    #                     f"Среднее время: {stats['average_response_time']:.2f}с"
    #                 )
    #                 self.perf_stats_label.config(text=stats_text)
    #         except:
    #             # Если асинхронный клиент недоступен
    #             self.perf_stats_label.config(text="Режим: Синхронный\nАсинхронный режим недоступен")

    def update_perf_stats(self):
        """Обновление статистики производительности"""
        if hasattr(self, 'perf_stats_label'):
            mode = "Асинхронный" if self.async_mode.get() else "Синхронный"

            # Считаем только пользовательские запросы
            user_messages = [msg for msg in self.chat_history if msg['type'] == 'user']
            total_requests = len(user_messages)

            stats_text = (
                f"Режим: {mode}\n"
                f"Запросов: {total_requests}\n"
                f"Сообщений: {len(self.chat_history)}"
            )
            self.perf_stats_label.config(text=stats_text)
    
    def setup_modern_chat_panel(self, parent):
        """Настраивает современную панель чата"""
        chat_frame = tk.Frame(parent, bg=self.colors['card_bg'])
        chat_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Заголовок чата
        chat_header = tk.Frame(chat_frame, bg=self.colors['primary'], height=45)
        chat_header.pack(fill=tk.X)
        chat_header.pack_propagate(False)
        
        chat_title = tk.Label(chat_header,
                             text="💭 Диалог с AI ассистентом",
                             font=('Segoe UI', 12, 'bold'),
                             fg='white',
                             bg=self.colors['primary'])
        chat_title.pack(pady=12)
        
        # Область отображения чата
        text_frame = tk.Frame(chat_frame, bg=self.colors['card_bg'])
        text_frame.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
        
        self.chat_display = scrolledtext.ScrolledText(
            text_frame,
            wrap=tk.WORD,
            font=('Segoe UI', 10),
            bg='#1a1a1a',
            fg=self.colors['text_primary'],
            padx=15,
            pady=15,
            insertbackground=self.colors['text_primary'],
            selectbackground=self.colors['primary'],
            relief='flat',
            borderwidth=0,
            cursor='xterm',
            state='disabled'
        )
        self.chat_display.pack(fill=tk.BOTH, expand=True)
        
        # Добавляем контекстное меню для чата
        self.setup_chat_context_menu()
        
        # Панель ввода
        input_frame = tk.Frame(chat_frame, bg=self.colors['card_bg'], height=70)
        input_frame.pack(fill=tk.X, pady=5)
        input_frame.pack_propagate(False)
        
        input_container = tk.Frame(input_frame, bg=self.colors['card_bg'])
        input_container.pack(fill=tk.BOTH, padx=10, pady=10)
        
        self.question_entry = tk.Entry(
            input_container,
            font=('Segoe UI', 11),
            bg='#374151',
            fg=self.colors['text_primary'],
            insertbackground=self.colors['text_primary'],
            relief='flat',
            selectbackground=self.colors['primary']
        )
        self.question_entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10), ipady=6)
        self.question_entry.bind('<Return>', lambda e: self.ask_question())
        
        # Добавляем контекстное меню для поля ввода
        self.setup_entry_context_menu()
        
        # Кнопка отправки
        self.ask_button = ttk.Button(
            input_container,
            text="Отправить",
            command=self.ask_question,
            style='Modern.Primary.TButton',
            width=10
        )
        self.ask_button.pack(side=tk.RIGHT)
    
    def setup_chat_context_menu(self):
        """Добавляет контекстное меню для чата"""
        self.chat_menu = tk.Menu(self.chat_display, tearoff=0, bg='#2d2d2d', fg='white')
        self.chat_menu.add_command(label="Копировать", command=lambda: self.chat_display.event_generate('<<Copy>>'))
        self.chat_menu.add_command(label="Выделить все", command=lambda: self.chat_display.event_generate('<<SelectAll>>'))
        self.chat_menu.add_separator()
        self.chat_menu.add_command(label="Очистить чат", command=self.clear_chat)
        
        # Привязываем правую кнопку мыши
        self.chat_display.bind("<Button-3>", self.show_chat_context_menu)
    
    def setup_entry_context_menu(self):
        """Добавляет контекстное меню для поля ввода"""
        self.entry_menu = tk.Menu(self.question_entry, tearoff=0, bg='#2d2d2d', fg='white')
        self.entry_menu.add_command(label="Вставить", command=lambda: self.question_entry.event_generate('<<Paste>>'))
        self.entry_menu.add_command(label="Вырезать", command=lambda: self.question_entry.event_generate('<<Cut>>'))
        self.entry_menu.add_command(label="Копировать", command=lambda: self.question_entry.event_generate('<<Copy>>'))
        self.entry_menu.add_command(label="Выделить все", command=lambda: self.question_entry.event_generate('<<SelectAll>>'))
        
        # Привязываем правую кнопку мыши
        self.question_entry.bind("<Button-3>", self.show_entry_context_menu)
    
    def show_chat_context_menu(self, event):
        """Показывает контекстное меню для чата"""
        try:
            self.chat_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.chat_menu.grab_release()
    
    def show_entry_context_menu(self, event):
        """Показывает контекстное меню для поля ввода"""
        try:
            self.entry_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.entry_menu.grab_release()
    
    def setup_modern_status_bar(self):
        """Настраивает современный статус бар"""
        status_frame = tk.Frame(self.root, bg='#151515', height=30)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        status_frame.pack_propagate(False)
        
        self.status_var = tk.StringVar(value="🔄 Подготовка системы...")
        
        status_label = tk.Label(status_frame,
                               textvariable=self.status_var,
                               font=('Segoe UI', 9),
                               bg='#151515',
                               fg=self.colors['text_secondary'])
        status_label.pack(side=tk.LEFT, padx=15, pady=6)
        
        # Индикатор загрузки
        self.progress = ttk.Progressbar(status_frame,
                                       mode='indeterminate',
                                       length=100)
        self.progress.pack(side=tk.RIGHT, padx=15, pady=8)
    
    def initialize_system(self):
        """Инициализирует RAG систему"""
        self.progress.start()
        
        def setup_thread():
            try:
                self.update_status("🔍 Проверка окружения...")
                
                # ИСПОЛЬЗУЕМ ОБНОВЛЕННУЮ RAG СИСТЕМУ
                self.update_status("🔄 Загрузка модульной системы...")
                self.rag = UpdatedSimpleRAG()
                
                if self.rag.setup():
                    self.update_status("✅ Система готова")
                    self.update_system_info()
                    self.add_to_chat("system", 
                                   "🎉 Добро пожаловать в V.L.A.D. GPT с модульной архитектурой!\n\n"
                                   "Система успешно загружена и готова к работе. "
                                   "Теперь используется улучшенная модульная система.\n\n"
                                   "🔧 Новые возможности:\n"
                                   "• Умное чанкование текста\n"
                                   "• Кэширование эмбеддингов\n"
                                   "• Модульная архитектура\n"
                                   "• Улучшенная производительность\n\n"
                                   "💡 Советы:\n"
                                   "• Ctrl+M - информация о модулях\n"
                                   "• Правый клик - меню действий\n"
                                   "• Используйте Enter для быстрой отправки", 
                                   "success")
                else:
                    self.update_status("❌ Ошибка загрузки")
                    self.add_to_chat("system", 
                                   "❌ Не удалось загрузить систему. "
                                   "Проверьте наличие документов в папке documents/.",
                                   "error")
                    
            except Exception as e:
                self.update_status(f"❌ Ошибка: {str(e)}")
                self.add_to_chat("system", 
                               f"❌ Критическая ошибка при запуске: {str(e)}",
                               "error")
            finally:
                self.progress.stop()
        
        threading.Thread(target=setup_thread, daemon=True).start()

    def ask_question(self):
        """Обрабатывает вопрос пользователя с поддержкой асинхронного режима"""
        if self.is_processing:
            return

        question = self.question_entry.get().strip()
        if not question:
            return

        if not self.rag:
            messagebox.showwarning("Система не готова",
                                   "Пожалуйста, подождите завершения инициализации системы.")
            return

        self.is_processing = True

        # Сохраняем вопрос в историю
        self.chat_history.append({
            'type': 'user',
            'content': question,
            'timestamp': datetime.now().isoformat()
        })

        # Очищаем поле ввода
        self.question_entry.delete(0, tk.END)
        self.ask_button.config(state='disabled')
        self.progress.start()

        # Добавляем вопрос в чат
        self.add_to_chat("user", question, "user")

        def ask_thread():
            try:
                self.update_status("🔍 Поиск в документах...")

                # ИСПОЛЬЗУЕМ АСИНХРОННЫЙ ИЛИ СИНХРОННЫЙ РЕЖИМ
                if self.async_mode.get() and hasattr(self.rag, 'ask_async'):
                    # Создаем новый event loop для этого потока
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    try:
                        result = loop.run_until_complete(self.rag.ask_async(question))
                    finally:
                        loop.close()
                else:
                    result = self.rag.ask(question)

                # Сохраняем ответ в историю
                self.chat_history.append({
                    'type': 'ai',
                    'content': result['answer'],
                    'timestamp': datetime.now().isoformat(),
                    'sources': result['sources']
                })

                # Добавляем ответ в чат
                self.add_to_chat("ai", result['answer'], "ai")

                # Показываем источники
                good_sources = [s for s in result['sources'] if s['score'] > 0.2]
                if good_sources:
                    sources_text = "📚 Использованные источники:\n" + "\n".join(
                        [f"   • {s['source']} (релевантность: {s['score']:.3f})"
                         for s in good_sources[:3]]
                    )
                    self.add_to_chat("system", sources_text, "sources")

                # Обновляем статистику производительности
                self.update_perf_stats()

                self.update_status("✅ Ответ получен")

            except Exception as e:
                error_msg = f"❌ Ошибка при обработке запроса: {str(e)}"
                self.add_to_chat("system", error_msg, "error")
                self.update_status("❌ Ошибка обработки")
            finally:
                self.is_processing = False
                self.ask_button.config(state='normal')
                self.progress.stop()
                self.question_entry.focus_set()

        threading.Thread(target=ask_thread, daemon=True).start()
    
    def add_to_chat(self, sender, message, msg_type):
        """Добавляет сообщение в чат с современным форматированием"""
        def update_chat():
            self.chat_display.config(state=tk.NORMAL)
            
            # Стили для разных типов сообщений
            styles = {
                "user": {"color": "#60a5fa", "icon": "👤"},
                "ai": {"color": "#34d399", "icon": "🤖"},
                "system": {"color": "#fbbf24", "icon": "⚙️"},
                "success": {"color": "#34d399", "icon": "✅"},
                "error": {"color": "#f87171", "icon": "❌"},
                "sources": {"color": "#fbbf24", "icon": "📚"}
            }
            
            style = styles.get(msg_type, styles["system"])
            timestamp = datetime.now().strftime("%H:%M")
            
            # Добавляем сообщение с красивым форматированием
            self.chat_display.insert(tk.END, 
                                   f"{style['icon']} [{timestamp}]\n", 
                                   f"sender_{msg_type}")
            
            self.chat_display.insert(tk.END, 
                                   f"{message}\n\n", 
                                   f"message_{msg_type}")
            
            self.chat_display.insert(tk.END, "─" * 60 + "\n", "separator")
            
            self.chat_display.see(tk.END)
            self.chat_display.config(state=tk.DISABLED)
        
        self.root.after(0, update_chat)
    
    def reload_system(self):
        """Перезагружает систему"""
        if self.is_processing:
            messagebox.showwarning("Операция занята", "Дождитесь завершения текущего запроса")
            return
            
        def reload_thread():
            self.progress.start()
            self.update_status("🔄 Перезагрузка...")
            self.add_to_chat("system", "🔄 Перезагрузка модульной системы...", "system")
            
            try:
                if self.rag and self.rag.setup():
                    self.update_status("✅ Система обновлена")
                    self.update_system_info()
                    self.add_to_chat("system", "✅ Модульная система успешно перезагружена!", "success")
                else:
                    self.update_status("❌ Ошибка перезагрузки")
                    self.add_to_chat("system", "❌ Ошибка при перезагрузке", "error")
            except Exception as e:
                self.update_status("❌ Ошибка перезагрузки")
                self.add_to_chat("system", f"❌ Ошибка при перезагрузке: {str(e)}", "error")
            finally:
                self.progress.stop()
        
        threading.Thread(target=reload_thread, daemon=True).start()
    
    def show_detailed_status(self):
        """Показывает детальный статус системы"""
        if self.rag:
            system_info = self.rag.get_system_info()
            
            doc_count = len(set(chunk['source'].split('_chunk_')[0] for chunk in self.rag.chunks)) if self.rag.chunks else 0
            chunk_count = len(self.rag.chunks) if self.rag.chunks else 0
            
            status_info = f"""
📊 Детальная информация о системе:

📁 Документы:
   • Загружено документов: {doc_count}
   • Создано чанков: {chunk_count}
   • Модель эмбеддингов: {system_info['embedding_model']}

🤖 AI Модель:
   • Сервер Ollama: {'✅ Доступен' if self.rag else '❌ Не доступен'}
   • Основная модель: mistral:7b
   • Эмбеддинги: {system_info['embeddings_created']} векторов

🔧 Модули:
"""
            for module_name, status in system_info.get("modules_status", {}).items():
                status_icon = "✅" if status['initialized'] else "❌"
                status_info += f"   • {module_name}: {status_icon} {status['initialized'] and 'Активен' or 'Неактивен'}\n"
            
            # Информация о кэше
            cache_stats = system_info.get("cache_stats", {})
            if cache_stats:
                status_info += f"\n💾 Кэш:\n"
                status_info += f"   • Файлов в кэше: {cache_stats.get('cache_files', 0)}\n"
                status_info += f"   • Размер кэша: {cache_stats.get('total_size_mb', 0)} MB\n"
                status_info += f"   • Hit rate: {cache_stats.get('hit_rate', 0) * 100:.1f}%\n"
            
            messagebox.showinfo("Статус системы", status_info)
        else:
            messagebox.showwarning("Статус", "❌ Система не инициализирована")
    
    def show_modules_info(self):
        """Показывает подробную информацию о модулях"""
        if self.rag:
            system_info = self.rag.get_system_info()
            
            modules_info = "🔧 Детальная информация о модулях:\n\n"
            
            for module_name, status in system_info.get("modules_status", {}).items():
                modules_info += f"📦 {module_name}:\n"
                modules_info += f"   Статус: {'✅ Инициализирован' if status['initialized'] else '❌ Ошибка'}\n"
                
                # Специфическая информация для каждого модуля
                if module_name == "embedding_cache":
                    cache_stats = system_info.get("cache_stats", {})
                    modules_info += f"   Кэш: {'✅ Включен' if cache_stats.get('enabled') else '❌ Выключен'}\n"
                    modules_info += f"   Файлов в кэше: {cache_stats.get('cache_files', 0)}\n"
                    modules_info += f"   Размер кэша: {cache_stats.get('total_size_mb', 0)} MB\n"
                    modules_info += f"   Hit rate: {cache_stats.get('hit_rate', 0) * 100:.1f}%\n"
                    modules_info += f"   Hits/Misses: {cache_stats.get('hits', 0)}/{cache_stats.get('misses', 0)}\n"
                
                elif module_name == "smart_chunker":
                    chunk_stats = system_info.get("chunking_stats", {})
                    modules_info += f"   Всего чанков: {chunk_stats.get('total_chunks', 0)}\n"
                    modules_info += f"   Средняя длина: {chunk_stats.get('avg_word_count', 0):.1f} слов\n"
                    modules_info += f"   Типы чанков: {chunk_stats.get('chunk_types', {})}\n"
                
                modules_info += "\n"
            
            # Добавляем информацию о здоровье системы
            health_info = system_info.get("modules_health", {})
            modules_info += "❤️ Здоровье системы:\n"
            for module_name, health in health_info.items():
                status_icon = "✅" if health.get('status') == 'healthy' else "❌"
                modules_info += f"   {status_icon} {module_name}: {health.get('status', 'unknown')}\n"
            
            messagebox.showinfo("Информация о модулях", modules_info)
        else:
            messagebox.showwarning("Модули", "❌ Система не инициализирована")
    
    def show_documents(self):
        """Показывает список документов с детальной информацией"""
        if self.rag and self.rag.chunks:
            sources = {}
            for chunk in self.rag.chunks:
                doc_name = chunk['source'].split('_chunk_')[0]
                if doc_name not in sources:
                    sources[doc_name] = 0
                sources[doc_name] += 1
            
            docs_text = "📚 Загруженные документы:\n\n"
            for doc_name, chunk_count in sources.items():
                docs_text += f"   📄 {doc_name}\n      └── {chunk_count} чанков\n\n"
            
            messagebox.showinfo("Документы", docs_text)
        else:
            messagebox.showinfo("Документы", "📭 Документы не загружены")
    
    def clear_chat(self):
        """Очищает историю чата"""
        if self.is_processing:
            messagebox.showwarning("Операция занята", "Дождитесь завершения текущего запроса")
            return
            
        if messagebox.askyesno("Очистка чата", 
                              "Вы уверены, что хотите очистить историю диалога?"):
            self.chat_display.config(state=tk.NORMAL)
            self.chat_display.delete(1.0, tk.END)
            self.chat_display.config(state=tk.DISABLED)
            self.chat_history.clear()
            self.add_to_chat("system", "🧹 История чата очищена", "success")
    
    def clear_cache(self):
        """Очищает кэш эмбеддингов"""
        if self.rag:
            if messagebox.askyesno("Очистка кэша", 
                                  "Вы уверены, что хотите очистить кэш эмбеддингов?\n\nЭто ускорит следующий запуск, но текущие эмбеддинги будут пересозданы."):
                if self.rag.clear_cache():
                    messagebox.showinfo("Успех", "✅ Кэш эмбеддингов очищен")
                    self.add_to_chat("system", "🗑️ Кэш эмбеддингов очищен", "success")
                else:
                    messagebox.showerror("Ошибка", "❌ Не удалось очистить кэш")
        else:
            messagebox.showwarning("Ошибка", "❌ Система не инициализирована")
    
    def export_chat(self):
        """Экспортирует историю чата в файл"""
        if not self.chat_history:
            messagebox.showinfo("Экспорт", "История чата пуста")
            return
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("Text files", "*.txt"), ("All files", "*.*")],
            title="Сохранить историю чата"
        )
        
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(self.chat_history, f, ensure_ascii=False, indent=2)
                messagebox.showinfo("Успех", f"✅ История чата сохранена в {filename}")
            except Exception as e:
                messagebox.showerror("Ошибка", f"❌ Не удалось сохранить файл: {str(e)}")
    
    def exit_app(self):
        """Выход из приложения"""
        if self.is_processing:
            if not messagebox.askyesno("Выход", 
                                      "Идет обработка запроса. Вы уверены, что хотите выйти?"):
                return
        
        if messagebox.askokcancel("Выход", 
                                 "Вы уверены, что хотите выйти из приложения?"):
            self.root.destroy()
    
    def update_status(self, message):
        """Обновляет статус бар"""
        def update():
            self.status_var.set(message)
        
        self.root.after(0, update)
    
    def update_system_info(self):
        """Обновляет информацию о системе"""
        def update():
            if self.rag and self.rag.chunks:
                sources = set(chunk['source'].split('_chunk_')[0] for chunk in self.rag.chunks)
                
                self.system_info_labels['doc_count'].config(
                    text=str(len(sources)), 
                    fg=self.colors['success']
                )
                self.system_info_labels['chunk_count'].config(
                    text=str(len(self.rag.chunks)), 
                    fg=self.colors['success']
                )
                self.system_info_labels['model_status'].config(
                    text="✅ Активна", 
                    fg=self.colors['success']
                )
                self.system_info_labels['ollama_status'].config(
                    text="✅ Доступен", 
                    fg=self.colors['success']
                )
                
                # Информация о кэше
                system_info = self.rag.get_system_info()
                cache_stats = system_info.get("cache_stats", {})
                if cache_stats.get('enabled'):
                    hit_rate = cache_stats.get('hit_rate', 0) * 100
                    cache_text = f"{cache_stats.get('cache_files', 0)} файлов ({hit_rate:.1f}% hit)"
                    self.system_info_labels['cache_status'].config(
                        text=cache_text,
                        fg="#10b981" if hit_rate > 50 else "#f59e0b"
                    )
                else:
                    self.system_info_labels['cache_status'].config(
                        text="Выключен",
                        fg=self.colors['text_secondary']
                    )
        
        self.root.after(0, update)

def main():
    # Создаем главное окно
    root = tk.Tk()
    
    # Создаем и запускаем приложение
    app = ModernAIAgentUI(root)
    
    # Настраиваем стили текста в чате
    chat_styles = {
        "sender_user": {'foreground': '#60a5fa', 'font': ('Segoe UI', 9, 'bold')},
        "message_user": {'foreground': '#dbeafe', 'font': ('Segoe UI', 10)},
        "sender_ai": {'foreground': '#34d399', 'font': ('Segoe UI', 9, 'bold')},
        "message_ai": {'foreground': '#d1fae5', 'font': ('Segoe UI', 10)},
        "sender_system": {'foreground': '#fbbf24', 'font': ('Segoe UI', 9, 'bold')},
        "message_system": {'foreground': '#fef3c7', 'font': ('Segoe UI', 10)},
        "sender_success": {'foreground': '#34d399', 'font': ('Segoe UI', 9, 'bold')},
        "message_success": {'foreground': '#d1fae5', 'font': ('Segoe UI', 10)},
        "sender_error": {'foreground': '#f87171', 'font': ('Segoe UI', 9, 'bold')},
        "message_error": {'foreground': '#fecaca', 'font': ('Segoe UI', 10)},
        "sender_sources": {'foreground': '#fbbf24', 'font': ('Segoe UI', 9, 'bold')},
        "message_sources": {'foreground': '#fef3c7', 'font': ('Segoe UI', 9)},
        "separator": {'foreground': '#374151', 'font': ('Segoe UI', 8)}
    }
    
    for style_name, style_config in chat_styles.items():
        app.chat_display.tag_configure(style_name, **style_config)
    
    # Запускаем приложение
    root.mainloop()

if __name__ == "__main__":
    main()