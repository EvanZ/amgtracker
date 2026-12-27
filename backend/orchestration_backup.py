"""Upload a consistent backup of Dagster's small local scheduling metadata."""
import hashlib
import json
import os
import sqlite3
import tarfile
import tempfile
from pathlib import Path
from src.db.storage import S3Catalog

def backup_orchestration():
    source=Path(os.environ['DAGSTER_HOME'])
    storage=S3Catalog()
    with tempfile.TemporaryDirectory(prefix='amg-dagster-backup-') as directory:
        stage=Path(directory)/'state';stage.mkdir()
        for path in source.rglob('*.db'):
            target=stage/path.relative_to(source);target.parent.mkdir(parents=True,exist_ok=True)
            with sqlite3.connect('file:'+str(path)+'?mode=ro',uri=True) as src, sqlite3.connect(target) as dst:
                src.backup(dst)
                if dst.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                    raise RuntimeError('Dagster metadata backup failed integrity check')
        manifest={str(p.relative_to(stage)):hashlib.sha256(p.read_bytes()).hexdigest() for p in stage.rglob('*.db')}
        (stage/'checksums.json').write_text(json.dumps(manifest))
        archive=Path(directory)/'dagster.tar.gz'
        with tarfile.open(archive,'w:gz') as out:out.add(stage,arcname='dagster')
        body=archive.read_bytes()
        storage.s3.put_object(Bucket=storage.bucket,Key='operations/dagster/latest.tar.gz',Body=body,ServerSideEncryption='AES256',Metadata={'sha256':hashlib.sha256(body).hexdigest()})
    return len(manifest)
