# Lab 3 — Kubernetes and etcd quorum

With Docker running, create the kind cluster and verify three control-plane
nodes, two workers, and three etcd pods.

```sh
kind create cluster --config kind-cluster.yaml --retain
kubectl --context kind-lectures get nodes -o wide
kubectl --context kind-lectures -n kube-system get pods -l component=etcd -o wide
```

Use the handout's etcd and ConfigMap probes. Record the Raft leader and term
at 3/3, after pausing the leader (2/3), after pausing a second member (1/3),
and after recovery. Writes should work with two members, fail with one,
and resume after recovery. Recheck timed-out writes after restoring quorum.
