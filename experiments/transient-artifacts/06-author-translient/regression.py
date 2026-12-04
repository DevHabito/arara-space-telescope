"""Re-run stages 01–04 in copied directories; compare canonical JSON bytewise."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1]).resolve()/'experiments/transient-artifacts'
stages = [
    ('01-equal-psf-pilot','pilot.py',True),
    ('02-separate-flux-motion','followup.py',True),
    ('03-horizontal-noise','covariance.py',False),
    ('04-2d-noise','covariance_2d.py',False),
]
results = []
with tempfile.TemporaryDirectory() as t:
    for name, program, uses_stdout in stages:
        dest = Path(t)/name
        shutil.copytree(root/name,dest)
        result = dest/'result.json'
        expected = result.read_bytes()
        result.unlink()
        run = subprocess.run([sys.executable,program],cwd=dest,check=True,capture_output=True)
        actual = run.stdout if uses_stdout else result.read_bytes()
        results.append({'stage':name,'byte_identical':actual==expected,
                        'json_equal':json.loads(actual)==json.loads(expected),
                        'expected_sha256':hashlib.sha256(expected).hexdigest(),
                        'actual_sha256':hashlib.sha256(actual).hexdigest()})
print(json.dumps(results,indent=2))
sys.exit(not all(x['json_equal'] for x in results))
