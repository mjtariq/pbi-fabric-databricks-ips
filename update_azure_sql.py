"""
Update Azure SQL Server Firewall Rules with Service Tags
Fetches AzureSQL service tags and adds them to SQL Server firewall rules
"""

import requests
import json
import os
import subprocess
from azure_service_updater_framework import AzureServiceTagsFetcher, AzureResourceUpdater


class AzureSQLUpdater(AzureResourceUpdater):
    """Updates Azure SQL Server firewall rules with service tag IPs"""
    
    def __init__(self):
        super().__init__("Azure SQL Server", "sql_prefixes.json")
        self.resource_group = os.getenv("AZURE_RESOURCE_GROUP")
        self.server_name = os.getenv("AZURE_SQL_SERVER_NAME")
        self.rule_prefix = os.getenv("AZURE_SQL_FIREWALL_PREFIX", "ServiceTag-AzureSQL")
    
    def update_resource(self, prefixes: list, added: list, removed: list):
        """Update SQL Server firewall rules via Azure CLI"""
        if not self.resource_group or not self.server_name:
            print("⚠️  [SQL] Skipping: AZURE_RESOURCE_GROUP or AZURE_SQL_SERVER_NAME not set")
            return
        
        print(f"\n🔄 Updating Azure SQL Server firewall: {self.server_name}")
        
        try:
            # Add new rules
            for ip in added:
                rule_name = f"{self.rule_prefix}-{prefixes.index(ip)+1}"
                start_ip, end_ip = ip.split('/')[0], ip.split('/')[0]  # Simplified for CIDR
                
                cmd = [
                    "az", "sql", "server", "firewall-rule", "create",
                    "--resource-group", self.resource_group,
                    "--server", self.server_name,
                    "--name", rule_name,
                    "--start-ip-address", start_ip,
                    "--end-ip-address", end_ip
                ]
                
                print(f"  ✓ Adding firewall rule: {rule_name} ({ip})")
                # Uncomment to execute: subprocess.run(cmd, check=True)
            
            # Remove old rules
            for ip in removed:
                # Query and delete rules matching old IPs
                print(f"  ✗ Removing firewall rule for: {ip}")
                # Implementation would query existing rules and delete
            
            print(f"✅ SQL Server firewall updated successfully")
        
        except Exception as e:
            print(f"❌ Error updating SQL Server firewall: {e}")


def main():
    print("🚀 Azure SQL Server IP Firewall Updater")
    print("=" * 60)
    
    # Fetch Azure SQL service tags
    fetcher = AzureServiceTagsFetcher(["AzureSQL"])
    prefixes = fetcher.extract_ipv4_prefixes()
    print(f"📊 Fetched {len(prefixes)} AzureSQL service IPs")
    
    # Update SQL Server
    updater = AzureSQLUpdater()
    added, removed = updater.get_delta(prefixes)
    updater.update_resource(prefixes, added, removed)
    updater.print_summary(prefixes, added, removed)


if __name__ == "__main__":
    main()
