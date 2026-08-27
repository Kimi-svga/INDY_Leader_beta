FROM python:3.11-slim

# Устанавливаем рабочую директорию
WORKDIR /app

# Копируем зависимости
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем код
COPY . .

# Создаём папку для логов
RUN mkdir -p logs

# Указываем порт
EXPOSE 8000

# Запускаем бета-бота
CMD ["python", "bot_beta.py"] 
