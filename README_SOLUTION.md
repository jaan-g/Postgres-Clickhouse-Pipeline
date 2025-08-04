# AdTech Data Pipeline: PostgreSQL to ClickHouse

This project demonstrates a complete, production-ready ETL (Extract, Transform, Load) pipeline that moves advertising campaign data from a transactional PostgreSQL database to a high-performance ClickHouse analytical data warehouse.

The solution is containerized with Docker, automates database schema management, and follows a robust, incremental batch processing strategy to enable fast and efficient analytics on key business metrics like Click-Through Rates (CTR) and budget utilization.

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [How to Run the Solution](#how-to-run-the-solution)
  - [Prerequisites](#prerequisites)
  - [1. Start the Services](#1-start-the-services)
  - [2. Seed the Database](#2-seed-the-database)
  - [3. Run the ETL Pipeline](#3-run-the-etl-pipeline)
  - [4. Analyze the Data](#4-analyze-the-data)
- [Design Decisions & Trade-offs](#design-decisions--trade-offs)
  - [Pipeline Architecture](#pipeline-architecture)
  - [Data Synchronization & Updates](#data-synchronization--updates)
  - [Implementation Quality](#implementation-quality)
- [Project Structure](#project-structure)
- [Future Improvements](#future-improvements)

---

## Architecture Overview

The system is composed of four key services orchestrated by Docker Compose:

1.  **PostgreSQL (`psql_source`)**: The source **OLTP (Online Transaction Processing)** database. This represents a standard production application database where raw data about advertisers, campaigns, impressions, and clicks is generated and stored.

2.  **Flyway (`db_migrations`)**: An automated database migration tool. On startup, it connects to PostgreSQL and executes the SQL scripts found in the `/migrations` directory to ensure the source database schema is correctly created before any application tries to use it.

3.  **ClickHouse (`ch_analytics`)**: The destination **OLAP (Online Analytical Processing)** data warehouse. Its columnar storage engine is optimized for the high-speed analytical queries needed to calculate KPIs.

4.  **Python ETL Pipeline (`data_pipeline`)**: A custom Python application that acts as the pipeline's "engine." It connects to both databases and performs the work of extracting, transforming, and loading the data.

The data flows in a clear, sequential path:

```
+----------------+      +-------------------+      +---------------------+      +----------------+
|                |      |                   |      |    Python ETL       |      |                |
|  Flyway        |----->|  PostgreSQL       |<---->|    (data_pipeline)  |----->|   ClickHouse   |
|  (Applies DDL) |      |  (Source OLTP)    |      |                     |      |  (Dest. OLAP)  |
|                |      |                   |      |                     |      |                |
+----------------+      +-------------------+      +---------------------+      +----------------+
```

## How to Run the Solution

### Prerequisites

*   Docker
*   Docker Compose

### 1. Start the Services

From the project's root directory, start all services in the background. The `--build` flag ensures that the latest version of your pipeline code is used to create the Docker image.

```bash
docker-compose up --build -d
```
<!-- This command will:
- Start the PostgreSQL and ClickHouse containers.
- Run the Flyway container, which will create the necessary tables in PostgreSQL and then exit.
- Start the `data_pipeline` container, which will wait for the databases to be ready. -->

### 2. Seed the Database

<!-- To give the pipeline some data to work with, run the seeder application. This script connects to the running PostgreSQL container and populates it with test data. -->

*(Note: Ensure you have your local Python dependencies like `psycopg` `cliuckhouse-driver` installed, ideally in a virtual environment.)*

```bash
python seed/main.py --advertisers 5 --campaigns 10 --impressions 200
```
Your PostgreSQL database now contains fresh data.

### 3. Run the ETL Pipeline

The `data_pipeline` container is already running, but its main script is a single-run batch job. To trigger an ETL run manually, simply restart the service.

```bash
docker-compose restart data_pipeline
```
You can then watch its progress with the logs command:
```bash
docker-compose logs -f data_pipeline
```
You will see logs indicating that it's connecting, finding new data, and loading it into ClickHouse.

### 4. Analyze the Data

Once the pipeline has completed its run, you can connect to your new data warehouse to run analytics.

1.  **Connect to the ClickHouse CLI:**
    ```bash
    docker exec -it ch_analytics clickhouse-client -u clickhouse --password clickhouse
    ```

2.  **Run KPI Queries:**
    You are now inside the ClickHouse client. You can run SQL queries to get insights from your data. See the `kpi_queries.sql` file for examples.
    ```sql
    USE ads;

    -- Calculate CTR by campaign
    SELECT
        c.name AS campaign_name,
        countIf(e.event_type = 'click') AS clicks,
        countIf(e.event_type = 'impression') AS impressions,
        if(impressions > 0, round(clicks * 100.0 / impressions, 2), 0) AS ctr_pct
    FROM ads.fact_events AS e
    LEFT JOIN ads.campaign_dim AS c ON e.campaign_id = c.id
    GROUP BY campaign_name
    ORDER BY ctr_pct DESC;
    ```

## Design Decisions & Trade-offs

### Pipeline Architecture

This project implements a **batch ETL** architecture. This classic pattern was chosen for its reliability, simplicity, and efficiency for analytics use cases where near real-time data is not a strict requirement.

*   **Choice of Tools:** The stack (Python, PostgreSQL, ClickHouse, Docker) was chosen to reflect a modern, standard, and open-source data engineering environment. Each tool is used for what it does best.
*   **Trade-off:** This is not a real-time streaming pipeline. The data latency in the warehouse is determined by how frequently the batch job is run. For use cases requiring second-level latency, a more complex architecture involving a streaming platform like Kafka and a stream processor like Flink would be necessary (see [Future Improvements](#future-improvements)).

### Data Synchronization & Updates

The core of the pipeline is its **incremental, high-watermark synchronization** strategy.

*   **Approach:** The pipeline does not perform full table copies. Instead, it queries the destination (ClickHouse) to find the timestamp of the last record it received. It then queries the source (PostgreSQL) for only the records that are newer than that timestamp. This is highly efficient and scalable.
*   **State Management:** The "state" of the pipeline is stored implicitly in the destination database itself. This is a very reliable pattern because the data and the state are transactionally consistent, preventing issues like duplicate processing that can arise from managing state in external files.
*   **Handling Updates:** Updates to dimension tables (e.g., a campaign budget change) are handled elegantly by leveraging ClickHouse's **`ReplacingMergeTree`** engine. The pipeline simply inserts the new/updated batch, and the database engine automatically de-duplicates records, keeping only the most recent version based on the `updated_at` timestamp. This simplifies the Python code significantly.

### Implementation Quality

*   **Reliability & Idempotency:** The high-watermark strategy makes the pipeline idempotent—it can be run multiple times without creating duplicate data or changing the outcome. The use of `depends_on` in Docker Compose ensures a reliable startup sequence.
*   **Efficiency:** Database connections are opened once per ETL run and passed between functions (**Dependency Injection**), avoiding the high overhead of repeatedly opening and closing network connections. All data is loaded in efficient batches.
*   **Error Handling & Monitoring:** The application uses Python's standard `logging` module to provide clear, timestamped logs, which serve as the primary monitoring tool. The main orchestration logic is wrapped in a `try...finally` block to ensure database connections are always closed safely.
*   **Trade-off:** The current implementation lacks automatic retries for transient network errors and uses a passive logging approach. A production system could be enhanced by adding a retry library (like `tenacity`) to database clients and integrating with a dedicated monitoring stack (like Prometheus/Grafana) for active alerting.

## Project Structure

The project is organized into two main applications:
*   **`seed/`**: A standalone Python application for populating the source PostgreSQL database with test data.
*   **The ETL Pipeline**: A modular Python application responsible for moving data. Its logic is split into clear, single-responsibility modules:
    *   `clients.py`: Manages database connections.
    *   `extract.py`: Handles reading data from PostgreSQL.
    *   `transform.py`: Contains data transformation logic (e.g., getting watermarks).
    *   `load.py`: Handles writing data to ClickHouse.
    *   `orchestrator.py`: The central "engine" that calls other modules in the correct sequence.
    *   `pipeline.py`: The main entry point for the application.

## Future Improvements

*   **Real-Time Transformation:** The final `fact_events` table is currently built in a batch step. For lower latency, a ClickHouse **Materialized View** could be implemented. This would move the transformation logic into the database itself, allowing it to happen automatically and in near real-time as raw data streams in.
*   **Workflow Orchestration:** The pipeline is currently run manually. In a production environment, it would be orchestrated by a dedicated scheduler like **Apache Airflow** or a simple **cron** job to run automatically on a defined schedule (e.g., every 15 minutes).
*   **Configuration Management:** Secrets and configuration are currently managed in `docker-compose.yml`. In production, these should be managed with a more secure tool like HashiCorp Vault, AWS Secrets Manager, or Kubernetes Secrets.