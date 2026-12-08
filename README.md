# CI/CD Laboratory Work 5

This lab backs up PostgreSQL in Kubernetes. A Python controller watches the `DatabaseBackup` resource and manages a CronJob that saves backups to the `postgres-backups` PVC.

## Requirements

Docker (running), kind, and kubectl.

## Deployment

Run these commands from the repository root. The Secret uses demonstration credentials.

```sh
kind create cluster --name lab5
kubectl create namespace demo

kubectl apply -f k8s/databasebackup-crd.yaml
kubectl wait --for=condition=Established crd/databasebackups.backup.example.com --timeout=60s

kubectl -n demo create secret generic users-db-connection \
  --from-literal=PGHOST=postgres --from-literal=PGDATABASE=users \
  --from-literal=PGUSER=demo --from-literal=PGPASSWORD=demo-password

kubectl apply -f k8s/postgresql.yaml
kubectl -n demo rollout status deployment/postgres --timeout=180s
kubectl -n demo exec -i deployment/postgres -- psql -U demo -d users -v ON_ERROR_STOP=1 <<'SQL'
CREATE TABLE users (id integer PRIMARY KEY, name text NOT NULL);
INSERT INTO users (id, name) VALUES (1, 'Alice');
SQL

kubectl apply -f k8s/backup-pvc.yaml -f k8s/databasebackup.yaml
kubectl apply -f k8s/rbac.yaml

docker build -t databasebackup-controller:lab5 .
kind load docker-image databasebackup-controller:lab5 --name lab5
```

The deployment manifest contains a `template:w` typo. Correct it in the input to `kubectl` and wait for the controller.

```sh
sed 's/^  template:w$/  template:/' k8s/controller-deployment.yaml | kubectl apply -f -
kubectl -n demo rollout status deployment/databasebackup-controller --timeout=180s
```

## Verification

Check that the controller creates the CronJob, updates it to 03:00 UTC, and recreates it after deletion.

```sh
kubectl -n demo wait --for=create cronjob/users-db-backup --timeout=60s
kubectl -n demo get cronjob users-db-backup
kubectl -n demo patch databasebackup users-db-backup --type=merge \
  -p '{"spec":{"schedule":"0 3 * * *"}}'
kubectl -n demo wait '--for=jsonpath={.spec.schedule}=0 3 * * *' cronjob/users-db-backup --timeout=60s
kubectl -n demo delete cronjob users-db-backup
kubectl -n demo wait --for=create cronjob/users-db-backup --timeout=60s
```

Run a backup manually. The Job logs the archive path after `Backup created:`. Use that path to list the archive contents and restore it to `users_restored`.

```sh
kubectl -n demo create job backup-manual --from=cronjob/users-db-backup
kubectl -n demo wait --for=condition=Complete job/backup-manual --timeout=180s
archive=$(kubectl -n demo logs job/backup-manual | sed -n 's/^Backup created: //p')

kubectl apply -f k8s/restore-pod.yaml
kubectl -n demo wait --for=condition=Ready pod/backup-inspector --timeout=180s
kubectl -n demo exec backup-inspector -- pg_restore -l "$archive"
kubectl -n demo exec backup-inspector -- createdb users_restored
kubectl -n demo exec backup-inspector -- pg_restore --exit-on-error -d users_restored "$archive"
kubectl -n demo exec backup-inspector -- psql -d users_restored -c 'SELECT * FROM users;'
```

The query should return the test record for Alice.

Check that the controller ServiceAccount can `get`, `list`, and `watch` DatabaseBackups and `get`, `create`, and `patch` CronJobs in `demo`.

```sh
kubectl auth can-i --list -n demo --as=system:serviceaccount:demo:databasebackup-controller
```
