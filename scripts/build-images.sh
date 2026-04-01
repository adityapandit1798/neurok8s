#!/bin/bash
# Build and load Docker images for local Kubernetes cluster
# Works with containerd (kubeadm default) or Docker runtime

set -e

REGISTRY="local.registry"
VERSION="v1.0.0"
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "🔨 Building NeuroK8s images..."
echo "Project root: $PROJECT_ROOT"

# Function to build and tag image
build_image() {
    local name=$1
    local path=$2
    local image="${REGISTRY}/${name}:${VERSION}"
    
    echo "📦 Building ${image}..."
    docker build -t "${image}" "${PROJECT_ROOT}/${path}"
    
    # For containerd: export and import to node
    # For Docker runtime: just tag is enough
    echo "✅ Built ${image}"
}

# Build all images
build_image "backend" "src/backend"
build_image "worker" "src/worker"
build_image "frontend" "src/frontend"

echo ""
echo "🎉 Images built successfully!"
echo ""
echo "Next steps:"
echo "1. Push to local registry or load to nodes:"
echo "   - For containerd: crictl pull ${REGISTRY}/backend:${VERSION}"
echo "   - Or use imagePullPolicy: IfNotPresent with local images"
echo ""
echo "2. Update manifests/ to use image: ${REGISTRY}/<name>:${VERSION}"
echo ""
echo "Available images:"
docker images | grep "${REGISTRY}"
