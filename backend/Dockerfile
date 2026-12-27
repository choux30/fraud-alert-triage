FROM python:3.12-slim
WORKDIR /srv
COPY backend backend
RUN pip install --no-cache-dir ./backend
COPY artifacts artifacts
COPY scripts scripts
CMD ["python","scripts/bootstrap.py"]
