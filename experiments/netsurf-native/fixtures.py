# SPDX-License-Identifier: BSD-2-Clause
"""Ephemeral host-loopback TLS certificates for the explicit disposable test build."""
import os
import subprocess
from pathlib import Path


def prepare_tls(base,run):
    out=base/'test-fixture-tls';out.mkdir(exist_ok=True)
    openssl=Path('/opt/homebrew/opt/openssl@3/bin/openssl')
    if not openssl.exists():openssl=Path('/usr/bin/openssl')
    root=out/'ca.der'
    def reusable_rsa_certificate(path):
        if subprocess.run([openssl,'x509','-checkend','3600','-noout','-in',out/path],capture_output=True).returncode:
            return False
        details=subprocess.run([openssl,'x509','-in',out/path,'-text','-noout'],capture_output=True,text=True)
        return details.returncode==0 and 'Public Key Algorithm: rsaEncryption' in details.stdout and 'Public-Key: (2048 bit)' in details.stdout
    if root.exists() and all((out/name).exists() for name in ('ca.pem','server.key','server.pem')):
        if all(reusable_rsa_certificate(name) for name in ('ca.pem','server.pem')):return root
    old=os.umask(0o077)
    try:
        # Disposable guest images can be reused across several weeks of
        # development. Keep the private test CA long-lived and the leaf long
        # enough that a previously built image does not go stale after a few
        # days. These certificates are only for the explicitly controlled
        # fixture origin; they are not installed into system trust.
        # Use RSA-2048 for the disposable CA so the UTM TLS regression can
        # separate ECDSA certificate-signature handling from other handshake
        # failures. This test-only CA is never installed in production trust.
        run([openssl,'req','-x509','-newkey','rsa:2048','-nodes','-days','3650',
             '-subj','/CN=Disposable NetSurf Test CA','-keyout',out/'ca.key','-out',out/'ca.pem',
             '-addext','basicConstraints=critical,CA:TRUE','-addext','keyUsage=critical,keyCertSign,cRLSign'],out/'ca.log')
        run([openssl,'req','-new','-newkey','rsa:2048','-nodes',
             '-subj','/CN=10.0.2.2','-keyout',out/'server.key','-out',out/'server.csr'],out/'csr.log')
        ext=out/'server.ext';ext.write_text('basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\nsubjectAltName=IP:10.0.2.2\n')
        run([openssl,'x509','-req','-in',out/'server.csr','-CA',out/'ca.pem','-CAkey',out/'ca.key',
             '-CAcreateserial','-days','3650','-extfile',ext,'-out',out/'server.pem'],out/'sign.log')
        run([openssl,'x509','-in',out/'ca.pem','-outform','DER','-out',root],out/'der.log')
    finally:os.umask(old)
    return root
