"""
Generic Framework for Updating Azure Resources with Service Tags
This script provides a reusable template for fetching Azure Service Tags
and updating various Azure resources (SQL, Storage, Cosmos DB, etc.)
"""

import requests
import json
import os
from abc import ABC, abstractmethod

class AzureServiceTagsFetcher:
    """Fetches and extracts IPs from Azure Public Service Tags"""
    
    def __init__(self, service_tags: list):
        """
        Args:
            service_tags: List of service tag names (e.g., ["PowerBI", "AzureSQL"])
        """
        self.service_tags = service_tags
        self.download_page_url = "https://www.microsoft.com/en-us/download/details.aspx?id=56519"
        self.base_url = "https://download.microsoft.com/download/7/1/D/71D86715-5596-4529-9B13-DA13A5DE5B63"
    
    def fetch_service_tags_json(self):
        """Download the latest Service Tags JSON file"""
        resp = requests.get(self.download_page_url)
        resp.raise_for_status()
        page_text = resp.text
        
        start_idx = page_text.find("ServiceTags_Public_")
        if start_idx == -1:
            raise RuntimeError("Could not find ServiceTags_Public JSON filename on the download page.")
        
        end_idx = page_text.find(".json", start_idx)
        if end_idx == -1:
            raise RuntimeError("JSON filename parsing failed.")
        
        json_filename = page_text[start_idx:end_idx + len(".json")].strip()
        json_url = f"{self.base_url}/{json_filename}"
        
        print(f"📥 Fetching Service Tags JSON: {json_filename}")
        json_resp = requests.get(json_url)
        json_resp.raise_for_status()
        return json_resp.json()
    
    def extract_ipv4_prefixes(self, include_ipv6=False):
        """Extract IPv4 (or IPv6) prefixes for configured service tags"""
        data = self.fetch_service_tags_json()
        prefixes = []
        
        for entry in data.get("values", []):
            tag_name = entry.get("name", "")
            # Match: exact name or region-specific (e.g., "PowerBI" or "PowerBI.WestEurope")
            if any(tag_name == tag or tag_name.startswith(f"{tag}.") for tag in self.service_tags):
                for prefix in entry.get("properties", {}).get("addressPrefixes", []):
                    # Filter by IP version
                    if not include_ipv6 and ':' in prefix:
                        continue
                    if include_ipv6 and ':' not in prefix:
                        continue
                    prefixes.append(prefix)
        
        prefixes = sorted(set(prefixes))
        return prefixes


class AzureResourceUpdater(ABC):
    """Base class for updating Azure resources with IP lists"""
    
    def __init__(self, service_name: str, snapshot_file: str):
        self.service_name = service_name
        self.snapshot_file = snapshot_file
    
    @abstractmethod
    def update_resource(self, prefixes: list, added: list, removed: list):
        """Update the Azure resource with new prefixes. Implement in subclasses."""
        pass
    
    def get_delta(self, new_prefixes: list):
        """Compare with previous snapshot and return (added, removed)"""
        old_prefixes = []
        if os.path.exists(self.snapshot_file):
            try:
                with open(self.snapshot_file, 'r') as f:
                    old_prefixes = json.load(f)
            except json.JSONDecodeError:
                old_prefixes = []
        
        old_set = set(old_prefixes)
        new_set = set(new_prefixes)
        added = sorted(new_set - old_set)
        removed = sorted(old_set - new_set)
        
        # Save current list for next run
        with open(self.snapshot_file, 'w') as f:
            json.dump(new_prefixes, f, indent=2)
        
        return added, removed
    
    def print_summary(self, prefixes: list, added: list, removed: list):
        """Print summary of changes"""
        print(f"\n{'='*60}")
        print(f"📊 {self.service_name} IP Update Summary")
        print(f"{'='*60}")
        print(f"✓ Total IPv4 prefixes: {len(prefixes)}")
        print(f"➕ New prefixes: {len(added)}")
        for ip in added[:5]:  # Show first 5
            print(f"   + {ip}")
        if len(added) > 5:
            print(f"   ... and {len(added) - 5} more")
        
        print(f"➖ Removed prefixes: {len(removed)}")
        for ip in removed[:5]:  # Show first 5
            print(f"   - {ip}")
        if len(removed) > 5:
            print(f"   ... and {len(removed) - 5} more")
        print(f"{'='*60}\n")


# Example: Azure SQL Server Firewall Rules Updater
class AzureSQLUpdater(AzureResourceUpdater):
    """Updates Azure SQL Server firewall rules with service tag IPs"""
    
    def __init__(self):
        super().__init__("Azure SQL Server", "sql_prefixes.json")
        self.resource_group = os.getenv("AZURE_RESOURCE_GROUP")
        self.server_name = os.getenv("AZURE_SQL_SERVER_NAME")
    
    def update_resource(self, prefixes: list, added: list, removed: list):
        if not self.resource_group or not self.server_name:
            print("⚠️  [SQL] Skipping: AZURE_RESOURCE_GROUP or AZURE_SQL_SERVER_NAME not set")
            return
        
        print(f"\n🔄 Updating Azure SQL Server firewall rules: {self.server_name}")
        # Implementation would use Azure SDK or CLI
        # Example: az sql server firewall-rule create --resource-group ...
        pass


# Example: Azure Storage Account Network Rules Updater
class AzureStorageUpdater(AzureResourceUpdater):
    """Updates Azure Storage Account network rules with service tag IPs"""
    
    def __init__(self):
        super().__init__("Azure Storage Account", "storage_prefixes.json")
        self.storage_account = os.getenv("AZURE_STORAGE_ACCOUNT")
        self.resource_group = os.getenv("AZURE_RESOURCE_GROUP")
    
    def update_resource(self, prefixes: list, added: list, removed: list):
        if not self.storage_account or not self.resource_group:
            print("⚠️  [Storage] Skipping: AZURE_STORAGE_ACCOUNT or AZURE_RESOURCE_GROUP not set")
            return
        
        print(f"\n🔄 Updating Azure Storage Account network rules: {self.storage_account}")
        # Implementation would use Azure SDK or CLI
        pass


# Example: Azure Cosmos DB IP Firewall Updater
class AzureCosmosDBUpdater(AzureResourceUpdater):
    """Updates Azure Cosmos DB IP firewall rules with service tag IPs"""
    
    def __init__(self):
        super().__init__("Azure Cosmos DB", "cosmosdb_prefixes.json")
        self.account_name = os.getenv("COSMOS_ACCOUNT_NAME")
        self.resource_group = os.getenv("AZURE_RESOURCE_GROUP")
    
    def update_resource(self, prefixes: list, added: list, removed: list):
        if not self.account_name or not self.resource_group:
            print("⚠️  [Cosmos] Skipping: COSMOS_ACCOUNT_NAME or AZURE_RESOURCE_GROUP not set")
            return
        
        print(f"\n🔄 Updating Cosmos DB IP firewall: {self.account_name}")
        # Implementation would use Azure SDK or CLI
        pass


# Example: Azure App Service Access Restrictions Updater
class AzureAppServiceUpdater(AzureResourceUpdater):
    """Updates Azure App Service access restrictions with service tag IPs"""
    
    def __init__(self):
        super().__init__("Azure App Service", "appservice_prefixes.json")
        self.resource_group = os.getenv("AZURE_RESOURCE_GROUP")
        self.app_name = os.getenv("AZURE_APP_SERVICE_NAME")
    
    def update_resource(self, prefixes: list, added: list, removed: list):
        if not self.resource_group or not self.app_name:
            print("⚠️  [App Service] Skipping: AZURE_RESOURCE_GROUP or AZURE_APP_SERVICE_NAME not set")
            return
        
        print(f"\n🔄 Updating App Service access restrictions: {self.app_name}")
        # Implementation would use Azure SDK or CLI
        pass


if __name__ == "__main__":
    """
    Usage Example:
    
    # 1. Define service tags to fetch
    service_tags = ["AzureSQL", "Storage"]
    fetcher = AzureServiceTagsFetcher(service_tags)
    
    # 2. Extract IPs
    prefixes = fetcher.extract_ipv4_prefixes()
    
    # 3. Update your resource
    updater = AzureSQLUpdater()
    added, removed = updater.get_delta(prefixes)
    updater.update_resource(prefixes, added, removed)
    updater.print_summary(prefixes, added, removed)
    """
    print("✓ Framework loaded. Use in your own scripts.")
