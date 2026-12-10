"""Production-only immutable Reset history preserves three old ZIP timestamps."""
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import audit_candidate as audit
import repository

ADDON = 'script.reset_watchedstate'
VERSION = '0.0.10'
PUBLISHED = 'b628d8d357a79d3f65f61e4270c3ea2a7e60ee4605d2c7d899df1bacbb2e87e3'
MANIFEST = ('<?xml version="1.0" encoding="UTF-8"?>'
            '<addon id="script.reset_watchedstate" name="Test fixture" version="0.0.10" provider-name="fixture">'
            '<extension point="xbmc.python.script" library="addon.py"/>'
            '<extension point="xbmc.addon.metadata"><summary>Test</summary><description>Test</description>'
            '<platform>all</platform><license>GPL-2.0-only</license></extension></addon>').encode()


def fixture_zip(date, *, unsafe=False):
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as z:
        for name, data in [('LICENSE.txt', b'Synthetic fixture license\n'), ('addon.py', b'# local fixture\n'), ('addon.xml', MANIFEST)]:
            info = zipfile.ZipInfo(ADDON + '/' + name, date)
            info.create_system = 3
            info.external_attr = (0o120777 if unsafe else 0o100644) << 16
            z.writestr(info, data)
    return output.getvalue()


class ResetRetentionFormat(unittest.TestCase):
    def test_default_and_production_ledger_require_exact_digest_and_identity(self):
        canonical = fixture_zip((1980, 1, 1, 0, 0, 0))
        self.assertEqual(audit.archive_files(canonical)[0].get('id'), ADDON)
        older = fixture_zip((2020, 1, 1, 0, 0, 0))
        checksum = audit.digest(older)
        full_row = {'id': ADDON, 'version': VERSION, 'sha256': checksum}
        with self.assertRaisesRegex(AssertionError, 'timestamp'):
            audit.archive_files(older, [full_row])  # ledger alone isn't authority
        with patch.dict(audit.RESET_RETAINED_ARCHIVES, {checksum: VERSION}):
            self.assertEqual(audit.archive_files(older, [full_row])[0].get('version'), VERSION)
            for history in ([], [{**full_row, 'id': 'script.unrelated'}],
                            [{**full_row, 'version': '0.0.11'}]):
                with self.assertRaisesRegex(AssertionError, 'timestamp'):
                    audit.archive_files(older, history)
            with self.assertRaisesRegex(AssertionError, 'timestamp'):
                audit.archive_files(older + b'\0', [full_row])

    def test_exact_match_leaves_entry_type_and_member_date_checks_on(self):
        for broken in (fixture_zip((2020, 1, 1, 0, 0, 0), unsafe=True),
                       fixture_zip((2020, 1, 2, 0, 0, 0))):
            h = audit.digest(broken)
            with patch.dict(audit.RESET_RETAINED_ARCHIVES, {h: VERSION}), self.assertRaises(AssertionError):
                audit.archive_files(broken, [{'id': ADDON, 'version': VERSION, 'sha256': h}])

    def test_sidecar_preservation_is_production_exact_and_already_published(self):
        row = {'id': ADDON, 'version': VERSION, 'sha256': PUBLISHED}
        expected = (PUBLISHED + '  script.reset_watchedstate-0.0.10.zip\n').encode()
        for h, result in (([row], expected), ([], (PUBLISHED + '\n').encode())):
            self.assertEqual(audit.audit_package_sidecar((ADDON, VERSION), PUBLISHED, h), result)
        class Ledger:
            def read_text(self):
                return json.dumps({'packages': [row]})
        with patch.object(repository, 'ledger_path', return_value=Ledger()):
            self.assertEqual(repository.package_sidecar('production', ADDON, VERSION, PUBLISHED), expected)
            for profile, addon, ver, digest in (('candidate', ADDON, VERSION, PUBLISHED),
                                                ('production', 'script.unrelated', VERSION, PUBLISHED),
                                                ('production', ADDON, '0.0.11', PUBLISHED),
                                                ('production', ADDON, VERSION, '0'*64)):
                self.assertEqual(repository.package_sidecar(profile, addon, ver, digest),
                                 (digest + '\n').encode())
