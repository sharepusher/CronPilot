#!/usr/bin/env python3
"""Bounded, resumable preservation migration. Defaults to staging, never deletion-only."""
import argparse
import fcntl
import io
import json
import os
import re
import shutil
import sys
import tarfile
from collections import defaultdict
from html import escape
from pathlib import Path
from urllib.parse import unquote, urlsplit

if __package__ in {None, ''}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.check_doc_debt_reconciliation import (
    BASELINE,
    DELIVERY,
    IMAGE_INVENTORY_SHA,
    archive_bytes,
    digest,
    pixels,
    read_json,
    safe_path,
)

GALLERY = 'doc/qa/request-id-image-preservation-2026-11-11.html'
PHASES = ('archive', 'assets', 'manifest', 'html', 'markdown', 'retire', 'summary')


def encoded_json(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def markdown_bytes(stage, name):
    from scripts import html_docs_to_markdown as converter
    previous = converter.DOC
    try:
        converter.DOC = stage / 'doc'
        return converter.html_to_md(stage / name).encode('utf-8')
    finally:
        converter.DOC = previous


def png_bytes(data):
    from PIL import Image
    image = Image.open(io.BytesIO(data))
    if image.format != 'JPEG':
        raise ValueError('source_not_jpeg')
    image.load()
    out = io.BytesIO()
    image.convert('RGB').save(out, format='PNG')
    return out.getvalue()


def rewrite_links(text, source, root, replacements):
    def replace(match):
        url = urlsplit(match.group(2))
        if url.scheme or url.netloc or not url.path:
            return match.group(0)
        old = (source.parent / unquote(url.path)).resolve()
        target = replacements.get(old)
        if target is None:
            return match.group(0)
        relative = os.path.relpath(root / target, source.parent).replace(os.sep, '/')
        suffix = ('?' + url.query if url.query else '') + ('#' + url.fragment if url.fragment else '')
        return match.group(1) + relative + suffix + match.group(3)
    # Only actual attribute values, not prose, snapshots or JSON fields.
    return re.sub(r'((?:href|src)\s*=\s*[\"\'])([^\"\']+)([\"\'])', replace, text)


def gallery(entries):
    parts = ['<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
             '<meta name="viewport" content="width=device-width,initial-scale=1">'
             '<title>Request ID历史图片原件保全与展示台账</title>'
             '<style>body{font-family:system-ui;max-width:1100px;margin:auto;padding:24px;'
             'line-height:1.7;background:Canvas;color:CanvasText}img{max-width:100%;height:auto}'
             'code{overflow-wrap:anywhere}section{border-top:1px solid GrayText;margin-top:2em}</style>'
             '</head><body><h1>Request ID历史图片原件保全与展示台账</h1>'
             '<p>2026-11-11 · 原始采集路径32项；展示图为原JPEG解码后像素等价PNG。'
             '这里只验证保全/展示，不重新认证历史功能、角色或发布状态。</p>'
             '<p><a href="evidence/request-id-image-preservation-2026-11-11/originals.tar">'
             '下载全部原件（32个原路径成员；JPEG原字节）</a> · '
             '<a href="evidence/request-id-image-preservation-2026-11-11/mapping.json">'
             '逐项原SHA、衍生SHA与成员映射</a></p>']
    for e in entries:
        src = '../assets/screenshots/' + Path(e['canonical_path']).name
        image_tag = ('<img src="' + src + '" alt="' + e['id'] + ' 历史证据展示图">'
                     if not e.get('reuse_existing_asset') else
                     '<p>复用既有已审查资产；用上方链接查看，保留其原有渲染引用元数据。</p>')
        parts.append('<section id="' + e['id'] + '"><h2>' + e['id'] + ' · '
                     + escape(Path(e['path']).name) + '</h2><p><code>' + escape(e['path'])
                     + '</code></p><p>' + escape(e['assessment']) + '</p><p>原件SHA：<code>'
                     + e['original_sha256'] + '</code><br>PNG SHA：<code>' + e['derived_sha256']
                     + '</code></p><a href="' + src + '">打开规范展示图</a>'
                     + image_tag + '</section>')
    parts.append('<footer><a href="request-id-image-preservation-2026-11-11.md">Markdown版</a>'
                 ' · <a href="../index.html">文档索引</a></footer></body></html>')
    return '\n'.join(parts).encode('utf-8')


def create_stage(root, stage, inventory, reviews):
    """All source reads/validation precede live writes; stage is owned and retained."""
    root, stage = Path(root).resolve(), Path(stage).resolve()
    if stage.exists() and any(stage.iterdir()):
        raise ValueError('stage_not_empty')
    stage.mkdir(parents=True, exist_ok=True)
    records = inventory['entries']
    if len({e['path'] for e in records}) != len(records):
        raise ValueError('duplicate_inventory')
    reviewed = {e['path']: e for e in reviews['entries']}
    if set(reviewed) != {e['path'] for e in records}:
        raise ValueError('review_set_mismatch')
    originals, writes, entries, by_png = {}, {}, [], defaultdict(list)
    original_manifest = read_json(root / 'doc/assets/screenshots/manifest.json')
    existing_paths = {e['canonical_path'] for e in original_manifest['assets']}
    for e in records:
        data = safe_path(root, e['path']).read_bytes()
        review = reviewed[e['path']]
        if (digest(data) != e['sha256'] or review['original_sha256'] != e['sha256']
                or review['status'] != 'reviewed-no-obvious-sensitive-content'
                or review.get('sensitive_content_found') is not False
                or not review.get('reviewer') or not review.get('reviewed_on')):
            raise ValueError('source_or_review_mismatch')
        size, pixel_sha = pixels(data, 'JPEG')
        if size != (e['width'], e['height']) or pixel_sha != e['decoded_rgb_sha256']:
            raise ValueError('source_pixel_mismatch')
        png = png_bytes(data)
        if pixels(png, 'PNG') != (size, pixel_sha):
            raise ValueError('conversion_pixel_mismatch')
        canonical = 'doc/assets/screenshots/' + digest(png) + '.png'
        writes[canonical] = ('assets', png)
        originals[e['path']] = data
        row = dict(id=e['id'], path=e['path'], original_sha256=e['sha256'],
                   original_mime='image/jpeg', archive_member=e['path'],
                   canonical_path=canonical, derived_sha256=digest(png),
                   decoded_rgb_sha256=pixel_sha, width=size[0], height=size[1],
                   assessment=e['item_assessment'], content_review=review,
                   reuse_existing_asset=canonical in existing_paths)
        entries.append(row)
        by_png[canonical].append(row)
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode='w', format=tarfile.USTAR_FORMAT) as tar:
        for name, data in sorted(originals.items()):
            info = tarfile.TarInfo(name)
            info.size, info.mode, info.mtime = len(data), 0o644, 0
            tar.addfile(info, io.BytesIO(data))
    archive_path = DELIVERY + '/originals.tar'
    writes[archive_path] = ('archive', archive.getvalue())
    replacements = {(root / e['path']).resolve(): e['canonical_path'] for e in entries}
    for source in (root / 'doc').rglob('*.html'):
        text = source.read_text(encoding='utf-8')
        updated = rewrite_links(text, source, root, replacements)
        if text != updated:
            writes[str(source.relative_to(root))] = ('html', updated.encode('utf-8'))
    writes[GALLERY] = ('html', gallery(entries))
    # Add a complete new index item; never move or slice an existing item.
    marker = '<li><div class="title"><a href="qa/test-governance-b1-b2-delivery-2026-11-11.html">'
    index = (root / 'doc/index.html').read_text(encoding='utf-8')
    item = ('<li><div class="title"><a href="qa/request-id-image-preservation-2026-11-11.html">'
            'Request ID历史图片原件保全与展示台账</a><span class="blurb">原件32项保全、'
            '双SHA与像素等价展示；不重写历史验收</span></div><div class="links">'
            '<a href="qa/request-id-image-preservation-2026-11-11.html">HTML</a>'
            '<a href="qa/request-id-image-preservation-2026-11-11.md">MD</a></div></li>\n')
    if marker not in index:
        raise ValueError('index_anchor_missing')
    writes['doc/index.html'] = ('html', index.replace(marker, item + marker, 1).encode('utf-8'))
    index_md = (root / 'doc/index.md').read_text(encoding='utf-8')
    writes['doc/index.md'] = ('markdown', (index_md + '\n- Request ID历史图片原件保全与展示台账：'
                                        '[HTML](qa/request-id-image-preservation-2026-11-11.html) · '
                                        '[Markdown](qa/request-id-image-preservation-2026-11-11.md)\n').encode('utf-8'))
    for name, (_, data) in list(writes.items()):
        if name.endswith('.html') and name != 'doc/index.html':
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            writes[str(Path(name).with_suffix('.md'))] = ('markdown', markdown_bytes(stage, name))
    manifest = read_json(root / 'doc/assets/screenshots/manifest.json')
    existing = {e['canonical_path']: e for e in manifest['assets']}
    for canonical, rows in by_png.items():
        references, linked = set(), set()
        for name, (_, data) in writes.items():
            if not name.endswith(('.html', '.md')):
                continue
            text = data.decode('utf-8')
            if Path(canonical).name not in text:
                continue
            linked.add(name)
            if canonical not in existing and name in {GALLERY, str(Path(GALLERY).with_suffix('.md'))}:
                references.add(name)
        derived = defaultdict(list)
        for e in rows:
            derived[e['original_sha256']].append(e['path'])
        target_entries = manifest['assets'] if canonical not in existing else manifest.setdefault('preservation_aliases', [])
        target_entries.append(dict(
            sha256=rows[0]['derived_sha256'], canonical_path=canonical,
            byte_size=len(writes[canonical][1]), mime='image/png',
            legacy_paths=sorted(e['path'] for e in rows), referenced_by=sorted(references),
            linked_by=sorted(linked),
            derived_from_originals=[dict(original_sha256=h, original_mime='image/jpeg',
                                        archive_path=archive_path, original_paths=sorted(paths))
                                   for h, paths in sorted(derived.items())],
            provenance=dict(owner='CronPilot', source='original Request ID validation screenshots',
                            source_ref=archive_path, basis='project-owned local/isolated validation; original bytes preserved'),
            content_review=dict(reviewed_on='2026-11-11', reviewer='Codex agent',
                                status='reviewed-no-obvious-sensitive-content')))
    writes['doc/assets/screenshots/manifest.json'] = ('manifest', encoded_json(manifest))
    mapping = dict(schema_version=1, archive_path=archive_path, entries=entries,
                   original_inventory=BASELINE + '/inventory.json',
                   boundary='preservation and pixel equivalence only; no historical execution/release certification')
    writes[DELIVERY + '/mapping.json'] = ('manifest', encoded_json(mapping))
    writes[DELIVERY + '/existing-assets.json'] = ('archive', (root / 'doc/assets/screenshots/manifest.json').read_bytes())
    # Preserve immutable historical evidence and the existing gate implementations.
    protected = {}
    excluded = {e['path'] for e in entries}
    for source in (root / 'doc/qa/evidence').rglob('*'):
        name = str(source.relative_to(root))
        if (source.is_file() and name not in excluded and not name.startswith(DELIVERY + '/')
                and '/doc-debt-implementation-2026-11-11/' not in name):
            protected[name] = digest(source.read_bytes())
    for name in ['scripts/check_doc_image_assets.py', 'scripts/check_postmortem_completeness.py',
                 'scripts/check_qa_image_migration.py']:
        protected[name] = digest((root / name).read_bytes())
    for e in existing.values():
        protected[e['canonical_path']] = digest((root / e['canonical_path']).read_bytes())
    writes[DELIVERY + '/protected-evidence.json'] = ('archive', encoded_json(protected))
    ledger_name = 'doc/_pending_sync/已合并补丁记录.md'
    ledger = (root / ledger_name).read_text(encoding='utf-8')
    ledger += '\n\n## 2026-11-11 已确认rev.1：原件保全后迁出旧图片路径\n\n'
    for e in entries:
        ledger += ('- `' + e['path'] + '`：目录整改，非证据销毁。原字节先保全于`' + archive_path
                   + '`成员`' + e['archive_member'] + '`；原SHA `' + e['original_sha256']
                   + '`；展示衍生图`' + e['canonical_path'] + '`。归档回读与像素等价验证后才迁出。\n')
    writes[ledger_name] = ('markdown', ledger.encode('utf-8'))
    required = sum(len(data) * 3 for _, data in writes.values()) + 8 * 1024 * 1024
    if shutil.disk_usage(root).free < required:
        raise ValueError('insufficient_staging_capacity')
    plan = dict(schema_version=1, root=str(root), originals=records, archive_path=archive_path,
                writes=[], status='STAGED_NOT_APPLIED')
    for name, (phase, data) in sorted(writes.items()):
        target = safe_path(root, name)
        before = target.read_bytes() if target.exists() else None
        stored = stage / 'after' / name
        stored.parent.mkdir(parents=True, exist_ok=True)
        stored.write_bytes(data)
        if before is not None:
            backup = stage / 'before' / name
            backup.parent.mkdir(parents=True, exist_ok=True)
            backup.write_bytes(before)
        plan['writes'].append(dict(path=name, phase=phase, before=digest(before) if before is not None else None,
                                   after=digest(data)))
    (stage / 'plan.json').write_bytes(encoded_json(plan))
    archive_bytes(stage / 'after' / archive_path, {e['path']: e for e in records})
    return plan


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.doc-debt-tmp')
    if temp.exists():
        raise ValueError('temporary_target_collision')
    try:
        with temp.open('xb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def apply_stage(root, stage, fail_after=None):
    root, stage = Path(root).resolve(), Path(stage).resolve()
    plan = read_json(stage / 'plan.json')
    if plan['root'] != str(root):
        raise ValueError('stage_root_mismatch')
    lock = (stage / 'apply.lock').open('a')
    try:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        for e in plan['writes']:
            target = safe_path(root, e['path'])
            actual = digest(target.read_bytes()) if target.exists() else None
            if actual not in {e['before'], e['after']}:
                raise ValueError('concurrent_target_change:' + e['path'])
            if digest((stage / 'after' / e['path']).read_bytes()) != e['after']:
                raise ValueError('staged_bytes_changed')
        expected = {e['path']: e for e in plan['originals']}
        for name, e in expected.items():
            p = safe_path(root, name)
            if p.exists() and digest(p.read_bytes()) != e['sha256']:
                raise ValueError('concurrent_original_change')
        for phase in PHASES:
            for e in plan['writes']:
                if e['phase'] != phase:
                    continue
                target = safe_path(root, e['path'])
                actual = digest(target.read_bytes()) if target.exists() else None
                if actual == e['after']:
                    continue
                if actual != e['before']:
                    raise ValueError('concurrent_target_change:' + e['path'])
                atomic_write(target, (stage / 'after' / e['path']).read_bytes())
            if phase == 'retire':
                archive_bytes(root / plan['archive_path'], expected)
                # Verify every staged live output before removing any legacy path.
                if any(digest((root / e['path']).read_bytes()) != e['after'] for e in plan['writes']):
                    raise ValueError('live_output_changed_before_retirement')
                for i, (name, e) in enumerate(expected.items()):
                    p = safe_path(root, name)
                    if p.exists():
                        if digest(p.read_bytes()) != e['sha256']:
                            raise ValueError('original_changed_before_retirement')
                        p.unlink()  # All original bytes were re-read from the public archive above.
                    if fail_after == 'retire' and i == 0:
                        raise RuntimeError('injected_after_retire')
            atomic_write(stage / 'journal.json', encoded_json(dict(root=str(root), completed=phase)))
            if phase == fail_after:
                raise RuntimeError('injected_after_' + phase)
        return dict(status='PASS', original_occurrences=len(expected), stage=str(stage))
    finally:
        lock.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--stage-dir', type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve()
    inventory_path = root / BASELINE / 'inventory.json'
    if digest(inventory_path.read_bytes()) != IMAGE_INVENTORY_SHA:
        raise ValueError('frozen_inventory_changed')
    if not (args.stage_dir / 'plan.json').exists():
        create_stage(root, args.stage_dir, read_json(root / BASELINE / 'inventory.json'),
                     read_json(root / 'doc/qa/evidence/doc-debt-implementation-2026-11-11/content-review.json'))
    if args.apply:
        print(json.dumps(apply_stage(root, args.stage_dir)))
    else:
        print('STAGED_NOT_APPLIED; review plan.json, then use --apply with the same stage directory')
    return 0


if __name__ == '__main__':
    sys.exit(main())
