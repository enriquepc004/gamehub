FROM python:3.13-slim

WORKDIR /srv/fakenodo
RUN pip install --no-cache-dir Flask==3.1.0
COPY app.py .

CMD ["python", "-m", "flask", "--app", "app:app", "run", "--host=0.0.0.0", "--port=5000"]
