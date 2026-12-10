FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir wheel -r requirements.txt
COPY bot_sencillo.py calculadora.py ./
ENV PYTHONUNBUFFERED=1 XMPP_HOST=prosody BOT_JID=bot@ingserv99 XMPP_CA=/certs/ingserv99.crt
CMD ["python", "bot_sencillo.py"]
