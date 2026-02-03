# Custom Airflow Image with Pre-installed Dependencies
# Extends official Apache Airflow image with dbt and project dependencies

FROM apache/airflow:2.10.4-python3.11

# Switch to root to install system packages
USER root

# Install system dependencies if needed
RUN apt-get update \
  && apt-get install -y --no-install-recommends \
         build-essential \
  && apt-get autoremove -yqq --purge \
  && apt-get clean \
  && rm -rf /var/lib/apt/lists/*

# Switch back to airflow user
USER airflow

# Copy requirements files
COPY requirements.txt /requirements.txt
COPY ingestion/requirements.txt /ingestion-requirements.txt
COPY dbt_project/requirements.txt /dbt-requirements.txt

# Install Python dependencies
RUN pip install --no-cache-dir -r /requirements.txt && \
    pip install --no-cache-dir -r /ingestion-requirements.txt && \
    pip install --no-cache-dir -r /dbt-requirements.txt

# Optional: Pre-install dbt packages to avoid downloading on every run
# COPY dbt_project/packages.yml /tmp/packages.yml
# RUN cd /tmp && dbt deps || true

# Set working directory
WORKDIR /opt/airflow
