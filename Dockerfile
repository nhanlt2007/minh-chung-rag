FROM python:3.12-slim
WORKDIR /site
COPY docs/ ./
USER 10001:10001
EXPOSE 8080
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/lab.json',timeout=3)"
CMD ["python","-m","http.server","8080","--bind","0.0.0.0"]
