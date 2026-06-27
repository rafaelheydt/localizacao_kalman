#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LAR_DIR="$SCRIPT_DIR/lar_gazebo"
LAR_URL="https://github.com/lar-deeufba/lar_gazebo.git"
LAR_BRANCH="noetic"

# Garante que o submodule existe e está populado
if [[ ! -f "$LAR_DIR/package.xml" ]]; then
    echo ">>> lar_gazebo não encontrado. Configurando submodule..."

    if ! grep -q "lar_gazebo" "$SCRIPT_DIR/.gitmodules" 2>/dev/null; then
        git -C "$SCRIPT_DIR" submodule add -b "$LAR_BRANCH" "$LAR_URL" lar_gazebo
    fi

    git -C "$SCRIPT_DIR" submodule update --init --recursive
    echo ">>> Submodule pronto."
fi

xhost +local:docker

export EKF_DIR="$SCRIPT_DIR"

# Remove containers antigos para evitar conflito de nomes
echo ""
echo ">>> Removendo containers antigos..."
docker compose \
    -f "$SCRIPT_DIR/docker-compose.override.yml" \
    down 2>/dev/null || true

echo ""
echo ">>> Buildando imagem base lar-gazebo:noetic..."
docker compose \
    -f "$SCRIPT_DIR/docker-compose.override.yml" \
    build lar_gazebo

echo ""
echo ">>> Buildando imagem ekf-localization:noetic..."
docker compose \
    -f "$SCRIPT_DIR/docker-compose.override.yml" \
    build ekf_lab

echo ""
echo ">>> Subindo container..."
docker compose \
    -f "$SCRIPT_DIR/docker-compose.override.yml" \
    up -d ekf_lab

echo ""
echo "Container ekf_lab rodando. Entrando no bash..."
docker exec -it ekf_lab bash