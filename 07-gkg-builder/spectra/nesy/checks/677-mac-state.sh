#!/bin/bash
# 677 (build chat): state of the Mac mini before a macOS update. Read-only.
sw_vers; uname -m; df -h /System/Volumes/Data | tail -1; fdesetup status; uptime
softwareupdate --list 2>&1 | head -20
tmutil latestbackup 2>&1 | tail -1; tmutil status 2>&1 | grep -E "Running|Percent"
/opt/homebrew/bin/brew services list 2>&1 | head; ls ~/Library/LaunchAgents | grep -i -E "geometis|postgres|synapse"
~/geometis-venv/bin/python -I -c "import sys,torch,numpy,pandas,sklearn; print(sys.version.split()[0],torch.__version__,torch.backends.mps.is_available(),numpy.__version__,pandas.__version__,sklearn.__version__)"
/opt/homebrew/opt/postgresql@17/bin/psql -d geometis -Atc "select version(); " | cut -c1-80
exit 0
