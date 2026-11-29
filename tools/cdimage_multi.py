#!/usr/bin/env python3
"""Builds a multi-game CPS3 CD from YOUR original CD images, for the
battery-free BIOS.

Usage: cdimage_multi.py games.txt out.iso
  Every games.txt line that has the option dir=XX (2 characters, or dir=- for
  the root) puts all the files of its CD (10, 20, ... 92, 93) in folder XX of
  the image. The data is copied as is (encrypted with the game key, as on the
  original CD): the BIOS converts it while rewriting, exactly as from the
  original CD. The volume ID is the one of the 'multi ID' line of games.txt
  (default CAP-MULTI).
Then: burn out.iso (mode 1, 2048 bytes/sector) or, for MAME:
  chdman createcd -i out.cue -o out.chd   (out.cue is written next to it)
Needs genisoimage (or mkisofs).
"""
import sys, os, subprocess, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cdimage import iso_files, bin_of

def read_games(cfg):
    multi, games = 'CAP-MULTI', []
    base = os.path.dirname(os.path.abspath(cfg))
    for line in open(cfg):
        w = line.split('#')[0].split()
        if not w: continue
        if w[0] == 'multi':
            multi = w[1]; continue
        if w[0] == 'unicd':
            continue
        opts = dict(kv.split('=', 1) for kv in (w[4].split(',') if len(w) > 4 else []) if '=' in kv)
        if 'dir' in opts:
            cue = w[0] if os.path.isabs(w[0]) or os.path.exists(w[0]) else os.path.join(base, w[0])
            games.append((cue, opts['dir']))
    return multi, games

def main():
    cfg, out = sys.argv[1], sys.argv[2]
    multi, games = read_games(cfg)
    assert games, 'no line with dir= in ' + cfg
    tool = shutil.which('genisoimage') or shutil.which('mkisofs')
    assert tool, 'genisoimage (or mkisofs) is needed'
    tmp = tempfile.mkdtemp(prefix='cdmulti_', dir=os.path.dirname(os.path.abspath(out)))
    try:
        seen = set()
        for cue, d in games:
            assert d not in seen, 'folder used twice: ' + d
            seen.add(d)
            vol, files, read = iso_files(bin_of(cue), cue)
            dst = tmp if d == '-' else os.path.join(tmp, d)
            os.makedirs(dst, exist_ok=True)
            for nm, (lba, sz) in sorted(files.items()):
                assert '/' not in nm
                with open(os.path.join(dst, nm), 'wb') as f:
                    f.write(read(lba, sz))
            print('%-12s -> %-3s %s' % (vol, d, ' '.join(sorted(files))))
        subprocess.check_call([tool, '-quiet', '-iso-level', '2', '-d', '-V', multi, '-o', out, tmp])
    finally:
        shutil.rmtree(tmp)
    cue = os.path.splitext(out)[0] + '.cue'
    open(cue, 'w').write('FILE "%s" BINARY\n  TRACK 01 MODE1/2048\n    INDEX 01 00:00:00\n'
                         % os.path.basename(out))
    print('wrote %s (%d MB, volume %s) and %s' % (out, os.path.getsize(out) >> 20, multi, cue))

if __name__ == '__main__':
    main()
