# Quick Reference: Azure Service Updater Scripts

## All Available Scripts & Environment Variables

### 1. Databricks IP Updater
**File:** `import_requests.py`  
**Service Tags:** PowerBI, PowerPlatformInfra, PowerPlatformPlex

**Environment Variables:**
```bash
DATABRICKS_HOST=https://adb-12345.azuredatabricks.net
DATABRICKS_TOKEN=dapi1234567890abcdef
DATABRICKS_IP_LIST_LABEL=PowerBI-Fabric  # Optional, default: "PowerBI-Fabric"
DATABRICKS_IP_LIST_ID=12345             # Optional, for updating existing list
```

**Usage:**
```bash
python import_requests.py
```

---

### 2. Azure SQL Server Updater
**File:** `update_azure_sql.py`  
**Service Tags:** AzureSQL

**Environment Variables:**
```bash
AZURE_RESOURCE_GROUP=my-resource-group
AZURE_SQL_SERVER_NAME=myserver
AZURE_SQL_FIREWALL_PREFIX=ServiceTag-AzureSQL  # Optional
```

**Usage:**
```bash
python update_azure_sql.py
```

**Output:** Firewall rules created/updated for SQL Server

---

### 3. Azure Storage Account Updater
**File:** `update_azure_storage.py`  
**Service Tags:** Storage, StorageSync

**Environment Variables:**
```bash
AZURE_RESOURCE_GROUP=my-resource-group
AZURE_STORAGE_ACCOUNT=mystorageaccount
STORAGE_ACTION=Allow  # Optional, default: "Allow"
```

**Usage:**
```bash
python update_azure_storage.py
```

**Output:** Network rules updated for storage account

---

### 4. Azure Cosmos DB Updater
**File:** `update_azure_cosmosdb.py`  
**Service Tags:** CosmosDB

**Environment Variables:**
```bash
AZURE_RESOURCE_GROUP=my-resource-group
COSMOS_ACCOUNT_NAME=mycosmosaccount
AZURE_SUBSCRIPTION_ID=12345678-1234-1234-1234-123456789012
```

**Usage:**
```bash
python update_azure_cosmosdb.py
```

**Output:** IP firewall rules updated for Cosmos DB

---

### 5. Azure App Service Updater
**File:** `update_azure_appservice.py`  
**Service Tags:** AppService, AppServiceManagement

**Environment Variables:**
```bash
AZURE_RESOURCE_GROUP=my-resource-group
AZURE_APP_SERVICE_NAME=myappservice
APPSERVICE_RULE_PREFIX=ServiceTag-Access  # Optional
```

**Usage:**
```bash
python update_azure_appservice.py
```

**Output:** Access restrictions updated for web app

---

### 6. Azure Firewall Updater
**File:** `update_azure_firewall.py`  
**Service Tags:** AzureCloud, AppService, Storage, etc.

**Environment Variables:**
```bash
AZURE_RESOURCE_GROUP=my-resource-group
AZURE_FIREWALL_NAME=myfirewall
FIREWALL_RULE_COLLECTION=AllowServiceTags  # Optional
FIREWALL_RULE_PRIORITY=100                 # Optional
```

**Usage:**
```bash
python update_azure_firewall.py
```

**Output:** Firewall network rules updated

---

## Setting Environment Variables

### Windows PowerShell
```powershell
# Set for current session
$env:AZURE_RESOURCE_GROUP = "my-resource-group"
$env:AZURE_SQL_SERVER_NAME = "myserver"

# Verify
Write-Host $env:AZURE_RESOURCE_GROUP
```

### Windows Command Prompt
```cmd
set AZURE_RESOURCE_GROUP=my-resource-group
set AZURE_SQL_SERVER_NAME=myserver

REM Verify
echo %AZURE_RESOURCE_GROUP%
```

### Linux/macOS Bash
```bash
export AZURE_RESOURCE_GROUP="my-resource-group"
export AZURE_SQL_SERVER_NAME="myserver"

# Verify
echo $AZURE_RESOURCE_GROUP
```

### Create .env File (Load with python-dotenv)
```bash
# .env file
AZURE_RESOURCE_GROUP=my-resource-group
AZURE_SQL_SERVER_NAME=myserver
DATABRICKS_HOST=https://adb-12345.azuredatabricks.net
DATABRICKS_TOKEN=dapi1234567890abcdef
```

Then in Python:
```python
from dotenv import load_dotenv
load_dotenv()
```

---

## Common Tasks

### Task 1: Update SQL + Storage Together
```powershell
$env:AZURE_RESOURCE_GROUP = "my-rg"
$env:AZURE_SQL_SERVER_NAME = "myserver"
$env:AZURE_STORAGE_ACCOUNT = "mystorageacct"

python update_azure_sql.py
python update_azure_storage.py
```

### Task 2: Update Only Specific Region
```python
# Modify the script to use region-specific service tags
fetcher = AzureServiceTagsFetcher(["AzureSQL.EastUS", "AzureSQL.WestEurope"])
```

### Task 3: Dry-Run (Test Without Changes)
Comment out the actual API calls in the update methods:
```python
# print(f"Would update: {ip}")
# subprocess.run(cmd, check=True)  # <-- Comment this
```

### Task 4: Run on Schedule (Windows Task Scheduler)
```powershell
# Create scheduled task
$action = New-ScheduledTaskAction -Execute "C:\Users\jtariq\AppData\Local\Python\bin\python.exe" `
    -Argument "C:\path\to\update_azure_sql.py"
$trigger = New-ScheduledTaskTrigger -Daily -At 3am
Register-ScheduledTask -Action $action -Trigger $trigger -TaskName "UpdateAzureSQLIPs"
```

---

## Service Tags Reference

| Service | Tag Name | Common Use Cases |
|---------|----------|-----------------|
| SQL Database | `AzureSQL` | Firewall rules, connection strings |
| Storage | `Storage` | Blob, Queue, Table, File access |
| Cosmos DB | `CosmosDB` | NoSQL database access |
| App Service | `AppService` | Web apps, Function Apps |
| Service Bus | `ServiceBus` | Message queues, topics |
| Event Hubs | `EventHub` | Event streaming, IoT |
| Key Vault | `KeyVault` | Secrets, certificates |
| Power BI | `PowerBI` | BI service access |
| Databricks | No direct tag | Use PowerBI + PowerPlatformInfra |
| Azure Cloud | `AzureCloud` | All Azure service IPs |

---

## File Structure

```
pbi-fabric-databricks-ips/
├── import_requests.py                 # Databricks updater
├── update_azure_sql.py                # SQL Server updater
├── update_azure_storage.py            # Storage Account updater
├── update_azure_cosmosdb.py           # Cosmos DB updater
├── update_azure_appservice.py         # App Service updater
├── update_azure_firewall.py           # Azure Firewall updater
├── azure_service_updater_framework.py # Reusable framework
├── requirements.txt                   # Dependencies
├── .env.example                       # Environment template
├── MULTI_SERVICE_GUIDE.md             # Detailed guide
├── QUICK_REFERENCE.md                 # This file
├── README.md                          # Project documentation
├── AZURE_AUTOMATION_SETUP.md          # Automation guide
└── [snapshot files]
    ├── pbi_prefixes.json              # Databricks snapshot
    ├── sql_prefixes.json              # SQL Server snapshot
    ├── storage_prefixes.json          # Storage snapshot
    └── ...
```

---

## Dependencies

Install required packages:
```bash
pip install -r requirements.txt
```

**requirements.txt:**
```
requests>=2.25.0
python-dotenv>=0.19.0  # Optional, for .env file support
azure-identity>=1.7.0  # Optional, for Azure SDK auth
azure-mgmt-sql>=8.0.0  # Optional, for direct API calls
```

---

## Error Messages & Solutions

| Error | Cause | Solution |
|-------|-------|----------|
| `RuntimeError: Could not find ServiceTags_Public` | Download page format changed | Check Microsoft download page URL |
| `⚠️ Skipping: AZURE_RESOURCE_GROUP not set` | Missing env var | Set environment variables before running |
| `Error: Requested registry access is not allowed` | Need Azure CLI login | Run `az login` first |
| `429 Too Many Requests` | Rate limit hit | Wait a few minutes or add retry logic |
| `403 Forbidden` | Insufficient permissions | Check RBAC roles for your identity |

---

## Next Steps

1. ✅ Set environment variables for your target service
2. ✅ Run the appropriate script: `python update_azure_*.py`
3. ✅ Verify changes in Azure Portal or CLI
4. ✅ Schedule on Azure Automation or Task Scheduler (see AZURE_AUTOMATION_SETUP.md)
5. ✅ Create custom updaters for your own resources (see MULTI_SERVICE_GUIDE.md)

---

## Support

For detailed information:
- 📖 [MULTI_SERVICE_GUIDE.md](./MULTI_SERVICE_GUIDE.md) - Advanced usage
- 📖 [AZURE_AUTOMATION_SETUP.md](./AZURE_AUTOMATION_SETUP.md) - Scheduling
- 📖 [README.md](./README.md) - Project overview
