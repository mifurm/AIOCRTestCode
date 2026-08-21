# Mistral OCR on Microsoft Foundry

This repository contains a small Python client and a Bash `curl` example for
running Mistral OCR on Microsoft Foundry. The Python client accepts a local PDF,
sends it as a base64 data URL, saves the JSON response, and opens an HTML
side-by-side viewer.

## What to create in Microsoft Foundry

This demo needs exactly these Azure components:

| Component | Example name | Purpose |
| --- | --- | --- |
| Resource group | `rg-mistral-ocr-demo` | Contains everything created for the demo |
| Foundry resource | `foundry-mistral-ocr-<unique>` | Hosts the model deployment and inference endpoint |
| Foundry project | `mistral-ocr-demo` | Organizes the demo in the Foundry portal |
| Model deployment | `mistral-ocr-4-0` | Serves the Mistral OCR 4.0 model |
| Role assignment | `Cognitive Services User` | Allows the script's identity to call the model |

No storage account, search service, compute instance, hub, or agent is needed.
The model uses a serverless API deployment managed by Microsoft.

### Prerequisites

- An Azure subscription with a valid payment method. Model inference is billed
  to this subscription.
- Permission to create resources in the subscription or resource group.
- **Cognitive Services Contributor** (or equivalent permissions) on the
  Foundry resource to create the model deployment.
- **Owner** or **User Access Administrator** at the target scope to create the
  role assignment.
- Azure CLI installed locally for `az login`.

### 1. Create the Foundry project and resource

1. Open [Microsoft Foundry](https://ai.azure.com/) and sign in.
2. Turn on the **New Foundry** toggle. The labels below refer to the new portal.
3. Select the project name in the upper-left corner, then select
   **Create new project**.
4. Enter `mistral-ocr-demo` as the project name.
5. Expand **Advanced options**.
6. For **Resource group**, create `rg-mistral-ocr-demo`, or select a resource
   group approved by your organization.
7. For **Location**, select a region in which `mistral-ocr-4-0` is available.
   Model availability is checked again during deployment.
8. Select **Create project** and wait for the project overview to appear.

Creating the project also creates its parent **Foundry** resource. Record its
name from **Manage** > **Project details**; this is the `<resource-name>` used
below. Foundry resource names are globally unique, so the generated name can
differ from the example.

### 2. Deploy Mistral OCR 4.0

1. In the upper-right navigation, select **Discover**.
2. In the left pane, select **Models**.
3. Search for `mistral-ocr-4-0` and open that exact model card. It is an
   image-to-text model sold by Azure and is currently marked Preview.
4. Select **Deploy** > **Custom settings**.
5. Set **Deployment name** to exactly `mistral-ocr-4-0`. The Python request
   sends this value in its `model` field, so a different deployment name also
   requires setting `MISTRAL_OCR_MODEL` locally.
6. Select an available serverless deployment type and region. Keep the default
   quota/throughput setting unless the demo has a specific capacity need.
7. Review the pricing and data-processing location, then select **Deploy**.
8. Wait until the deployment status is **Succeeded**.
9. To confirm it later, select **Build** in the upper-right navigation and
   select **Models** in the left pane. The deployment should be listed there.

`mistral-ocr-4-0` is a model sold by Azure, so it doesn't require a separate
Azure Marketplace subscription. If it doesn't appear in the catalog, choose a
supported Foundry resource region or ask the subscription administrator to
check model access and policy restrictions.

### 3. Grant permission to call the deployment

The Python client uses Microsoft Entra ID rather than an API key.

1. Open [Azure portal](https://portal.azure.com/).
2. Search for and open the **Foundry** resource created in step 1. Select the
   parent resource, not only the project.
3. Select **Access control (IAM)**.
4. Select **Add** > **Add role assignment**.
5. Under **Job function roles**, search for and select
   **Cognitive Services User**, then select **Next**.
6. Under **Members**, choose **User, group, or service principal**.
7. Select **Select members** and choose the identity that will run the script:
   your signed-in user for local development, or the application's managed
   identity/service principal for hosted execution.
8. Select **Review + assign**, then select **Review + assign** again.
9. In **Access control (IAM)** > **Check access**, verify that the selected
   identity has **Cognitive Services User** on this Foundry resource.

Role assignments can take up to five minutes to become effective.

### 4. Copy the OCR endpoint

1. Return to Foundry and select **Build** > **Models**.
2. Open the `mistral-ocr-4-0` deployment and find its endpoint details.
3. Record the Foundry resource hostname. This demo calls the Mistral OCR route:

   ```text
   https://<resource-name>.services.ai.azure.com/providers/mistral/azure/ocr
   ```

4. Set the complete URL as `AZURE_MISTRAL_OCR_ENDPOINT`:

   ```bash
   export AZURE_MISTRAL_OCR_ENDPOINT="https://<resource-name>.services.ai.azure.com/providers/mistral/azure/ocr"
   export MISTRAL_OCR_MODEL="mistral-ocr-4-0"
   ```

The client requests a token for
`https://cognitiveservices.azure.com/.default`. Do not copy an Azure API key
into either script.

### 5. Sign in and verify the setup

Use the same user that received **Cognitive Services User**:

```bash
az login
az account set --subscription "<subscription-id-or-name>"
az account show --query '{subscription:name, tenant:tenantId, user:user.name}'
```

After completing the local installation below, make one OCR request:

```bash
python mistralocr-pdf.py path/to/document.pdf
```

A successful run prints paths for an `.ocr.json` response and an `.ocr.html`
viewer. In hosted environments, `DefaultAzureCredential` can use a managed
identity or environment-based service principal instead of the Azure CLI user;
assign **Cognitive Services User** to that identity on the same Foundry
resource.

Official references:

- [Create a Foundry project](https://learn.microsoft.com/azure/foundry/how-to/create-projects)
- [Deploy Foundry models](https://learn.microsoft.com/azure/foundry/foundry-models/how-to/deploy-foundry-models)
- [Configure keyless authentication](https://learn.microsoft.com/azure/foundry/foundry-models/how-to/configure-entra-id)
- [Mistral models sold by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure#mistral-models-sold-by-azure)

## Local setup

Python 3.9 or newer is recommended.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run the Python client

Run the script with a PDF path:

```bash
python mistralocr-pdf.py PDF/1-mifurmpc.pdf
```

The script writes these files next to the input PDF:

- `<file>.ocr.json`: the complete Mistral OCR response
- `<file>.ocr.html`: an HTML viewer with the original PDF and extracted text

The HTML viewer is opened automatically in the default browser. Input files
must have a `.pdf` extension.

### Configuration

The default endpoint is specific to the development resource used by this
repository. Override it for another Foundry resource or environment:

```bash
export AZURE_MISTRAL_OCR_ENDPOINT="https://<resource>.services.ai.azure.com/providers/mistral/azure/ocr"
export MISTRAL_OCR_MODEL="mistral-ocr-4-0"
export AZURE_TOKEN_SCOPE="https://cognitiveservices.azure.com/.default"
python mistralocr-pdf.py path/to/document.pdf
```

`DefaultAzureCredential` checks the standard Azure identity sources, including
Azure CLI login, environment-based service principal credentials, and managed
identity when deployed in Azure.

## Bash example

`quicktest-mistralocr.sh` shows the underlying HTTP request with an embedded
base64 sample PDF. It obtains a short-lived Bearer token from the active Azure
CLI login, so run `az login` first. It does not require or accept an Azure API
key.

Run it with the development endpoint from the script:

```bash
./quicktest-mistralocr.sh
```

For another Foundry resource, provide the same endpoint variable used by the
Python client:

```bash
AZURE_MISTRAL_OCR_ENDPOINT="https://<resource>.services.ai.azure.com/providers/mistral/azure/ocr" \
   ./quicktest-mistralocr.sh
```

The quick test prints the raw JSON response to standard output. Its model name
and sample document are embedded in the request. Use the Python client to OCR a
PDF file, save response files, and open the HTML viewer.

## Repository layout

```text
mistralocr-pdf.py   Python OCR client and HTML viewer
quicktest-mistralocr.sh  Raw Bash/curl request with an embedded sample PDF
requirements.txt    Python dependencies
PDF/                Example PDFs and generated OCR results
```

## Troubleshooting

- `401` or `403`: sign in with the intended Azure identity and verify its role
  assignment on the AI resource.
- `404`: verify the Foundry resource hostname and the Mistral OCR route.
- Model errors: verify that the deployment exists and that
  `MISTRAL_OCR_MODEL` matches its name.
- Local browser does not open: use the printed `.ocr.html` path manually.