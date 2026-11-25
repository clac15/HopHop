#!/bin/bash
# À lancer sur le serveur où k3s est installé. Déploie (ou met à jour) HopHop en une commande.
#
#   1. importe l'image de l'application dans k3s (fichier hophop-<version>.tar)
#   2. crée les secrets Kubernetes à partir de .env et du certificat (jamais versionnés)
#   3. applique tous les manifestes du dossier k8s/
#   4. attend que la base et l'application soient prêtes
#
# Usage : ./scripts/deployer.sh [version]     (par défaut 1.0)
set -euo pipefail
cd "$(dirname "$0")/.."

VERSION="${1:-1.0}"

[ -f .env ] || { echo "Fichier .env absent : cp .env.example .env puis remplir les secrets."; exit 1; }
[ -f certs/hophop.crt ] || ./scripts/generer_certificats.sh

if [ -f "hophop-$VERSION.tar" ]; then
  echo "== Import de l'image hophop:$VERSION dans k3s"
  sudo k3s ctr images import "hophop-$VERSION.tar"
fi

echo "== Namespace et secrets"
kubectl apply -f k8s/namespace.yaml
kubectl -n hophop create secret generic hophop-secrets --from-env-file=.env \
  --dry-run=client -o yaml | kubectl apply -f -
kubectl -n hophop create secret tls hophop-tls --cert=certs/hophop.crt --key=certs/hophop.key \
  --dry-run=client -o yaml | kubectl apply -f -

echo "== Application des manifestes"
kubectl apply -k k8s/

echo "== Attente du démarrage"
kubectl -n hophop rollout status statefulset/postgres --timeout=180s
kubectl -n hophop rollout status deployment/hophop-app --timeout=180s

kubectl -n hophop get pods,services,ingress -o wide
echo "HopHop est déployé : https://hophop.lab"
