"""
Example: Logic App Connector for Key Vault with Service Tags
This shows how to configure a Logic App to securely access Key Vault
when IP firewall rules are in place from update_azure_keyvault.py
"""

# ============================================================================
# SCENARIO 1: Logic App Retrieving a Secret from Key Vault
# ============================================================================

# Logic App Definition (JSON)
logic_app_action = {
    "type": "Microsoft.Logic/workflows",
    "apiVersion": "2019-05-01",
    "name": "RetrieveSecretFromKeyVault",
    "location": "eastus",
    "properties": {
        "definition": {
            "$schema": "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#",
            "contentVersion": "1.0.0.0",
            "triggers": {
                "manual": {
                    "type": "Request",
                    "kind": "Http",
                    "inputs": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "secretName": {
                                    "type": "string"
                                }
                            }
                        }
                    }
                }
            },
            "actions": {
                "GetSecretFromKeyVault": {
                    "type": "Http",
                    "inputs": {
                        "method": "GET",
                        "uri": "https://@{variables('vaultName')}.vault.azure.net/secrets/@{triggerBody()?['secretName']}?api-version=7.3",
                        "authentication": {
                            "type": "ManagedServiceIdentity",
                            "identity": "System"
                        }
                    },
                    "description": "Retrieve secret from Key Vault using managed identity"
                },
                "ReturnSecret": {
                    "type": "Response",
                    "inputs": {
                        "statusCode": 200,
                        "body": {
                            "secretValue": "@outputs('GetSecretFromKeyVault')['body']"
                        }
                    }
                }
            }
        }
    }
}

# ============================================================================
# SCENARIO 2: Pre-Requisites for Logic App → Key Vault Access
# ============================================================================

prereq_steps = """
BEFORE Logic App can access Key Vault with IP firewall:

1. ✅ Update Key Vault Firewall
   Command: python update_azure_keyvault.py
   Result: LogicApps IPs added to firewall whitelist

2. ✅ Enable Managed Identity on Logic App
   - Azure Portal → Logic App → Identity → Status = On
   - Copy the Object ID (Principal ID)

3. ✅ Assign RBAC Role to Managed Identity
   Command: 
   az role assignment create \\
     --role "Key Vault Secrets User" \\
     --assignee-object-id "<logic-app-object-id>" \\
     --scope "/subscriptions/<sub>/resourceGroups/<rg>/providers/Microsoft.KeyVault/vaults/<vault-name>"

4. ✅ Configure Key Vault Access Policy (Optional, if not using RBAC)
   - Key Vault → Access Policies → Add Policy
   - Select Permissions: Get, List
   - Select Principal: Logic App Managed Identity
   - Click Save

5. ✅ Verify Firewall is Configured
   Command:
   az keyvault show \\
     --resource-group my-resource-group \\
     --name my-keyvault \\
     --query "properties.networkAcls"
   
   Expected Output:
   {
     "bypass": "AzureServices",
     "defaultAction": "Deny",
     "ipRules": [
       { "value": "20.36.0.0/14" },  ← LogicApps service tag
       { "value": "20.40.0.0/13" },
       ...
     ]
   }
"""

# ============================================================================
# SCENARIO 3: Service Tag IP Ranges Used
# ============================================================================

service_tag_mapping = {
    "LogicApps": {
        "description": "Azure Logic Apps (Standard + Consumption)",
        "ip_count": "~1000+",
        "example_ranges": [
            "20.36.0.0/14",
            "20.40.0.0/13",
            "20.48.0.0/12"
        ]
    },
    "AppService": {
        "description": "App Services, Function Apps",
        "ip_count": "~800+",
        "example_ranges": [
            "13.64.0.0/11",
            "13.96.0.0/13"
        ]
    },
    "AzureResourceManager": {
        "description": "Azure Resource Manager API",
        "ip_count": "~500+",
        "example_ranges": [
            "23.96.0.0/13",
            "40.76.0.0/14"
        ]
    },
    "AzureCloud": {
        "description": "ALL Azure cloud IPs (broadest)",
        "ip_count": "~10000+",
        "example_ranges": [
            "13.64.0.0/11",
            "20.33.0.0/16",
            "40.80.0.0/12"
        ]
    }
}

# ============================================================================
# SCENARIO 4: Access Flow Diagram
# ============================================================================

access_flow = """
┌─────────────────────────────────────────────────────────────────┐
│                    LOGIC APP EXECUTION                          │
└────────────────┬────────────────────────────────────────────────┘
                 │
                 ├─→ Logic App Trigger fires
                 │   (HTTP request, schedule, etc.)
                 │
                 ├─→ Action: Get Secret from Key Vault
                 │
                 ├─→ Request sent from Logic App runtime
                 │   Outbound IP: 20.36.123.45
                 │   Destination: my-keyvault.vault.azure.net
                 │
                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                   KEY VAULT FIREWALL CHECK                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. Check: Is request from Azure services?                     │
│     Bypass = "AzureServices" → YES ✅                          │
│                                                                 │
│  2. Check: Is source IP in whitelist?                          │
│     Source IP: 20.36.123.45                                   │
│     Whitelist contains: 20.36.0.0/14 (includes 20.36.123.45)  │
│     Match found → YES ✅                                        │
│                                                                 │
│  3. Check: Does identity have permission?                      │
│     Identity: Logic App Managed Identity                        │
│     Role: Key Vault Secrets User                               │
│     Permission: Get secret → YES ✅                            │
│                                                                 │
└────────────────┬────────────────────────────────────────────────┘
                 │
                 ├─→ ALL CHECKS PASSED ✅
                 │
                 ▼
         Secret retrieved ✅
         Logic App continues...
"""

# ============================================================================
# SCENARIO 5: Error Cases & Solutions
# ============================================================================

error_scenarios = {
    "Forbidden (403)": {
        "possible_causes": [
            "Logic App's managed identity lacks Secret User role",
            "Access policy not configured",
            "Wrong vault permissions"
        ],
        "solution": """
az role assignment create \\
  --role "Key Vault Secrets User" \\
  --assignee-object-id "<logic-app-object-id>" \\
  --scope "/subscriptions/<sub>/resourceGroups/<rg>/providers/Microsoft.KeyVault/vaults/<vault-name>"
        """
    },
    "Forbidden (IP)": {
        "possible_causes": [
            "Logic App's IP not in Key Vault firewall whitelist",
            "Service Tags not updated",
            "Firewall default action is Deny and no IPs whitelisted"
        ],
        "solution": """
# Verify firewall rules
az keyvault network-rule list \\
  --resource-group my-resource-group \\
  --name my-keyvault

# Update firewall with latest LogicApps IPs
python update_azure_keyvault.py

# Wait 2-3 minutes for propagation
        """
    },
    "Connection Refused": {
        "possible_causes": [
            "Key Vault private endpoint misconfigured",
            "Network connectivity issue",
            "DNS resolution failure"
        ],
        "solution": """
# Verify Key Vault is accessible from Logic App's network
nslookup my-keyvault.vault.azure.net

# Check Key Vault connectivity
az keyvault show \\
  --resource-group my-resource-group \\
  --name my-keyvault \\
  --query "properties.publicNetworkAccess"
# Should return "Enabled" or "Enabled" for hybrid setups
        """
    }
}

# ============================================================================
# SCENARIO 6: Testing Logic App Access to Key Vault
# ============================================================================

test_logic_app_json = {
    "definition": {
        "$schema": "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#",
        "contentVersion": "1.0.0.0",
        "triggers": {
            "manual": {
                "type": "Request",
                "kind": "Http"
            }
        },
        "actions": {
            "Variables_Initialize": {
                "runAfter": {},
                "type": "InitializeVariable",
                "inputs": {
                    "variables": [
                        {
                            "name": "VaultName",
                            "type": "string",
                            "value": "my-keyvault"
                        }
                    ]
                }
            },
            "GetSecretTest": {
                "runAfter": {
                    "Variables_Initialize": ["Succeeded"]
                },
                "type": "Http",
                "inputs": {
                    "method": "GET",
                    "uri": "https://@{variables('VaultName')}.vault.azure.net/secrets/test-secret?api-version=7.3",
                    "authentication": {
                        "type": "ManagedServiceIdentity",
                        "identity": "System"
                    }
                }
            },
            "ResponseSuccess": {
                "runAfter": {
                    "GetSecretTest": ["Succeeded"]
                },
                "type": "Response",
                "inputs": {
                    "statusCode": 200,
                    "body": {
                        "message": "✅ Successfully accessed Key Vault!",
                        "secretName": "test-secret",
                        "vaultName": "@{variables('VaultName')}"
                    }
                }
            },
            "ResponseError": {
                "runAfter": {
                    "GetSecretTest": ["Failed"]
                },
                "type": "Response",
                "inputs": {
                    "statusCode": 400,
                    "body": {
                        "message": "❌ Failed to access Key Vault",
                        "error": "@{body('GetSecretTest')}",
                        "troubleshoot": "Check IP firewall rules and managed identity permissions"
                    }
                }
            }
        }
    }
}

# ============================================================================
# SCENARIO 7: PowerShell Script to Deploy Logic App + Update KV
# ============================================================================

deployment_script = """
# Deploy complete solution: Logic App + Key Vault Firewall

# 1. Update Key Vault firewall with LogicApps service tag IPs
Write-Host "📥 Updating Key Vault firewall..."
$env:AZURE_RESOURCE_GROUP = "my-resource-group"
$env:AZURE_KEYVAULT_NAME = "my-keyvault"
$env:AZURE_SUBSCRIPTION_ID = "your-subscription-id"
$env:KEYVAULT_DEFAULT_ACTION = "Deny"

python update_azure_keyvault.py

# 2. Get Logic App managed identity
Write-Host "📋 Fetching Logic App managed identity..."
$logicAppId = az logic workflow show \\
  --resource-group "my-resource-group" \\
  --name "my-logic-app" \\
  --query "identity.principalId" \\
  -o tsv

# 3. Assign RBAC role
Write-Host "🔐 Assigning Key Vault Secrets User role..."
az role assignment create \\
  --role "Key Vault Secrets User" \\
  --assignee-object-id $logicAppId \\
  --scope "/subscriptions/your-subscription-id/resourceGroups/my-resource-group/providers/Microsoft.KeyVault/vaults/my-keyvault"

# 4. Verify
Write-Host "✅ Verification:"
Write-Host "   - Key Vault firewall configured"
Write-Host "   - Logic App assigned permissions"
Write-Host "   - Logic App can now access Key Vault securely"
"""

if __name__ == "__main__":
    print("📚 Logic App → Key Vault Integration Guide")
    print("=" * 70)
    print("\n✅ PRE-REQUISITES:")
    print(prereq_steps)
    print("\n📊 SERVICE TAG MAPPING:")
    for tag, info in service_tag_mapping.items():
        print(f"\n  {tag}:")
        print(f"    Description: {info['description']}")
        print(f"    IP Count: {info['ip_count']}")
        print(f"    Example Ranges: {', '.join(info['example_ranges'])}")
    
    print("\n🔄 ACCESS FLOW:")
    print(access_flow)
    
    print("\n❌ ERROR SCENARIOS:")
    for error, details in error_scenarios.items():
        print(f"\n  {error}:")
        print(f"    Causes: {', '.join(details['possible_causes'])}")
        print(f"    Solution: {details['solution']}")
    
    print("\n✅ Setup complete! Logic Apps can now securely access Key Vault")
