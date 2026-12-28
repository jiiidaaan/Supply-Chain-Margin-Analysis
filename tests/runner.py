"""Runs one test class and prints one line on a pass, or only the failing tests."""
import sys
import unittest


def run(case, name):
    result = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromTestCase(case).run(result)
    bad = result.failures + result.errors
    for test, trace in bad:
        message = trace.strip().split("AssertionError: ", 1)[-1] if (test, trace) in result.failures else trace.strip()
        print(f"FAILED {getattr(test, '_testMethodName', test)}\n{message}\n")
    print(f"{name}: {len(bad)} failed, {result.testsRun - len(bad)} passed" if bad else f"{name}: {result.testsRun} passed")
    sys.exit(bool(bad) or result.testsRun == 0)
