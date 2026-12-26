#!/usr/bin/env python3
"""Package one checked common OTA image and its ESPHome HTTP-update manifest."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = 'simonbl778/airdot-kress'
OTA_PARTITION_BYTES = 8126464
VERSION_PATTERN = r'v\d+\.\d+\.\d+-rk\.\d+'


def manifest(version, image):
    if not re.fullmatch(VERSION_PATTERN, version):
        raise ValueError('Expected a reviewed common vX.Y.Z-rk.N version')
    base = f'https://github.com/{REPOSITORY}/releases/download/{version}'
    return {
        'name': 'AirDot · Kress & Vogt',
        'version': version,
        'builds': [{
            'chipFamily': 'ESP32-S3',
            'ota': {
                'path': f'{base}/AirDot-{version}.firmware.ota.bin',
                'md5': hashlib.md5(image, usedforsecurity=False).hexdigest(),
                'summary': 'Gemeinsame Firmware für originale SENSY-ONE-AirDots. Installation nur auf ausdrücklichen Befehl.',
                'release_url': f'https://github.com/{REPOSITORY}/releases/tag/{version}',
            },
        }],
    }


def validate_image(path, version):
    from esptool.bin_image import LoadFirmwareImage
    raw = path.read_bytes()
    if not 1024 <= len(raw) <= OTA_PARTITION_BYTES:
        raise ValueError('OTA image does not fit the application partition')
    image = LoadFirmwareImage('esp32s3', str(path))
    image.verify()
    if image.chip_id != 9:
        raise ValueError('OTA image is not for ESP32-S3')
    if image.checksum != image.calculate_checksum():
        raise ValueError('Invalid ESP image checksum')
    if not image.append_digest or image.stored_digest != image.calc_digest:
        raise ValueError('Invalid or missing ESP image validation hash')
    if (version.encode() + b'\0') not in raw:
        raise ValueError('Configured firmware version not present in the image')
    return raw


def package(image, output):
    version = yaml.safe_load((ROOT / 'substitutions.yaml').read_text())['device_firmware_version']
    # Validate all names before creating files or URLs.
    manifest(version, b'')
    if subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no'], cwd=ROOT).strip():
        raise ValueError('Commit reviewed source changes before packaging a release')
    raw = validate_image(image, version)
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip()
    output.mkdir(parents=True, exist_ok=True)
    firmware = output / f'AirDot-{version}.firmware.ota.bin'
    firmware.write_bytes(raw)
    sha = hashlib.sha256(raw).hexdigest()
    (output / (firmware.name + '.sha256')).write_text(f'{sha}  {firmware.name}\n')
    (output / 'airdot-manifest.json').write_text(json.dumps(manifest(version, raw), indent=2, ensure_ascii=False) + '\n')
    build = {
        'firmware_version': version,
        'source_repository': f'https://github.com/{REPOSITORY}',
        'source_commit': commit,
        'packaged_utc': datetime.now(timezone.utc).isoformat(),
        'target': 'original SENSY-ONE AirDot / ESP32-S3 / 16 MiB flash',
        'filename': firmware.name,
        'size_bytes': len(raw),
        'sha256': sha,
        'esphome': '2026.7.0',
        'toolchain': 'platformio / ESP-IDF 5.5.4',
        'manufacturer_update_policy': 'manual upstream review only',
        'own_update_policy': 'manual check and manual install only',
        'preferences_reset': False,
        'hardware_test': 'not performed by packaging',
    }
    (output / f'AirDot-{version}-build-info.json').write_text(json.dumps(build, indent=2) + '\n')
    shutil.copyfile(ROOT / 'LICENSE.txt', output / 'LICENSE.vendor.txt')
    shutil.copyfile(ROOT / 'kress/release-notes.md', output / 'release-notes.md')
    print(json.dumps(build, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path, default=ROOT / '.esphome/build/airdot/.pioenvs/airdot/firmware.ota.bin')
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/release')
    args = parser.parse_args()
    package(args.image, args.output)
