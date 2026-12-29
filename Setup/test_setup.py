import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('setup_worker', Path(__file__).with_name('install_new.py'))
worker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(worker)

class SetupTests(unittest.TestCase):
    def test_existing_installation_is_untouched(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            root = home / 'InjectZ'
            root.mkdir()
            sentinel = root / 'InjectZ.swift'
            sentinel.write_text('KEEP MY APP')
            with patch.object(Path, 'home', return_value=home), patch('sys.argv', ['install_new.py', '--repo', temporary, '--iw3-python', '/unused', '--sharp', 'no']):
                with self.assertRaisesRegex(RuntimeError, 'Existing'):
                    worker.main()
            self.assertEqual(sentinel.read_text(), 'KEEP MY APP')
            self.assertEqual(list(root.iterdir()), [sentinel])

    def test_only_invalid_layout_span_is_repaired(self):
        with tempfile.TemporaryDirectory() as temporary:
            gui = Path(temporary) / 'gui.py'
            original = ("layout.Add(widget, (0, 1), (0, 2))\n"
                        "layout.Add(other, pos=(0, 2), span=(0, 3))\n"
                        "layout.Add(good, (0, 0), (1, 3))\n"
                        "other.Add(unrelated, (0, 1), (0, 2))\n")
            gui.write_text(original)
            self.assertEqual(worker.fix_iw3_zero_spans(gui), 2)
            updated = gui.read_text()
            self.assertIn("layout.Add(widget, (0, 1), (1, 2))", updated)
            self.assertIn("pos=(0, 2), span=(1, 3)", updated)
            self.assertIn("layout.Add(good, (0, 0), (1, 3))", updated)
            self.assertIn("other.Add(unrelated, (0, 1), (0, 2))", updated)
            self.assertEqual((gui.parent / 'gui.py.injectz-original').read_text(), original)
            self.assertEqual(worker.fix_iw3_zero_spans(gui), 0)

    def test_resolve_defaults_adds_checkout_to_python_path(self):
        import os, subprocess, sys
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'iw3').mkdir()
            (root / 'iw3/__init__.py').write_text('')
            (root / 'iw3/utils.py').write_text("import argparse\ndef create_parser(required_true=False):\n return argparse.ArgumentParser()\n")
            settings = root / 'settings.json'
            settings.write_text('[]')
            script = Path(__file__).with_name('resolve_defaults.py')
            env = dict(os.environ); env.pop('PYTHONPATH', None)
            subprocess.run([sys.executable, str(script), str(settings), str(settings)], cwd=root, env=env, check=True)

    def test_model_hash_must_match_before_install(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / 'download'
            source.write_bytes(b'checkpoint fixture')
            target = root / 'model.pt'
            with self.assertRaisesRegex(RuntimeError, 'checksum mismatch'):
                worker.download_verified(source.as_uri(), target, '0' * 64)
            self.assertFalse(target.exists())
            target.with_suffix('.pt.partial').unlink()
            worker.download_verified(source.as_uri(), target, hashlib.sha256(source.read_bytes()).hexdigest())
            self.assertEqual(target.read_bytes(), source.read_bytes())

if __name__ == '__main__':
    unittest.main()
