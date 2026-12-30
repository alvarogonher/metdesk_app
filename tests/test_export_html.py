import json,unittest
import export_html

class HtmlExportTests(unittest.TestCase):
    def test_self_contained_snapshot_blocks_connections_and_escapes_script_delimiters(self):
        data={'date':'2026-12-16','tabs':[],'risk':{},'note':'</script><script>unexpected()</script>'}
        text=export_html.render(data)
        self.assertIn("connect-src 'none'",text)
        self.assertNotIn('<script>unexpected()',text)
        self.assertIn('\\u003c/script\\u003e',text)
        self.assertNotIn('<script src=',text)
        self.assertIn('IntersectionObserver',text)
        self.assertIn('Plotly.newPlot',text)
        self.assertIn('Standalone snapshot—not a live app.',text)
        self.assertNotIn('__DATA__',text)
        self.assertNotIn('__PLOTLY__',text)
    def test_snapshot_rejects_credential_fields(self):
        with self.assertRaises(ValueError):export_html.render({'token':'private'})

if __name__=='__main__':unittest.main()
