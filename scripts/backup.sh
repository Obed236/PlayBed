#!/usr/bin/env bash
set -euo pipefail
umask 077
: "${PGDATABASE:?Définir PGDATABASE pour la base source}"
: "${BACKUP_DIR:?Définir un répertoire de sauvegarde privé}"
mkdir -p "$BACKUP_DIR"
tmp=$(mktemp "$BACKUP_DIR/.playbed-XXXXXXXX")
trap 'rm -f -- "$tmp"' EXIT
pg_dump --format=custom --file="$tmp"
pg_restore --list "$tmp" >/dev/null
file="$BACKUP_DIR/playbed-$(date -u +%Y%m%dT%H%M%SZ)-${tmp##*-}.dump"
mv -- "$tmp" "$file"
printf '%s\n' "$file"
