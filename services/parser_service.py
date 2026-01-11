"""Сервис для парсинга веб-страниц с использованием браузера Chrome через Selenium"""
from bs4 import BeautifulSoup
from typing import Dict, Optional
import config
import asyncio
import sys
import os
from concurrent.futures import ThreadPoolExecutor


class ParserService:
    """Класс для парсинга веб-страниц с использованием Selenium и Chrome"""
    
    def __init__(self):
        self._driver = None
        self._browser_error: Optional[str] = None
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="selenium")
    
    def _init_browser_sync(self):
        """Синхронная инициализация браузера Chrome (выполняется в отдельном потоке)"""
        from selenium import webdriver
        from selenium.webdriver.chrome.service import Service
        from selenium.webdriver.chrome.options import Options
        from webdriver_manager.chrome import ChromeDriverManager
        
        if self._driver is None:
            try:
                print("Инициализация Selenium Chrome...")
                
                # Настройки Chrome
                chrome_options = Options()
                chrome_options.add_argument('--headless')  # Запуск в фоновом режиме
                chrome_options.add_argument('--no-sandbox')
                chrome_options.add_argument('--disable-dev-shm-usage')
                chrome_options.add_argument('--disable-gpu')
                chrome_options.add_argument('--window-size=1920,1080')
                chrome_options.add_argument(f'user-agent={config.PARSER_USER_AGENT}')
                
                # Автоматическая установка ChromeDriver через webdriver-manager
                service = Service(ChromeDriverManager().install())
                
                # Создаем драйвер
                self._driver = webdriver.Chrome(service=service, options=chrome_options)
                
                # Устанавливаем таймауты (увеличиваем для медленных страниц)
                page_load_timeout = max(config.PARSER_TIMEOUT * 2, 60)  # Удваиваем таймаут, минимум 60 секунд
                self._driver.set_page_load_timeout(page_load_timeout)
                self._driver.implicitly_wait(15)  # Неявное ожидание для элементов (увеличено)
                print(f"Таймаут загрузки страницы установлен: {page_load_timeout} секунд")
                
                print("Браузер Chrome успешно запущен через Selenium")
            except Exception as e:
                print(f"Ошибка при инициализации браузера: {e}")
                import traceback
                traceback.print_exc()
                raise
    
    def _close_browser_sync(self):
        """Синхронное закрытие браузера (выполняется в отдельном потоке)"""
        if self._driver:
            try:
                self._driver.quit()
            except Exception as e:
                print(f"Ошибка при закрытии браузера: {e}")
            finally:
                self._driver = None
    
    async def _ensure_browser(self):
        """Инициализация браузера Chrome при первом использовании"""
        if self._driver is None:
            # Проверяем, не было ли ошибки ранее
            if self._browser_error:
                raise RuntimeError(self._browser_error)
            
            try:
                # Используем синхронный Selenium в отдельном потоке
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(self._executor, self._init_browser_sync)
            except Exception as e:
                error_msg = str(e)
                error_type = type(e).__name__
                print(f"Ошибка при инициализации браузера ({error_type}): {error_msg}")
                import traceback
                traceback.print_exc()
                
                if "chromedriver" in error_msg.lower() or "webdriver" in error_msg.lower():
                    error_msg = (
                        "Не удалось запустить Chrome через Selenium.\n"
                        "Убедитесь, что:\n"
                        "1. Google Chrome установлен на системе\n"
                        "2. ChromeDriver будет установлен автоматически через webdriver-manager\n"
                        f"Детали ошибки: {error_msg}"
                    )
                else:
                    error_msg = f"Ошибка инициализации браузера ({error_type}): {error_msg}"
                
                self._browser_error = error_msg
                raise RuntimeError(error_msg) from e
    
    async def _close_browser(self):
        """Закрытие браузера"""
        if self._driver:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(self._executor, self._close_browser_sync)
    
    def _parse_url_sync(self, url: str) -> Dict[str, Optional[str]]:
        """Синхронный парсинг URL (выполняется в отдельном потоке)"""
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.common.exceptions import TimeoutException, WebDriverException
        import time
        
        try:
            # Открываем страницу с обработкой таймаута
            print(f"Открытие страницы: {url}")
            try:
                self._driver.get(url)
            except TimeoutException:
                # Если страница не загрузилась полностью, но частично загружена - продолжаем
                print(f"Предупреждение: страница не загрузилась полностью в течение таймаута, но продолжаем парсинг")
                # Пытаемся получить хотя бы частично загруженный контент
                pass
            
            # Ждем загрузки DOM и JavaScript контента
            try:
                # Ждем, пока body загрузится
                WebDriverWait(self._driver, 15).until(
                    EC.presence_of_element_located(("tag name", "body"))
                )
                print("Body элемент успешно загружен")
            except TimeoutException:
                print("Предупреждение: body не найден в течение таймаута, но продолжаем")
            
            # Дополнительная пауза для загрузки JavaScript контента
            # Увеличена пауза для медленных страниц с динамическим контентом
            time.sleep(5)  # Увеличена до 5 секунд для лучшей загрузки JavaScript
            print("Ожидание завершено, начинаем извлечение контента")
            
            # Получаем HTML после выполнения JavaScript
            html = self._driver.page_source
            
            # Получаем текст страницы (видимый контент)
            try:
                page_text = self._driver.find_element("tag name", "body").text
            except Exception:
                page_text = ""
            
            # Парсим HTML с помощью BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            
            # Извлекаем title
            title_tag = soup.find('title')
            title = title_tag.get_text(strip=True) if title_tag else None
            
            # Извлекаем h1
            h1_tag = soup.find('h1')
            h1 = h1_tag.get_text(strip=True) if h1_tag else None
            
            # Извлекаем первый абзац
            first_paragraph = None
            paragraphs = soup.find_all('p')
            if paragraphs:
                first_paragraph = paragraphs[0].get_text(strip=True)
            
            # Извлекаем мета-описание
            meta_description = None
            meta_desc_tag = soup.find('meta', attrs={'name': 'description'})
            if meta_desc_tag:
                meta_description = meta_desc_tag.get('content', '').strip()
            
            # Получаем основной текст страницы (первые 2000 символов для анализа)
            main_text = page_text[:2000] if page_text else ""
            
            print(f"Парсинг завершен: title={title}, h1={h1}")
            
            return {
                "status": "success",
                "url": url,
                "title": title or "Не найден",
                "h1": h1 or "Не найден",
                "first_paragraph": first_paragraph or "Не найден",
                "meta_description": meta_description or "Не найден",
                "page_text": main_text,  # Текст страницы для анализа ИИ
                "html_length": len(html)  # Длина HTML для информации
            }
        except TimeoutException as e:
            print(f"Ошибка таймаута при парсинге страницы: {e}")
            # Пытаемся получить хотя бы частично загруженный контент
            try:
                html = self._driver.page_source
                if html and len(html) > 100:  # Если есть хотя бы какой-то контент
                    soup = BeautifulSoup(html, 'html.parser')
                    title_tag = soup.find('title')
                    title = title_tag.get_text(strip=True) if title_tag else None
                    
                    return {
                        "status": "success",
                        "url": url,
                        "title": title or "Не найден",
                        "h1": "Не найден",
                        "first_paragraph": "Не найден",
                        "meta_description": "Не найден",
                        "page_text": "",
                        "html_length": len(html),
                        "warning": "Страница загружена частично из-за таймаута"
                    }
            except Exception:
                pass
            
            raise RuntimeError(f"Страница не загрузилась в течение установленного времени ({config.PARSER_TIMEOUT} секунд). Попробуйте увеличить PARSER_TIMEOUT в настройках или проверить доступность сайта.") from e
        except WebDriverException as e:
            print(f"Ошибка WebDriver при парсинге страницы: {e}")
            raise RuntimeError(f"Ошибка при загрузке страницы: {str(e)}") from e
        except Exception as e:
            print(f"Ошибка при парсинге страницы: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    async def parse_url(self, url: str) -> Dict[str, Optional[str]]:
        """Парсинг URL с использованием Chrome браузера и извлечение контента для анализа ИИ"""
        try:
            # Убеждаемся, что браузер запущен
            await self._ensure_browser()
            
            # Выполняем парсинг в отдельном потоке (синхронный код)
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(self._executor, self._parse_url_sync, url)
            return result
            
        except RuntimeError as e:
            # Специальная обработка ошибки отсутствия браузера
            return {
                "status": "error",
                "message": str(e),
                "error_type": "browser_not_installed"
            }
        except Exception as e:
            error_msg = str(e)
            return {
                "status": "error",
                "message": f"Ошибка при парсинге страницы: {error_msg}"
            }
    
    async def close(self):
        """Закрытие браузера (вызывать при завершении работы приложения)"""
        await self._close_browser()
        if self._executor:
            self._executor.shutdown(wait=True)
