"""Independent ingestion workers publish incremental data directly to S3."""
import fcntl
import hashlib
import json
import logging
import os
import subprocess
import sys
import tempfile
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo
import requests
from botocore.exceptions import ClientError
from dagster import Definitions, DefaultScheduleStatus, DefaultSensorStatus, DagsterRunStatus, RetryPolicy, ScheduleDefinition, RunRequest, RunsFilter, sensor, job, op, run_status_sensor
from backend.api.apple_music import AppleMusicClient
from src.db.storage import S3Catalog
from src.db.database import Database, rows
from backend.review_queue import queue_client, queue_url


def save_art(storage,url):
    # Fetch only artwork from the review source or Apple, with bounded redirects.
    for _ in range(4):
        parsed=urlparse(url);host=parsed.hostname or ''
        if parsed.scheme != 'https' or not (host=='angrymetalguy.com' or host.endswith('.angrymetalguy.com') or host.endswith('.mzstatic.com')):
            raise ValueError('Unexpected artwork host')
        response=requests.get(url,timeout=(10,30),stream=True,allow_redirects=False)
        if response.is_redirect:
            from urllib.parse import urljoin
            url=urljoin(url,response.headers['Location']);response.close();continue
        response.raise_for_status()
        if not response.headers.get('Content-Type','').startswith('image/'):
            raise ValueError('Artwork is not an image')
        data=bytearray()
        for block in response.iter_content(65536):
            data.extend(block)
            if len(data)>10*1024*1024:raise ValueError('Artwork exceeds 10 MB')
        response.close()
        image_signature = data.startswith((b'\xff\xd8\xff', b'\x89PNG\r\n\x1a\n', b'GIF87a', b'GIF89a')) or (data[:4] == b'RIFF' and data[8:12] == b'WEBP')
        if not image_signature:
            raise ValueError('Unsupported artwork encoding')
        digest=hashlib.sha256(data).hexdigest()
        filename='amg_'+digest+'.img'
        try:
            storage.s3.put_object(Bucket=storage.bucket,Key='artwork/covers/'+filename,Body=bytes(data),ContentType=response.headers['Content-Type'],ServerSideEncryption='AES256',IfNoneMatch='*',Metadata={'sha256':digest})
        except ClientError as exc:
            if exc.response['Error']['Code'] not in ('PreconditionFailed','412'):raise
        return 'covers/'+filename
    raise ValueError('Too many artwork redirects')


def scrape_cutoff(catalog,today=None):
    result=rows(catalog.conn,"SELECT max(review_date) AS latest FROM reviews WHERE source IN ('AngryMetalGuy','Angry Metal Guy')")
    latest=result[0]['latest'] if result else None
    if latest:return latest.isoformat()
    today=today or datetime.now(ZoneInfo('America/Los_Angeles')).date()
    return (today-timedelta(days=3)).isoformat()


def run_pipeline(context):
    storage=S3Catalog()
    run_id=getattr(context,'run_id','manual')
    lock_path=os.getenv('AMG_PIPELINE_LOCK','/tmp/amgtracker-pipeline.lock')
    with open(lock_path,'a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError('Another catalog update is running') from None
        catalog=None
        try:
            catalog=Database(storage=storage)
            # Revisit the newest scraped day so same-day reviews are not missed.
            # A failed run never advances this catalog-derived cutoff.
            cutoff=scrape_cutoff(catalog)
            context.log.info('Scraping reviews dated %s or later',cutoff)
            env={**os.environ,'SCRAPY_CUTOFF_DATE':cutoff,'SCRAPY_LIMIT_PAGES':os.getenv('AMG_SCRAPE_PAGES','10')}
            with tempfile.TemporaryDirectory(prefix='amg-scrape-') as folder:
                feed=str(Path(folder)/'reviews.json')
                subprocess.run([sys.executable,'-m','backend.scrape_stage',feed],env=env,check=True,timeout=1500)
                items=json.loads(Path(feed).read_text())
            current=rows(catalog.conn,'SELECT id,band_name,album_name,apple_music_id,local_art_path FROM albums')
            known={(a['band_name'].casefold(),a['album_name'].casefold()):a for a in current}
            apple=AppleMusicClient();warnings=0
            for item in items:
                album=item['album']
                if not album.get('band_name') or not album.get('album_name') or not item.get('review',{}).get('review_date'):
                    raise ValueError('Scraper returned an incomplete album or review date')
                existing=known.get((album['band_name'].casefold(),album['album_name'].casefold()),{})
                if apple.is_configured():
                    try:
                        match={'id':existing['apple_music_id']} if existing.get('apple_music_id') else apple.search_album(album['band_name'],album['album_name'])
                        if match:
                            details=apple.get_album_details(match['id'])
                            if details:
                                item['songs']=details.pop('tracks')
                                details.pop('id',None)
                                album.update(details)
                    except Exception as exc:
                        context.log.warning('Apple enrichment unavailable: %s',type(exc).__name__);warnings+=1
                else:
                    warnings+=1
                if existing.get('local_art_path'):
                    album['local_art_path']=existing['local_art_path']
                else:
                    url=album.get('album_art_url') or album.get('amg_artwork_url')
                    if url:
                        try:album['local_art_path']=save_art(storage,url)
                        except Exception as exc:
                            context.log.warning('Artwork unavailable: %s',type(exc).__name__);warnings+=1
            # A single batch publishes a complete logical update, including empty/no-op runs.
            if len(items)>500:raise ValueError('Batch exceeds 500; reduce the recent window')
            result=catalog.ingest(items)
            storage.prune(days=30)
            message=f'Catalog update completed: {len(items)} reviews checked.'
            if warnings:message+=f' {warnings} enrichment/artwork steps need attention.'
            storage.record_status(True,message,run_id)
            context.log.info(message)
            return result
        except Exception as exc:
            # Persist a bounded, non-secret failure notice; keep local Dagster errors
            # if S3 itself is down so a failing alert cannot hide the original error.
            try:storage.record_status(False,'Daily catalog update failed ('+type(exc).__name__+'). The previous published catalog remains available.',run_id)
            except Exception:context.log.error('Could not upload failure notice to S3')
            raise
        finally:
            if catalog is not None:catalog.close()

@op(retry_policy=RetryPolicy(max_retries=2,delay=60))
def update_catalog(context):return run_pipeline(context)

@job
def daily_catalog_job():update_catalog()

daily_schedule=ScheduleDefinition(job=daily_catalog_job,cron_schedule=os.getenv('AMG_DAILY_CRON','0 6 * * *'),execution_timezone='America/Los_Angeles',default_status=DefaultScheduleStatus.RUNNING)
@run_status_sensor(run_status=DagsterRunStatus.SUCCESS, default_status=DefaultSensorStatus.RUNNING, monitored_jobs=[daily_catalog_job])
def backup_run_metadata(context):
    from backend.orchestration_backup import backup_orchestration
    context.log.info('Backed up %s Dagster metadata databases to S3', backup_orchestration())

@run_status_sensor(run_status=DagsterRunStatus.FAILURE, default_status=DefaultSensorStatus.RUNNING, monitored_jobs=[daily_catalog_job])
def report_failed_run(context):
    storage=S3Catalog()
    storage.record_status(False, 'Daily catalog update failed. The last published catalog remains available.', context.dagster_run.run_id)
    from backend.orchestration_backup import backup_orchestration
    backup_orchestration()

@sensor(job=daily_catalog_job,minimum_interval_seconds=30,default_status=DefaultSensorStatus.RUNNING)
def review_request_sensor(context):
    sqs=queue_client();url=queue_url()
    response=sqs.receive_message(QueueUrl=url,MaxNumberOfMessages=10,WaitTimeSeconds=0,VisibilityTimeout=120)
    for message in response.get('Messages',[]):
        try:
            body=json.loads(message['Body'])
            if body['version'] != 1 or body['type'] != 'review-update':raise ValueError('Unsupported message')
            request_id=str(uuid.UUID(body['request_id']))
        except (ValueError,KeyError,TypeError):
            # Leave invalid messages for SQS redrive into the dead-letter queue.
            context.log.warning('Invalid review request; retained for dead-letter delivery')
            continue
        existing=context.instance.get_runs(filters=RunsFilter(tags={'amg/request_id':request_id}),limit=1)
        if existing:
            # Acknowledge only after Dagster has durably recorded the run.
            # If this tick crashes, replay finds the same run rather than creating another.
            sqs.delete_message(QueueUrl=url,ReceiptHandle=message['ReceiptHandle'])
            continue
        yield RunRequest(run_key='review-'+request_id,tags={'amg/request_id':request_id,'amg/trigger':'owner'})


defs=Definitions(jobs=[daily_catalog_job],schedules=[daily_schedule],sensors=[review_request_sensor,backup_run_metadata,report_failed_run])
