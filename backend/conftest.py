"""
AgriMind AI — pytest configuration
Loads the test isolation (throwaway DB, upload folder, blank LLM keys) before pytest imports
any test module, then checks that the app really is bound to the throwaway storage.
"""

import testing_env


def pytest_sessionstart(session):
    testing_env.verify_isolation()
