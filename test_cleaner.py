"""Compatibility launcher. The assertion-based tests now live in tests/."""
if __name__ == '__main__':
    import subprocess,sys
    raise SystemExit(subprocess.call([sys.executable,'-m','pytest','tests/test_cleaner.py','-q']))
