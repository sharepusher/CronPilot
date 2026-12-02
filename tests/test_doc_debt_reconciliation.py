"""Preservation, independent negative controls and recovery on disposable repositories."""
import importlib.util
import io
import json
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    from PIL import Image
except ImportError:
    Image = None

from scripts import check_doc_debt_reconciliation as guard
from scripts import reconcile_request_id_images as migration


@unittest.skipUnless(Image is not None and importlib.util.find_spec('markdownify'),
                     'Pillow and markdownify required; documentation CI installs dedicated requirements')
class PreservationTests(unittest.TestCase):
    def test_protected_log_archive_checks_member_set_and_bytes(self):
        root, _, pins = self.evolution_fixture()
        name = 'doc/qa/evidence/example.log'
        data = b'original log\n'
        manifest = root / guard.DELIVERY / 'protected-evidence.json'
        manifest.write_text(json.dumps({name: guard.digest(data)}))
        pins['PROTECTED_EVIDENCE_SHA'] = guard.digest(manifest.read_bytes())
        path = root / guard.DELIVERY / 'protected-logs.tar.gz'
        for members, expected in (
            ([], ['evidence_structure_or_content_invalid']),
            ([(name, data)], []),
            ([(name, b'wrong')], ['evidence_structure_or_content_invalid']),
            ([(name, data), (name, data)], ['evidence_structure_or_content_invalid']),
            ([('../example.log', data)], ['evidence_structure_or_content_invalid']),
        ):
            with self.subTest(members=members):
                with tarfile.open(path, 'w:gz') as archive:
                    for member_name, content in members:
                        info = tarfile.TarInfo(member_name)
                        info.size = len(content)
                        archive.addfile(info, io.BytesIO(content))
                self.assertEqual(self.evolution_check(root, pins), expected)

    def evolution_fixture(self):
        """A fully pinned synthetic repository; production algorithms stay intact."""
        root, _, inventory, _ = self.completed()
        base = root / guard.BASELINE
        base.mkdir(parents=True, exist_ok=True)
        (base / 'inventory.json').write_text(json.dumps(inventory))
        (base / 'postmortem-inventory.json').write_text('{"entries":[]}')
        manifest = guard.read_json(root / 'doc/assets/screenshots/manifest.json')
        (root / guard.DELIVERY / 'existing-assets.json').write_text(json.dumps(manifest))
        for name in ('RELEASE_NOTES.md', 'doc/RELEASE_NOTES.html', 'doc/RELEASE_NOTES.md'):
            (root / name).write_text('\n'.join(guard.HISTORICAL_LIMITATIONS))
        pins = {}
        for key, folder, name in (
            ('IMAGE_INVENTORY_SHA', guard.BASELINE, 'inventory.json'),
            ('POST_INVENTORY_SHA', guard.BASELINE, 'postmortem-inventory.json'),
            ('MAPPING_SHA', guard.DELIVERY, 'mapping.json'),
            ('PROTECTED_EVIDENCE_SHA', guard.DELIVERY, 'protected-evidence.json'),
            ('EXISTING_MANIFEST_SHA', guard.DELIVERY, 'existing-assets.json'),
        ):
            pins[key] = guard.digest((root / folder / name).read_bytes())
        return root, manifest, pins

    def evolution_check(self, root, pins):
        with patch.multiple(guard, **pins):
            return guard.check(root)

    def test_real_cli_composition_accepts_new_html_markdown_references_without_refreezing(self):
        root, manifest, pins = self.evolution_fixture()
        self.assertEqual(self.evolution_check(root, pins), [])
        canonical = manifest['assets'][0]['canonical_path']
        (root / 'doc/new.html').write_text('<img src="' + canonical[4:] + '" alt="new reference">')
        (root / 'doc/new.md').write_text('![new reference](' + canonical[4:] + ')')
        manifest['assets'][0]['referenced_by'] += ['doc/new.html', 'doc/new.md']
        (root / 'doc/assets/screenshots/manifest.json').write_text(json.dumps(manifest))
        self.assertEqual(self.evolution_check(root, pins), [])
        # Calibrate fixture pins only, not any production validation function.
        code = ("import json,sys;from scripts import check_doc_debt_reconciliation as g;"
                "[setattr(g,k,v) for k,v in json.loads(sys.argv[1]).items()];"
                "sys.argv=['guard','--root',sys.argv[2],'--check'];raise SystemExit(g.main())")
        root_source = Path(guard.__file__).resolve().parents[1]
        result = subprocess.run([sys.executable, '-c', code, json.dumps(pins), str(root)],
                                cwd=root_source, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        result = subprocess.run([sys.executable, str(root_source / 'scripts/check_doc_image_assets.py'),
                                 '--root', str(root), '--check'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_immutable_metadata_and_old_reference_removal_still_fail(self):
        root, manifest, pins = self.evolution_fixture()
        path = root / 'doc/assets/screenshots/manifest.json'
        original = json.loads(json.dumps(manifest))
        for field in ('provenance', 'content_review', 'new_unknown_field'):
            with self.subTest(field=field):
                changed = json.loads(json.dumps(original))
                if field == 'new_unknown_field':
                    changed['assets'][0][field] = True
                else:
                    changed['assets'][0][field]['owner' if field == 'provenance' else 'reviewer'] = 'changed'
                path.write_text(json.dumps(changed))
                self.assertTrue(any(e.startswith('existing_asset_metadata_changed:')
                                    for e in self.evolution_check(root, pins)))
        manifest = json.loads(json.dumps(original))
        removed = manifest['assets'][0]['referenced_by'].pop()
        (root / removed).unlink()  # Even a self-consistent new index cannot erase history.
        path.write_text(json.dumps(manifest))
        self.assertTrue(any(e.startswith('existing_asset_reference_removed:')
                            for e in self.evolution_check(root, pins)))

    def test_duplicate_or_fabricated_references_and_symlinks_cannot_pass(self):
        root, manifest, pins = self.evolution_fixture()
        path = root / 'doc/assets/screenshots/manifest.json'
        original = json.loads(json.dumps(manifest))
        for variant in ('duplicate_asset', 'duplicate_reference', 'fake_reference', 'traversal'):
            changed = json.loads(json.dumps(original))
            if variant == 'duplicate_asset':
                changed['assets'].append(changed['assets'][0])
            elif variant == 'duplicate_reference':
                changed['assets'][0]['referenced_by'] *= 2
            else:
                (root / 'doc/fake.html').write_text('No image reference here.')
                changed['assets'][0]['referenced_by'].append('doc/fake.html' if variant == 'fake_reference'
                                                           else 'doc/../fake.html')
            path.write_text(json.dumps(changed))
            with self.subTest(variant=variant):
                self.assertTrue(self.evolution_check(root, pins))
        external = tempfile.TemporaryDirectory()
        self.addCleanup(external.cleanup)
        sentinel = Path(external.name) / 'sentinel.html'
        sentinel.write_text('must not be read by guard')
        (root / 'doc/symlink.html').symlink_to(sentinel)
        manifest['assets'][0]['referenced_by'].append('doc/symlink.html')
        path.write_text(json.dumps(manifest))
        read_text, observed = Path.read_text, []
        def observe(p, *args, **kwargs):
            if p.resolve() == sentinel.resolve():
                observed.append(str(p))
            return read_text(p, *args, **kwargs)
        with patch.object(Path, 'read_text', observe):
            self.assertTrue(self.evolution_check(root, pins))
        self.assertEqual(observed, [])

    def test_disabling_target_metadata_check_only_admits_its_mutant_not_original_corruption(self):
        root, manifest, pins = self.evolution_fixture()
        manifest['assets'][0]['provenance']['owner'] = 'changed but nonempty'
        (root / 'doc/assets/screenshots/manifest.json').write_text(json.dumps(manifest))
        self.assertTrue(any(e.startswith('existing_asset_metadata_changed:')
                            for e in self.evolution_check(root, pins)))
        with patch.object(guard, 'immutable_asset_metadata', return_value={}):
            self.assertEqual(self.evolution_check(root, pins), [])
            (root / guard.DELIVERY / 'originals.tar').write_bytes(b'broken original archive')
            self.assertTrue(self.evolution_check(root, pins))

    def test_disabling_reference_check_does_not_hide_unrelated_original_corruption(self):
        root, manifest, pins = self.evolution_fixture()
        (root / 'doc/fake.html').write_text('not an image reference')
        manifest['assets'][0]['referenced_by'].append('doc/fake.html')
        (root / 'doc/assets/screenshots/manifest.json').write_text(json.dumps(manifest))
        self.assertTrue(any(e.startswith('current_image_contract:') for e in self.evolution_check(root, pins)))
        with patch.object(guard, 'check_current_images', return_value=[]):
            self.assertEqual(self.evolution_check(root, pins), [])
            (root / guard.DELIVERY / 'originals.tar').write_bytes(b'broken original archive')
            self.assertTrue(self.evolution_check(root, pins))

    def fixture(self):
        temp = tempfile.TemporaryDirectory(prefix='test-doc-preservation-')
        self.addCleanup(temp.cleanup)
        parent = Path(temp.name)
        root, stage = parent / 'repo', parent / 'stage'
        (root / 'doc/assets/screenshots').mkdir(parents=True)
        (root / 'doc/assets/screenshots/manifest.json').write_text('{"schema_version":1,"assets":[]}')
        (root / 'doc/_pending_sync').mkdir()
        (root / 'doc/_pending_sync/已合并补丁记录.md').write_text('history\n')
        marker = '<li><div class="title"><a href="qa/test-governance-b1-b2-delivery-2026-11-11.html">'
        (root / 'doc/index.html').write_text('<html><ul>' + marker + 'prior</a></div></li></ul></html>')
        (root / 'doc/index.md').write_text('prior index\n')
        (root / 'scripts').mkdir()
        for name in ['check_doc_image_assets.py', 'check_postmortem_completeness.py', 'check_qa_image_migration.py']:
            (root / 'scripts' / name).write_text('# existing gate, immutable\n')
        stream = io.BytesIO()
        Image.new('RGB', (12, 7), (41, 83, 157)).save(stream, format='JPEG')
        data = stream.getvalue()
        entries, reviews = [], []
        for i in range(2):
            name = 'doc/qa/evidence/test-source-' + str(i) + '/old.png'
            path = root / name
            path.parent.mkdir(parents=True)
            path.write_bytes(data)
            entries.append(dict(id='I0' + str(i + 1), path=name, sha256=guard.digest(data), byte_size=len(data),
                                width=12, height=7, decoded_rgb_sha256=guard.pixels(data, 'JPEG')[1],
                                item_assessment='historical fixture; not a new execution claim'))
            reviews.append(dict(path=name, original_sha256=guard.digest(data),
                                status='reviewed-no-obvious-sensitive-content', sensitive_content_found=False,
                                reviewer='fixture', reviewed_on='2026-11-11'))
        (root / 'doc/page.html').write_text('<html><a href="qa/evidence/test-source-0/old.png">evidence</a></html>')
        inventory = dict(entries=entries)
        migration.create_stage(root, stage, inventory, dict(entries=reviews))
        return root, stage, inventory

    def completed(self):
        root, stage, inventory = self.fixture()
        migration.apply_stage(root, stage)
        mapping = guard.read_json(root / guard.DELIVERY / 'mapping.json')
        return root, stage, inventory, mapping

    def test_dry_run_does_not_touch_live_files(self):
        root, stage, inventory = self.fixture()
        self.assertTrue((stage / 'plan.json').is_file())
        self.assertEqual([], guard.read_json(root / 'doc/assets/screenshots/manifest.json')['assets'])
        self.assertIn('old.png', (root / 'doc/page.html').read_text())
        for e in inventory['entries']:
            self.assertTrue((root / e['path']).exists())
        self.assertFalse((root / guard.DELIVERY).exists())

    def test_preserves_every_occurrence_and_exact_pixels(self):
        root, _, inventory, mapping = self.completed()
        self.assertEqual([], guard.check_images(root, inventory, mapping))
        self.assertEqual(2, len(mapping['entries']))
        self.assertEqual(1, len({e['canonical_path'] for e in mapping['entries']}))
        originals = guard.archive_bytes(root / mapping['archive_path'], {e['path']: e for e in inventory['entries']})
        self.assertEqual(2, len(originals))
        self.assertNotEqual(mapping['entries'][0]['original_sha256'], mapping['entries'][0]['derived_sha256'])

    def test_existing_identical_png_reused_without_rewriting_review_metadata(self):
        root, stage, inventory = self.fixture()
        manifest = guard.read_json(stage / 'after/doc/assets/screenshots/manifest.json')
        original = manifest['assets'][0]
        original['legacy_paths'] = []
        original['derived_from_originals'] = []
        original['referenced_by'] = []
        original['content_review']['reviewed_on'] = '2026-01-01'
        canonical = original['canonical_path']
        (root / canonical).write_bytes((stage / 'after' / canonical).read_bytes())
        (root / 'doc/assets/screenshots/manifest.json').write_text(json.dumps(manifest))
        reviews = dict(entries=[dict(path=e['path'], original_sha256=e['sha256'],
                                    status='reviewed-no-obvious-sensitive-content', sensitive_content_found=False,
                                    reviewer='fixture', reviewed_on='2026-11-11') for e in inventory['entries']])
        second = stage.parent / 'second-stage'
        migration.create_stage(root, second, inventory, reviews)
        migration.apply_stage(root, second)
        after = guard.read_json(root / 'doc/assets/screenshots/manifest.json')
        self.assertEqual(original, after['assets'][0])
        self.assertEqual(1, len(after['preservation_aliases']))
        self.assertEqual([], guard.check_images(root, inventory, guard.read_json(root / guard.DELIVERY / 'mapping.json')))

    def test_all_seven_interruption_boundaries_resume_without_evidence_loss(self):
        for phase in migration.PHASES:
            with self.subTest(phase=phase):
                root, stage, inventory = self.fixture()
                with self.assertRaisesRegex(RuntimeError, 'injected_after_'):
                    migration.apply_stage(root, stage, fail_after=phase)
                # Even after partial retirement, both source occurrences are recoverable.
                expected = {e['path']: e for e in inventory['entries']}
                self.assertEqual(2, len(guard.archive_bytes(root / guard.DELIVERY / 'originals.tar', expected)))
                migration.apply_stage(root, stage)
                mapping = guard.read_json(root / guard.DELIVERY / 'mapping.json')
                self.assertEqual([], guard.check_images(root, inventory, mapping))
                migration.apply_stage(root, stage)  # Completed stages are idempotent.

    def test_concurrent_document_edit_rejects_before_first_live_write(self):
        root, stage, _ = self.fixture()
        (root / 'doc/page.html').write_text('another author changed this')
        with self.assertRaisesRegex(ValueError, 'concurrent_target_change'):
            migration.apply_stage(root, stage)
        self.assertFalse((root / guard.DELIVERY).exists())
        self.assertEqual('another author changed this', (root / 'doc/page.html').read_text())

    def test_changed_original_rejects_before_first_live_write(self):
        root, stage, inventory = self.fixture()
        (root / inventory['entries'][0]['path']).write_bytes(b'changed evidence')
        with self.assertRaisesRegex(ValueError, 'concurrent_original_change'):
            migration.apply_stage(root, stage)
        self.assertFalse((root / guard.DELIVERY).exists())

    def test_corrupt_stage_and_wrong_root_rejected(self):
        root, stage, _ = self.fixture()
        with self.assertRaisesRegex(ValueError, 'stage_root_mismatch'):
            migration.apply_stage(root.parent, stage)
        plan = guard.read_json(stage / 'plan.json')
        (stage / 'after' / plan['writes'][0]['path']).write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError, 'staged_bytes_changed'):
            migration.apply_stage(root, stage)

    def test_archive_missing_extra_duplicate_unsafe_and_symlink_rejected(self):
        root, _, inventory, mapping = self.completed()
        expected = {e['path']: e for e in inventory['entries']}
        original = guard.archive_bytes(root / mapping['archive_path'], expected)
        for variant in ['missing', 'extra', 'duplicate', 'unsafe', 'symlink', 'changed']:
            with self.subTest(variant=variant):
                path = root / 'bad.tar'
                pairs = list(original.items())
                if variant == 'missing':
                    pairs = pairs[:-1]
                elif variant == 'extra':
                    pairs.append(('extra.png', pairs[0][1]))
                elif variant == 'duplicate':
                    pairs.append(pairs[0])
                elif variant == 'unsafe':
                    pairs[0] = ('../escape.png', pairs[0][1])
                elif variant == 'changed':
                    pairs[0] = (pairs[0][0], bytes([pairs[0][1][0] ^ 1]) + pairs[0][1][1:])
                with tarfile.open(path, 'w') as archive:
                    for i, (name, data) in enumerate(pairs):
                        info = tarfile.TarInfo(name)
                        info.size = len(data)
                        if variant == 'symlink' and i == 0:
                            info.type = tarfile.SYMTYPE
                            info.linkname = '/tmp/escape'
                        archive.addfile(info, io.BytesIO(data))
                with self.assertRaisesRegex(ValueError, 'archive_member|original_bytes_hash'):
                    guard.archive_bytes(path, expected)

    def test_size_mime_and_pixel_changes_are_not_hidden_by_new_hash(self):
        root, _, inventory, mapping = self.completed()
        manifest_path = root / 'doc/assets/screenshots/manifest.json'
        original_manifest = guard.read_json(manifest_path)
        for size, color, fmt in [((13, 7), (41, 83, 157), 'PNG'),
                                 ((12, 7), (255, 0, 0), 'PNG'), ((12, 7), (41, 83, 157), 'JPEG')]:
            with self.subTest(size=size, color=color, format=fmt):
                stream = io.BytesIO()
                Image.new('RGB', size, color).save(stream, format=fmt)
                data = stream.getvalue()
                sha = guard.digest(data)
                canonical = 'doc/assets/screenshots/' + sha + '.png'
                (root / canonical).write_bytes(data)
                changed = json.loads(json.dumps(mapping))
                for entry in changed['entries']:
                    entry['derived_sha256'], entry['canonical_path'] = sha, canonical
                manifest = json.loads(json.dumps(original_manifest))
                manifest['assets'][0]['sha256'] = sha
                manifest['assets'][0]['canonical_path'] = canonical
                manifest_path.write_text(json.dumps(manifest))
                if fmt != 'PNG':
                    with self.assertRaisesRegex(ValueError, 'actual_image_format_mismatch'):
                        guard.check_images(root, inventory, changed)
                else:
                    self.assertTrue(any('derivation_or_pixel' in e for e in guard.check_images(root, inventory, changed)))
                manifest_path.write_text(json.dumps(original_manifest))

    def test_mapping_missing_duplicate_and_original_hash_as_derived_fail(self):
        root, _, inventory, mapping = self.completed()
        broken = dict(mapping, entries=mapping['entries'][:-1])
        self.assertEqual(['mapping_set_mismatch'], guard.check_images(root, inventory, broken))
        broken = dict(mapping, entries=mapping['entries'] * 2)
        self.assertEqual(['duplicate_inventory_or_mapping'], guard.check_images(root, inventory, broken))
        mapping['entries'][0]['derived_sha256'] = mapping['entries'][0]['original_sha256']
        self.assertTrue(any('derivation_or_pixel' in e for e in guard.check_images(root, inventory, mapping)))

    def test_missing_manifest_derivation_and_old_active_link_fail(self):
        root, _, inventory, mapping = self.completed()
        path = root / 'doc/assets/screenshots/manifest.json'
        manifest = guard.read_json(path)
        manifest['assets'][0]['derived_from_originals'] = []
        path.write_text(json.dumps(manifest))
        self.assertTrue(any('manifest_derivation_missing' in e for e in guard.check_images(root, inventory, mapping)))
        (root / 'doc/stale.html').write_text('<a href="qa/evidence/test-source-0/old.png">old</a>')
        self.assertTrue(any('old_active_link' in e for e in guard.check_images(root, inventory, mapping)))
        old = root / inventory['entries'][0]['path']
        old.write_bytes(b'leftover')
        self.assertTrue(any('legacy_image_still_present' in e for e in guard.check_images(root, inventory, mapping)))

    def test_no_silent_skip_for_missing_pillow(self):
        with patch.dict('sys.modules', {'PIL': None}):
            with self.assertRaises(ImportError):
                guard.pixels(b'input', 'JPEG')

    def test_unreviewed_original_refused_without_live_changes(self):
        root, stage, inventory = self.fixture()
        reviews = dict(entries=[dict(path=e['path'], original_sha256=e['sha256'],
                                    status='reviewed-no-obvious-sensitive-content', sensitive_content_found=True,
                                    reviewer='fixture', reviewed_on='2026-11-11') for e in inventory['entries']])
        with self.assertRaisesRegex(ValueError, 'source_or_review_mismatch'):
            migration.create_stage(root, stage.parent / 'unreviewed-stage', inventory, reviews)
        self.assertFalse((root / guard.DELIVERY).exists())

    def test_capacity_failure_leaves_live_repository_unchanged(self):
        root, stage, inventory = self.fixture()
        reviews = dict(entries=[dict(path=e['path'], original_sha256=e['sha256'],
                                    status='reviewed-no-obvious-sensitive-content', sensitive_content_found=False,
                                    reviewer='fixture', reviewed_on='2026-11-11') for e in inventory['entries']])
        before = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()}
        with patch.object(migration.shutil, 'disk_usage', return_value=type('Space', (), {'free': 0})()):
            with self.assertRaisesRegex(ValueError, 'insufficient_staging_capacity'):
                migration.create_stage(root, stage.parent / 'capacity-stage', inventory, reviews)
        self.assertEqual(before, {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()})

    def test_existing_png_gate_keeps_legacy_and_hash_rejections(self):
        from scripts.check_doc_image_assets import check
        root, _, _, mapping = self.completed()
        self.assertEqual([], check(root))
        (root / 'doc/legacy.png').write_bytes(b'not a PNG')
        self.assertTrue(any('legacy documentation PNG remains' in error for error in check(root)))
        path = root / mapping['entries'][0]['canonical_path']
        path.write_bytes(path.read_bytes() + b'changed')
        self.assertTrue(any('asset hash mismatch' in error for error in check(root)))

    def test_symlink_and_parent_escape_refused(self):
        root, _, _ = self.fixture()
        with self.assertRaisesRegex(ValueError, 'unsafe_relative_path'):
            guard.safe_path(root, '../outside')
        (root / 'link').symlink_to(root / 'doc')
        with self.assertRaisesRegex(ValueError, 'symlink_target'):
            guard.safe_path(root, 'link/index.html')


class CitationTests(unittest.TestCase):
    def fixture(self):
        temp = tempfile.TemporaryDirectory(prefix='test-doc-citations-')
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        (root / 'doc/postmortem').mkdir(parents=True)
        html, md = root / 'doc/postmortem/a.html', root / 'doc/postmortem/a.md'
        html.write_text('<html>historical plan; not implemented</html>')
        md.write_text('historical plan; not implemented')
        posts = dict(entries=[dict(id='P01', path='doc/postmortem/a.html',
                                   sha256=guard.digest(html.read_bytes()), markdown_sha256=guard.digest(md.read_bytes()))])
        (root / 'RELEASE_NOTES.md').write_text('[Historical plan](doc/postmortem/a.html)\nValidation pending.')
        (root / 'doc/RELEASE_NOTES.html').write_text('<a href="postmortem/a.html">Historical plan</a>Validation pending.')
        (root / 'doc/RELEASE_NOTES.md').write_text('[Historical plan](postmortem/a.html)\nValidation pending.')
        return root, posts

    def test_migration_cli_rejects_changed_frozen_inventory_before_staging(self):
        root, _ = self.fixture()
        source = root / guard.BASELINE / 'inventory.json'
        source.parent.mkdir(parents=True)
        source.write_text('{"entries": []}')
        stage = root / 'must-not-be-created'
        result = subprocess.run([sys.executable, str(Path(migration.__file__).resolve()),
                                 '--root', str(root), '--stage-dir', str(stage)],
                                capture_output=True, text=True)
        self.assertNotEqual(0, result.returncode)
        self.assertIn('frozen_inventory_changed', result.stderr)
        self.assertFalse(stage.exists())

    def test_real_links_and_historical_limitations_pass(self):
        root, posts = self.fixture()
        self.assertEqual([], guard.check_citations(root, posts, ['Validation pending.']))

    def test_string_comment_code_hidden_and_missing_link_cannot_pass(self):
        root, posts = self.fixture()
        for text in ['a.html', '<!-- <a href="postmortem/a.html">fake</a> -->',
                     '<pre><a href="postmortem/a.html">fake</a></pre>',
                     '<div hidden><a href="postmortem/a.html">fake</a></div>',
                     '<a style="display:none" href="postmortem/a.html">fake</a>',
                     '<a href="postmortem/a.html"></a>', '<a href="postmortem/missing.html">broken</a>']:
            with self.subTest(text=text):
                (root / 'doc/RELEASE_NOTES.html').write_text(text + 'Validation pending.')
                self.assertTrue(any('missing_visible' in e for e in guard.check_citations(root, posts, ['Validation pending.'])))
        for text in ['<!-- [fake](doc/postmortem/a.html) -->',
                     '```md\n[fake](doc/postmortem/a.html)\n```', '`[fake](doc/postmortem/a.html)`']:
            with self.subTest(markdown=text):
                (root / 'RELEASE_NOTES.md').write_text(text + '\nValidation pending.')
                self.assertTrue(any('RELEASE_NOTES.md:P01' in e for e in guard.check_citations(root, posts, [])))

    def test_pending_replaced_by_shipped_and_source_rewrite_fail(self):
        root, posts = self.fixture()
        path = root / 'RELEASE_NOTES.md'
        path.write_text(path.read_text().replace('Validation pending.', 'Shipped and verified.'))
        self.assertTrue(any('missing_historical_limitation' in e for e in guard.check_citations(root, posts, ['Validation pending.'])))
        (root / posts['entries'][0]['path']).write_text('claimed complete now')
        self.assertTrue(any('historical_postmortem_modified' in e for e in guard.check_citations(root, posts, [])))
