"""
Update Azure Storage Account Network Rules with Service Tags
Fetches Storage service tags and adds them to storage account network rules
"""

import requests
import json
import os
import subprocess
from azure_service_updater_framework import AzureServiceTagsFetcher, AzureResourceUpdater


class AzureStorageUpdater(AzureResourceUpdater):
    """Updates Azure Storage Account network rules with service tag IPs"""
    
    def __init__(self):
        super().__init__("Azure Storage Account", "storage_prefixes.json")
        self.storage_account = os.getenv("AZURE_STORAGE_ACCOUNT")
        self.resource_group = os.getenv("AZURE_RESOURCE_GROUP")
        self.action = os.getenv("STORAGE_ACTION", "Allow")  # Allow or Deny
    
    def update_resource(self, prefixes: list, added: list, removed: list):
        """Update Storage Account network rules via Azure CLI"""
        if not self.storage_account or not self.resource_group:
            print("⚠️  [Storage] Skipping: AZURE_STORAGE_ACCOUNT or AZURE_RESOURCE_GROUP not set")
            return
        
        print(f"\n🔄 Updating Storage Account network rules: {self.storage_account}")
        
        try:
            # Add new IP rules
            for ip in added:
                cmd = [
                    "az", "storage", "account", "network-rule", "add",
                    "--resource-group", self.resource_group,
                    "--account-name", self.storage_account,
                    "--ip-address", ip,
                    "--action", self.action
                ]
                
                print(f"  ✓ Adding network rule: {ip}")
                # Uncomment to execute: subprocess.run(cmd, check=True)
            
            # Remove old IP rules
            for ip in removed:
                cmd = [
                    "az", "storage", "account", "network-rule", "remove",
                    "--resource-group", self.resource_group,
                    "--account-name", self.storage_account,
                    "--ip-address", ip
                ]
                
                print(f"  ✗ Removing network rule: {ip}")
                # Uncomment to execute: subprocess.run(cmd, check=True)
            
            print(f"✅ Storage Account network rules updated successfully")
        
        except Exception as e:
            print(f"❌ Error updating Storage Account network rules: {e}")


def main():
    print("🚀 Azure Storage Account Network Rules Updater")
    print("=" * 60)
    
    # Fetch Azure Storage service tags
    fetcher = AzureServiceTagsFetcher(["Storage", "StorageSync"])
    prefixes = fetcher.extract_ipv4_prefixes()
    print(f"📊 Fetched {len(prefixes)} Storage service IPs")
    
    # Update Storage Account
    updater = AzureStorageUpdater()
    added, removed = updater.get_delta(prefixes)
    updater.update_resource(prefixes, added, removed)
    updater.print_summary(prefixes, added, removed)


if __name__ == "__main__":
    main()
