FROM python:3.9-slim AS prep

WORKDIR /app

COPY main.py /app/main.py
COPY requirements.txt /app/requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

FROM python:3.9-slim AS runtime

COPY --from=prep /usr/local /usr/local
COPY --from=prep /app /app

EXPOSE 5050

ENV FLASK_ENV=development
ENV SECRET_KEY=super_secret_key_12345_do_not_change_this

USER root

CMD ["python", "/app/main.py"]
