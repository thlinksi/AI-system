# BookVocab AI - Інструкція запуску

Локальний вебзастосунок на базі Streamlit та Google Gemini API для перевірки перекладу уривків англомовних книг та автоматичного формування контекстного словника.

## Вимоги
- Python 3.10 або новіший
- API-ключ Google Gemini (безкоштовно отримується у Google AI Studio)

## Крок 1. Встановлення залежностей
Відкрийте термінал у папці `solution/` та виконайте:
```bash
pip install -r requirements.txt
```

## Крок 2. Налаштування ключа API
Скопіюйте файл `.env.example` у `.env`:
```bash
cp .env.example .env
```
Відкрийте `.env` та вставте свій ключ:
```env
GEMINI_API_KEY=ключ
```

## Крок 3. Запуск
```bash
python -m streamlit run app.py
```
Після запуску інтерфейс автоматично відкриється у браузері за адресою `http://localhost:8501`.
