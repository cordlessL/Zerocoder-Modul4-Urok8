#!/usr/bin/env python
"""Скрипт для запуска приложения"""
import uvicorn
import config

if __name__ == "__main__":
    print(f"Запуск сервера на http://{config.HOST}:{config.PORT}")
    print(f"Веб-интерфейс: http://localhost:{config.PORT}")
    print(f"API документация: http://localhost:{config.PORT}/docs")
    uvicorn.run(
        "main:app",
        host=config.HOST,
        port=config.PORT,
        reload=True
    )
