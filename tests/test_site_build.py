"""Journal publishing, Works auto-discovery, and A-share cockpit removal invariants."""
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('site_build', REPO_ROOT / 'scripts/build_site.py')
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


class JournalBuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.oldroot = build.ROOT
        build.ROOT = Path(self.temp.name)
        for locale in build.LOCALES:
            (build.ROOT / f'content/journal/{locale}').mkdir(parents=True)

    def tearDown(self):
        build.ROOT = self.oldroot
        self.temp.cleanup()

    def entry(self, locale='en', draft='false'):
        path = build.ROOT / f'content/journal/{locale}/2026-10-11-test.md'
        path.write_text(
            f'---\ntitle: Test & notes\ndraft: {draft}\n---\n\n## A heading\n\n**Bold** text.\n\n```python\nprint("test")\n```\n'
        )
        return path

    def test_translation_fallback_and_markdown(self):
        self.entry()
        entries = build.journal_entries()
        for locale in build.LOCALES:
            build.build_journal(locale, entries)
        page = (build.ROOT / 'tw/journal/2026-10-11-test/index.html').read_text()
        self.assertIn('<strong>Bold</strong>', page)
        self.assertIn('lang="en"', page)
        self.assertIn('這篇日記的原文語言是', page)
        self.assertIn('Test &amp; notes', page)
        self.entry('zh-TW')
        build.build_journal('zh-TW', build.journal_entries())
        self.assertNotIn('translation-note', (build.ROOT / 'tw/journal/2026-10-11-test/index.html').read_text())

    def test_drafts_and_deleted_entries_remove_generated_pages(self):
        path = self.entry()
        build.build_journal('en', build.journal_entries())
        article = build.ROOT / 'journal/2026-10-11-test/index.html'
        self.assertTrue(article.exists())
        self.entry(draft='true')
        build.build_journal('en', build.journal_entries())
        self.assertFalse(article.exists())
        self.entry()
        build.build_journal('en', build.journal_entries())
        path.unlink()
        build.build_journal('en', build.journal_entries())
        self.assertFalse(article.exists())

    def test_invalid_date_is_rejected(self):
        (build.ROOT / 'content/journal/en/2026-02-30-test.md').write_text('test')
        with self.assertRaises(ValueError):
            build.journal_entries()


class WorksAutoDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.oldroot = build.ROOT
        build.ROOT = Path(self.temp.name)
        for rel in ('content', 'assets/data', 'assets/art', 'assets/projects'):
            (build.ROOT / rel).mkdir(parents=True, exist_ok=True)
        (build.ROOT / 'assets/art/eazylee-wordmark.svg').write_text('<svg/>')
        (build.ROOT / 'assets/data/wordmark.json').write_text('{}')
        (build.ROOT / 'assets/data/contributions.json').write_text(
            json.dumps({'fetched_at': '2026-12-01T00:00:00+00:00', 'days': [{'date': '2026-12-01', 'level': 2, 'count': 3}]})
        )
        (build.ROOT / 'assets/projects/curated.svg').write_text('<svg/>')

    def tearDown(self):
        build.ROOT = self.oldroot
        self.temp.cleanup()

    def test_resolve_projects_filters_and_synthesizes_metadata(self):
        curated = [
            {
                'name': 'curated-app',
                'title': 'Curated App',
                'media': 'curated.svg',
                'visit': 'https://curated.example.com',
                'description': {'en': 'Curated EN', 'zh-CN': '精选中文', 'zh-TW': '精選中文'},
            }
        ]
        excluded = ['EazyLee30', 'eazylee30.github.io', 'whooper-privacy', 'shadow-mirror']
        repos = [
            {'name': 'curated-app', 'description': 'Raw desc', 'pushed_at': '2026-11-28T00:00:00Z', 'language': 'Python', 'fork': False, 'archived': False, 'private': False, 'size': 100},
            {'name': 'new-ai-cli', 'description': '开源命令行工具，支持软件自动化。', 'homepage': 'https://cli.example.com', 'pushed_at': '2026-12-01T00:00:00Z', 'language': None, 'fork': False, 'archived': False, 'private': False, 'size': 42},
            {'name': 'plain-en-tool', 'description': 'Fast utility', 'homepage': 'javascript:alert(1)', 'pushed_at': '2026-11-29T00:00:00Z', 'language': 'Rust', 'fork': False, 'archived': False, 'private': False, 'size': 10},
            {'name': 'secret-project', 'description': 'Private repo', 'pushed_at': '2026-12-01T12:00:00Z', 'language': 'Rust', 'fork': False, 'archived': False, 'private': True, 'size': 99},
            {'name': 'forked-project', 'description': 'Fork', 'pushed_at': '2026-12-01T11:00:00Z', 'language': 'Go', 'fork': True, 'archived': False, 'private': False, 'size': 50},
            {'name': 'archived-project', 'description': 'Old', 'pushed_at': '2026-12-01T10:00:00Z', 'language': 'Go', 'fork': False, 'archived': True, 'private': False, 'size': 50},
            {'name': 'shadow-mirror', 'description': None, 'pushed_at': '2026-12-01T09:00:00Z', 'language': None, 'fork': False, 'archived': False, 'private': False, 'size': 0},
            {'name': 'empty-placeholder', 'description': '', 'pushed_at': '2026-12-01T08:00:00Z', 'language': None, 'fork': False, 'archived': False, 'private': False, 'size': 0},
            {'name': 'EazyLee30', 'description': 'readme', 'pushed_at': '2026-12-01T07:00:00Z', 'language': None, 'fork': False, 'archived': False, 'private': False, 'size': 100},
        ]
        resolved = build.resolve_projects(repos, curated, excluded)
        names = [p['name'] for p in resolved]
        self.assertEqual(names, ['new-ai-cli', 'plain-en-tool', 'curated-app'])

        auto_zh = resolved[0]
        self.assertEqual(auto_zh['title'], 'New AI CLI')
        self.assertEqual(auto_zh['visit'], 'https://cli.example.com')
        self.assertTrue(auto_zh['auto'])
        self.assertEqual(auto_zh['description']['zh-CN'], '开源命令行工具，支持软件自动化。')
        self.assertIn('軟體', auto_zh['description']['zh-TW'])
        self.assertIn('開源', auto_zh['description']['zh-TW'])

        auto_en = resolved[1]
        self.assertEqual(auto_en['title'], 'Plain En Tool')
        self.assertNotIn('visit', auto_en)
        self.assertEqual(auto_en['description']['zh-TW'], 'Fast utility')

        curated_item = resolved[2]
        self.assertEqual(curated_item['title'], 'Curated App')
        self.assertEqual(curated_item['description']['en'], 'Curated EN')

    def test_fallback_cover_and_build_columns_end_to_end(self):
        cfg = {
            'exclude': ['EazyLee30', 'eazylee30.github.io', 'whooper-privacy', 'shadow-mirror'],
            'projects': [
                {
                    'name': 'curated-missing-art',
                    'title': 'Curated Missing Art',
                    'media': 'does-not-exist.png',
                    'closed': True,
                    'description': {'en': 'Curated fallback', 'zh-CN': '精选回退', 'zh-TW': '精選回退'},
                }
            ],
        }
        (build.ROOT / 'content/projects.json').write_text(json.dumps(cfg))
        repos = [
            {'name': 'brand-new-3dof', 'description': 'Spatial tool', 'homepage': 'https://example.org', 'pushed_at': '2026-12-01T05:00:00Z', 'language': None, 'fork': False, 'archived': False, 'private': False, 'size': 12},
            {'name': 'curated-missing-art', 'description': 'Raw', 'homepage': None, 'pushed_at': '2026-11-30T05:00:00Z', 'language': None, 'fork': False, 'archived': False, 'private': False, 'size': 20},
            {'name': 'private-secret', 'description': 'Hidden', 'pushed_at': '2026-12-01T06:00:00Z', 'language': 'Python', 'fork': False, 'archived': False, 'private': True, 'size': 50},
        ]
        (build.ROOT / 'assets/data/github.json').write_text(
            json.dumps({'fetched_at': '2026-12-01T06:00:00+00:00', 'repositories': repos})
        )
        for locale in build.LOCALES:
            build.build_columns(locale, repos)

        en_html = (build.ROOT / 'works/index.html').read_text()
        self.assertIn('data-project-name="brand-new-3dof"', en_html)
        self.assertIn('data-auto-project="true"', en_html)
        self.assertIn('work-media-auto', en_html)
        self.assertIn('Brand New 3DoF', en_html)
        self.assertIn('<span data-project-language>GitHub</span>', en_html)
        self.assertIn('<span data-project-language>Releases</span>', en_html)
        self.assertIn('id="works-config"', en_html)
        self.assertNotIn('private-secret', en_html)
        # Auto-discovered project appears before older curated project and inside site menu.
        self.assertLess(en_html.index('data-project-name="brand-new-3dof"'), en_html.index('data-project-name="curated-missing-art"'))
        self.assertIn('href="https://example.org"', en_html)

    def test_client_portfolio_js_auto_inserts_and_filters(self):
        portfolio_js = REPO_ROOT / 'assets/js/portfolio.js'
        script = f"""
        const fs = require('fs');
        function makeEl(tag, ns) {{
          const el = {{
            tagName: tag.toUpperCase(),
            namespaceURI: ns || null,
            className: '',
            dataset: {{}},
            attrs: {{}},
            children: [],
            hidden: false,
            textContent: '',
            href: '',
            dateTime: '',
            setAttribute(k, v) {{ this.attrs[k] = String(v); }},
            getAttribute(k) {{ return this.attrs[k]; }},
            append(...nodes) {{
              for (const n of nodes) {{
                const i = this.children.indexOf(n);
                if (i >= 0) this.children.splice(i, 1);
                this.children.push(n);
              }}
            }},
            querySelector(sel) {{
              for (const c of this.children) {{
                if (sel === 'time' && c.tagName === 'TIME') return c;
                if (sel === '[data-project-language]' && 'projectLanguage' in c.dataset) return c;
                if (sel === '[data-auto-caption]' && 'autoCaption' in c.dataset) return c;
                if (sel === '[data-auto-description]' && 'autoDescription' in c.dataset) return c;
                const found = c.querySelector ? c.querySelector(sel) : null;
                if (found) return found;
              }}
              return null;
            }},
            querySelectorAll(sel) {{
              if (sel === '[data-project-name]') return this.children.filter(c => c.dataset && c.dataset.projectName);
              return [];
            }},
          }};
          return el;
        }}
        const gallery = makeEl('div');
        const curated = makeEl('article');
        curated.dataset.projectName = 'aiui-immersive-3dof';
        const cTime = makeEl('time');
        const cLang = makeEl('span');
        cLang.dataset.projectLanguage = '';
        curated.append(cLang, cTime);
        gallery.append(curated);

        const status = makeEl('span');
        const configEl = {{ textContent: JSON.stringify({{ owner: 'EazyLee30', excluded: ['EazyLee30', 'eazylee30.github.io', 'whooper-privacy', 'shadow-mirror'] }}) }};

        globalThis.document = {{
          documentElement: {{ lang: 'en' }},
          getElementById: id => (id === 'works-config' ? configEl : null),
          querySelector: sel => (sel === '.works-grid' ? gallery : sel === '[data-github-status]' ? status : null),
          querySelectorAll: () => [],
          createElement: tag => makeEl(tag),
          createElementNS: (ns, tag) => makeEl(tag, ns),
          createTextNode: text => ({{ nodeType: 3, textContent: String(text) }}),
          createDocumentFragment: () => makeEl('fragment'),
        }};

        eval(fs.readFileSync({json.dumps(str(portfolio_js))}, 'utf8'));
        const payload = {{
          fetched_at: '2026-12-01T15:00:00Z',
          repositories: [
            {{ name: 'aiui-immersive-3dof', pushed_at: '2026-11-29T18:00:00Z', language: 'JavaScript', fork: false, archived: false, private: false, size: 100 }},
            {{ name: 'future-agent-kit', description: 'Live auto card', homepage: 'https://agent.example.com', pushed_at: '2026-12-01T14:00:00Z', language: 'Rust', fork: false, archived: false, private: false, size: 50 }},
            {{ name: 'no-lang-repo', description: 'No language yet', homepage: 'javascript:alert(1)', pushed_at: '2026-11-30T10:00:00Z', language: null, fork: false, archived: false, private: false, size: 12 }},
            {{ name: 'sahasra', description: 'Private', pushed_at: '2026-12-01T15:00:00Z', language: 'Python', fork: false, archived: false, private: true, size: 200 }},
            {{ name: 'shadow-mirror', description: null, pushed_at: '2026-12-01T15:00:00Z', language: null, fork: false, archived: false, private: false, size: 0 }},
            {{ name: 'empty-new', description: '', pushed_at: '2026-12-01T15:00:00Z', language: null, fork: false, archived: false, private: false, size: 0 }},
            {{ name: 'forked-repo', description: 'Fork', pushed_at: '2026-12-01T15:00:00Z', language: 'Go', fork: true, archived: false, private: false, size: 10 }},
            {{ name: 'archived-repo', description: 'Archived', pushed_at: '2026-12-01T15:00:00Z', language: 'Go', fork: false, archived: true, private: false, size: 10 }},
          ],
        }};
        globalThis.__portfolioWorks.render(payload, false);
        // Second render must not duplicate cards.
        globalThis.__portfolioWorks.render(payload, false);
        const out = gallery.children.map(c => ({{
          name: c.dataset.projectName,
          auto: c.dataset.autoProject || null,
          hidden: c.hidden,
          lang: c.querySelector('[data-project-language]')?.textContent || null,
          date: c.querySelector('time')?.textContent || null,
          hasVisit: JSON.stringify(c).includes('https://agent.example.com'),
          hasBadJs: JSON.stringify(c).includes('javascript:'),
        }}));
        console.log(JSON.stringify({{ status: status.textContent, cards: out }}));
        """
        raw = subprocess.check_output(['node', '-e', script], text=True)
        result = json.loads(raw)
        self.assertEqual([c['name'] for c in result['cards']], ['future-agent-kit', 'no-lang-repo', 'aiui-immersive-3dof'])
        self.assertEqual(result['cards'][0]['lang'], 'Rust')
        self.assertTrue(result['cards'][0]['hasVisit'])
        self.assertEqual(result['cards'][1]['lang'], 'GitHub')
        self.assertFalse(result['cards'][1]['hasBadJs'])
        self.assertEqual(result['cards'][2]['auto'], None)
        self.assertEqual(result['status'], 'Updated 2026.12.01')


class RepoInvariantsTests(unittest.TestCase):
    def test_curated_projects_and_assets_are_valid(self):
        cfg = json.loads((REPO_ROOT / 'content/projects.json').read_text())
        self.assertIsInstance(cfg, dict)
        self.assertEqual(set(cfg['exclude']), {'EazyLee30', 'eazylee30.github.io', 'whooper-privacy', 'shadow-mirror'})
        names = [p['name'] for p in cfg['projects']]
        self.assertIn('spatial-dock-panel', names)
        self.assertIn('spatial-dock-screens', names)
        for project in cfg['projects']:
            media = project.get('media')
            if media:
                self.assertTrue((REPO_ROOT / 'assets/projects' / media).exists(), f'Missing asset {media}')

    def test_a_share_cockpit_removed(self):
        self.assertFalse((REPO_ROOT / 'stock').exists())
        self.assertFalse((REPO_ROOT / 'scripts/mx_cn_pipeline.py').exists())
        for rel in ('.gitignore', '.github/workflows/deploy.yml', 'content/site.json', 'scripts/build_site.py'):
            text = (REPO_ROOT / rel).read_text()
            for forbidden in ('MX_APIKEY', 'mx_cn_pipeline', 'stock/cn', 'stockDesc'):
                self.assertNotIn(forbidden, text, f'Found {forbidden} in {rel}')
        workflow = (REPO_ROOT / '.github/workflows/deploy.yml').read_text()
        self.assertIn('workflow_dispatch:', workflow)
        self.assertEqual(workflow.count('cron:'), 1)


if __name__ == '__main__':
    unittest.main()
