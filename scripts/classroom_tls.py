"""Issue a certificate for the laptop's LAN address with a private classroom CA."""

import argparse
import ipaddress
import os
import subprocess
import tempfile
from pathlib import Path


def openssl(*args: str) -> None:
    """Run OpenSSL and propagate unsuccessful certificate operations."""
    subprocess.run(["openssl", *args], check=True, capture_output=True)


def main() -> None:
    """Create the classroom CA once and issue a host certificate for one LAN IP."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ip", type=ipaddress.ip_address)
    parser.add_argument("--directory", type=Path,
                        default=Path.home() / ".local" / "share" / "looply-host" / "tls")
    args = parser.parse_args()
    if not args.ip.is_private or args.ip.is_unspecified or args.ip.is_multicast:
        parser.error("Use the private IP of the classroom laptop.")
    os.umask(0o077)
    folder = args.directory.expanduser().resolve()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    ca, ca_key = folder / "classroom-ca.crt", folder / "classroom-ca.key"
    cert, key = folder / f"host-{args.ip}.crt", folder / f"host-{args.ip}.key"
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        work = Path(temp)
        if ca.exists() != ca_key.exists() or cert.exists() != key.exists():
            parser.error("Incomplete existing key pair. Recover it before issuing another certificate.")
        if not ca.exists():
            openssl("req", "-x509", "-newkey", "rsa:3072", "-noenc", "-sha256",
                    "-days", "366", "-subj", "/CN=LOOPLY Classroom CA",
                    "-addext", "basicConstraints=critical,CA:TRUE,pathlen:0",
                    "-addext", "keyUsage=critical,keyCertSign,cRLSign",
                    "-keyout", str(work / "ca.key"), "-out", str(work / "ca.crt"))
            (work / "ca.key").rename(ca_key)
            (work / "ca.crt").rename(ca)
        if not cert.exists():
            openssl("req", "-new", "-newkey", "rsa:2048", "-noenc", "-sha256",
                    "-subj", "/CN=LOOPLY classroom host", "-keyout", str(work / "host.key"),
                    "-out", str(work / "host.csr"))
            ext = work / "extensions"
            ext.write_text(f"subjectAltName=IP:{args.ip}\n"
                           "keyUsage=critical,digitalSignature,keyEncipherment\n"
                           "extendedKeyUsage=serverAuth\nbasicConstraints=critical,CA:FALSE\n")
            openssl("x509", "-req", "-in", str(work / "host.csr"), "-CA", str(ca),
                    "-CAkey", str(ca_key), "-set_serial", str(int.from_bytes(os.urandom(16))),
                    "-days", "90", "-sha256", "-extfile", str(ext), "-out", str(work / "host.crt"))
            (work / "host.key").rename(key)
            (work / "host.crt").rename(cert)
    openssl("verify", "-CAfile", str(ca), "-verify_ip", str(args.ip), str(cert))
    print(f"Server certificate: {cert}\nServer key: {key}\nPublic CA to share: {ca}")


if __name__ == "__main__":
    main()
