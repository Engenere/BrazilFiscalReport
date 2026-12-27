#!/usr/bin/env bash
# Abre a PR de bump de versão, ou atualiza a que já estiver aberta.
#
#   scripts/bump.sh patch            # 1.7.1 -> 1.7.2
#   scripts/bump.sh minor            # 1.7.1 -> 1.8.0
#   scripts/bump.sh major            # 1.7.1 -> 2.0.0
#   scripts/bump.sh patch --dry-run  # só mostra o que faria
#
# Parte sempre da main do GitHub, numa worktree temporária: não mexe na branch
# nem nos arquivos em que você está trabalhando. O merge da PR lança a versão
# (.github/workflows/release.yml). Requer o gh autenticado.
set -euo pipefail

FILE=brazilfiscalreport/__init__.py
BEGIN='<!-- bump: lista -->'
END='<!-- bump: fim da lista -->'

die() { echo "erro: $*" >&2; exit 1; }

part=${1:-}
dry_run=false
case "$#:${2:-}" in
  1:) ;;
  2:--dry-run) dry_run=true ;;
  *) die "uso: scripts/bump.sh patch|minor|major [--dry-run]" ;;
esac

cd "$(dirname "$0")/.."
git fetch --quiet --tags origin main
main=$(git rev-parse FETCH_HEAD)

current=$(git show "$main:$FILE" | sed -nE 's/^__version__ = "([0-9]+\.[0-9]+\.[0-9]+)"$/\1/p')
[ -n "$current" ] || die "versão X.Y.Z não encontrada em $FILE"
[ -n "$(git ls-remote --tags origin "refs/tags/v$current")" ] ||
  die "a main já está na $current, que ainda não foi lançada (sem a tag v$current)"

IFS=. read -r major minor patch <<< "$current"
case "$part" in
  patch) new=$major.$minor.$((patch + 1)) ;;
  minor) new=$major.$((minor + 1)).0 ;;
  major) new=$((major + 1)).0.0 ;;
  *) die "uso: scripts/bump.sh patch|minor|major [--dry-run]" ;;
esac
branch=bump-$new
title="chore: sobe a versão para $new"

# As mesmas PRs que o GitHub vai listar no release, sem as @menções.
notes=$(gh api 'repos/{owner}/{repo}/releases/generate-notes' \
  -f tag_name="v$new" -f target_commitish="$main" \
  -f previous_tag_name="v$current" -q .body)
prs=$(sed -nE 's|^\* (.*) by @[^ ]+ in https://[^ ]+/pull/([0-9]+)\r?$|- #\2 — \1|p' <<< "$notes")
[ -n "$prs" ] || die "nenhuma PR mergeada desde a v$current"

pr=$(gh pr list --head "$branch" --base main --state open --json number -q '.[0].number // empty')

echo "$current -> $new"
echo "$prs"
if $dry_run; then
  if [ -n "$pr" ]; then echo "Atualizaria a PR #$pr."; else echo "Abriria uma PR nova."; fi
  exit
fi

tmp=$(mktemp -d)
trap 'git worktree remove --force "$tmp/repo" 2>/dev/null || true; rm -rf "$tmp"' EXIT

if [ -n "$pr" ]; then
  git fetch --quiet origin "$branch"
  git worktree add --quiet --detach "$tmp/repo" FETCH_HEAD
  git -C "$tmp/repo" merge --quiet -m "Merge da main na $branch" "$main"
else
  git worktree add --quiet --detach "$tmp/repo" "$main"
  sed -i.bak "s/^__version__ = .*/__version__ = \"$new\"/" "$tmp/repo/$FILE"
  rm "$tmp/repo/$FILE.bak"
  git -C "$tmp/repo" commit --quiet -m "$title" -- "$FILE"
fi
git -C "$tmp/repo" push --quiet origin "HEAD:refs/heads/$branch"

if [ -z "$pr" ]; then
  cat > "$tmp/body.md" <<BODY
Bump para $new, para publicar no PyPI o que entrou desde a \`v$current\`:

$BEGIN
$prs
$END

O merge desta PR cria o release \`v$new\` e publica no PyPI.
BODY
  gh pr create --base main --head "$branch" --title "$title" --body-file "$tmp/body.md"
else
  # Troca só a lista, para não perder o que foi escrito à mão na descrição.
  gh pr view "$pr" --json body -q .body | tr -d '\r' > "$tmp/old.md"
  if grep -qxF -- "$BEGIN" "$tmp/old.md" && grep -qxF -- "$END" "$tmp/old.md"; then
    printf '%s\n' "$prs" > "$tmp/prs.md"
    awk -v b="$BEGIN" -v e="$END" -v f="$tmp/prs.md" '
      $0 == b { print; while ((getline line < f) > 0) print line; skip = 1 }
      $0 == e { skip = 0 }
      !skip { print }
    ' "$tmp/old.md" > "$tmp/body.md"
    gh pr edit "$pr" --body-file "$tmp/body.md"
  else
    echo "Branch atualizada, mas a descrição da PR #$pr não tem mais os marcadores da lista: ajuste à mão." >&2
  fi
fi
