import threading
import unittest
from unittest.mock import patch

import webapp


class PreviewLaunchTests(unittest.TestCase):
    def test_second_launch_reopens_root_without_recovering_jobs(self):
        with webapp.PreviewServer((webapp.HOST, 0), webapp.Handler) as server:
            port = server.server_address[1]
            worker = threading.Thread(target=server.serve_forever)
            worker.start()
            try:
                with (patch.object(webapp, 'PORT', port),
                      patch('webbrowser.open') as open_browser,
                      patch.object(webapp.workspace, 'recover') as recover):
                    webapp.main()
                    open_browser.assert_called_once_with(f'http://127.0.0.1:{port}/')
                    recover.assert_not_called()
            finally:
                server.shutdown()
                worker.join()
