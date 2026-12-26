import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('release', ROOT / 'tools/package_release.py')
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class ReleaseTests(unittest.TestCase):
    def test_native_image_validation_rejects_bad_checksum_hash_chip_and_version(self):
        from esptool.bin_image import ESP32S3FirmwareImage, ImageSegment
        from esptool.util import FatalError
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'fixture.firmware.ota.bin'
            image = ESP32S3FirmwareImage()
            image.chip_id = 9
            image.entrypoint = 0x40380000
            image.segments = [ImageSegment(0x3fc90000, b'v1.5.11-rk.5\0' + bytes(2048))]
            image.segments[0].name = '.test'
            image.save(str(path))
            original = path.read_bytes()
            self.assertEqual(release.validate_image(path, 'v1.5.11-rk.5'), original)
            with self.assertRaises(ValueError):
                release.validate_image(path, 'v1.5.11-rk.6')
            wrong_chip = bytearray(original)
            wrong_chip[12:14] = b'\x00\x00'
            wrong_chip[-32:] = hashlib.sha256(wrong_chip[:-32]).digest()
            path.write_bytes(wrong_chip)
            with self.assertRaisesRegex(ValueError, 'ESP32-S3'):
                release.validate_image(path, 'v1.5.11-rk.5')
            for position in [80, len(original) - 1, 12]:
                damaged = bytearray(original)
                damaged[position] ^= 1
                path.write_bytes(damaged)
                with self.subTest(position=position), self.assertRaises((ValueError, FatalError)):
                    release.validate_image(path, 'v1.5.11-rk.5')
            path.write_bytes(bytes(16))
            with self.assertRaises(ValueError):
                release.validate_image(path, 'v1.5.11-rk.5')

    def test_native_esphome_manifest_matches_the_exact_immutable_release_asset(self):
        image = b'example OTA payload'
        data = release.manifest('v1.5.11-rk.5', image)
        data = json.loads(json.dumps(data))
        self.assertEqual(data['version'], 'v1.5.11-rk.5')
        self.assertEqual(len(data['builds']), 1)
        build = data['builds'][0]
        self.assertEqual(build['chipFamily'], 'ESP32-S3')
        self.assertEqual(build['ota']['path'], 'https://github.com/simonbl778/airdot-kress/releases/download/v1.5.11-rk.5/AirDot-v1.5.11-rk.5.firmware.ota.bin')
        self.assertEqual(build['ota']['md5'], hashlib.md5(image, usedforsecurity=False).hexdigest())
        self.assertEqual(build['ota']['release_url'], 'https://github.com/simonbl778/airdot-kress/releases/tag/v1.5.11-rk.5')
        self.assertNotEqual(data, release.manifest('v1.5.11-rk.5', image + b'changed'))

    def test_invalid_version_cannot_create_paths_or_shell_inputs(self):
        for value in ['main', '../../file', 'v1.5.11-rk.5/other', 'v1.5.11-rk.5\n', '$(command)', 'v1.5.12']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                release.manifest(value, b'')

    def test_workflow_requires_manual_dispatch_and_publishing_is_opt_in(self):
        # BaseLoader keeps YAML's 'on' key as text, matching GitHub's YAML handling.
        workflow = yaml.load((ROOT / '.github/workflows/firmware-release.yml').read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(set(workflow['on']), {'workflow_dispatch'})
        self.assertEqual(workflow['on']['workflow_dispatch']['inputs']['publish']['default'], 'false')
        self.assertEqual(workflow['permissions'], {'contents': 'read'})
        self.assertEqual(workflow['jobs']['publish']['permissions'], {'contents': 'write'})
        self.assertIn('inputs.publish', workflow['jobs']['publish']['if'])
        self.assertEqual(workflow['jobs']['publish']['needs'], 'build')
        self.assertEqual(workflow['jobs']['build']['steps'][0]['with']['fetch-depth'], '0')
        text = (ROOT / '.github/workflows/firmware-release.yml').read_text()
        self.assertNotIn('--clobber', text)
        self.assertNotIn('sensy-one/AirDot/releases', text)
        self.assertIn('ESPHOME_DEFAULT_COMPILE_PROCESS_LIMIT: 3', text)
        self.assertIn('--draft=false --latest', text)
        self.assertIn('--target "$SOURCE_COMMIT" --draft', text)


if __name__ == '__main__':
    unittest.main()
