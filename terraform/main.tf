# Azure Visitor Monitor - Infrastructure as Code (Terraform)
# ===========================================================
# This Terraform configuration deploys the visitor monitoring application to Azure
# It creates all necessary cloud resources including container registry, app service, and monitoring

# Terraform Configuration Block
# Specifies required Terraform and provider versions for consistency across deployments
terraform {
  required_version = ">= 1.0"  # Minimum Terraform version required
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"  # Official Azure provider
      version = "~> 3.0"              # Use version 3.x (allows minor updates but not major)
    }
  }
}

# Azure Provider Configuration
# Authenticates with Azure and configures default behaviors
provider "azurerm" {
  features {}  # Required block for provider configuration
}

# Input Variables
# These allow customization of the deployment without changing the main code

# Azure region where resources will be created
variable "location" {
  description = "Azure region"
  type        = string
  default     = "East US"
}

# Environment name (e.g., production, staging, development)
# Used in resource naming to distinguish between environments
variable "environment" {
  description = "Environment name"
  type        = string
  default     = "production"
}

# Application name used in resource naming
variable "app_name" {
  description = "Application name"
  type        = string
  default     = "visitor-monitor"
}

# Resource Group
# Logical container for all Azure resources in this deployment
resource "azurerm_resource_group" "main" {
  name     = "rg-${var.app_name}-${var.environment}"  # Naming convention: rg-visitor-monitor-production
  location = var.location

  # Tags for resource organization, cost tracking, and management
  tags = {
    Environment = var.environment
    ManagedBy   = "Terraform"      # Indicates this resource is managed by IaC
    Application = var.app_name
  }
}

# Azure Container Registry (ACR)
# Private Docker container registry for storing application container images
resource "azurerm_container_registry" "acr" {
  name                = "acr${replace(var.app_name, "-", "")}${var.environment}"  # ACR names can't have hyphens
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku                 = "Basic"         # Pricing tier (Basic, Standard, or Premium)
  admin_enabled       = true            # Enable admin user for simple authentication

  tags = {
    Environment = var.environment
    ManagedBy   = "Terraform"
  }
}

# App Service Plan
# Defines the compute resources (CPU, memory) for the web application
resource "azurerm_service_plan" "main" {
  name                = "asp-${var.app_name}-${var.environment}"  # Naming convention: asp-visitor-monitor-production
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  os_type             = "Linux"         # Linux is required for Docker containers
  sku_name            = "B1"            # Basic tier, 1 core, 1.75 GB RAM (cost-effective for small apps)

  tags = {
    Environment = var.environment
    ManagedBy   = "Terraform"
  }
}

# Linux Web App (Container)
# The actual web application running the Docker container
resource "azurerm_linux_web_app" "main" {
  name                = "app-${var.app_name}-${var.environment}"  # Must be globally unique across Azure
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  service_plan_id     = azurerm_service_plan.main.id  # Links to the service plan defined above

  # Site Configuration
  site_config {
    always_on = true  # Keeps the app loaded (prevents cold starts, not available on Free tier)
    
    # Docker container configuration
    application_stack {
      docker_image_name   = "visitor-monitor:latest"  # Name and tag of the container image
      docker_registry_url = "https://${azurerm_container_registry.acr.login_server}"  # ACR URL
    }

    # Health check endpoint - Azure will ping this to verify app health
    health_check_path = "/health"
  }

  # Application Settings (Environment Variables)
  # These are injected into the container at runtime
  app_settings = {
    "WEBSITES_ENABLE_APP_SERVICE_STORAGE" = "false"  # Use container filesystem instead of Azure Storage
    "DOCKER_REGISTRY_SERVER_URL"          = "https://${azurerm_container_registry.acr.login_server}"
    "DOCKER_REGISTRY_SERVER_USERNAME"     = azurerm_container_registry.acr.admin_username  # ACR credentials
    "DOCKER_REGISTRY_SERVER_PASSWORD"     = azurerm_container_registry.acr.admin_password
    "PORT"                                = "5000"  # Port the Flask app listens on
  }

  # Logging Configuration
  # Captures application logs, errors, and HTTP requests for troubleshooting
  # Logging Configuration
  # Captures application logs, errors, and HTTP requests for troubleshooting
  logs {
    detailed_error_messages = true  # Include detailed error information in logs
    failed_request_tracing  = true  # Enable tracing for failed HTTP requests

    # HTTP request logging configuration
    http_logs {
      file_system {
        retention_in_days = 7   # Keep logs for 7 days before automatic deletion
        retention_in_mb   = 35  # Maximum 35 MB of log storage
      }
    }
  }

  tags = {
    Environment = var.environment
    ManagedBy   = "Terraform"
  }
}

# Application Insights
# Azure's application performance monitoring service
# Provides telemetry, analytics, and diagnostics for the web application
resource "azurerm_application_insights" "main" {
  name                = "appi-${var.app_name}-${var.environment}"  # Naming convention for App Insights
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  application_type    = "web"  # Type of application being monitored (web, mobile, etc.)

  # Benefits of Application Insights:
  # - Request/response time tracking
  # - Failure rate monitoring
  # - Dependency tracking (database, external APIs)
  # - Custom event tracking
  # - Live metrics stream
  # - Performance profiling

  tags = {
    Environment = var.environment
    ManagedBy   = "Terraform"
  }
}

# Terraform Outputs
# These values are displayed after deployment and can be used by other scripts/tools

# Output: Web application URL
# This is the public URL where the application can be accessed
output "web_app_url" {
  value       = "https://${azurerm_linux_web_app.main.default_hostname}"
  description = "The URL of the web application"
}

# Output: Azure Container Registry login server
# Used for pushing Docker images to the registry
output "acr_login_server" {
  value       = azurerm_container_registry.acr.login_server
  description = "The login server URL for the Azure Container Registry"
}

# Output: Application Insights instrumentation key
# Used to send telemetry data from the application to Application Insights
output "app_insights_instrumentation_key" {
  value       = azurerm_application_insights.main.instrumentation_key
  description = "Application Insights instrumentation key"
  sensitive   = true  # Marked as sensitive - won't be displayed in console output
}

# Output: Resource group name
# Useful for management scripts and Azure CLI commands
output "resource_group_name" {
  value       = azurerm_resource_group.main.name
  description = "The name of the resource group"
}
