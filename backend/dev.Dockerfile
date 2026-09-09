FROM python:3.13-slim

WORKDIR /backend

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY certs/keycloak-dev-ca.pem /tmp/keycloak-dev-ca.pem
RUN cat /tmp/keycloak-dev-ca.pem >> $(python -c "import certifi; print(certifi.where())")

COPY . .

CMD ["python", "-m", "app.main"]
