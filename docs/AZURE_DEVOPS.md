# Lab 1 Azure DevOps setup

1. Create the `<namespace>/karazin-ci-cd` repository in Docker Hub.
2. In your Azure DevOps project, create a Docker Registry service connection
   of type Docker Hub named `docker-hub`. Use a Docker Hub token with write access.
3. Create an Azure pipeline with GitHub as the source. Choose your repository,
   select **Existing Azure Pipelines YAML file**, and choose branch `lab1`
   and path `/azure-pipelines.yml`.
4. Set the pipeline variable `dockerHubRepository` to
   `<namespace>/karazin-ci-cd`. Grant the pipeline access to `docker-hub`.
5. Push a change to `lab1` or run it from Azure Pipelines. Verify that
   `BuildAndTest` and `PublishImage` pass, then check the `lab1` tag in Docker Hub.

To run the image, supply PostgreSQL connection settings. See the
[project README](../README.md) for the local Docker Compose setup.
