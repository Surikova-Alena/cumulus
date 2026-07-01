# Cumulus

Локальная платформа хранения медиафайлов с модулем компьютерного зрения.
Практическая работа: применение нейросетей к задаче классификации сцены
(5 архитектур) и детекции объектов (3 модели).

## Требования

- Docker и Docker Compose

## Запуск

Из корня проекта:

```
docker compose up --build
```

Поднимаются три сервиса: база данных (PostgreSQL), backend (FastAPI),
frontend (React + nginx).

После сборки открыть в браузере:

```
http://localhost:5173
```

Backend доступен на `http://localhost:8088` (для проверки API).

Остановка:

```
docker compose down
```

## Проверка API

```
http://localhost:8088/api/health            — статус сервера
http://localhost:8088/api/trained/results   — метрики классификации
http://localhost:8088/api/trained/det_results — метрики детекции
```

## Веса моделей

Веса обученных моделей уже в комплекте:

- `backend/trained/` — классификация (5 архитектур)
- `backend/trained_det/` — детекция (3 модели)

Дополнительно размещать ничего не нужно. Веса получены дообучением
предобученных моделей в Google Colab (GPU Tesla T4).

## Разделы интерфейса

- Обзор — статистика по медиатеке
- Хранилище — загрузка файлов, папки, автоматическая раскладка по классам
- Анализ — классификация и детекция загруженного изображения, сравнение
  моделей по времени инференса
- Модели — метрики всех обученных моделей (accuracy/precision/recall/F1 для
  классификации; mAP/precision/recall для детекции)

## Стек

- Backend: Python, FastAPI, SQLAlchemy, PostgreSQL
- Компьютерное зрение: PyTorch, torchvision, timm, Ultralytics (YOLOv8, RT-DETR)
- Frontend: React, Vite, nginx
- Развёртывание: Docker Compose

## Структура

```
cumulus/
  backend/        FastAPI-приложение, модули CV, веса моделей
  frontend/       React-приложение
  docker-compose.yml
```

## Порты

- 5173 — веб-интерфейс
- 8088 — backend API
- база данных порт наружу не публикует (внутренняя сеть Docker)