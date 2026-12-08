import logging
import time

from kubernetes import client, config, watch
from kubernetes.client.exceptions import ApiException

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

NAMESPACE = "demo"
GROUP = "backup.example.com"
VERSION = "v1alpha1"
PLURAL = "databasebackups"

QUERY = {
    "group": GROUP,
    "version": VERSION,
    "namespace": NAMESPACE,
    "plural": PLURAL,
}

BACKUP_SCRIPT = """
set -eu

tmp=$(mktemp /backups/backup-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX)
trap 'rm -f "$tmp"' EXIT

pg_dump -Fc -f "$tmp"
mv "$tmp" "$tmp.dump"

echo "Backup created: $tmp.dump"
"""


def build_cronjob(backup):
    metadata = backup["metadata"]
    spec = backup["spec"]

    return {
        "apiVersion": "batch/v1",
        "kind": "CronJob",
        "metadata": {
            "name": metadata["name"],
            "namespace": NAMESPACE,
            "ownerReferences": [
                {
                    "apiVersion": f"{GROUP}/{VERSION}",
                    "kind": "DatabaseBackup",
                    "name": metadata["name"],
                    "uid": metadata["uid"],
                    "controller": True,
                }
            ],
        },
        "spec": {
            "schedule": spec["schedule"],
            "timeZone": spec.get("timeZone", "Etc/UTC"),
            "concurrencyPolicy": "Forbid",
            "jobTemplate": {
                "spec": {
                    "template": {
                        "spec": {
                            "restartPolicy": "Never",
                            "automountServiceAccountToken": False,
                            "containers": [
                                {
                                    "name": "backup",
                                    "image": "postgres:16-alpine",
                                    "command": ["sh", "-c"],
                                    "args": [BACKUP_SCRIPT],
                                    "envFrom": [
                                        {
                                            "secretRef": {
                                                "name": spec["connectionSecretName"]
                                            }
                                        }
                                    ],
                                    "volumeMounts": [
                                        {
                                            "name": "backups",
                                            "mountPath": "/backups",
                                        }
                                    ],
                                }
                            ],
                            "volumes": [
                                {
                                    "name": "backups",
                                    "persistentVolumeClaim": {
                                        "claimName": spec["backupPVCName"]
                                    },
                                }
                            ],
                        }
                    }
                }
            },
        },
    }


def matches(actual, desired):
    if isinstance(desired, dict):
        return isinstance(actual, dict) and all(
            key in actual and matches(actual[key], value)
            for key, value in desired.items()
        )

    if isinstance(desired, list):
        return (
            isinstance(actual, list)
            and len(actual) == len(desired)
            and all(matches(a, d) for a, d in zip(actual, desired))
        )

    return actual == desired


def reconcile(custom_api, batch_api, name):
    try:
        backup = custom_api.get_namespaced_custom_object(
            **QUERY,
            name=name,
        )
    except ApiException as error:
        if error.status == 404:
            return
        raise

    if backup["metadata"].get("deletionTimestamp"):
        return

    desired = build_cronjob(backup)

    try:
        current = batch_api.read_namespaced_cron_job(
            name=name,
            namespace=NAMESPACE,
        )
    except ApiException as error:
        if error.status != 404:
            raise

        batch_api.create_namespaced_cron_job(
            namespace=NAMESPACE,
            body=desired,
        )

        logging.info("Created CronJob: %s", name)
        return

    owners = current.metadata.owner_references or []

    owned = any(
        owner.uid == backup["metadata"]["uid"]
        and owner.controller
        for owner in owners
    )

    if not owned:
        logging.warning("CronJob ownership conflict: %s", name)
        return

    actual = batch_api.api_client.sanitize_for_serialization(current)

    if not matches(actual["spec"], desired["spec"]):
        batch_api.patch_namespaced_cron_job(
            name=name,
            namespace=NAMESPACE,
            body={
                "metadata": {
                    "resourceVersion": current.metadata.resource_version
                },
                "spec": desired["spec"],
            },
            _content_type="application/merge-patch+json",
        )

        logging.info("Updated CronJob: %s", name)


def safe_reconcile(custom_api, batch_api, name):
    try:
        reconcile(custom_api, batch_api, name)
    except ApiException as error:
        logging.error("Reconciliation failed for %s: %s", name, error)


def main():
    config.load_incluster_config()

    custom_api = client.CustomObjectsApi()
    batch_api = client.BatchV1Api()

    logging.info("DatabaseBackup controller started")

    while True:
        stream = watch.Watch()

        try:
            snapshot = custom_api.list_namespaced_custom_object(**QUERY)

            for backup in snapshot["items"]:
                safe_reconcile(
                    custom_api,
                    batch_api,
                    backup["metadata"]["name"],
                )

            resource_version = snapshot["metadata"]["resourceVersion"]

            for event in stream.stream(
                custom_api.list_namespaced_custom_object,
                **QUERY,
                resource_version=resource_version,
                timeout_seconds=30,
                _request_timeout=40,
            ):
                if event["type"] in {"ADDED", "MODIFIED", "DELETED"}:
                    safe_reconcile(
                        custom_api,
                        batch_api,
                        event["object"]["metadata"]["name"],
                    )

        except ApiException as error:
            if error.status == 410:
                logging.info("Resource version expired; listing again")
            else:
                logging.error("API error: %s", error)
                time.sleep(2)

        except Exception:
            logging.exception("Controller error")
            time.sleep(2)

        finally:
            stream.stop()


if __name__ == "__main__":
    main()