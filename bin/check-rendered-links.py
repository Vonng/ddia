#!/usr/bin/env python3
"""Check internal links, fragments and media in built Hugo pages, read-only.

By default check the primary Simplified Chinese pages; --all includes every
rendered language and generated page. --second-edition includes all HTML source
pages except v1/v1_tw and still checks every local destination. Cross-edition
links are excluded only from the default scope. This script requires an existing
build and never runs Hugo. --editions also checks the six publication scopes.
"""

from __future__ import annotations

import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urljoin, urlsplit

from book_sources import CHAPTERS, public_stem


LANGUAGES = ('zh', 'tw', 'en')
LEGACY_LANGUAGES = {'v1': 'zh', 'v1_tw': 'tw'}
EXCLUDED_PREFIXES = ('/tw/', '/en/', '/v1/', '/v1_tw/')
SKIPPED_SCHEMES = {'data', 'javascript', 'mailto', 'tel'}


class References(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.targets = []; self.anchors = set()
        self.search_index = None
        self.book_pages = []
        self.canonical = None
        self.version_url = None
        self.version_targets = set()
        self.translations = set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'a' and values.get('href'):
            if 'td-nav-hover-menu__option' in values.get('class', '').split():
                self.version_targets.add(values['href'])
            if values.get('hreflang'):
                self.translations.add(values['href'])
        if tag == 'html':
            self.version_url = values.get('data-td-version-html')
        if values.get('data-td-index-src'):
            self.search_index = values['data-td-index-src']
        if values.get('data-td-book-page'):
            self.book_pages.append(values['data-td-book-page'])
        if tag == 'link' and values.get('rel') == 'canonical':
            self.canonical = values.get('href')
        for key in ('id', 'name'):
            if values.get(key):
                self.anchors.add(values[key])
        for key in ('href', 'src'):
            if values.get(key):
                self.targets.append(values[key])
        for candidate in (values.get('srcset') or '').split(','):
            parts = candidate.strip().split(maxsplit=1)
            if parts:
                self.targets.append(parts[0])


def output_path(public: Path, url_path: str) -> Path | None:
    relative = unquote(url_path).lstrip('/'); direct = public/relative
    candidates = [direct]
    if url_path.endswith('/') or not direct.suffix:
        candidates.insert(0, direct/'index.html')
    if not direct.suffix:
        candidates.append(public/f'{relative}.html')
    return next((candidate for candidate in candidates if candidate.is_file()), None)


def edition_root(version, language):
    parts = ([version] if version != 'v2' else []) + ([language] if language != 'zh' else [])
    return '/' + ''.join(part + '/' for part in parts)


def check_editions(root, public, parse):
    """Check the six published books, native topic pairing and historic URLs."""
    errors = []
    matrix = {}
    for version, topics in CHAPTERS.items():
        isbn = {'v2': '9781098119058', 'v1': '9781491903063'}[version]
        publisher = f'https://www.oreilly.com/library/view/designing-data-intensive-applications/{isbn}/'
        slugs = [f'ch{n}' for n in range(1, len(topics) + 1)]
        other = 'v1' if version == 'v2' else 'v2'
        for lang in LANGUAGES:
            prefix = edition_root(version, lang)
            folder = public / prefix.lstrip('/')
            try:
                home = parse(folder/'index.html')
                toc = parse(folder/'toc/index.html')
                printed = parse(folder/'_print/index.html').book_pages
                rows = json.loads((public / urlsplit(home.search_index or '').path.lstrip('/')).read_bytes())
                search = {*slugs, 'toc'}
                if lang != 'en':
                    search.update(('preface', 'glossary', 'colophon'))
                checks = {
                    'native edition home': home.version_url == prefix,
                    'scoped search': sorted(row['ref'] for row in rows) == sorted(prefix + slug + '/' for slug in search),
                    'printed chapter order': [p[1:] for p in printed if p[1:] in topics] == list(topics),
                }
                if lang == 'en':
                    pages = {*slugs, 'toc', 'part-i', 'part-ii', 'part-iii'}
                    checks['English public pages'] = (
                        {f.relative_to(folder).as_posix() for f in folder.rglob('index.md')}
                        == {'index.md', *(f'{slug}/index.md' for slug in pages)}
                    )
                    checks['English publisher'] = publisher in home.targets and publisher in toc.targets
                for number, (topic, slug) in enumerate(zip(topics, slugs), 1):
                    page = parse(folder/slug/'index.html')
                    translations = {edition_root(version, peer) + slug + '/' for peer in LANGUAGES if peer != lang}
                    checks[f'{slug} translations'] = translations <= page.translations
                    counterpart = edition_root(other, lang)
                    if topic in CHAPTERS[other]:
                        counterpart += public_stem(topic, other) + '/'
                    checks[f'{slug} edition switch'] = counterpart in page.version_targets
                    if version == 'v2':
                        pinned = parse(public/'v2'/prefix.lstrip('/')/slug/'index.html')
                        checks[f'{slug} pinned address'] = urlsplit(pinned.canonical or '').path == prefix + slug + '/'
                    if lang == 'en':
                        checks[f'{slug} directory links'] = translations <= set(toc.targets)
                        checks[f'{slug} publisher'] = publisher + f'ch{number:02}.html' in page.targets
                        # All bibliographic entries must survive even when the citing paragraph is omitted.
                        source = (root/f'reference/v2/en/{slug}.md' if version == 'v2'
                                  else root/'content/v1/zh'/f'{topic}.md').read_text()
                        if version == 'v2':
                            count = len(re.findall(r'^\[\^\d+\]:', source, re.M))
                        else:
                            count = len(re.findall(r'^\d+\. ', source.split('## 参考文献')[-1], re.M))
                        refs = {f'ref-{number}-{n}' for n in range(1, count + 1)}
                        markdown = (folder/slug/'index.md').read_text()
                        headings = re.findall(r'^## (.+?) \{#[^}]+\}$', markdown, re.M)
                        checks[f'{slug} excerpt headings'] = (
                            headings == ['Opening', 'Summary', 'References']
                            and len(re.findall(r'^## ', markdown, re.M)) == len(headings)
                        )
                        checks[f'{slug} opening, summary and bibliography'] = (
                            count > 0 and refs == {a for a in page.anchors if a.startswith(f'ref-{number}-')}
                            and {'opening', 'summary', 'references'} <= page.anchors
                        )
                for check, passed in checks.items():
                    if not passed:
                        errors.append({'source': prefix, 'check': check})
                matrix[f'{version}/{lang}'] = {'home': prefix, 'search_pages': len(rows), 'print_chapters': len(topics)}
            except (OSError, KeyError, ValueError) as exc:
                errors.append({'source': prefix, 'check': 'edition outputs', 'detail': str(exc)})

    canonical_root = public/'v1/tw'
    for current in sorted(canonical_root.rglob('*')):
        if not current.is_file():
            continue
        relative = current.relative_to(canonical_root)
        previous = public/'v1_tw'/relative
        if not previous.is_file():
            errors.append({'check': 'missing legacy address', 'target': str(relative)})
        elif current.suffix == '.html':
            target = '/v1/tw/' + relative.as_posix().removesuffix('index.html')
            if urlsplit(parse(previous).canonical or '').path != target:
                errors.append({'check': 'legacy redirect destination', 'target': target})
    return matrix, errors


def run_checks(root: Path, public: Path, *, language: str = 'zh', all_pages: bool = False,
               edition: str = 'v2', second_edition: bool = False, editions: bool = False,
               origin: str = 'https://ddia.vonng.com') -> dict:
    public = public.resolve(); errors = []; pages = {}; sources = []
    if all_pages and second_edition:
        raise ValueError('--all and --second-edition are mutually exclusive')
    if all_pages or second_edition:
        sources = sorted(path for path in public.rglob('*.html')
                         if not second_edition or path.relative_to(public).parts[0] not in ('v1', 'v1_tw'))
        excluded = ()
        if not sources:
            errors.append({'check': 'missing rendered pages', 'target': str(public)})
    else:
        if language in LEGACY_LANGUAGES:
            edition, language = 'v1', LEGACY_LANGUAGES[language]
        prefix = Path('v1' if edition == 'v1' else '') / ('' if language == 'zh' else language)
        manuscripts = root/'content'/edition/language
        sources = [public/prefix/'index.html']
        sources += [public/prefix/public_stem(source.stem, edition)/'index.html'
                    for source in sorted(manuscripts.glob('*.md')) if source.stem != '_index']
        excluded = EXCLUDED_PREFIXES if (edition, language) == ('v2', 'zh') else ()

    def parse(path):
        resolved = path.resolve()
        if resolved not in pages:
            parser = References(); parser.feed(path.read_text(encoding='utf-8')); pages[resolved] = parser
        return pages[resolved]

    for path in sources:
        if not path.is_file():
            errors.append({'check': 'missing rendered page', 'target': str(path)})
        else:
            parse(path)
    checked = 0; hostname = urlsplit(origin).netloc
    # Destination parsing may add cached pages; iterate only the source list.
    for source in sources:
        if not source.is_file():
            continue
        source_rel = source.relative_to(public).as_posix()
        source_url = '/' if source_rel == 'index.html' else f'/{source_rel.removesuffix("index.html")}'
        for raw in parse(source).targets:
            try:
                target = urlsplit(urljoin(origin+source_url, raw))
            except ValueError:
                errors.append({'source': source_url, 'check': 'invalid URL', 'target': raw}); continue
            if target.scheme in SKIPPED_SCHEMES or target.netloc not in ('', hostname):
                continue
            if any(target.path.startswith(prefix) or target.path == prefix.rstrip('/') for prefix in excluded):
                continue
            checked += 1; destination = output_path(public, target.path)
            if destination is None:
                errors.append({'source': source_url, 'check': 'missing rendered target', 'target': raw})
            elif target.fragment and destination.suffix == '.html':
                if unquote(target.fragment) not in parse(destination).anchors:
                    errors.append({'source': source_url, 'check': 'missing rendered fragment', 'target': raw})
    scope = ('all rendered pages' if all_pages else 'rendered HTML outside v1/v1_tw' if second_edition
             else f'rendered {edition}/{language} content pages')
    matrix, edition_errors = check_editions(root, public, parse) if editions else ({}, [])
    errors.extend(edition_errors)
    return {'scope': scope, **({'editions': matrix} if editions else {}),
            'totals': {'source_pages': len(sources), 'parsed_pages': len(pages), 'internal_targets': checked},
            'errors': errors}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument('--public', type=Path, help='existing Hugo output directory; default ROOT/public')
    parser.add_argument('--edition', choices=('v2', 'v1'), default='v2')
    parser.add_argument('--language', choices=(*LANGUAGES, *LEGACY_LANGUAGES), default='zh')
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--all', action='store_true', help='check all rendered pages and languages')
    scope.add_argument('--second-edition', action='store_true',
                       help='check all HTML sources except v1/v1_tw; check destinations in every edition')
    parser.add_argument('--editions', action='store_true', help='verify the six native sites and legacy URLs')
    parser.add_argument('--origin', default='https://ddia.vonng.com', help='site origin for absolute same-site URLs')
    parser.add_argument('--json', type=Path, help='explicit optional report destination')
    args = parser.parse_args(argv); root = args.root.resolve()
    try:
        result = run_checks(root, args.public or root/'public', language=args.language, all_pages=args.all,
                            edition=args.edition, editions=args.editions, second_edition=args.second_edition, origin=args.origin.rstrip('/'))
    except (OSError, ValueError) as error:
        print(f'FAIL rendered links: {error}'); return 1
    if args.json:
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(f"{'FAIL' if result['errors'] else 'PASS'} rendered links ({len(result['errors'])} errors)")
    print(json.dumps(result['totals'], sort_keys=True))
    for error in result['errors']:
        print(json.dumps(error, ensure_ascii=False))
    return int(bool(result['errors']))


if __name__ == '__main__':
    raise SystemExit(main())
