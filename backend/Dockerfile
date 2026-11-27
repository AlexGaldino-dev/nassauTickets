FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
RUN chmod +x docker/entrypoint.sh
EXPOSE 5000
ENTRYPOINT ["docker/entrypoint.sh"]
