"""A valid proposal should be inspectable before changing a toy table."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import dntool


PROGRAM = Path(dntool.__file__).resolve()


def call(directory, *arguments):
    return subprocess.run(
        [sys.executable, str(PROGRAM), *arguments], cwd=directory,
        text=True, capture_output=True, check=False,
    )


def prepare(directory):
    result = call(directory, 'init')
    assert result.returncode == 0, result.stderr
    cfg = dntool.default_config()
    proposal = dntool.parse_package((directory / 'package.anon').read_text())
    landing = dntool.build_tokens(cfg)[0][cfg.landing_names['L2']]
    row = next(item for item in proposal if item['prefix'] == '198.18.0.0/30')
    row['ifc'] = landing
    (directory / 'work.anon').write_text(dntool.dump_package(cfg, proposal))


with TemporaryDirectory(prefix='toy-proposal-preview-') as tmp:
    root = Path(tmp)
    control = root / 'control'
    preview = root / 'preview'
    control.mkdir()
    preview.mkdir()

    prepare(control)
    old_control = (control / 'real.json').read_bytes()
    result = call(control, 'apply', '--design', 'work.anon')
    assert result.returncode == 0 and 'ACCEPTED change' in result.stdout, result.stderr
    assert (control / 'real.json').read_bytes() != old_control
    print('Control: accepting the authorized proposal changes only the local simulator table.', flush=True)

    prepare(preview)
    old_preview = (preview / 'real.json').read_bytes()
    trial = call(preview, 'apply', '--design', 'work.anon', '--dry-run')
    assert trial.returncode == 0 and trial.stdout.strip() and (
        preview / 'real.json'
    ).read_bytes() == old_preview, (
        'VALID_PROPOSAL_NEEDS_READ_ONLY_PREVIEW: a normal proposal must show its trial outcome without committing'
    )
