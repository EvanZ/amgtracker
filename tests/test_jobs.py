import fcntl
import os
import subprocess
import tempfile
import unittest
from datetime import date
from unittest.mock import MagicMock,patch
from backend.jobs import run_pipeline,update_catalog,daily_schedule,scrape_cutoff
from src.db.database import Database

class JobTests(unittest.TestCase):
    def test_failure_reports_and_propagates(self):
        with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,{'AMG_PIPELINE_LOCK':directory+'/lock'}),patch('backend.jobs.S3Catalog') as storage,patch('backend.jobs.Database'),patch('backend.jobs.scrape_cutoff',return_value='2026-12-25'),patch('backend.jobs.subprocess.run',side_effect=subprocess.CalledProcessError(1,'scrape')):
            context=MagicMock();context.run_id='test'
            with self.assertRaises(subprocess.CalledProcessError):run_pipeline(context)
            self.assertFalse(storage.return_value.record_status.call_args.args[0])
    def test_overlapping_run_rejected_before_scraping(self):
        with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,{'AMG_PIPELINE_LOCK':directory+'/lock'}),patch('backend.jobs.S3Catalog'),patch('backend.jobs.subprocess.run') as scrape:
            with open(directory+'/lock','a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                with self.assertRaisesRegex(RuntimeError,'is running'):run_pipeline(MagicMock())
            scrape.assert_not_called()
    def test_bounded_retries_and_explicit_timezone(self):
        self.assertEqual(update_catalog.retry_policy.max_retries,2)
        self.assertEqual(daily_schedule.execution_timezone,'America/Los_Angeles')
    def test_cutoff_uses_latest_scraped_review_inclusively(self):
        catalog=Database(records={'albums':[{'id':1,'band_name':'Band','album_name':'Album'}],
                                  'reviews':[{'id':1,'album_id':1,'source':'AngryMetalGuy','review_date':'2026-12-24'},
                                             {'id':2,'album_id':1,'source':'Other','review_date':'2026-12-27'}]})
        try:self.assertEqual(scrape_cutoff(catalog,date(2026,12,27)),'2026-12-24')
        finally:catalog.close()
    def test_empty_catalog_has_short_initial_window(self):
        catalog=Database(records={})
        try:self.assertEqual(scrape_cutoff(catalog,date(2026,12,27)),'2026-12-24')
        finally:catalog.close()

if __name__=='__main__':unittest.main()
