"""Сервис для работы с OpenAI API"""
import base64
import json
import mimetypes
from typing import Optional
from openai import OpenAI
import config


class OpenAIService:
    """Класс для взаимодействия с OpenAI API"""
    
    def __init__(self):
        if not config.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY не установлен в переменных окружения")
        self.client = OpenAI(api_key=config.OPENAI_API_KEY)
        self.model = config.OPENAI_MODEL
    
    async def analyze_text(self, text: str) -> dict:
        """Анализ конкурентного текста"""
        prompt = """Проанализируй следующий текст конкурента и предоставь структурированную аналитику в формате JSON.

ВАЖНО: Ответь ТОЛЬКО валидным JSON объектом без дополнительного текста, markdown разметки или комментариев.

Формат JSON:
{{
    "сильные_стороны": ["список сильных сторон"],
    "слабые_стороны": ["список слабых сторон"],
    "уникальные_предложения": ["список уникальных предложений"],
    "рекомендации": ["рекомендации по улучшению стратегии"],
    "design_score": число_от_0_до_10,
    "competitive_potential": "оценка конкурентного потенциала (низкий/средний/высокий) с кратким обоснованием"
}}

design_score - оценка визуального стиля и дизайна текста/контента от 0 до 10, где:
- 0-3: плохой стиль, устаревший подход
- 4-6: средний стиль, требует улучшений
- 7-8: хороший современный стиль
- 9-10: отличный стиль, премиум уровень

competitive_potential - оценка конкурентного потенциала (низкий/средний/высокий) с кратким обоснованием в 1-2 предложениях.

Текст для анализа:
{text}
"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Ты эксперт по анализу конкурентов и маркетингу. Твоя задача - анализировать текст и возвращать результат ТОЛЬКО в формате валидного JSON объекта. Не добавляй никаких комментариев, объяснений или markdown разметки. Только чистый JSON."},
                    {"role": "user", "content": prompt.format(text=text)}
                ],
                response_format={"type": "json_object"},
                temperature=0.7
            )
            
            result = response.choices[0].message.content
            
            # Проверяем, что результат не пустой
            if not result:
                print("Ошибка: модель вернула пустой ответ")
                return {
                    "status": "error",
                    "message": "Модель вернула пустой ответ. Попробуйте еще раз."
                }
            
            # Очистка от возможных markdown блоков
            original_result = result
            result = result.strip()
            
            # Удаляем markdown блоки кода
            if result.startswith('```'):
                lines = result.split('\n')
                if lines[0].startswith('```'):
                    lines = lines[1:]
                if lines and lines[-1].strip() == '```':
                    lines = lines[:-1]
                result = '\n'.join(lines).strip()
            
            # Логируем для отладки (первые 200 символов)
            print(f"Ответ от модели (первые 200 символов): {result[:200]}")
            
            # Валидация JSON
            try:
                parsed_json = json.loads(result)
                # Дополнительная проверка, что это словарь
                if not isinstance(parsed_json, dict):
                    raise ValueError("Ответ не является JSON объектом")
            except json.JSONDecodeError as e:
                # Логируем полную ошибку для отладки
                print(f"Ошибка парсинга JSON в analyze_text:")
                print(f"  Тип ошибки: {type(e).__name__}")
                print(f"  Сообщение: {e.msg if hasattr(e, 'msg') else str(e)}")
                print(f"  Позиция: {e.pos if hasattr(e, 'pos') else 'неизвестно'}")
                print(f"  Первые 500 символов ответа: {result[:500]}")
                print(f"  Оригинальный ответ (первые 200): {original_result[:200]}")
                
                return {
                    "status": "error",
                    "message": "Модель вернула невалидный JSON. Попробуйте еще раз или используйте другую модель.",
                    "raw_response": result[:500] if result else "Пустой ответ"
                }
            except ValueError as e:
                print(f"Ошибка валидации JSON: {e}")
                print(f"Ответ: {result[:500]}")
                return {
                    "status": "error",
                    "message": "Модель вернула некорректный формат данных. Попробуйте еще раз.",
                    "raw_response": result[:500] if result else "Пустой ответ"
                }
            
            return {
                "status": "success",
                "analysis": parsed_json,  # Возвращаем распарсенный JSON объект, а не строку
                "model": self.model
            }
        except Exception as e:
            # Логируем полную ошибку для отладки
            error_type = type(e).__name__
            error_message = str(e)
            print(f"Ошибка в analyze_text ({error_type}): {error_message}")
            
            # Формируем понятное сообщение об ошибке
            if "JSON" in error_type or "json" in error_message.lower():
                user_message = "Ошибка при обработке ответа от модели. Попробуйте еще раз."
            elif "rate limit" in error_message.lower() or "quota" in error_message.lower():
                user_message = "Превышен лимит запросов. Попробуйте позже."
            elif "authentication" in error_message.lower() or "api key" in error_message.lower():
                user_message = "Ошибка аутентификации. Проверьте API ключ."
            else:
                user_message = "Произошла ошибка при обращении к модели. Попробуйте еще раз."
            
            return {
                "status": "error",
                "message": user_message
            }
    
    async def analyze_image(self, image_data: bytes, filename: Optional[str] = None, content_type: Optional[str] = None) -> dict:
        """Анализ изображения конкурента"""
        # Конвертируем изображение в base64
        image_base64 = base64.b64encode(image_data).decode('utf-8')
        
        # Определяем MIME тип
        if content_type and content_type.startswith('image/'):
            mime_type = content_type
        elif filename:
            mime_type, _ = mimetypes.guess_type(filename)
            if not mime_type or not mime_type.startswith('image/'):
                mime_type = 'image/jpeg'  # По умолчанию
        else:
            mime_type = 'image/jpeg'  # По умолчанию
        
        prompt = """Проанализируй это изображение конкурента (баннер, сайт, упаковка товара) и предоставь структурированную аналитику в формате JSON:
        
        {{
            "описание": "детальное описание изображения",
            "маркетинговые_инсайты": ["список маркетинговых инсайтов"],
            "визуальный_стиль": "оценка визуального стиля конкурента",
            "рекомендации": ["рекомендации по улучшению"],
            "design_score": число_от_0_до_10,
            "competitive_potential": "оценка конкурентного потенциала (низкий/средний/высокий) с кратким обоснованием"
        }}
        
        design_score - оценка визуального стиля и дизайна изображения от 0 до 10, где:
        - 0-3: плохой дизайн, устаревший стиль
        - 4-6: средний дизайн, требует улучшений
        - 7-8: хороший современный дизайн
        - 9-10: отличный дизайн, премиум уровень
        
        competitive_potential - оценка конкурентного потенциала (низкий/средний/высокий) с кратким обоснованием в 1-2 предложениях.
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{mime_type};base64,{image_base64}"
                                }
                            }
                        ]
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.7,
                max_tokens=1000
            )
            
            result = response.choices[0].message.content
            
            # Очистка от возможных markdown блоков
            if result:
                result = result.strip()
                if result.startswith('```'):
                    lines = result.split('\n')
                    if lines[0].startswith('```'):
                        lines = lines[1:]
                    if lines and lines[-1].strip() == '```':
                        lines = lines[:-1]
                    result = '\n'.join(lines).strip()
            
            # Валидация и парсинг JSON
            try:
                parsed_json = json.loads(result)
                # Дополнительная проверка, что это словарь
                if not isinstance(parsed_json, dict):
                    raise ValueError("Ответ не является JSON объектом")
            except json.JSONDecodeError as e:
                print(f"Ошибка парсинга JSON в analyze_image: {e}")
                print(f"Первые 500 символов ответа: {result[:500] if result else 'Пустой ответ'}")
                return {
                    "status": "error",
                    "message": "Модель вернула невалидный JSON. Попробуйте еще раз или используйте другую модель.",
                    "raw_response": result[:500] if result else "Пустой ответ"
                }
            except ValueError as e:
                print(f"Ошибка валидации JSON: {e}")
                print(f"Ответ: {result[:500] if result else 'Пустой ответ'}")
                return {
                    "status": "error",
                    "message": "Модель вернула некорректный формат данных. Попробуйте еще раз.",
                    "raw_response": result[:500] if result else "Пустой ответ"
                }
            
            return {
                "status": "success",
                "analysis": parsed_json,  # Возвращаем распарсенный JSON объект, а не строку
                "model": self.model,
                "filename": filename
            }
        except Exception as e:
            # Логируем полную ошибку для отладки
            error_type = type(e).__name__
            error_message = str(e)
            print(f"Ошибка в analyze_text ({error_type}): {error_message}")
            
            # Формируем понятное сообщение об ошибке
            if "JSON" in error_type or "json" in error_message.lower():
                user_message = "Ошибка при обработке ответа от модели. Попробуйте еще раз."
            elif "rate limit" in error_message.lower() or "quota" in error_message.lower():
                user_message = "Превышен лимит запросов. Попробуйте позже."
            elif "authentication" in error_message.lower() or "api key" in error_message.lower():
                user_message = "Ошибка аутентификации. Проверьте API ключ."
            else:
                user_message = "Произошла ошибка при обращении к модели. Попробуйте еще раз."
            
            return {
                "status": "error",
                "message": user_message
            }
    
    async def analyze_parsed_content(self, title: str, h1: str, first_paragraph: str, 
                                     meta_description: str = "", page_text: str = "") -> dict:
        """Анализ контента, извлеченного с веб-страницы"""
        content = f"""
        Заголовок страницы (title): {title}
        Заголовок H1: {h1}
        Мета-описание: {meta_description}
        Первый абзац: {first_paragraph}
        """
        
        # Добавляем текст страницы, если он есть
        if page_text:
            content += f"\n\nОсновной текст страницы:\n{page_text}"
        
        prompt = """Проанализируй контент с веб-страницы конкурента и предоставь структурированную аналитику в формате JSON:
        
        {{
            "сильные_стороны": ["список сильных сторон"],
            "слабые_стороны": ["список слабых сторон"],
            "уникальные_предложения": ["список уникальных предложений"],
            "рекомендации": ["рекомендации по улучшению стратегии"],
            "ключевые_слова": ["ключевые слова и фразы"],
            "целевая_аудитория": "описание целевой аудитории на основе контента",
            "маркетинговые_приемы": ["используемые маркетинговые приемы и техники"],
            "design_score": число_от_0_до_10,
            "competitive_potential": "оценка конкурентного потенциала (низкий/средний/высокий) с кратким обоснованием"
        }}
        
        design_score - оценка визуального стиля и дизайна сайта от 0 до 10, где:
        - 0-3: плохой дизайн, устаревший стиль
        - 4-6: средний дизайн, требует улучшений
        - 7-8: хороший современный дизайн
        - 9-10: отличный дизайн, премиум уровень
        
        competitive_potential - оценка конкурентного потенциала (низкий/средний/высокий) с кратким обоснованием в 1-2 предложениях.
        
        Контент для анализа:
        {{content}}
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Ты эксперт по анализу конкурентов и маркетингу. Отвечай только валидным JSON."},
                    {"role": "user", "content": prompt.format(content=content)}
                ],
                response_format={"type": "json_object"},
                temperature=0.7
            )
            
            result = response.choices[0].message.content
            
            # Очистка от возможных markdown блоков
            if result:
                result = result.strip()
                if result.startswith('```'):
                    lines = result.split('\n')
                    if lines[0].startswith('```'):
                        lines = lines[1:]
                    if lines and lines[-1].strip() == '```':
                        lines = lines[:-1]
                    result = '\n'.join(lines).strip()
            
            # Валидация и парсинг JSON
            parsed_json = None
            try:
                parsed_json = json.loads(result)
                # Дополнительная проверка, что это словарь
                if not isinstance(parsed_json, dict):
                    raise ValueError("Ответ не является JSON объектом")
                
                # Логируем успешный парсинг
                print(f"JSON успешно распарсен. Ключи: {list(parsed_json.keys())}")
            except json.JSONDecodeError as e:
                print(f"Ошибка парсинга JSON в analyze_parsed_content: {e}")
                print(f"Первые 500 символов ответа: {result[:500] if result else 'Пустой ответ'}")
                return {
                    "status": "error",
                    "message": "Модель вернула невалидный JSON. Попробуйте еще раз или используйте другую модель.",
                    "raw_response": result[:500] if result else "Пустой ответ"
                }
            except ValueError as e:
                print(f"Ошибка валидации JSON: {e}")
                print(f"Ответ: {result[:500] if result else 'Пустой ответ'}")
                return {
                    "status": "error",
                    "message": "Модель вернула некорректный формат данных. Попробуйте еще раз.",
                    "raw_response": result[:500] if result else "Пустой ответ"
                }
            except KeyError as e:
                print(f"KeyError при обработке JSON: {e}")
                if parsed_json:
                    print(f"Распарсенный JSON: {parsed_json}")
                print(f"Исходный ответ (первые 500 символов): {result[:500] if result else 'Пустой ответ'}")
                raise
            
            return {
                "status": "success",
                "analysis": parsed_json,  # Возвращаем распарсенный JSON объект, а не строку
                "model": self.model
            }
        except Exception as e:
            # Логируем полную ошибку для отладки
            error_type = type(e).__name__
            error_message = str(e)
            print(f"Ошибка в analyze_parsed_content ({error_type}): {error_message}")
            import traceback
            traceback.print_exc()
            
            # Формируем понятное сообщение об ошибке
            if "JSON" in error_type or "json" in error_message.lower():
                user_message = "Ошибка при обработке ответа от модели. Попробуйте еще раз."
            elif "rate limit" in error_message.lower() or "quota" in error_message.lower():
                user_message = "Превышен лимит запросов. Попробуйте позже."
            elif "authentication" in error_message.lower() or "api key" in error_message.lower():
                user_message = "Ошибка аутентификации. Проверьте API ключ."
            else:
                user_message = "Произошла ошибка при обращении к модели. Попробуйте еще раз."
            
            return {
                "status": "error",
                "message": user_message
            }
