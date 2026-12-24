"""End-to-end stdio MCP test using exact arguments from mcp.json (stdlib unittest)."""
import json, subprocess, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

class McpTests(unittest.TestCase):
    def test_mcp_session(self):
        cfg = json.loads((ROOT / 'mcp.json').read_text(encoding='utf-8'))['mcpServers']['cann-repo-finder']
        args = [sys.executable] + cfg['args'][1:]
        p = subprocess.Popen(args, cwd=str(ROOT), stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        def call(i, method, params=None):
            p.stdin.write(json.dumps({'jsonrpc':'2.0','id':i,'method':method,'params':params or {}}) + '\n')
            p.stdin.flush()
            return json.loads(p.stdout.readline())
        self.assertEqual(call(1, 'initialize', {'protocolVersion':'2024-11-05'})['result']['serverInfo']['name'], 'cann-repo-finder')
        self.assertEqual(len(call(2, 'tools/list')['result']['tools']), 4)
        r = call(3, 'tools/call', {'name':'search_cann_paths','arguments':{'query':'Add','limit':2}})
        body = json.loads(r['result']['content'][0]['text'])
        self.assertTrue(body['results'])
        self.assertIn('/blob/', body['results'][0]['url'])
        p.stdin.close()
        p.wait(timeout=10)

if __name__ == '__main__':
    unittest.main()
