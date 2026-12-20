from functools import lru_cache
from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore', case_sensitive=False)
    app_version: str = '1.2.0'
    database_mode: Literal['integrated', 'external'] = 'integrated'
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    postgres_password_file: str = ''
    postgres_sslrootcert: str = ''
    update_image_namespace: str = 'fdm91'
    update_auto_check: bool = True
    update_channel: Literal['latest', 'stable'] = 'stable'
    antivirus_socket: str = ''
    host_storage_monitor_enabled: bool = False
    host_storage_snapshot: str = '/run/xtrapec-monitor/storage.json'
    backup_root: str = '/data/backups'
    backup_mount_root: str = '/backup/remote'
    backup_key_file: str = '/run/secrets/xtrapec_backup_key'
    backup_rclone_config: str = '/run/backup-config/rclone.conf'
    backup_max_bytes: int = Field(default=107374182400,ge=1048576)
    backup_min_free_bytes: int = Field(default=2147483648,ge=1048576)
    # Explicit opt-in; independently provisioned recovery vault.
    provider_retention_enabled: bool = False
    provider_recovery_root: str = ''
    backup_enabled: bool = False
    backup_restore_enabled: bool = False
    backup_restore_url_file: str = '/run/secrets/xtrapec_restore_url'
    backup_restore_root: str = '/recovery/mail'
    syslog_ca_file: str = ''
    pec_trust_bundle: str = ''
    pec_historical_bundle: str = ''
    pec_tsa_bundle: str = ''
    pec_timestamp_dir: str = ''
    worker_mode: Literal["combined", "coordinator", "imap"] = "combined"
    worker_imap_concurrency: int = Field(default=1,ge=1,le=4)
    audit_checkpoint_interval_hours: int = Field(default=0,ge=0,le=168)
    audit_checkpoint_dir: str = ''
    database_url: str | None = None
    postgres_db: str = 'megapec'
    postgres_user: str = 'megapec'
    postgres_password: str = ''
    postgres_host: str = 'db'
    app_encryption_key: str = ''
    cookie_secure: bool = True
    session_hours: int = Field(default=8, ge=1, le=168)
    bootstrap_admin_email: str = ''
    bootstrap_admin_password: str = ''
    storage_root: str = '/data/mail'
    pst_import_root: str = ''
    worker_poll_seconds: int = Field(default=15, ge=5)
    max_message_bytes: int = Field(default=150000000, ge=1048576)
    webauthn_rp_id: str = Field(default='', validation_alias='APP_WEBAUTHN_RP_ID')
    webauthn_origin: str = Field(default='', validation_alias='APP_WEBAUTHN_ORIGIN')
    # Explicit, deployment-admin-owned opt-in. No implicit external relay.
    mobile_push_gateway_enabled: bool = False
    mobile_push_gateway_url: str = ''
    mobile_push_gateway_project: str = ''
    mobile_push_gateway_app_id: str = ''
    mobile_push_gateway_client_api_key: str = ''
    android_passkey_package: str = Field(default='', validation_alias='APP_ANDROID_PASSKEY_PACKAGE')
    android_passkey_cert_sha256: str = Field(default='', validation_alias='APP_ANDROID_PASSKEY_CERT_SHA256')


@lru_cache

def get_settings() -> Settings:
    return Settings()
