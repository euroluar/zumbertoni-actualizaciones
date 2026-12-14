#!/usr/bin/env bash
# Guarda los datos nuevos en el repositorio, reintentando si otra tarea guardó antes.
set -e
git config user.name "zumBertoni datos"
git config user.email "datos@users.noreply.github.com"
git add -A datos; [ -d archivo ] && git add -A archivo
if git diff --cached --quiet; then echo "Sin cambios"; exit 0; fi
git commit -q -m "$1"
for i in 1 2 3 4 5; do
  if git push -q; then exit 0; fi
  git pull -q --rebase -X theirs || true
  sleep $((i * 5))
done
exit 1
