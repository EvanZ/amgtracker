from dagster import DagsterInstance
from backend.jobs import daily_catalog_job

if __name__ == '__main__':
    with DagsterInstance.get() as instance:
        result=daily_catalog_job.execute_in_process(instance=instance,raise_on_error=False)
        raise SystemExit(0 if result.success else 1)
