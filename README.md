# Lab 4 — Flutter, PostgreSQL, and Helm

The [chart](k8s/Chart.yaml) deploys Flutter Web, the Serverpod task API,
PostgreSQL with a PVC, and a migration Job. Traefik routes `/` to Flutter and
`/api` to the backend. For a local demo, run `docker compose up --build -d`
and open `http://localhost:8083`.

## CI

Set the Actions variable `DOCKERHUB_REPOSITORY` to `<namespace>/karazin-ci-cd`.
Give `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` write access to that Docker Hub
repository and its `-flutter` and `-migrations` counterparts. A push to `lab4`
builds, tests, and publishes the three images as `:lab4`. The
[Helm workflow](.github/workflows/helm-chart.yml) validates the chart and uploads
`karazin-ci-cd-0.1.0.tgz` on chart changes.

## Package and deploy

Run from the root with Docker, kind, kubectl, and Helm 3.

```sh
DOCKERHUB_REPOSITORY='<namespace>/karazin-ci-cd'
helm lint ./k8s --strict --set-string "images.repository=$DOCKERHUB_REPOSITORY"
helm package ./k8s --destination dist

export KUBECONFIG="$(mktemp -d)/karazin-lab4.kubeconfig"
kind create cluster --name karazin-lab4 --image kindest/node:v1.34.0
helm repo add traefik https://traefik.github.io/charts
helm upgrade --install traefik traefik/traefik --version 42.4.0 \
  -n traefik --create-namespace --wait --skip-crds \
  --set service.spec.type=ClusterIP \
  --set providers.kubernetesCRD.enabled=false \
  --set providers.kubernetesIngress.strictPrefixMatching=true
kubectl create namespace karazin-lab4
openssl rand -hex 32 | tr -d '\n' | kubectl -n karazin-lab4 create secret generic karazin-db \
  --from-file=password=/dev/stdin

helm upgrade --install karazin dist/karazin-ci-cd-0.1.0.tgz -n karazin-lab4 \
  --set-string "images.repository=$DOCKERHUB_REPOSITORY" --wait --wait-for-jobs --timeout 6m
kubectl -n karazin-lab4 get pods,jobs,pvc,ingress
kubectl -n traefik port-forward svc/traefik 18080:80
```

Open `http://localhost:18080` and try task CRUD. Refresh after saving to check
persistence. Keep the database Secret while reusing the PVC. Use
`images.pullSecrets` for private images.
