# Copyright 2017 Mycroft AI Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Self-signed TLS certificate generation for the messagebus wss:// listener.

``ovos_utils.security.create_self_signed_cert`` writes a 1024-bit RSA key
signed with SHA-1, which OpenSSL 3 refuses to load
(``[SSL: EE_KEY_TOO_SMALL] ee key too small``). This module writes
RSA-2048/SHA-256 with a subjectAltName, which TLS clients require.

It uses ``cryptography`` directly because pyOpenSSL >= 26 has no
``X509.add_extensions()``.
"""
from datetime import datetime, timedelta, timezone
from ipaddress import ip_address
from os import makedirs
from os.path import exists, join
from socket import gethostname
from typing import Tuple


def create_self_signed_cert(cert_dir: str, name: str = "ovos-messagebus") -> Tuple[str, str]:
    """Create a self-signed certificate/key pair, or reuse the one on disk.

    The subjectAltName covers the local hostname, ``localhost`` and
    ``127.0.0.1``. ``cert_dir`` is created when it does not exist.

    Returns:
        (cert_path, key_path) of the PEM files ``<name>.crt`` and ``<name>.key``.

    Raises:
        ImportError: 'cryptography' (the 'ssl' extra) is not installed.
    """
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    cert_path = join(cert_dir, f"{name}.crt")
    key_path = join(cert_dir, f"{name}.key")

    makedirs(cert_dir, exist_ok=True)

    if exists(cert_path) and exists(key_path):
        return cert_path, key_path

    hostname = gethostname()

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "PT"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Europe"),
        x509.NameAttribute(NameOID.LOCALITY_NAME, "Mountains"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "OpenVoiceOS"),
        x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, "ovos-messagebus"),
        x509.NameAttribute(NameOID.COMMON_NAME, hostname),
    ])

    san_names = {x509.DNSName("localhost"), x509.DNSName(hostname)}
    now = datetime.now(timezone.utc)

    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + timedelta(days=10 * 365))
        .add_extension(
            x509.SubjectAlternativeName(
                sorted(san_names, key=lambda n: n.value) +
                [x509.IPAddress(ip_address("127.0.0.1"))]
            ),
            critical=False,
        )
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )

    with open(cert_path, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))
    with open(key_path, "wb") as f:
        f.write(key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        ))

    return cert_path, key_path
