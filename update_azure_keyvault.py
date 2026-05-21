"""
Update Azure Key Vault IP Firewall with Service Tags
Allows Logic Apps and other Azure services to access Key Vault based on Service Tags
"""

import requests
import json
import os
from azure.identity import DefaultAzureCredential
from azure.keyvault.administration import KeyVaultBackupClient
from azure_service_updater_framework import AzureServiceTagsFetcher, AzureResourceUpdater


class AzureKeyVaultUpdater(AzureResourceUpdater):
    """Updates Azure Key Vault IP firewall rules with service tag IPs"""
    
    def __init__(self):
        super().__init__("Azure Key Vault", "keyvault_prefixes.json")
        self.resource_group = os.getenv("AZURE_RESOURCE_GROUP")
        self.vault_name = os.getenv("AZURE_KEYVAULT_NAME")
        self.subscription_id = os.getenv("AZURE_SUBSCRIPTION_ID")
        self.default_action = os.getenv("KEYVAULT_DEFAULT_ACTION", "Deny")  # Deny or Allow
    
    def update_resource(self, prefixes: list, added: list, removed: list):
        """Update Key Vault IP firewall via Azure CLI or REST API"""
        if not self.resource_group or not self.vault_name:
            print("⚠️  [Key Vault] Skipping: AZURE_RESOURCE_GROUP or AZURE_KEYVAULT_NAME not set")
            return
        
        print(f"\n🔄 Updating Key Vault IP firewall: {self.vault_name}")
        
        try:
            # Get access token for REST API
            credential = DefaultAzureCredential()
            token = credential.get_token("https://management.azure.com/.default").token
            
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            }
            
            # Key Vault Management API endpoint
            resource_url = (
                f"https://management.azure.com/subscriptions/{self.subscription_id}/"
                f"resourceGroups/{self.resource_group}/"
                f"providers/Microsoft.KeyVault/vaults/{self.vault_name}"
                f"?api-version=2023-07-01"
            )
            
            # Prepare IP rules for firewall
            ip_rules = [{"value": ip} for ip in prefixes]
            
            # Get current vault configuration
            get_resp = requests.get(resource_url, headers=headers)
            get_resp.raise_for_status()
            vault_config = get_resp.json()
            
            # Update firewall settings
            vault_config["properties"]["networkAcls"] = {
                "defaultAction": self.default_action,  # Deny all by default, then whitelist
                "bypass": "AzureServices",              # Always allow Azure services
                "ipRules": ip_rules
            }
            
            # Apply updates
            update_resp = requests.put(resource_url, headers=headers, json=vault_config)
            update_resp.raise_for_status()
            
            print(f"  ✓ Default action: {self.default_action}")
            print(f"  ✓ Bypass: AzureServices (allows Azure infrastructure)")
            print(f"  ✓ IP Rules: {len(prefixes)} allowed IPs")
            print(f"  ✓ Added {len(added)} new IP ranges")
            print(f"  ✓ Removed {len(removed)} old IP ranges")
            print(f"✅ Key Vault IP firewall updated successfully")
        
        except Exception as e:
            print(f"❌ Error updating Key Vault firewall: {e}")


def main():
    print("🚀 Azure Key Vault IP Firewall Updater")
    print("=" * 60)
    
    # Fetch service tags for Logic Apps and integration services
    # These are the services that commonly access Key Vault
    service_tags = [
        "LogicApps",              # Logic Apps service
        "AppService",             # App Services calling Key Vault
        "AzureCloud",             # All Azure services (broader, use carefully)
        "AzureResourceManager",   # ARM API calls to KV
    ]
    
    fetcher = AzureServiceTagsFetcher(service_tags)
    prefixes = fetcher.extract_ipv4_prefixes()
    print(f"📊 Fetched {len(prefixes)} service IPs for Key Vault access")
    
    # Update Key Vault
    updater = AzureKeyVaultUpdater()
    added, removed = updater.get_delta(prefixes)
    updater.update_resource(prefixes, added, removed)
    updater.print_summary(prefixes, added, removed)


if __name__ == "__main__":
    main()
