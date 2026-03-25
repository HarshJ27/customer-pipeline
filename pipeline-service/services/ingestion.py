import os
import httpx
import dlt
from dlt.sources.rest_api import rest_api_source

MOCK_SERVER_URL = os.getenv("MOCK_SERVER_URL", "http://mock-server:5000")


def fetch_all_customers_paginated() -> list[dict]:
    """Fetch all customers from Flask API, handling pagination manually."""
    all_customers = []
    page = 1
    limit = 10

    with httpx.Client(timeout=30) as client:
        while True:
            response = client.get(
                f"{MOCK_SERVER_URL}/api/customers",
                params={"page": page, "limit": limit}
            )
            response.raise_for_status()
            payload = response.json()

            data = payload.get("data", [])
            all_customers.extend(data)

            total = payload.get("total", 0)
            if len(all_customers) >= total or not data:
                break

            page += 1

    return all_customers


@dlt.resource(name="customers", write_disposition="merge", primary_key="customer_id")
def customers_resource():
    """dlt resource that yields all customer records."""
    records = fetch_all_customers_paginated()
    for record in records:
        yield record


def run_ingestion_pipeline(database_url: str) -> int:
    """
    Run the dlt pipeline to ingest customers from Flask into PostgreSQL.
    Returns the number of records processed.
    """
    pipeline = dlt.pipeline(
        pipeline_name="customer_pipeline",
        destination=dlt.destinations.postgres(database_url),
        dataset_name="public",
    )

    load_info = pipeline.run(customers_resource())

    # Count processed records
    records_count = 0
    for package in load_info.load_packages:
        for job in package.jobs.get("completed_jobs", []):
            records_count += getattr(job, "row_counts", {}).get("customers", 0)

    # Fallback: count from source if dlt doesn't expose row count
    if records_count == 0:
        records_count = len(fetch_all_customers_paginated())

    return records_count
