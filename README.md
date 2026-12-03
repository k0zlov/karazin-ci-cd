# Lab 1 — REST API and Azure DevOps

Dart/Serverpod task CRUD with PostgreSQL. Swagger UI is at
`http://localhost:8082/docs`, OpenAPI at `/openapi.json`, and CRUD at
`/api/tasks` and `/api/tasks/{id}`.

```sh
(cd karazin_ci_cd_server && docker compose up --build -d)
docker build -f karazin_ci_cd_server/Dockerfile -t karazin-ci-cd .
dart pub get
(cd karazin_ci_cd_server && dart test)
```

In Azure DevOps, create a GitHub pipeline from branch `lab1` and file
`/azure-pipelines.yml`. Add the Docker Hub service connection `docker-hub` and
set `dockerHubRepository` to `<namespace>/karazin-ci-cd`. Push to `lab1` to
build, test, and publish the image as `:lab1`.

Run the Flutter Web starter with `flutter run -d chrome` from
`karazin_ci_cd_flutter/`.
