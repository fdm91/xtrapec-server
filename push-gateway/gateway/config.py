"""Only the central operator supplies secrets. Never use installation credentials."""
from dataclasses import dataclass, field
from pathlib import Path
import os
import re
from cryptography.fernet import Fernet

APP = re.compile(r'1:[0-9]{5,24}:android:[a-f0-9]{8,64}', re.ASCII)
PROJECT = re.compile(r'[a-z][a-z0-9-]{4,28}[a-z0-9]', re.ASCII)
PACKAGES = {'production': 'it.xtrapec.android', 'test': 'it.xtrapec.android.test'}


def flag(name):
    value = os.getenv(name, 'false')
    if value not in ('true', 'false'):
        raise ValueError('invalid boolean configuration')
    return value == 'true'


@dataclass(frozen=True)
class Config:
    project: str
    app_id: str
    package: str
    environment: str
    credentials_file: Path
    key: bytes = field(repr=False)
    database: Path
    accept_traffic: bool
    public_ready: bool

    @classmethod
    def load(cls):
        environment = os.getenv('PUSH_ENVIRONMENT', '')
        project = os.getenv('PUSH_FIREBASE_PROJECT_ID', '')
        app_id = os.getenv('PUSH_FIREBASE_APP_ID', '')
        if environment not in PACKAGES or not PROJECT.fullmatch(project) or not APP.fullmatch(app_id):
            raise ValueError('invalid Firebase project/app configuration')
        package = PACKAGES[environment]
        key = Path('/run/secrets/push_registry_key').read_bytes().strip()
        Fernet(key)
        accept = flag('PUSH_ACCEPT_TRAFFIC')
        public = flag('PUSH_PUBLIC_READY')
        if public and not accept:
            raise ValueError('public readiness requires traffic enabled')
        return cls(project, app_id, package, environment,
                   Path('/run/secrets/push_firebase_service_account'),
                   key, Path('/data/registry.sqlite3'), accept, public)
