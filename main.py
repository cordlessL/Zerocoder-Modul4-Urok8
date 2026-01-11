"""FastAPI приложение для мониторинга конкурентов"""
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, HttpUrl
from typing import Optional
import os

from services.openai_service import OpenAIService
from services.history_service import HistoryService
from services.parser_service import ParserService

app = FastAPI(
    title="Мониторинг конкурентов API",
    description="Мультимодальное приложение для анализа конкурентов",
    version="1.0.0"
)

# Инициализация сервисов
try:
    openai_service = OpenAIService()
except ValueError as e:
    print(f"Предупреждение: {e}")
    openai_service = None

history_service = HistoryService()
parser_service = ParserService()

# Монтируем статические файлы
if os.path.exists("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")


class TextAnalysisRequest(BaseModel):
    text: str


class ParseRequest(BaseModel):
    url: HttpUrl


@app.get("/", response_class=HTMLResponse)
async def root():
    """Главная страница с веб-интерфейсом"""
    html_path = "static/index.html"
    if os.path.exists(html_path):
        with open(html_path, 'r', encoding='utf-8') as f:
            return f.read()
    return """
    <html>
        <head><title>Мониторинг конкурентов</title></head>
        <body>
            <h1>API работает!</h1>
            <p>Откройте /static/index.html для веб-интерфейса</p>
            <p>Документация API: <a href="/docs">/docs</a></p>
        </body>
    </html>
    """


@app.post("/analyze_text")
async def analyze_text(request: TextAnalysisRequest):
    """Анализ конкурентного текста"""
    if not openai_service:
        raise HTTPException(status_code=500, detail="OpenAI сервис не настроен")
    
    result = await openai_service.analyze_text(request.text)
    
    # Сохраняем в историю
    history_service.add_request(
        "text_analysis",
        request.text,
        result
    )
    
    return result


@app.post("/analyze_image")
async def analyze_image(file: UploadFile = File(...)):
    """Анализ изображения конкурента"""
    if not openai_service:
        raise HTTPException(status_code=500, detail="OpenAI сервис не настроен")
    
    # Читаем файл
    image_data = await file.read()
    
    # Проверяем формат
    if not file.content_type or not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="Файл должен быть изображением")
    
    result = await openai_service.analyze_image(image_data, file.filename, file.content_type)
    
    # Сохраняем в историю
    history_service.add_request(
        "image_analysis",
        f"Изображение: {file.filename}",
        result
    )
    
    return result


@app.post("/parse_demo")
async def parse_demo(request: ParseRequest):
    """Парсинг веб-страницы и анализ контента"""
    if not openai_service:
        raise HTTPException(status_code=500, detail="OpenAI сервис не настроен")
    
    # Парсим URL
    parse_result = await parser_service.parse_url(str(request.url))
    
    if parse_result.get("status") != "success":
        return parse_result
    
    # Анализируем извлеченный контент
    analysis_result = await openai_service.analyze_parsed_content(
        parse_result.get("title", ""),
        parse_result.get("h1", ""),
        parse_result.get("first_paragraph", ""),
        parse_result.get("meta_description", ""),
        parse_result.get("page_text", "")
    )
    
    # Объединяем результаты
    result = {
        "parse_result": parse_result,
        "analysis": analysis_result
    }
    
    # Сохраняем в историю
    history_service.add_request(
        "url_parse",
        str(request.url),
        result
    )
    
    return result


@app.get("/history")
async def get_history():
    """Получение истории запросов"""
    history = history_service.get_history()
    return {
        "status": "success",
        "count": len(history),
        "history": history
    }


@app.get("/health")
async def health():
    """Проверка здоровья сервиса"""
    return {
        "status": "ok",
        "openai_configured": openai_service is not None
    }


@app.on_event("shutdown")
async def shutdown_event():
    """Закрытие браузера при завершении приложения"""
    await parser_service.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
