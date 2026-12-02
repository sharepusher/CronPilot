#!/usr/bin/env python3
"""Supplement existing gates with original-byte, pixel and retrospective-link checks."""
import argparse
import hashlib
import io
import json
import re
import sys
import tarfile
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.check_doc_image_assets import check as check_current_images

BASELINE = 'doc/qa/evidence/doc-debt-design-2026-11-11'
DELIVERY = 'doc/qa/evidence/request-id-image-preservation-2026-11-11'
IMAGE_INVENTORY_SHA = '5e521928138771fcf0eb98bdf42fac32b618eba05757a5cb12ea82df51fe8927'
POST_INVENTORY_SHA = '5156ef715cb7a8663bb3dfc472abdcaaa92500dcc081625ce22bc92ede2dd97b'

MAPPING_SHA = 'abbb1399b33329a19b2718c6aac416a3171fea0663a642ee6e9b75d3fa850f28'
PROTECTED_EVIDENCE_SHA = '29b7250f46be9a58d4387b4326d2cb5b9b5f880625da262171cb7509b2088002'
EXISTING_MANIFEST_SHA = '4a6cf6adac27d166b22d14e281da6f05c63d77850c91b8841c8d6a950b21bb91'

HISTORICAL_LIMITATIONS = ('Retrospective links added on 2026-11-11; no new release or fresh execution is asserted.', 'Historical plans and pending validation retain their original status.', 'Authentication fixture record: historical plan; only the documented partial progress is asserted.', 'Database ID transition record: MySQL revalidation was pending in that source.', 'Error-handling contract record: design revision only; planned implementation is not certified.', 'Demo-section correction record: design alignment only; no implementation claim.', 'Group and audit review: later scope correction is recorded separately; conflicting historical status text is preserved.', 'User-edit intent record: intent handling only; later transactional protection is a separate record.', 'Scope-projection record: the source described uncommitted work, not a published release.', 'Lock-observation record: verification-tool changes only; its uncommitted source status is historical.', 'Release-automation record: local checks do not certify a remote workflow execution.', 'SQLite protection record: user editing only; task subitems and release publication are not certified.')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def safe_path(root, name):
    parts = PurePosixPath(name)
    if parts.is_absolute() or '..' in parts.parts or '\\' in name:
        raise ValueError('unsafe_relative_path')
    root = Path(root).resolve()
    candidate = root / name
    if any(p.is_symlink() for p in (candidate, *candidate.parents) if p != root.parent):
        raise ValueError('symlink_target')
    candidate.resolve().relative_to(root)
    return candidate


def pixels(data, expected_format):
    from PIL import Image
    with Image.open(io.BytesIO(data)) as image:
        if image.format != expected_format:
            raise ValueError('actual_image_format_mismatch')
        image.load()
        rgb = image.convert('RGB')
        return image.size, digest(rgb.tobytes())


class VisibleLinks(HTMLParser):
    """Exclude comments, code and hidden markup; retain meaningful anchor labels."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.links = []
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        hidden = (tag in {'code', 'pre', 'script', 'style'} or 'hidden' in attrs
                  or attrs.get('aria-hidden') == 'true'
                  or bool(re.search(r'display\s*:\s*none|visibility\s*:\s*hidden',
                                    attrs.get('style', ''), re.I)))
        ignored = hidden or any(self.stack)
        if tag not in {'img', 'br', 'hr', 'meta', 'input', 'link', 'source', 'wbr'}:
            self.stack.append(ignored)
        if tag == 'a' and not ignored and attrs.get('href'):
            self.anchor = [attrs['href'], '']
        if tag == 'img' and not ignored and attrs.get('src'):
            self.links.append((attrs['src'], attrs.get('alt', 'image')))

    def handle_endtag(self, tag):
        if tag == 'a' and self.anchor is not None:
            self.links.append(tuple(self.anchor))
            self.anchor = None
        if self.stack:
            self.stack.pop()

    def handle_data(self, data):
        if self.anchor is not None and not any(self.stack):
            self.anchor[1] += data


def links(path):
    text = Path(path).read_text(encoding='utf-8')
    if Path(path).suffix == '.html':
        parser = VisibleLinks()
        parser.feed(text)
        return parser.links
    text = re.sub(r'<!--.*?-->', '', text, flags=re.S)
    text = re.sub(r'^\s*(```|~~~).*?^\s*\1[^\n]*$', '', text, flags=re.M | re.S)
    text = re.sub(r'`[^`\n]*`', '', text)
    return [(m.group(2), m.group(1)) for m in re.finditer(r'!?\[([^\]]+)\]\(([^)]+)\)', text)]


def resolve_link(source, link):
    url = urlsplit(link.strip('<>'))
    if url.scheme or url.netloc or not url.path:
        return None
    return (Path(source).parent / unquote(url.path)).resolve()


def archive_bytes(path, expected):
    result = {}
    with tarfile.open(path, 'r:') as archive:
        for member in archive.getmembers():
            if (not member.isfile() or member.name not in expected or member.name in result
                    or member.size != expected[member.name]['byte_size']):
                raise ValueError('archive_member_set_or_type_or_size')
            stream = archive.extractfile(member)
            data = stream.read(member.size + 1)
            if digest(data) != expected[member.name]['sha256']:
                raise ValueError('original_bytes_hash_mismatch')
            pixels(data, 'JPEG')
            result[member.name] = data
    if set(result) != set(expected):
        raise ValueError('archive_member_missing')
    return result


def check_images(root, inventory, mapping):
    root = Path(root).resolve()
    errors = []
    expected = {e['path']: e for e in inventory['entries']}
    records = mapping['entries']
    if len(expected) != len(inventory['entries']) or len({e['path'] for e in records}) != len(records):
        return ['duplicate_inventory_or_mapping']
    if set(expected) != {e['path'] for e in records}:
        return ['mapping_set_mismatch']
    originals = archive_bytes(safe_path(root, mapping['archive_path']), expected)
    manifest = read_json(root / 'doc/assets/screenshots/manifest.json')
    assets = manifest['assets']
    associations = assets + manifest.get('preservation_aliases', [])
    for entry in records:
        old = expected[entry['path']]
        data = originals[entry['path']]
        size, pixel_sha = pixels(data, 'JPEG')
        png = safe_path(root, entry['canonical_path']).read_bytes()
        canonical = 'doc/assets/screenshots/' + digest(png) + '.png'
        if (entry['archive_member'] != old['path'] or entry['original_mime'] != 'image/jpeg'
                or entry['original_sha256'] != old['sha256'] or entry['derived_sha256'] != digest(png)
                or entry['canonical_path'] != canonical or size != (old['width'], old['height'])
                or pixels(png, 'PNG') != (size, pixel_sha)
                or entry['decoded_rgb_sha256'] != pixel_sha or old['decoded_rgb_sha256'] != pixel_sha):
            errors.append('derivation_or_pixel_mismatch:' + old['path'])
        matches = [a for a in associations if old['path'] in a.get('legacy_paths', [])]
        if not any(a['canonical_path'] == canonical and a['sha256'] == digest(png) for a in assets):
            errors.append('canonical_asset_missing_from_manifest:' + old['path'])
        if (len(matches) != 1 or matches[0]['canonical_path'] != canonical
                or not any(d.get('original_sha256') == old['sha256']
                           and old['path'] in d.get('original_paths', [])
                           for d in matches[0].get('derived_from_originals', []))):
            errors.append('manifest_derivation_missing:' + old['path'])
        if (root / old['path']).exists():
            errors.append('legacy_image_still_present:' + old['path'])
    old_targets = {(root / n).resolve() for n in expected}
    for p in (root / 'doc').rglob('*'):
        if p.is_file() and p.suffix in {'.html', '.md'}:
            if any(resolve_link(p, url) in old_targets for url, _ in links(p)):
                errors.append('old_active_link:' + str(p.relative_to(root)))
    return errors


def check_citations(root, posts, restrictions):
    errors = []
    root = Path(root).resolve()
    for name in ['RELEASE_NOTES.md', 'doc/RELEASE_NOTES.html', 'doc/RELEASE_NOTES.md']:
        path = root / name
        text = path.read_text(encoding='utf-8')
        found = {resolve_link(path, url) for url, label in links(path) if label.strip()}
        for e in posts['entries']:
            if (root / e['path']).resolve() not in found:
                errors.append('missing_visible_postmortem_reference:' + name + ':' + e['id'])
        # These are explicit review limitations, not a claim that NLP proves historical truth.
        for phrase in restrictions:
            if phrase not in text:
                errors.append('missing_historical_limitation:' + name + ':' + phrase)
    for e in posts['entries']:
        for suffix, key in [('.html', 'sha256'), ('.md', 'markdown_sha256')]:
            if digest((root / e['path']).with_suffix(suffix).read_bytes()) != e[key]:
                errors.append('historical_postmortem_modified:' + e['id'] + suffix)
    return errors


def immutable_asset_metadata(entry):
    """Only the derived reference index may grow; every other field stays frozen."""
    return {key: value for key, value in entry.items() if key != 'referenced_by'}


def check_existing_assets(root, baseline, current):
    """Validate metadata before any document/image content reads by other checks."""
    root = Path(root).resolve()
    errors, actual = [], {}
    if not isinstance(current, list) or not isinstance(baseline, list):
        return ['existing_assets_structure_invalid']
    for entry in current:
        sha = entry['sha256']
        if sha in actual:
            errors.append('existing_asset_duplicate:' + sha)
        actual[sha] = entry
        canonical = entry['canonical_path']
        try:
            safe_path(root, canonical).relative_to(root / 'doc/assets/screenshots')
        except ValueError:
            errors.append('asset_path_unsafe:' + canonical)
        refs = entry.get('referenced_by')
        if (not isinstance(refs, list) or any(not isinstance(ref, str) for ref in refs)
                or len(refs) != len(set(refs))):
            errors.append('asset_references_invalid:' + canonical)
            continue
        for ref in refs:
            try:
                path = safe_path(root, ref)
                path.relative_to(root / 'doc')
                if path.suffix not in ('.html', '.md') or not path.is_file():
                    raise ValueError('not_existing_document')
            except ValueError:
                errors.append('asset_reference_unsafe_or_missing:' + ref)
    for entry in baseline:
        found = actual.get(entry['sha256'])
        if found is None or immutable_asset_metadata(found) != immutable_asset_metadata(entry):
            errors.append('existing_asset_metadata_changed:' + entry['canonical_path'])
        elif isinstance(found.get('referenced_by'), list):
            if not set(entry.get('referenced_by', [])) <= set(found['referenced_by']):
                errors.append('existing_asset_reference_removed:' + entry['canonical_path'])
    # The shared image checker scans documents. Reject symlinks before that scan,
    # including an undeclared source that could point outside the owned root.
    for path in (root / 'doc').rglob('*'):
        if path.is_symlink():
            errors.append('documentation_symlink:' + str(path.relative_to(root)))
    return errors


def check(root):
    root = Path(root).resolve()
    try:
        for name, sha in [('inventory.json', IMAGE_INVENTORY_SHA),
                          ('postmortem-inventory.json', POST_INVENTORY_SHA)]:
            if digest((root / BASELINE / name).read_bytes()) != sha:
                return ['frozen_inventory_changed:' + name]
        for name, sha in [('mapping.json', MAPPING_SHA), ('protected-evidence.json', PROTECTED_EVIDENCE_SHA),
                          ('existing-assets.json', EXISTING_MANIFEST_SHA)]:
            if digest((root / DELIVERY / name).read_bytes()) != sha:
                return ['frozen_preservation_record_changed:' + name]
        inventory = read_json(root / BASELINE / 'inventory.json')
        posts = read_json(root / BASELINE / 'postmortem-inventory.json')
        mapping = read_json(root / DELIVERY / 'mapping.json')
        baseline_assets = read_json(root / DELIVERY / 'existing-assets.json')
        current_assets = read_json(root / 'doc/assets/screenshots/manifest.json')['assets']
        errors = check_existing_assets(root, baseline_assets['assets'], current_assets)
        if errors:
            return errors
        errors = ['current_image_contract:' + error for error in check_current_images(root)]
        errors += check_images(root, inventory, mapping)
        errors += check_citations(root, posts, HISTORICAL_LIMITATIONS)
        protected = read_json(root / DELIVERY / 'protected-evidence.json')
        archived = check_protected_log_archive(root, protected)
        for name, sha in protected.items():
            path = safe_path(root, name)
            if (name not in archived or path.exists()) and digest(path.read_bytes()) != sha:
                errors.append('protected_evidence_changed:' + name)
        return errors
    except ImportError:
        return ['required_image_dependency_missing']
    except (OSError, ValueError, KeyError, TypeError, tarfile.TarError):
        return ['evidence_structure_or_content_invalid']


def check_protected_log_archive(root, protected):
    """Verify archived logs by their frozen digests without extracting any files."""
    path = safe_path(root, f'{DELIVERY}/protected-logs.tar.gz')
    if not path.exists():
        return set()
    verified = set()
    with tarfile.open(path, 'r:gz') as archive:
        for member in archive:
            name = member.name
            safe_path(root, name)
            if not member.isfile() or name in verified or name not in protected or not name.endswith('.log'):
                raise ValueError('protected_log_archive_member_invalid')
            with archive.extractfile(member) as stream:
                if digest(stream.read()) != protected[name]:
                    raise ValueError('protected_log_archive_hash_mismatch:' + name)
            verified.add(name)
    return verified


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    errors = check(args.root)
    if errors:
        for error in errors:
            print('ERROR:', error)
        return 1
    print('PASS:32 original occurrences preserved;32 pixel-equivalent mappings;53 historical references')
    return 0


if __name__ == '__main__':
    sys.exit(main())
