import imaplib
import smtplib
import ssl
from app.models import Mailbox
from app.security import decrypt_secret


def imap_connect_credentials(host, port, security, username, password):
    """Use only TLS IMAP with a bounded socket timeout. Never log credentials."""
    context = ssl.create_default_context()
    if security == 'ssl':
        connection = imaplib.IMAP4_SSL(host, port, ssl_context=context, timeout=25)
    elif security == 'starttls':
        connection = imaplib.IMAP4(host, port, timeout=25)
        connection.starttls(ssl_context=context)
    else:
        raise ValueError('IMAP richiede TLS')
    try:
        connection.login(username, password)
    except Exception:
        try:
            connection.logout()
        except Exception:
            pass
        raise
    return connection


def imap_connect(box: Mailbox):
    return imap_connect_credentials(box.imap_host, box.imap_port, box.imap_security,
                                    box.imap_username, decrypt_secret(box.imap_password_encrypted))


def imap_connect_archive(archive):
    return imap_connect_credentials(archive.imap_host, archive.imap_port, archive.imap_security,
                                    archive.imap_username, decrypt_secret(archive.imap_password_encrypted))


def smtp_connect(box: Mailbox):
    context = ssl.create_default_context()
    if box.smtp_security == 'ssl':
        connection = smtplib.SMTP_SSL(box.smtp_host, box.smtp_port, timeout=25, context=context)
    elif box.smtp_security == 'starttls':
        connection = smtplib.SMTP(box.smtp_host, box.smtp_port, timeout=25)
        connection.ehlo()
        connection.starttls(context=context)
        connection.ehlo()
    else:
        raise ValueError('SMTP richiede TLS')
    try:
        connection.login(box.smtp_username, decrypt_secret(box.smtp_password_encrypted))
    except Exception:
        connection.quit()
        raise
    return connection
