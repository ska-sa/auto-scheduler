FROM python:3.13-slim

WORKDIR /backend

# Set user to root to avoid permission issues
USER root

COPY requirements.txt .

# Upgrade pip to the latest version
RUN python -m pip install --upgrade pip

RUN pip install --no-cache-dir -r requirements.txt

ENV PYTHONPATH=/backend

COPY certs/keycloak-dev-ca.pem /tmp/keycloak-dev-ca.pem
RUN cat /tmp/keycloak-dev-ca.pem >> $(python -c "import certifi; print(certifi.where())")

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
