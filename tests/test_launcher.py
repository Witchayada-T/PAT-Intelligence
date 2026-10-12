import tempfile,unittest
from pathlib import Path
from launch_pat import server_command
class LauncherTests(unittest.TestCase):
 def test_prebuilt_package_uses_exact_python_path(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);(root/'pat-intelligence.exe').touch();args=server_command(root,'C:/Program Files/Python311/python.exe')
   self.assertEqual(args[4],'C:/Program Files/Python311/python.exe');self.assertEqual(args[-2:],['-collect-interval','5m'])
 def test_source_checkout_uses_dist_binary(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);(root/'dist').mkdir();(root/'dist/pat-intelligence.exe').touch();self.assertIn('dist',server_command(root,'python')[0])
 def test_missing_binary_is_reported(self):
  with tempfile.TemporaryDirectory() as temp:
   with self.assertRaises(FileNotFoundError):server_command(Path(temp),'python')
