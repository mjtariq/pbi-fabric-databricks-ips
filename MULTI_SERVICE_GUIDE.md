# Multi-Service Azure IP Updater Framework

This guide shows how to use the generic framework to update **multiple Azure services** with Azure Service Tags.

## Overview

The original `import_requests.py` script is designed specifically for Databricks. The framework decouples the **Service Tags fetching logic** from the **resource update logic**, making it easy to:

- ✅ Update different Azure services (SQL, Storage, Cosmos DB, etc.)
- ✅ Reuse the same Service Tags fetching mechanism
- ✅ Track changes automatically (added/removed IPs)
- ✅ Extend for new services without duplicating code

## Architecture

```
Azure Service Tags JSON
        ↓
AzureServiceTagsFetcher (fetches + extracts IPs)
        ↓
    [IPs extracted]
        ↓
Snapshot comparison (added/removed tracking)
        ↓
    AzureResourceUpdater (subclass)
        ├── AzureSQLUpdater
        ├── AzureStorageUpdater
        ├── AzureCosmosDBUpdater
        ├── AzureAppServiceUpdater
        ├── AzureFirewallUpdater
        └── CustomUpdater (your own)
```

## Available Scripts

| Service | Script | Service Tags | Example Use Case |
|---------|--------|--------------|------------------|
| **Databricks** | `import_requests.py` | PowerBI, PowerPlatformInfra | Update Databricks IP allowlists for Power BI access |
| **Azure SQL** | `update_azure_sql.py` | AzureSQL | Firewall rules for SQL Server |
| **Storage Account** | `update_azure_storage.py` | Storage, StorageSync | Network rules for blob/file storage |
| **Cosmos DB** | `update_azure_cosmosdb.py` | CosmosDB | IP firewall for NoSQL database |
| **App Service** | `update_azure_appservice.py` | AppService, AppServiceManagement | Access restrictions for web apps |
| **Azure Firewall** | `update_azure_firewall.py` | AzureCloud, AppService, Storage | Network filtering and security |

## Common Azure Service Tags

Here are frequently used service tags you can fetch:

```python
# Microsoft Services
"AzureCloud"              # All Azure public cloud IPs
"AzureSQL"                # Azure SQL Database
"Storage"                 # Blob, Queue, Table, File storage
"CosmosDB"                # Cosmos DB
"AppService"              # App Service (Web Apps, Functions)
"ServiceBus"              # Service Bus messaging
"EventHub"                # Event Hubs
"KeyVault"                # Key Vault
"VirtualNetwork"          # VNet IPs

# Power BI & Fabric
"PowerBI"                 # Power BI service
"PowerPlatformInfra"      # Power Platform infrastructure
"PowerPlatformPlex"       # Power Platform Plex

# Analytics & AI
"CognitiveServices"       # AI/ML services
"MachineLearning"         # Azure ML
"DataFactory"             # Data Factory

# Integration
"LogicApps"               # Logic Apps
"IntegrationServiceEnvironment"  # ISE
```

## Quick Start: Update SQL Server

### 1. Set Environment Variables

**Windows PowerShell:**
```powershell
$env:AZURE_RESOURCE_GROUP = "my-rg"
$env:AZURE_SQL_SERVER_NAME = "myserver"
$env:AZURE_SUBSCRIPTION_ID = "12345678-1234-1234-1234-123456789012"
```

**Linux/macOS:**
```bash
export AZURE_RESOURCE_GROUP="my-rg"
export AZURE_SQL_SERVER_NAME="myserver"
export AZURE_SUBSCRIPTION_ID="12345678-1234-1234-1234-123456789012"
```

### 2. Run the Script

```bash
python update_azure_sql.py
```

**Output:**
```
🚀 Azure SQL Server IP Firewall Updater
============================================================
📥 Fetching Service Tags JSON: ServiceTags_Public_20260519.json
📊 Fetched 120 AzureSQL service IPs

🔄 Updating Azure SQL Server firewall: myserver
  ✓ Adding firewall rule: ServiceTag-AzureSQL-1 (13.64.0.0/10)
  ✓ Adding firewall rule: ServiceTag-AzureSQL-2 (40.74.0.0/16)
  ... 118 more

✅ SQL Server firewall updated successfully

============================================================
📊 Azure SQL Server IP Update Summary
============================================================
✓ Total IPv4 prefixes: 120
➕ New prefixes: 120
   + 13.64.0.0/10
   + 40.74.0.0/16
   ... and 118 more

============================================================
```

## Creating Your Own Updater

### Step 1: Create a Subclass

```python
from azure_service_updater_framework import AzureResourceUpdater, AzureServiceTagsFetcher

class MyCustomUpdater(AzureResourceUpdater):
    def __init__(self):
        super().__init__("My Service", "custom_prefixes.json")
        self.resource_id = os.getenv("MY_RESOURCE_ID")
    
    def update_resource(self, prefixes: list, added: list, removed: list):
        """Implement your update logic here"""
        if not self.resource_id:
            print("⚠️  Skipping: MY_RESOURCE_ID not set")
            return
        
        print(f"\n🔄 Updating My Service: {self.resource_id}")
        
        # Your update logic using Azure SDK, CLI, or REST API
        for ip in added:
            print(f"  ✓ Adding: {ip}")
        
        for ip in removed:
            print(f"  ✗ Removing: {ip}")
        
        print(f"✅ My Service updated successfully")
```

### Step 2: Create a Main Script

```python
from azure_service_updater_framework import AzureServiceTagsFetcher

def main():
    print("🚀 My Custom Service Updater")
    
    # Fetch service tags
    fetcher = AzureServiceTagsFetcher(["MyServiceTag"])
    prefixes = fetcher.extract_ipv4_prefixes()
    
    # Update resource
    updater = MyCustomUpdater()
    added, removed = updater.get_delta(prefixes)
    updater.update_resource(prefixes, added, removed)
    updater.print_summary(prefixes, added, removed)

if __name__ == "__main__":
    main()
```

### Step 3: Run Your Script

```bash
export MY_RESOURCE_ID="my-resource-123"
python my_custom_updater.py
```

## Advanced: Update Multiple Services at Once

```python
from azure_service_updater_framework import AzureServiceTagsFetcher
from update_azure_sql import AzureSQLUpdater
from update_azure_storage import AzureStorageUpdater

def main():
    print("🚀 Multi-Service Updater")
    
    # SQL Server
    print("\n1️⃣  Updating SQL Server...")
    fetcher_sql = AzureServiceTagsFetcher(["AzureSQL"])
    prefixes_sql = fetcher_sql.extract_ipv4_prefixes()
    updater_sql = AzureSQLUpdater()
    added_sql, removed_sql = updater_sql.get_delta(prefixes_sql)
    updater_sql.update_resource(prefixes_sql, added_sql, removed_sql)
    
    # Storage Account
    print("\n2️⃣  Updating Storage Account...")
    fetcher_storage = AzureServiceTagsFetcher(["Storage"])
    prefixes_storage = fetcher_storage.extract_ipv4_prefixes()
    updater_storage = AzureStorageUpdater()
    added_storage, removed_storage = updater_storage.get_delta(prefixes_storage)
    updater_storage.update_resource(prefixes_storage, added_storage, removed_storage)
    
    print("\n✅ All services updated!")

if __name__ == "__main__":
    main()
```

## Common Pattern: Using Azure CLI

All update functions follow this pattern with Azure CLI:

```bash
# Add rule
az [resource] [operation] add \
  --resource-group "rg-name" \
  --name "resource-name" \
  --[setting-name] value

# Remove rule
az [resource] [operation] remove \
  --resource-group "rg-name" \
  --name "resource-name" \
  --[setting-name] value
```

## Common Pattern: Using Azure SDK (Python)

```python
from azure.identity import DefaultAzureCredential
from azure.mgmt.sql import SqlManagementClient

def update_with_sdk(prefixes):
    credential = DefaultAzureCredential()
    client = SqlManagementClient(credential, subscription_id)
    
    # Use client methods to update resources
    for ip in prefixes:
        client.firewall_rules.create_or_update(...)
```

## Filtering Service Tags by Region

Service Tags include both global and region-specific entries:

```python
# Fetch global + all regions
fetcher = AzureServiceTagsFetcher(["AzureSQL"])
all_ips = fetcher.extract_ipv4_prefixes()  # ~120 entries

# Manually filter for specific region
# Example: PowerBI.WestEurope for West Europe only
fetcher = AzureServiceTagsFetcher(["PowerBI.WestEurope", "PowerBI.EastUS"])
regional_ips = fetcher.extract_ipv4_prefixes()
```

## Scheduling with Azure Automation

Each script can run on a schedule via Azure Automation:

```powershell
# Create a runbook that calls your Python script
./update_azure_sql.py
./update_azure_storage.py
./update_azure_cosmosdb.py
```

See [AZURE_AUTOMATION_SETUP.md](./AZURE_AUTOMATION_SETUP.md) for detailed instructions.

## Troubleshooting

### Service Tags Not Found
```
RuntimeError: Could not find ServiceTags_Public JSON filename
```
**Solution:** Check if the Microsoft download page URL has changed or your internet connection is blocked.

### Authentication Failed
```
Error: Requested registry access is not allowed
```
**Solution:** Ensure you're logged in to Azure: `az login`

### Service Tag Doesn't Exist
```
⚠️  Fetching 0 IPs
```
**Solution:** Verify the service tag name in [Azure Service Tags documentation](https://docs.microsoft.com/en-us/azure/virtual-network/service-tags-overview)

## Summary: Service Tag → Resource Update Flow

1. **Identify Service Tags** → Find the right service tag names
2. **Fetch + Extract IPs** → Use `AzureServiceTagsFetcher`
3. **Track Changes** → Use `get_delta()` for added/removed
4. **Update Resource** → Implement `AzureResourceUpdater` subclass
5. **Schedule** → Run on Azure Automation or local scheduler

## More Examples

- Update **Azure Front Door**: Filter CDN IPs
- Update **API Management**: Add backend IPs
- Update **WAF (Web Application Firewall)**: Add service IPs
- Update **Network Security Groups (NSGs)**: Add security rules
- Update **Private Link endpoints**: Limit access to specific services

Start with one of the provided scripts and adapt as needed!
