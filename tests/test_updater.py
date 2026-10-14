import unittest
from update_pat import source_merge
class UpdaterTests(unittest.TestCase):
 def test_configuration_and_custom_sources_preserved(self):
  result=source_merge([dict(name='Existing',enabled=False,feed_url='https://custom.example/feed'),dict(name='Custom',enabled=True)],[dict(name='Existing',enabled=True,website_url='https://publisher.example')])
  self.assertFalse(result[0]['enabled']);self.assertEqual(result[0]['feed_url'],'https://custom.example/feed');self.assertEqual(result[1]['name'],'Custom')
 def test_reference_upgrades_to_requested_feed_adapter(self):
  result=source_merge([dict(name='Splash247',kind='reference',enabled=False)],[dict(name='Splash247',kind='feed_candidate',enabled=True,feed_url='https://splash247.com/feed/')])
  self.assertTrue(result[0]['enabled'])
 def test_connector_version_upgrades_managed_collection_fields(self):
  old=dict(name='Royal Thai Government',kind='reference',enabled=False,feed_url=None,connector_version=0)
  new=dict(name='Royal Thai Government',kind='official_sitemap',enabled=True,feed_url='https://www.thaigov.go.th/sitemap.xml',rights_basis='Public official metadata',connector_version=1)
  result=source_merge([old],[new])[0]
  self.assertTrue(result['enabled']);self.assertEqual(result['feed_url'],new['feed_url']);self.assertEqual(result['rights_basis'],new['rights_basis'])
 def test_one_time_connector_migration_does_not_repeat(self):
  old=dict(name='Royal Thai Government',kind='official_sitemap',enabled=False,connector_version=1)
  new=dict(name='Royal Thai Government',kind='official_sitemap',enabled=True,connector_version=1,migration_enable_once=True)
  result=source_merge([old],[new])[0]
  self.assertFalse(result['enabled']);self.assertNotIn('migration_enable_once',result)
 def test_checksum_install_preserves_database(self):
  import tempfile,io,zipfile,hashlib,json
  from pathlib import Path
  from unittest.mock import patch
  from contextlib import redirect_stdout
  import update_pat
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);(root/'data').mkdir();(root/'data'/'news.sqlite3').write_bytes(b'preserve-user-data');(root/'pat-intelligence.exe').write_bytes(b'old');(root/'Start-PAT.bat').write_text('old launcher')
   stream=io.BytesIO()
   with zipfile.ZipFile(stream,'w') as z:
    z.writestr('pat-intelligence.exe',b'new');z.writestr('background/config/sources.json','[]')
   archive=stream.getvalue();digest=hashlib.sha256(archive).hexdigest().encode()
   with patch.object(update_pat,'ROOT',root),patch.object(update_pat,'fetch',side_effect=[archive,digest]),redirect_stdout(io.StringIO()):update_pat.main()
   self.assertEqual((root/'pat-intelligence.exe').read_bytes(),b'new');self.assertEqual((root/'data'/'news.sqlite3').read_bytes(),b'preserve-user-data');self.assertTrue((root/'background/config/sources.json').is_file());self.assertFalse((root/'Start-PAT.bat').exists());self.assertEqual(next((root/'.pat-backups').glob('*/legacy-launchers/Start-PAT.bat')).read_text(),'old launcher')
 def test_bad_checksum_leaves_application_unchanged(self):
  import tempfile,io
  from pathlib import Path
  from unittest.mock import patch
  from contextlib import redirect_stdout
  import update_pat
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);(root/'pat-intelligence.exe').write_bytes(b'old')
   with patch.object(update_pat,'ROOT',root),patch.object(update_pat,'fetch',side_effect=[b'bad','0'.encode()*64]),redirect_stdout(io.StringIO()):
    with self.assertRaises(ValueError):update_pat.main()
   self.assertEqual((root/'pat-intelligence.exe').read_bytes(),b'old')
