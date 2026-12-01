"""Read-only baseline approval contract. A candidate is never approval."""
import hashlib
import json
import platform
import re
from pathlib import Path

from scripts.visual_verification import PAGES


def require_baseline_ref(value):
    if not isinstance(value, str) or re.fullmatch(r'[0-9a-f]{40}', value) is None:
        raise ValueError('approved_baseline_ref_missing_or_invalid')
    return value


def snapshot_digest(sources):
    return hashlib.sha256(json.dumps(sources, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def validate_baseline(directory, browser_version=None):
    directory = Path(directory)
    path = directory / 'review.json'
    if not path.is_file():
        raise ValueError('visual_baseline_review_missing')
    review = json.loads(path.read_text())
    if review.get('status') != 'APPROVED' or not all(
            isinstance(review.get(key), str) and review[key].strip()
            for key in ('reviewer', 'review_reference', 'source_head', 'browser_version', 'playwright_version')):
        raise ValueError('visual_baseline_not_approved')
    if re.fullmatch(r'[0-9a-f]{40}', review['source_head']) is None:
        raise ValueError('visual_baseline_source_head_invalid')
    sources = review.get('source_sha256')
    if (review.get('source_dirty') is not False or not isinstance(sources, dict) or not sources or
            any(not isinstance(value, str) or re.fullmatch(r'[0-9a-f]{64}', value) is None
                for value in sources.values()) or review.get('source_snapshot_sha256') != snapshot_digest(sources)):
        raise ValueError('visual_baseline_source_snapshot_invalid')
    if review.get('platform') != platform.system().lower() or review.get('viewport') != [1280, 900]:
        raise ValueError('visual_baseline_environment_mismatch')
    if browser_version is not None and review['browser_version'] != browser_version:
        raise ValueError('visual_baseline_browser_mismatch')
    expected = [slug for slug, _ in PAGES]
    rows = review.get('observations', [])
    if not expected or sorted(row.get('scene', '') for row in rows) != sorted(expected):
        raise ValueError('visual_baseline_scene_set_mismatch')
    for row in rows:
        image = directory / (row['scene'] + '.png')
        if row.get('status') != 'PASS' or row.get('http_status') != 200 or not image.is_file():
            raise ValueError('visual_baseline_image_missing_or_invalid')
        if hashlib.sha256(image.read_bytes()).hexdigest() != row.get('sha256'):
            raise ValueError('visual_baseline_image_hash_mismatch')
    return review
