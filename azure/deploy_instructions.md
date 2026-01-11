# Azure deployment — instructions

This document shows steps to deploy the project to Azure App Service using GitHub Actions (CI). The provided workflow (`.github/workflows/azure-deploy.yml`) performs resource creation (if missing), ZIP-deploys the repo, and configures app settings from GitHub Secrets.

Prerequisites
- An Azure subscription with permission to create resources.
- Azure CLI (locally) or Azure Portal access.
- A GitHub repository with this code.

Recommended GitHub Secrets
- `AZURE_CREDENTIALS` — service principal JSON (used by `azure/login`). Create with `az ad sp create-for-rbac --name "gh-actions-deploy" --role contributor --scopes /subscriptions/<sub>` and copy the JSON output into this secret.
- `AZURE_RESOURCE_GROUP` — target resource group name (e.g., `rg-policy-agent`).
- `AZURE_LOCATION` — Azure region (e.g., `eastus`).
- `AZURE_APP_SERVICE_PLAN` — name for the App Service plan (e.g., `policy-plan`).
- `AZURE_WEBAPP_NAME` — unique web app name (public URL will be https://<name>.azurewebsites.net).
- `AZURE_PUBLISH_PROFILE` — optional (can be used by `azure/webapps-deploy`). You can download this from the Azure portal (Get publish profile) and paste into this secret.

Secrets for the application (put them in GitHub Secrets so the workflow can set App Service settings)
- `AZURE_OPENAI_ENDPOINT` — your Azure OpenAI endpoint (e.g., `https://mrm.openai.azure.com/`).
- `AZURE_OPENAI_API_KEY` — Azure OpenAI key.
- `AZURE_OPENAI_CHAT_DEPLOYMENT` — chat model deployment name (e.g., `gpt-5-chat`).
- `AZURE_OPENAI_EMBEDDING_DEPLOYMENT` — embedding deployment (e.g., `text-embedding-3-large`).
- `AZURE_OPENAI_API_VERSION` — e.g., `2024-02-15-preview`.
- `AZURE_SEARCH_SERVICE_NAME` — Azure Cognitive Search name (if used).
- `AZURE_SEARCH_API_KEY` — Azure Search admin key (if used).

Quick local steps (optional)

1. Create a resource group and service principal (example):

```bash
az group create --name rg-policy-agent --location eastus
az ad sp create-for-rbac --name "gh-actions-deploy" --role contributor --scopes /subscriptions/<SUBSCRIPTION_ID>/resourceGroups/rg-policy-agent
```

Copy the JSON output and paste it into the `AZURE_CREDENTIALS` GitHub secret.

2. Create an App Service and get publish profile (if you prefer publish profile method):

```bash
az appservice plan create --name policy-plan --resource-group rg-policy-agent --sku B1 --is-linux
az webapp create --resource-group rg-policy-agent --plan policy-plan --name <YOUR_WEBAPP_NAME> --runtime "PYTHON|3.11"
az webapp deployment list-publishing-profiles --name <YOUR_WEBAPP_NAME> --resource-group rg-policy-agent --output json
```

3. Set application settings directly (example):

```bash
az webapp config appsettings set --resource-group rg-policy-agent --name <YOUR_WEBAPP_NAME> --settings \
  AZURE_OPENAI_ENDPOINT="https://mrm.openai.azure.com/" \
  AZURE_OPENAI_API_KEY="<your_key>" \
  AZURE_OPENAI_CHAT_DEPLOYMENT="gpt-5-chat" \
  AZURE_OPENAI_EMBEDDING_DEPLOYMENT="text-embedding-3-large" \
  AZURE_OPENAI_API_VERSION="2024-02-15-preview"
```

What the workflow does
- Uses `azure/login` with `AZURE_CREDENTIALS` to authenticate.
- Ensures the resource group, App Service plan and Web App exist.
- Deploys the repo using `azure/webapps-deploy` (ZIP deployment).
- Calls `az webapp config appsettings set` to push configured secrets from GitHub Secrets into App Service settings.

Making the app publicly accessible
- The app will be reachable at `https://<AZURE_WEBAPP_NAME>.azurewebsites.net` once the workflow completes and the web app is started.

Bonus: Dockerized deployment
- The repo already contains a `Dockerfile`. If you prefer container-based deployment with ACR:
  1. Create an ACR instance and grant the GitHub workflow push rights.
  2. Build and push the image in the workflow, then configure the Web App for Containers to use the image.

Bonus: Azure Monitor / basic logging
- Enable Application Insights for the Web App in the portal or via `az monitor`.
- Add `APPINSIGHTS_INSTRUMENTATIONKEY` (or `APPLICATIONINSIGHTS_CONNECTION_STRING`) to app settings and configure your Python app to export logs (standard Python `logging` works and gets picked up by App Service).

Next steps
1. Add the required GitHub Secrets (see list above).
2. Push to `main` (or open a PR to merge) to trigger the workflow.
3. Verify the app URL and check logs (GitHub Actions + App Service logs) for any runtime errors.
