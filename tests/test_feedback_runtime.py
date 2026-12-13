import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import feedback_runtime as runtime


class ManagedRuntimeTest(unittest.TestCase):
    def test_missing_staged_paths_do_not_start_a_process(self):
        with patch.dict(os.environ, {'CLIPPS_LLAMA_SERVER': '', 'CLIPPS_LLAMA_MODEL': ''}):
            with self.assertRaisesRegex(ValueError, 'staged local file'):
                runtime.ensure()

    def test_lease_rejects_duplicate_and_can_be_reacquired(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(
            runtime.tempfile, 'gettempdir', return_value=folder
        ):
            first = runtime.acquire_lease()
            try:
                with self.assertRaises(OSError):
                    runtime.acquire_lease()
            finally:
                first.close()
            runtime.acquire_lease().close()
