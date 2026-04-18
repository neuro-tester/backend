FROM python:3.12.10

WORKDIR /app

ENV PYTHONPATH=/app

RUN apt-get update \
    && apt-get install -y curl \
    && pip install --upgrade pip \
    && pip install --no-cache-dir certifi \
    && curl -k "https://gu-st.ru/content/lending/russian_trusted_root_ca_pem.crt" -w "\n" >> $(python -m certifi) \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir --prefer-binary -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python3", "src/main.py"]