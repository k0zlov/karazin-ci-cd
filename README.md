# Lab 3 — Kubernetes and etcd quorum

This kind cluster has three control-plane nodes and two workers. The cluster
name is `lectures`, so the kubectl context is `kind-lectures`.

With Docker and kind running, create the cluster and verify the topology:

```sh
kind create cluster --config kind-cluster.yaml --retain
kubectl --context kind-lectures get nodes -o wide
kubectl --context kind-lectures -n kube-system get pods -l component=etcd -o wide
```

For the defense, record the etcd leader and Raft term with all three members
online, after pausing the leader, after pausing a second control-plane node,
and after restoring quorum. Use the etcd and ConfigMap probes in the lab
handout and check the result of timed-out writes after recovery.
