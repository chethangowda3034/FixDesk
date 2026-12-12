FROM python:3.12-slim
ARG FIXDESK_VERSION=dev
ENV FIXDESK_VERSION=${FIXDESK_VERSION}
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt requirements-postgres.txt ./
RUN pip install --no-cache-dir -r requirements-postgres.txt && useradd --system --uid 10001 fixdesk
COPY app ./app
USER 10001
EXPOSE 8000
CMD ["python","-m","uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
