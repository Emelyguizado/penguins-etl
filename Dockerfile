# 1. Start from a small official Python image that uses Linux.
FROM python:3.14-slim

# Information about the image (OCI labels).
# "source" connects the image on ghcr.io to your GitHub repository.
LABEL org.opencontainers.image.source="https://github.com/Emelyguizado/penguins-etl" \
      org.opencontainers.image.description="ETL pipeline for the Palmer Penguins dataset" \
      org.opencontainers.image.licenses="MIT"

# 2. Do not write .pyc cache files, and show print() output immediately.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 3. Use /app as the work folder in the container.
WORKDIR /app

# 4. Copy only requirements.txt first, then install the packages.
#    Docker keeps the result of each step (a "layer").
#    If you change only your code, Docker does not install pandas again.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy the code, the tests, and the data into the image.
COPY src/ src/
COPY tests/ tests/
COPY data/ data/

# 6. The default command: run the pipeline.
#    "-m src.pipeline" runs the file as a module from /app.
#    This is the same import style that your tests use ("from src.pipeline import ...").
CMD ["python", "-m", "src.pipeline"]
