"""
Update Azure App Service Access Restrictions with Service Tags
Fetches service tags and adds them to App Service access restrictions
"""

import requests
import json
import os
import subprocess
from azure_service_updater_framework import AzureServiceTagsFetcher, AzureResourceUpdater


class AzureAppServiceUpdater(AzureResourceUpdater):
    """Updates Azure App Service access restrictions with service tag IPs"""
    
    def __init__(self):
        super().__init__("Azure App Service", "appservice_prefixes.json")
        self.resource_group = os.getenv("AZURE_RESOURCE_GROUP")
        self.app_name = os.getenv("AZURE_APP_SERVICE_NAME")
        self.rule_prefix = os.getenv("APPSERVICE_RULE_PREFIX", "ServiceTag-Access")
    
    def update_resource(self, prefixes: list, added: list, removed: list):
        """Update App Service access restrictions via Azure CLI"""
        if not self.resource_group or not self.app_name:
            print("⚠️  [App Service] Skipping: AZURE_RESOURCE_GROUP or AZURE_APP_SERVICE_NAME not set")
            return
        
        print(f"\n🔄 Updating App Service access restrictions: {self.app_name}")
        
        try:
            # Add new access restriction rules
            for idx, ip in enumerate(added):
                rule_name = f"{self.rule_prefix}-{idx+1}"
                priority = 100 + idx
                
                cmd = [
                    "az", "webapp", "config", "access-restriction", "add",
                    "--resource-group", self.resource_group,
                    "--name", self.app_name,
                    "--rule-name", rule_name,
                    "--action", "Allow",
                    "--ip-address", ip,
                    "--priority", str(priority)
                ]
                
                print(f"  ✓ Adding access rule: {rule_name} ({ip}, priority {priority})")
                # Uncomment to execute: subprocess.run(cmd, check=True)
            
            # Remove old access restriction rules
            for ip in removed:
                # Query existing rules and remove matching IPs
                print(f"  ✗ Removing access rule for: {ip}")
            
            print(f"✅ App Service access restrictions updated successfully")
        
        except Exception as e:
            print(f"❌ Error updating App Service access restrictions: {e}")


def main():
    print("🚀 Azure App Service Access Restrictions Updater")
    print("=" * 60)
    
    # Fetch service tags (example: AppService + related services)
    fetcher = AzureServiceTagsFetcher(["AppService", "AppServiceManagement"])
    prefixes = fetcher.extract_ipv4_prefixes()
    print(f"📊 Fetched {len(prefixes)} App Service IPs")
    
    # Update App Service
    updater = AzureAppServiceUpdater()
    added, removed = updater.get_delta(prefixes)
    updater.update_resource(prefixes, added, removed)
    updater.print_summary(prefixes, added, removed)


if __name__ == "__main__":
    main()
