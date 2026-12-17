#!/usr/bin/env python3
"""Build Debian APT indexes for the DebRepo GitHub Pages repository."""

from pathlib import Path
import bz2
import gzip
import hashlib
import io
import lzma
import subprocess
import tarfile
import time

ROOT = Path(__file__).resolve().parents[1]
POOL = ROOT / "pool"


def read_ar(path):
    data = path.read_bytes()
    if not data.startswith(b"!<arch>\\n"):
        raise ValueError("not a Debian ar archive")

    pos = 8
    members = {}
    while pos < len(data):
        if pos + 60 > len(data):
            raise ValueError("truncated ar member header")

        header = data[pos:pos + 60]
        if header[58:60] != b"`\n":
            raise ValueError("invalid ar member header")

        raw_name = header[0:16].decode("utf-8", "replace").strip()
        name = raw_name.rstrip("/")
        try:
            size = int(header[48:58].decode("ascii").strip())
        except ValueError as exc:
            raise ValueError("invalid ar member size") from exc

        body_start = pos + 60
        body_end = body_start + size
        if size < 0 or body_end > len(data):
            raise ValueError(f"truncated ar member: {name}")

        body = data[body_start:body_end]
        if raw_name not in {"/", "//"} and not raw_name.startswith("__.SYMDEF"):
            members[name] = body

        pos = body_end + (size % 2)

    return members


def decompress_control(data, name):
    if name.endswith(".gz"):
        return gzip.decompress(data)
    if name.endswith(".xz"):
        return lzma.decompress(data)
    if name.endswith(".bz2"):
        return bz2.decompress(data)
    if name.endswith(".zst"):
        result = subprocess.run(
            ["zstd", "-d", "-q", "-c"],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
        )
        return result.stdout
    return data


def get_control(deb):
    members = read_ar(deb)
    control_name = next(
        (name for name in members if name.startswith("control.tar")),
        None,
    )
    if control_name is None:
        raise ValueError("control.tar.* is missing")

    tar_data = decompress_control(members[control_name], control_name)
    with tarfile.open(fileobj=io.BytesIO(tar_data), mode="r:*") as archive:
        member = next(
            (
                item for item in archive.getmembers()
                if item.name.lstrip("./") == "control"
            ),
            None,
        )
        if member is None:
            raise ValueError("DEBIAN/control is missing")

        stream = archive.extractfile(member)
        if stream is None:
            raise ValueError("DEBIAN/control cannot be read")
        return stream.read().decode("utf-8", "replace").strip()


def parse_control(text):
    fields = {}
    current_key = None

    for line in text.splitlines():
        if line.startswith((" ", "\\t")) and current_key:
            fields[current_key] += "\\n" + line
        elif not line.strip():
            continue
        elif ":" in line:
            current_key, value = line.split(":", 1)
            current_key = current_key.strip()
            if current_key in fields:
                raise ValueError(f"duplicate control field: {current_key}")
            fields[current_key] = value.strip()
        else:
            raise ValueError(f"invalid control line: {line[:80]}")

    return fields


def digest(path, algorithm):
    hasher = hashlib.new(algorithm)
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def build_package_entry(deb):
    fields = parse_control(get_control(deb))
    required = ("Package", "Version", "Architecture")
    missing = [key for key in required if not fields.get(key, "").strip()]
    if missing:
        raise ValueError("missing required fields: " + ", ".join(missing))

    generated = {"Filename", "Size", "MD5sum", "SHA1", "SHA256", "SHA512"}
    lines = [
        f"{key}: {value}"
        for key, value in fields.items()
        if key not in generated
    ]
    lines.extend(
        [
            f"Filename: ./pool/{deb.name}",
            f"Size: {deb.stat().st_size}",
            f"MD5sum: {digest(deb, 'md5')}",
            f"SHA1: {digest(deb, 'sha1')}",
            f"SHA256: {digest(deb, 'sha256')}",
            f"SHA512: {digest(deb, 'sha512')}",
        ]
    )
    return fields, "\\n".join(lines)


def main():
    deb_files = sorted(POOL.glob("*.deb"))
    if not deb_files:
        raise SystemExit("ERROR: no .deb packages found in pool/")

    entries = []
    seen = set()
    errors = []

    for deb in deb_files:
        try:
            fields, entry = build_package_entry(deb)
            identity = (
                fields["Package"],
                fields["Version"],
                fields["Architecture"],
            )
            if identity in seen:
                raise ValueError(
                    "duplicate package/version/architecture: "
                    + " / ".join(identity)
                )
            seen.add(identity)
            entries.append(entry)
            print(f"Indexed: {deb.name}")
        except Exception as exc:
            errors.append(f"{deb.name}: {exc}")
            print(f"ERROR: {deb.name}: {exc}")

    if errors:
        raise SystemExit(
            f"Refusing to publish incomplete metadata: {len(errors)} "
            "package(s) failed validation."
        )

    packages = "\\n\\n".join(entries) + "\\n"
    packages_path = ROOT / "Packages"
    packages_path.write_text(packages, encoding="utf-8", newline="\\n")

    with gzip.GzipFile(
        filename=str(ROOT / "Packages.gz"),
        mode="wb",
        compresslevel=9,
        mtime=0,
    ) as compressed:
        compressed.write(packages.encode("utf-8"))

    release = [
        "Origin: DebRepo",
        "Label: DebRepo",
        "Suite: stable",
        "Codename: stable",
        "Architectures: iphoneos-arm iphoneos-arm64",
        "Components: main",
        "Description: DebRepo jailbreak repository by RenG1n",
        f"Date: {time.strftime('%a, %d %b %Y %H:%M:%S UTC', time.gmtime())}",
        "",
    ]

    for algorithm, title in (
        ("md5", "MD5Sum:"),
        ("sha256", "SHA256:"),
        ("sha512", "SHA512:"),
    ):
        release.append(title)
        for filename in ("Packages", "Packages.gz"):
            path = ROOT / filename
            release.append(
                f" {digest(path, algorithm)} {path.stat().st_size:16d} {filename}"
            )

    (ROOT / "Release").write_text(
        "\\n".join(release) + "\\n",
        encoding="utf-8",
        newline="\\n",
    )
    print(f"Done: {len(entries)} package(s) indexed and validated.")


if __name__ == "__main__":
    main()
