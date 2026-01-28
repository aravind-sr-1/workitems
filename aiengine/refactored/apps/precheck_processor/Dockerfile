# Dockerfile for Precheck Processor Application
FROM amr-registry-pre.caas.intel.com/onekit/ai/python:3.11-slim
ENV http_proxy http://proxy-chain.intel.com:911
ENV https_proxy http://proxy-chain.intel.com:912
ENV socks_proxy http://proxy-chain.intel.com:1080
ENV no_proxy intel.com,*.intel.com,.intel.com,10.0.0.0/8,192.168.0.0/16,localhost,127.0.0.0/8,134.134.0.0/16
#install Intel Certificates
ADD http://certificates.intel.com/repository/certificates/Intel%20Root%20Certificate%20Chain%20Base64.zip /usr/local/share/ca-certificates/intelrootcert.zip
ADD http://certificates.intel.com/repository/certificates/IntelSHA2RootChain-Base64.zip /usr/local/share/ca-certificates/intelrootchain.zip
RUN apt-get update
RUN apt-get install unzip -y
RUN apt-get install gcc libkrb5-dev -y
WORKDIR /usr/local/share/ca-certificates
RUN unzip intelrootcert.zip
RUN unzip intelrootchain.zip
RUN rm *.zip
RUN rm *.pem
RUN update-ca-certificates -v

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create config directory
RUN mkdir -p /app/config

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV API_HOST=0.0.0.0
ENV API_PORT=8080

# Expose API port
EXPOSE 8080

# Copy .env.example as reference (actual .env will be mounted or env vars provided by k8s)
COPY .env.example .

# Run the application
CMD ["python", "app.py"]
