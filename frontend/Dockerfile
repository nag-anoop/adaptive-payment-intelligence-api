FROM python:3.12-slim
WORKDIR /app
RUN groupadd --system apix && useradd --system --gid apix --home /app apix
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . /app
RUN chown -R apix:apix /app
USER apix
EXPOSE 8501
CMD ["streamlit", "run", "streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0"]
