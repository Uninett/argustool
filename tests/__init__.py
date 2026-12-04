import unittest
from unittest.mock import patch


class ClientTestCase(unittest.TestCase):
    """Replaces argustool's Client class for the duration of each test

    self.client is the instance the code under test gets from Client(...).
    Tests configure its methods' return_value or side_effect.
    """

    def setUp(self):
        patcher = patch("argustool.__main__.Client", autospec=True, spec_set=True)
        self.client_class = patcher.start()
        self.addCleanup(patcher.stop)
        self.client = self.client_class.return_value
