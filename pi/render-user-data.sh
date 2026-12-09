#!/bin/bash
# Nutzung: render-user-data.sh HOSTNAME USER PWHASH_DATEI SSH_PUBKEY_DATEI ZIEL
# Beispiel: render-user-data.sh monitor-orange m_orange ~/pwhash.txt ~/.ssh/id_ed25519.pub /Volumes/bootfs/user-data
set -euo pipefail
[ $# -eq 5 ] || { sed -n 2,3p "$0"; exit 1; }
python3 -I -c '
import sys
tpl, host, user, hashf, keyf, out = sys.argv[1:]
t = open(tpl).read()
for k, v in (("__HOSTNAME__", host), ("__USER__", user),
             ("__PWHASH__", open(hashf).read().strip()),
             ("__SSHKEY__", open(keyf).read().strip())):
    t = t.replace(k, v)
open(out, "w").write(t)
' "$(dirname "$0")/user-data.template" "$@"
