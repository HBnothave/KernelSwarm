"""Self-contained smoke tests (run with a Python env where openjiuwen and numpy are installed)."""
import asyncio, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from operator_spec import OperatorSpecValidator
from precision_gate import PrecisionGateTool
from candidate_bench import CandidateBenchmarkTool
from ascendc_scaffold import AscendCScaffolderTool

class ToolkitTests(unittest.IsolatedAsyncioTestCase):
    async def test_spec_and_gate(self):
        r = await OperatorSpecValidator().invoke({'goal': 'Add [8,1024] fp32'})
        self.assertTrue(r['success'])
        self.assertFalse((await OperatorSpecValidator().invoke({'goal': 'matmul fp16'}))['success'])
        g = await PrecisionGateTool().invoke({'mode': 'arrays', 'reference': [0.0, 1.0], 'actual': [0.0, 5.0]})
        self.assertFalse(g['passed'])
        self.assertEqual(g['first_violation_indices'], [1])
    async def test_bench_stream_and_scaffold(self):
        chunks = []
        async for c in CandidateBenchmarkTool().stream({'operator': 'Add', 'elements': 16384, 'chunks': [256]}):
            chunks.append(c)
        self.assertEqual(len(chunks), 1)
        with tempfile.TemporaryDirectory() as td:
            s = await AscendCScaffolderTool().invoke({'output_dir': td, 'op': 'Add'})
            self.assertTrue(s['success'])

if __name__ == '__main__':
    unittest.main()
