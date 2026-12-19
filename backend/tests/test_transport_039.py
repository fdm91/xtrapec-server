"""Synthetic transport evidence only; never contact a provider."""
from email import policy
from email.parser import BytesParser
from xml.etree import ElementTree
import unittest
from app.services.pec_transport import classify_transport


def classify(raw):
    def xml(data):
        try:return ElementTree.fromstring(data)
        except ElementTree.ParseError:return None
    return classify_transport(BytesParser(policy=policy.default).parsebytes(raw), xml)


def envelope(header=b'X-Trasporto: posta-certificata', xml=b'<postacert tipo="posta-certificata"/>'):
    return header+b'\r\nContent-Type: multipart/signed; protocol="application/pkcs7-signature"; boundary=s\r\n\r\n--s\r\nContent-Type: multipart/mixed; boundary=m\r\n\r\n--m\r\nContent-Type: application/xml\r\nContent-Disposition: attachment; filename=daticert.xml\r\n\r\n'+xml+b'\r\n--m\r\nContent-Type: message/rfc822\r\nContent-Disposition: attachment; filename=postacert.eml\r\n\r\nFrom: sender@example.com\r\n\r\nSynthetic\r\n--m--\r\n--s\r\nContent-Type: application/pkcs7-signature\r\n\r\nsynthetic not a real signature\r\n--s--\r\n'


class TransportTests(unittest.TestCase):
    def test_domain_and_headers_never_prove_pec(self):
        self.assertEqual(classify(b'From: sender@example.com\r\n\r\nSynthetic'),'ordinary')
        self.assertEqual(classify(b'X-Trasporto: posta-certificata\r\n\r\nSynthetic'),'anomalous')
        self.assertEqual(classify(envelope()),'recognized_unverified')
        self.assertEqual(classify(envelope(xml=b'<wrong/>')),'anomalous')
        self.assertEqual(classify(envelope(header=b'X-Trasporto: posta-certificata\r\nX-Ricevuta: accettazione')),'anomalous')

    def test_signed_envelope_without_unsigned_outer_claim_is_recognized(self):
        raw = envelope().split(b'\r\n', 1)[1]
        self.assertEqual(classify(raw), 'recognized_unverified')
        self.assertEqual(classify(raw.replace(b'application/pkcs7-signature', b'application/octet-stream')),
                         'anomalous')

    def test_nested_forward_is_ordinary(self):
        raw=b'Content-Type: message/rfc822\r\n\r\n'+envelope()
        self.assertEqual(classify(raw),'ordinary')
