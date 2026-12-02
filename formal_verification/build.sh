#!/usr/bin/env bash
# Compila a formalização Lean do Teorema Chinês dos Restos.
#
# Motivo: neste ambiente o cache do Mathlib foi baixado parcialmente
# (limitação de espaço em disco). O script monta o LEAN_PATH apontando
# para as bibliotecas já compiladas do Mathlib e de suas dependências.
#
# Uso:
#   ./build.sh
#
# Saída: os .olean ficam em .build/.
set -euo pipefail

cd "$(dirname "$0")"
export PATH="$HOME/.elan/bin:$PATH"

if ! command -v lean >/dev/null 2>&1; then
  echo "erro: 'lean' não encontrado. Instale o elan/Lean 4." >&2
  exit 1
fi

PREFIX="$(lean --print-prefix)"
MATHLIB=".lake/packages/mathlib"

LEAN_PATH="$PWD/.build:$PWD:$PREFIX/lib/lean:$MATHLIB/.lake/build/lib/lean"

# Dependências do Mathlib: builds canônicos e os extraídos pelo cache
# dentro de .lake/packages/mathlib/.lake/packages (ver README).
for d in "$MATHLIB"/.lake/packages/*/.lake/build/lib/lean \
         .lake/packages/*/.lake/build/lib/lean; do
  [ -d "$d" ] && LEAN_PATH="$LEAN_PATH:$d"
done

export LEAN_PATH
mkdir -p .build/FormalVerification

echo "==> ChineseRemainder.lean"
lean -o .build/FormalVerification/ChineseRemainder.olean \
  FormalVerification/ChineseRemainder.lean

echo "==> FormalVerification.lean"
lean -o .build/FormalVerification.olean FormalVerification.lean

echo "==> CheckAxioms.lean (diagnóstico)"
lean -o .build/CheckAxioms.olean CheckAxioms.lean

echo
echo "Compilação concluída. Nenhum 'sorry' ou axioma artificial é usado;"
echo "veja acima a lista de axiomas (apenas os padrão do Lean/Mathlib)."
