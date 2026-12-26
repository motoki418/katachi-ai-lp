from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / '.github' / 'workflows'


class ReleaseSecurityTests(unittest.TestCase):
    def test_site_wide_headers(self):
        lines = (ROOT / '_headers').read_text().splitlines()
        headers = {}
        for line in lines[lines.index('/*') + 1:]:
            if not line.startswith((' ', '\t')):
                break
            name, value = line.strip().split(':', 1)
            headers[name.lower()] = value.strip()
        self.assertEqual(headers['x-frame-options'], 'DENY')
        self.assertEqual(headers['strict-transport-security'], 'max-age=31536000')
        for feature in ('camera', 'microphone', 'geolocation', 'payment'):
            self.assertIn(feature + '=()', headers['permissions-policy'])
        directives = {d.strip() for d in headers['content-security-policy'].split(';')}
        self.assertTrue({"frame-ancestors 'none'", "base-uri 'none'", "object-src 'none'",
                         'form-action https://api.web3forms.com'} <= directives)

    def test_external_actions_are_pinned(self):
        for path in WORKFLOWS.glob('*.y*ml'):
            for action in re.findall(r'^\s*(?:-\s*)?uses:\s*(\S+)', path.read_text(), re.M):
                if not action.startswith('./'):
                    self.assertRegex(action, r'@[0-9a-f]{40}$', path.name)

    def test_release_tool_versions(self):
        node = (ROOT / '.node-version').read_text().strip()
        self.assertGreaterEqual(tuple(map(int, node.split('.'))), (24, 24, 0))
        deploy = (WORKFLOWS / 'deploy.yml').read_text()
        version = re.search(r'wranglerVersion: "(\d+)\.(\d+)\.(\d+)"', deploy)
        self.assertIsNotNone(version)
        self.assertGreaterEqual(tuple(map(int, version.groups())), (4, 173, 1))
