# Non-production Kubernetes manifests

These manifests are a non-production deployment example for the fictional Northstar Internal Services app. They are not deployed by this repository and make no claim that a cluster is available.

Before using them, build and publish the project image, then replace `REPLACE_WITH_YOUR_REGISTRY/qafusion-service-desk:demo` in `deployment.yaml` with an image reference that your cluster can pull. The `qafusion-service-desk` image and Secret names are retained technical identifiers for compatibility, not another product name. The ConfigMap deliberately contains only safe demo configuration; provide any real credentials through a separately managed secret mechanism if a future deployment needs them.

The Deployment runs one replica behind a ClusterIP Service on port 80, targets port 8000, uses `/api/health` for readiness and liveness checks, runs as the image's non-root UID, drops Linux capabilities, disallows privilege escalation, uses a read-only root filesystem, and grants SQLite an ephemeral writable `/app/data` volume. Data in that volume is lost when a pod is replaced. SQLite is also not safe for this example to scale beyond one replica: scaling requires shared storage and a production database, plus a distributed event bus rather than this process-local setup. This configuration is not suitable for production persistence or horizontal scaling.

## Suggested validation and application

After choosing a real image reference and an appropriate namespace, validate and apply with:

```sh
kubectl create secret generic qafusion-service-desk-secrets \
  --from-literal=SECRET_KEY='replace-with-a-random-secret-at-least-32-characters-long'
kubectl apply --dry-run=client -f k8s/
kubectl apply -f k8s/
```

Create the Secret in the same namespace as the Deployment and use a genuinely random value; do not reuse the placeholder above.

Validation performed in this workspace is limited to PyYAML parsing and YAML/semantic asset tests through `tests/assets/test_ci_k8s_assets.py`. `actionlint`, `kubectl`, and Docker are unavailable locally, so workflow linting, Kubernetes server-side/client validation, and Docker image build/runtime validation were not run. No manifests were applied and no cluster deployment was attempted.
