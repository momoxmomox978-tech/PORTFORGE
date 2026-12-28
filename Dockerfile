FROM python:3.12.16-alpine3.25
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORTFORGE_HOST=0.0.0.0 PORTFORGE_PORT=8080
WORKDIR /app
COPY portforge/app.py /app/app.py
RUN adduser -D -H -u 10001 labuser
USER labuser
EXPOSE 8080
CMD ["python", "/app/app.py"]
