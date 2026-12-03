# Lab 2 — GitHub Actions CI

The Dart/Serverpod task API provides CRUD at `/api/tasks` and Swagger at
`http://localhost:8082/docs`.

```sh
(cd karazin_ci_cd_server && docker compose up --build -d)
dart pub get
(cd karazin_ci_cd_server && dart test)
```

[CI](.github/workflows/ci.yml) runs on pushes to `lab2`, `main`, `feature/*`,
and `bugfix/*`. Changes limited to `docs/**` and the root README are skipped.
`build-n-test` builds and tests the server before calling the
[reusable Docker workflow](.github/workflows/docker-pack-n-push.yml) with a
repository and tag.

Set the Actions variable `DOCKERHUB_REPOSITORY` to `<namespace>/karazin-ci-cd`.
On `lab2`, download the run artifact and load it with
`docker load -i image.tar.gz`. Only `main` publishes `:latest`, using the
`DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` secrets.
