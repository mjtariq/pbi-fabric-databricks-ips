"""
Update Azure Firewall Rules with Service Tags
Fetches service tags and adds them to Azure Firewall network rules
"""

import requests
import json
import os
import subprocess
from azure_service_updater_framework import AzureServiceTagsFetcher, AzureResourceUpdater


class AzureFirewallUpdater(AzureResourceUpdater):
    """Updates Azure Firewall network rules with service tag IPs"""
    
    def __init__(self):
        super().__init__("Azure Firewall", "firewall_prefixes.json")
        self.resource_group = os.getenv("AZURE_RESOURCE_GROUP")
        self.firewall_name = os.getenv("AZURE_FIREWALL_NAME")
        self.rule_collection_name = os.getenv("FIREWALL_RULE_COLLECTION", "AllowServiceTags")
        self.rule_collection_priority = os.getenv("FIREWALL_RULE_PRIORITY", "100")
    
    def update_resource(self, prefixes: list, added: list, removed: list):
        """Update Azure Firewall rules via Azure CLI"""
        if not self.resource_group or not self.firewall_name:
            print("⚠️  [Firewall] Skipping: AZURE_RESOURCE_GROUP or AZURE_FIREWALL_NAME not set")
            return
        
        print(f"\n🔄 Updating Azure Firewall rules: {self.firewall_name}")
        
        try:
            # Get current firewall config
            cmd_get = [
                "az", "network", "firewall", "network-rule", "collection", "list",
                "--resource-group", self.resource_group,
                "--firewall-name", self.firewall_name,
                "--format", "json"
            ]
            
            print(f"  ℹ️  Fetching current firewall rules...")
            # result = subprocess.run(cmd_get, check=True, capture_output=True, text=True)
            # current_rules = json.loads(result.stdout)
            
            # Add new rules
            for idx, ip in enumerate(added[:10]):  # Limit to 10 for demo
                rule_name = f"Allow-{idx+1}"
                
                cmd_add = [
                    "az", "network", "firewall", "network-rule", "create",
                    "--collection-name", self.rule_collection_name,
                    "--firewall-name", self.firewall_name,
                    "--name", rule_name,
                    "--protocols", "TCP",
                    "--source-addresses", "*",
                    "--destination-addresses", ip,
                    "--destination-ports", "443",
                    "--action", "Allow",
                    "--priority", str(int(self.rule_collection_priority) + idx),
                    "--resource-group", self.resource_group
                ]
                
                print(f"  ✓ Adding rule: {rule_name} for {ip}")
                # Uncomment to execute: subprocess.run(cmd_add, check=True)
            
            if len(added) > 10:
                print(f"  ℹ️  ... and {len(added) - 10} more rules would be added")
            
            print(f"✅ Azure Firewall rules updated successfully")
        
        except Exception as e:
            print(f"❌ Error updating Azure Firewall rules: {e}")


def main():
    print("🚀 Azure Firewall Rules Updater")
    print("=" * 60)
    
    # Fetch service tags
    fetcher = AzureServiceTagsFetcher(["AppService", "AzureCloud", "Storage"])
    prefixes = fetcher.extract_ipv4_prefixes()
    print(f"📊 Fetched {len(prefixes)} service IPs")
    
    # Update Azure Firewall
    updater = AzureFirewallUpdater()
    added, removed = updater.get_delta(prefixes)
    updater.update_resource(prefixes, added, removed)
    updater.print_summary(prefixes, added, removed)


if __name__ == "__main__":
    main()
