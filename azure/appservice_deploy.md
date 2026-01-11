# Azure App Service Deployment Guide

The application runs a FastAPI server defined in `src/server.py`. The steps below provision the required Azure resources, configure secrets for Azure OpenAI, deploy the app to Azure App Service, and verify the public endpoint.

## Prerequisites

- Azure CLI 2.55+ installed and logged in (`az login`).
- Azure subscription ID with access to create resources.
- Python 3.10+ and project dependencies installed locally.
- Azure OpenAI resource provisioned (if not, see step 2 below).

## 1. Define Environment Variables Locally

```bash
setx AZ_SUBSCRIPTION_ID "<your-subscription>"
setx AZ_RESOURCE_GROUP "policy-agent-rg"
setx AZ_REGION "eastus"
setx AZ_WEBAPP_NAME "policy-agent-api-<suffix>"
setx AZ_OPENAI_NAME "policy-openai-<suffix>"
setx AZ_APP_SERVICE_PLAN "policy-agent-plan"
```

On macOS/Linux use `export` instead of `setx`.

## 2. Create Resource Group and Azure OpenAI (if needed)

```bash
az account set --subscription %AZ_SUBSCRIPTION_ID%
az group create -n %AZ_RESOURCE_GROUP% -l %AZ_REGION%
az cognitiveservices account create ^
  -n %AZ_OPENAI_NAME% ^
  -g %AZ_RESOURCE_GROUP% ^
  -l %AZ_REGION% ^
  --kind OpenAI ^
  --sku S0 ^
  --yes
```

Record the endpoint and API key:

```bash
az cognitiveservices account keys list -n %AZ_OPENAI_NAME% -g %AZ_RESOURCE_GROUP%
```

Deploy or locate your GPT and embedding deployments (e.g., `gpt-4o-mini`, `text-embedding-3-small`).

## 3. Provision App Service Plan and Web App

```bash
az appservice plan create ^
  -g %AZ_RESOURCE_GROUP% ^
  -n %AZ_APP_SERVICE_PLAN% ^
  --sku P1v2 ^
  --is-linux

az webapp create ^
  -g %AZ_RESOURCE_GROUP% ^
  -n %AZ_WEBAPP_NAME% ^
  --plan %AZ_APP_SERVICE_PLAN% ^
  --runtime "PYTHON|3.11"
```

## 4. Configure Application Settings

```bash
az webapp config appsettings set ^
  -g %AZ_RESOURCE_GROUP% ^
  -n %AZ_WEBAPP_NAME% ^
  --settings ^
    AZURE_OPENAI_ENDPOINT="https://%AZ_OPENAI_NAME%.openai.azure.com/" ^
    AZURE_OPENAI_API_KEY="<openai-api-key>" ^
    AZURE_OPENAI_DEPLOYMENT_NAME="<chat-deployment>" ^
    AZURE_OPENAI_EMBEDDING_DEPLOYMENT="<embedding-deployment>" ^
    AGENT_TEMPERATURE="0.2"
```

Optional fallbacks (only if using public OpenAI):

```bash
    OPENAI_API_KEY="<openai-key>"
    OPENAI_MODEL="gpt-4o-mini"
    OPENAI_EMBEDDING_MODEL="text-embedding-3-small"
```

## 5. Enable Startup Command

```bash
az webapp config set ^
  -g %AZ_RESOURCE_GROUP% ^
  -n %AZ_WEBAPP_NAME% ^
  --startup-file "python -m uvicorn src.server:app --host 0.0.0.0 --port 8000"
```

## 6. Deploy Application Code

Use ZIP deployment from project root:

```bash
cd c:\Users\kuruv\project\assignment
zip -r app.zip src docs requirements.txt README.md
az webapp deploy ^
  -g %AZ_RESOURCE_GROUP% ^
  -n %AZ_WEBAPP_NAME% ^
  --src-path app.zip ^
  --type zip
```

Alternatively, use `az webapp up --runtime "PYTHON:3.11" --name %AZ_WEBAPP_NAME%` but ensure the `startup-file` is set afterwards.

## 7. Verify Deployment

```bash
az webapp show -g %AZ_RESOURCE_GROUP% -n %AZ_WEBAPP_NAME% --query "defaultHostName"
# Example response: policy-agent-api-xyz.azurewebsites.net

curl -X POST https://policy-agent-api-xyz.azurewebsites.net/ask ^
  -H "Content-Type: application/json" ^
  -d "{\"query\": \"What is the remote work limit?\"}"
```

Expect `answer` plus `source` array in the JSON payload.

## 8. (Bonus) Containerized Deployment

1. Create Dockerfile (see outline below) and build image:
   ```Dockerfile
   FROM mcr.microsoft.com/devcontainers/python:3.11
   WORKDIR /app
   COPY requirements.txt .
   RUN pip install --no-cache-dir -r requirements.txt
   COPY . .
   CMD ["python", "-m", "uvicorn", "src.server:app", "--host", "0.0.0.0", "--port", "8000"]
   ```
2. Build and push:
   ```bash
   docker build -t <acr-name>.azurecr.io/policy-agent:latest .
   az acr login -n <acr-name>
   docker push <acr-name>.azurecr.io/policy-agent:latest
   ```
3. Create Container App or Web App for Containers referencing the pushed image, then configure the same environment variables as step 4.

## 9. Azure Monitor (Optional)

- Enable App Service logs:
  ```bash
  az webapp log config -g %AZ_RESOURCE_GROUP% -n %AZ_WEBAPP_NAME% --application-logging filesystem --level Information
  ```
- Link to Log Analytics workspace for centralized logging:
  ```bash
  az monitor diagnostic-settings create ^
    --name "policy-agent-logs" ^
    --resource "/subscriptions/%AZ_SUBSCRIPTION_ID%/resourceGroups/%AZ_RESOURCE_GROUP%/providers/Microsoft.Web/sites/%AZ_WEBAPP_NAME%" ^
    --workspace "/subscriptions/%AZ_SUBSCRIPTION_ID%/resourceGroups/<log-rg>/providers/Microsoft.OperationalInsights/workspaces/<workspace-name>" ^
    --logs '[{"category":"AppServiceHTTPLogs","enabled":true},{"category":"AppServiceConsoleLogs","enabled":true}]'
  ```

## Cleanup

```bash
az group delete -n %AZ_RESOURCE_GROUP% --no-wait --yes
```
