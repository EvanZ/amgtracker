"""Small durable update messages; no Dagster or catalog dependency in the web app."""
import json
import os
import uuid
from datetime import datetime, timezone
import boto3
from botocore.config import Config


def queue_client():
    return boto3.client('sqs',region_name=os.getenv('AWS_REGION','us-west-1'),
                        config=Config(connect_timeout=3,read_timeout=10,retries={'max_attempts':2}))


def queue_url():
    return os.environ['AMG_REVIEW_QUEUE_URL']


def enqueue_update():
    request_id=str(uuid.uuid4())
    queue_client().send_message(QueueUrl=queue_url(),MessageBody=json.dumps({
        'version':1,'type':'review-update','request_id':request_id,
        'requested_at':datetime.now(timezone.utc).isoformat(),
    }))
    return request_id
