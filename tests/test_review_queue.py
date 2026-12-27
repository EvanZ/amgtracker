import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from dagster import DagsterInstance, build_sensor_context
from backend.review_queue import enqueue_update
from backend.jobs import daily_catalog_job, review_request_sensor, run_pipeline

REQUEST_ID='a84468bf-98fc-4582-8478-03c6b811782d'
MESSAGE={'Body':json.dumps({'version':1,'type':'review-update','request_id':REQUEST_ID}),
         'ReceiptHandle':'receipt','MessageId':'delivery-id'}

class ReviewQueueTests(unittest.TestCase):
    def test_web_sends_only_small_job_message(self):
        with patch('backend.review_queue.queue_client') as client,patch.dict(os.environ,{'AMG_REVIEW_QUEUE_URL':'test-queue'}):
            request_id=enqueue_update()
        sent=client.return_value.send_message.call_args.kwargs
        body=json.loads(sent['MessageBody'])
        self.assertEqual(body['request_id'],request_id)
        self.assertEqual(body['type'],'review-update')
        self.assertEqual(set(body),{'version','type','request_id','requested_at'})
    def test_sensor_replay_acknowledges_only_a_recorded_run(self):
        with DagsterInstance.ephemeral() as instance,build_sensor_context(instance=instance) as context,patch('backend.jobs.queue_client') as client,patch('backend.jobs.queue_url',return_value='test-queue'):
            sqs=client.return_value;sqs.receive_message.return_value={'Messages':[MESSAGE]}
            first=list(review_request_sensor(context))
            replay=list(review_request_sensor(context))
            self.assertEqual(len(first),1)
            self.assertEqual(first[0].run_key,replay[0].run_key)
            sqs.delete_message.assert_not_called()
            instance.create_run_for_job(daily_catalog_job,tags=first[0].tags)
            self.assertEqual(list(review_request_sensor(context)),[])
            sqs.delete_message.assert_called_once_with(QueueUrl='test-queue',ReceiptHandle='receipt')
    def test_invalid_messages_are_not_acknowledged(self):
        with DagsterInstance.ephemeral() as instance,build_sensor_context(instance=instance) as context,patch('backend.jobs.queue_client') as client,patch('backend.jobs.queue_url',return_value='test-queue'):
            client.return_value.receive_message.return_value={'Messages':[{'Body':'not-json'}]}
            self.assertEqual(list(review_request_sensor(context)),[])
            client.return_value.delete_message.assert_not_called()
    def test_worker_publishes_without_website(self):
        def scrape(command,**kwargs):Path(command[-1]).write_text('[]')
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,{'AMG_PIPELINE_LOCK':folder+'/lock'}),patch('backend.jobs.S3Catalog') as storage,patch('backend.jobs.Database') as database,patch('backend.jobs.rows',return_value=[]),patch('backend.jobs.subprocess.run',side_effect=scrape),patch('backend.jobs.requests.request',side_effect=AssertionError('Website must not be called')):
            database.return_value.ingest.return_value={'processed':0}
            result=run_pipeline(MagicMock())
            self.assertEqual(result,{'processed':0})
            database.return_value.ingest.assert_called_once_with([])
            database.return_value.close.assert_called_once()
            self.assertTrue(storage.return_value.record_status.call_args.args[0])

if __name__=='__main__':unittest.main()
