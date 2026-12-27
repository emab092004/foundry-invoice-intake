# Start from official lightweight Python 3.12 on Linux
FROM python:3.12-slim

# Work inside /app inside the container
WORKDIR /app

# Install Python libraries first (cached if requirements.txt doesn't change)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy your FastAPI Python package into the container
COPY app/ ./app/

# Expose port 8000 and run FastAPI with uvicorn
# 0.0.0.0 is required inside Docker so Windows outside the container can reach it!
EXPOSE 8000
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000"]