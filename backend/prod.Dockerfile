FROM python:3.13-slim

WORKDIR /backend

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

ENV PYTHONPATH=/backend

COPY . .

CMD ["python", "-m", "app.main"]