FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=ca,target=/run/secrets/ca.pem if [ -f /run/secrets/ca.pem ]; then export PIP_CERT=/run/secrets/ca.pem; fi; pip install --no-cache-dir -r requirements.txt
COPY estate estate
COPY web web
COPY sample sample
RUN useradd -m agent && mkdir /storage && chown agent /storage && chmod -R a+rX estate web sample
ENV LEAD_DB=/storage/leads.sqlite
USER agent
EXPOSE 7860
CMD ["uvicorn","estate.api:app","--host","0.0.0.0","--port","7860"]
