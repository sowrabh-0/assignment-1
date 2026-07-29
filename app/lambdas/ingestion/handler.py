"""Start an incremental Bedrock ingestion job after S3 document changes."""

from __future__ import annotations

import logging
import os
from typing import Any

import boto3
from botocore.exceptions import ClientError

LOGGER = logging.getLogger()
LOGGER.setLevel(logging.INFO)

BEDROCK_AGENT = boto3.client("bedrock-agent")
KNOWLEDGE_BASE_ID = os.environ["KNOWLEDGE_BASE_ID"]
DATA_SOURCE_ID = os.environ["DATA_SOURCE_ID"]


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    records = event.get("Records") or []
    changed_keys = [
        record.get("s3", {}).get("object", {}).get("key", "")
        for record in records
        if record.get("s3", {}).get("object", {}).get("key")
    ]

    if not changed_keys:
        LOGGER.info("No S3 document records were present")
        return {"started": False}

    try:
        result = BEDROCK_AGENT.start_ingestion_job(
            knowledgeBaseId=KNOWLEDGE_BASE_ID,
            dataSourceId=DATA_SOURCE_ID,
            description=f"Automatic sync for {len(changed_keys)} S3 change(s)",
        )
    except ClientError as error:
        error_code = error.response.get("Error", {}).get("Code", "Unknown")
        LOGGER.exception(
            "Unable to start ingestion job",
            extra={"error_code": error_code, "changed_keys": changed_keys},
        )
        # Raising allows Lambda's asynchronous S3 invocation retry policy to retry
        # conflicts caused by another active ingestion job.
        raise

    ingestion_job = result["ingestionJob"]
    job_id = ingestion_job["ingestionJobId"]
    LOGGER.info(
        "Started ingestion job",
        extra={"ingestion_job_id": job_id, "changed_keys": changed_keys},
    )
    return {"started": True, "ingestionJobId": job_id}
