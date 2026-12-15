#!/bin/bash

NAMESPACE="junior-devops"
PROFILE="devops-fresh"

echo "=========================================="
echo "       DEVOPS DAILY HEALTH CHECK"
echo "=========================================="

WARNINGS=0

echo ""
echo "========== 1. MINIKUBE STATUS =========="

if minikube status -p "$PROFILE" >/dev/null 2>&1; then
    echo "HEALTHY: Minikube is running"
else
    echo "WARNING: Minikube is not running"
    WARNINGS=$((WARNINGS + 1))
    exit 1
fi

echo ""
echo "========== 2. KUBERNETES NODE =========="

kubectl get nodes

if kubectl get nodes --no-headers | awk '$2 != "Ready" {bad=1} END {exit bad}'; then
    echo "HEALTHY: Kubernetes nodes are Ready"
else
    echo "WARNING: A Kubernetes node is not Ready"
    WARNINGS=$((WARNINGS + 1))
fi

echo ""
echo "========== 3. APPLICATION PODS =========="

kubectl get pods -n "$NAMESPACE" -o wide

echo ""
echo "========== 4. DEPLOYMENTS =========="

kubectl get deployments -n "$NAMESPACE"

while read -r name ready desired; do
    ready=${ready:-0}
    desired=${desired:-0}

    if [ "$ready" = "$desired" ]; then
        echo "HEALTHY: $name ($ready/$desired)"
    else
        echo "WARNING: $name ($ready/$desired)"
        WARNINGS=$((WARNINGS + 1))
    fi
done < <(kubectl get deployments -n "$NAMESPACE" \
    -o jsonpath='{range .items[*]}{.metadata.name}{" "}{.status.readyReplicas}{" "}{.spec.replicas}{"\n"}{end}')

echo ""
echo "========== 5. POSTGRESQL CLUSTER =========="

kubectl get cluster -n "$NAMESPACE"

DB_READY=$(kubectl get cluster todo-postgres -n "$NAMESPACE" \
    -o jsonpath='{.status.readyInstances}' 2>/dev/null)

DB_TOTAL=$(kubectl get cluster todo-postgres -n "$NAMESPACE" \
    -o jsonpath='{.spec.instances}' 2>/dev/null)

DB_PHASE=$(kubectl get cluster todo-postgres -n "$NAMESPACE" \
    -o jsonpath='{.status.phase}' 2>/dev/null)

if [ "$DB_READY" = "$DB_TOTAL" ] && [ "$DB_PHASE" = "Cluster in healthy state" ]; then
    echo "HEALTHY: PostgreSQL ($DB_READY/$DB_TOTAL)"
else
    echo "WARNING: PostgreSQL status needs investigation"
    WARNINGS=$((WARNINGS + 1))
fi

echo ""
echo "========== 6. HPA STATUS =========="

kubectl get hpa -n "$NAMESPACE"

echo ""
echo "========== 7. KUBERNETES SERVICES =========="

kubectl get svc -n "$NAMESPACE"

echo ""
echo "=========================================="
echo "             FINAL SUMMARY"
echo "=========================================="

if [ "$WARNINGS" -eq 0 ]; then
    echo "HEALTHY: No issues detected by basic checks."
else
    echo "WARNING: $WARNINGS issue(s) need investigation."
fi

echo "Health check completed."
