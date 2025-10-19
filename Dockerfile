### Stage 1: Build the frontend (Vite)
FROM node:18-alpine AS frontend-build

WORKDIR /frontend

# Install build dependencies
RUN apk add --no-cache python3 make g++

# Copy package files first
COPY package*.json ./

# Install dependencies
RUN npm install

# Copy the rest of the frontend files
COPY . .

# Build
ENV NODE_ENV=production
RUN npm run build

### Stage 2: Build the Python runtime and copy frontend static assets
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8080

# Copy and install Python requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the backend code
COPY main.py .

# Copy the built frontend from the frontend-build stage
COPY --from=frontend-build /frontend/dist ./static

EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
