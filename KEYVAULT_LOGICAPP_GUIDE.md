# Logic Apps → Key Vault Access with Service Tags

This guide explains how to use the Azure Service Tags updater to allow **Logic Apps** (and other Azure services) to securely access **Key Vault** through IP firewall rules.

## Problem Statement

When you restrict Key Vault access with IP firewall rules, legitimate Azure services like Logic Apps may be blocked if their outbound IPs aren't whitelisted. This creates a catch-22:

```
Logic App tries to access Key Vault
        ↓
Logic App's outbound IP is checked
        ↓
Is IP in Key Vault firewall whitelist?
        ├─ YES → Access granted ✅
        └─ NO → Access denied ❌
```

## Solution: Use Azure Service Tags

Azure Service Tags represent IP ranges for specific services. By fetching the **LogicApps** service tag and adding those IPs to Key Vault's firewall, you ensure Logic Apps can always access it.

## Architecture

```
Azure Service Tags JSON
        ↓
AzureServiceTagsFetcher extracts LogicApps IPs
        ↓
~1,000+ IP ranges collected
        ↓
Added to Key Vault firewall rules
        ↓
Logic App outbound IP matches → Access allowed ✅
```

## Setup: Step-by-Step

### 1. Set Environment Variables

**Windows PowerShell:**
```powershell
$env:AZURE_RESOURCE_GROUP = "my-resource-group"
$env:AZURE_KEYVAULT_NAME = "my-keyvault"
$env:AZURE_SUBSCRIPTION_ID = "12345678-1234-1234-1234-123456789012"
$env:KEYVAULT_DEFAULT_ACTION = "Deny"  # Deny all by default, whitelist specific IPs
```

**Linux/macOS:**
```bash
export AZURE_RESOURCE_GROUP="my-resource-group"
export AZURE_KEYVAULT_NAME="my-keyvault"
export AZURE_SUBSCRIPTION_ID="12345678-1234-1234-1234-123456789012"
export KEYVAULT_DEFAULT_ACTION="Deny"
```

### 2. Authenticate with Azure

```bash
az login
az account set --subscription "my-subscription-name"
```

### 3. Run the Key Vault Updater

```bash
python update_azure_keyvault.py
```

**Output:**
```
🚀 Azure Key Vault IP Firewall Updater
============================================================
📥 Fetching Service Tags JSON: ServiceTags_Public_20260511.json
📊 Fetched 2847 service IPs for Key Vault access

🔄 Updating Key Vault IP firewall: my-keyvault
  ✓ Default action: Deny
  ✓ Bypass: AzureServices (allows Azure infrastructure)
  ✓ IP Rules: 2847 allowed IPs
  ✓ Added 2847 new IP ranges
  ✓ Removed 0 old IP ranges
✅ Key Vault IP firewall updated successfully

============================================================
📊 Azure Key Vault IP Update Summary
============================================================
✓ Total IPv4 prefixes: 2847
➕ New prefixes: 2847
   + 20.36.0.0/14
   + 20.40.0.0/13
   + 20.48.0.0/12
   ... and 2844 more
```

## Understanding the Configuration

### Key Vault Firewall Settings

After running the updater, your Key Vault firewall is configured as:

```json
{
  "networkAcls": {
    "defaultAction": "Deny",              // 🚫 Block everything by default
    "bypass": "AzureServices",            // ✅ Always allow Azure infrastructure
    "ipRules": [                          // ✅ Whitelist specific service IPs
      { "value": "20.36.0.0/14" },
      { "value": "20.40.0.0/13" },
      ...
    ]
  }
}
```

### What This Means

| Setting | Value | Meaning |
|---------|-------|---------|
| `defaultAction` | `Deny` | **Block all external access** by default |
| `bypass` | `AzureServices` | **Always allow Azure platform infrastructure** (control plane) |
| `ipRules` | [LogicApps IPs] | **Whitelist specific service IPs** (data plane) |

## Service Tags Used

```python
service_tags = [
    "LogicApps",              # Logic Apps (recommended)
    "AppService",             # App Services, Function Apps
    "AzureResourceManager",   # Azure Resource Manager API
    "AzureCloud",             # All Azure cloud IPs (broadest)
]
```

**Recommended for Logic Apps:** Use `LogicApps` service tag specifically
**Recommended for mixed services:** Combine `LogicApps` + `AppService` + `AzureResourceManager`

## How Logic Apps Access Key Vault

### Flow 1: Logic App → Key Vault Secret

```
Logic App Connector (e.g., "Get Secret from Key Vault")
        ↓
Outbound request from Logic App runtime
        ↓
Source IP belongs to LogicApps service tag
        ↓
Matches Key Vault firewall ipRules
        ↓
Access Granted → Returns secret ✅
```

### Flow 2: Logic App Action to Retrieve Secret

```json
{
  "type": "Microsoft.KeyVault/vaults/secrets",
  "apiVersion": "2023-07-01",
  "name": "my-keyvault/my-secret"
}
```

The Logic App's managed identity + outbound IP must:
1. ✅ Have RBAC permission (Secret User role)
2. ✅ Have outbound IP in Key Vault firewall

## Common Service Tags for Key Vault Access

| Scenario | Service Tags |
|----------|--------------|
| **Logic Apps only** | `LogicApps` |
| **Logic Apps + Function Apps** | `LogicApps`, `AppService` |
| **All Azure services** | `AzureCloud` |
| **Power Automate (Cloud flows)** | `PowerPlatformInfra` |
| **App Services** | `AppService` |
| **Azure Resource Manager** | `AzureResourceManager` |

## Combining Multiple Service Tags

Update the script to fetch multiple service tags:

```python
# Fetch multiple services
fetcher = AzureServiceTagsFetcher([
    "LogicApps",
    "AppService",
    "PowerPlatformInfra",
    "AzureResourceManager"
])

prefixes = fetcher.extract_ipv4_prefixes()
```

## Testing Access

### Test 1: Verify Logic App Can Access Key Vault

Create a simple Logic App:

```
Trigger: Manual
Actions:
  1. Azure Key Vault - Get secret
     - Vault Name: my-keyvault
     - Secret Name: my-secret
  2. Response (show secret value)
```

If firewall is properly configured, the Logic App should successfully retrieve the secret.

### Test 2: Check Current Firewall Rules

```bash
# List current IP rules
az keyvault network-rule list \
  --resource-group my-resource-group \
  --name my-keyvault \
  --output table
```

### Test 3: Verify Bypass Settings

```bash
# Check bypass setting
az keyvault show \
  --resource-group my-resource-group \
  --name my-keyvault \
  --query "properties.networkAcls.bypass"
```

Expected output: `"AzureServices"`

## Advanced Configuration

### Scenario 1: Deny Internet Traffic, Allow Only Logic Apps

```powershell
$env:KEYVAULT_DEFAULT_ACTION = "Deny"
```

Then run the updater with `LogicApps` service tag only.

**Result:**
- ✅ Logic Apps can access Key Vault
- ✅ Internal Azure services can access Key Vault
- ❌ Direct internet traffic is blocked

### Scenario 2: Allow All, But Audit Logic Apps

```powershell
$env:KEYVAULT_DEFAULT_ACTION = "Allow"
```

**Result:**
- ✅ Anyone can access Key Vault (less secure)
- ✅ Enables development/testing
- ❌ Requires strong authentication (access policies + RBAC)

### Scenario 3: Regional Filtering

Fetch region-specific service tags:

```python
# Only allow Logic Apps in West Europe
fetcher = AzureServiceTagsFetcher(["LogicApps.WestEurope"])
```

## Troubleshooting

### Problem: Logic App Gets "Forbidden" Error

**Error Message:**
```
The client '20.36.123.45' with object id '' does not have permission to perform 
action 'Microsoft.KeyVault/vaults/secrets/getSecret/action' on resource ...
```

**Causes:**
1. ❌ Logic App's IP not in Key Vault firewall
2. ❌ Logic App's managed identity lacks permissions (Secret User role)
3. ❌ Key Vault firewall rules not updated

**Solutions:**

```bash
# 1. Verify Logic App's managed identity has Secret User role
az role assignment create \
  --role "Key Vault Secret User" \
  --assignee-object-id "<logic-app-managed-identity-id>" \
  --scope "/subscriptions/<sub>/resourceGroups/<rg>/providers/Microsoft.KeyVault/vaults/<vault-name>"

# 2. Update firewall rules
python update_azure_keyvault.py

# 3. Wait 2-3 minutes for rules to propagate

# 4. Test again in Logic App
```

### Problem: "Couldn't connect to Key Vault"

**Cause:** Firewall is blocking the request

**Solution:**

```bash
# Temporarily allow all traffic for testing
az keyvault update \
  --resource-group my-resource-group \
  --name my-keyvault \
  --default-action Allow

# Test Logic App
# If it works, firewall rules were the issue
# If it fails, it's a permissions issue
```

### Problem: Service Tag IPs Are Being Updated

**Note:** Service Tags change periodically (weekly or monthly). Your script automatically:
- ✅ Fetches latest IPs from Microsoft
- ✅ Compares with previous snapshot
- ✅ Adds new IPs
- ✅ Removes deprecated IPs

**Run the updater regularly:**
- Weekly via Azure Automation (recommended)
- Monthly via scheduled task
- On-demand when adding new Azure services

## Best Practices

### 1. Use Service Tags, Not Static IPs

❌ **Bad:** Hardcode specific IPs
```
"ipRules": [
  "20.36.123.45",  # Logic App IP (might change!)
  "20.40.234.56"   # This could break anytime
]
```

✅ **Good:** Use entire LogicApps service tag
```
"ipRules": [
  "20.36.0.0/14",   # All LogicApps IPs
  "20.40.0.0/13"    # Updated automatically
]
```

### 2. Combine with RBAC

```bash
# 1. Enable IP firewall
python update_azure_keyvault.py

# 2. Assign RBAC role to Logic App's managed identity
az role assignment create \
  --role "Key Vault Secrets User" \
  --assignee-object-id "<managed-identity-id>" \
  --scope "/subscriptions/<sub>/resourceGroups/<rg>/providers/Microsoft.KeyVault/vaults/<vault-name>"
```

### 3. Audit Access

```bash
# Check Key Vault diagnostics logs
az monitor diagnostic-settings create \
  --name "kv-diagnostics" \
  --resource /subscriptions/<sub>/resourceGroups/<rg>/providers/Microsoft.KeyVault/vaults/<vault-name> \
  --logs '[{"category": "AuditEvent", "enabled": true}]' \
  --workspace "<log-analytics-workspace-id>"
```

### 4. Schedule Regular Updates

Use Azure Automation to run `update_azure_keyvault.py` weekly:

```powershell
# Azure Automation Runbook (Python 3.10)
python update_azure_keyvault.py
```

## Related Scripts

- **`import_requests.py`** - Databricks updater (same pattern)
- **`update_azure_sql.py`** - SQL Server updater
- **`update_azure_storage.py`** - Storage Account updater
- **`update_azure_appservice.py`** - App Service updater

All use the same framework and pattern!

## Summary

| Step | What to Do | Command |
|------|-----------|---------|
| 1 | Set environment variables | `$env:AZURE_KEYVAULT_NAME = "my-vault"` |
| 2 | Authenticate | `az login` |
| 3 | Run updater | `python update_azure_keyvault.py` |
| 4 | Verify access | Test Logic App connector to Key Vault |
| 5 | Schedule updates | Add to Azure Automation (weekly) |

## Next Steps

1. ✅ Run `update_azure_keyvault.py` with your Key Vault name
2. ✅ Create a test Logic App that accesses Key Vault
3. ✅ Verify the connection works
4. ✅ Schedule the script on Azure Automation for weekly updates
5. ✅ Monitor Key Vault audit logs for access patterns

Your Logic Apps can now securely access Key Vault with automatically maintained IP firewall rules! 🔐
