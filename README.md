# Azure Visitor Monitor

A Flask-based web application that tracks and visualizes visitor analytics in real-time with Azure deployment support.

## Features

- **Real-time Visitor Tracking**: Automatically tracks every visitor with IP, user agent, and path information
- **Beautiful Dashboard**: Azure-themed monitoring dashboard with live statistics and charts
- **Analytics**: View total visitors, daily traffic, weekly trends, and unique visitors
- **Interactive Charts**: Hourly and daily traffic visualization using Chart.js
- **Top Pages**: See which endpoints are most popular
- **Health Monitoring**: Built-in health check endpoint for monitoring
- **Azure Ready**: Terraform configuration for Azure deployment
- **CI/CD Pipeline**: GitHub Actions workflow for automated testing and deployment

## Project Structure

\`\`\`
.
├── app.py                      # Flask application
├── templates/
│   ├── index.html             # Dashboard page
│   └── test.html              # Test traffic page
├── static/
│   ├── css/
│   │   └── styles.css         # Dashboard styles
│   └── js/
│       └── app.js             # Dashboard JavaScript
├── terraform/
│   ├── main.tf                # Azure infrastructure
│   └── variables.tf           # Terraform variables
├── .github/
│   └── workflows/
│       └── deploy.yml         # CI/CD pipeline
├── Dockerfile                  # Container configuration
├── requirements.txt            # Python dependencies
└── README.md                   # This file
\`\`\`

## Local Development

### Prerequisites

- Python 3.11+
- pip

### Installation

1. Clone the repository:
\`\`\`bash
git clone <your-repo-url>
cd visitor-monitor
\`\`\`

2. Install dependencies:
\`\`\`bash
pip install -r requirements.txt
\`\`\`

3. Run the application:
\`\`\`bash
python app.py
\`\`\`

4. Open your browser and navigate to `http://localhost:5000`

### Generate Test Traffic

Visit `http://localhost:5000/test` to generate some visitor data for testing.

## Docker Deployment

Build and run the Docker container:

\`\`\`bash
# Build the image
docker build -t visitor-monitor .

# Run the container
docker run -p 5000:5000 visitor-monitor
\`\`\`

## Azure Deployment

### Prerequisites

- Azure CLI installed
- Terraform installed
- Azure subscription

### Infrastructure Setup

1. Navigate to the terraform directory:
\`\`\`bash
cd terraform
\`\`\`

2. Initialize Terraform:
\`\`\`bash
terraform init
\`\`\`

3. Review the planned changes:
\`\`\`bash
terraform plan
\`\`\`

4. Apply the configuration:
\`\`\`bash
terraform apply
\`\`\`

This will create:
- Resource Group
- Azure Container Registry
- App Service Plan (Linux)
- Web App for Containers
- Application Insights

### CI/CD Setup

1. Create the following GitHub secrets:
   - `AZURE_CREDENTIALS`: Azure service principal credentials
   - `AZURE_CONTAINER_REGISTRY`: Your ACR login server
   - `ACR_USERNAME`: ACR admin username
   - `ACR_PASSWORD`: ACR admin password

2. Get Azure credentials:
\`\`\`bash
az ad sp create-for-rbac \
  --name "github-actions-visitor-monitor" \
  --role contributor \
  --scopes /subscriptions/{subscription-id}/resourceGroups/{resource-group} \
  --sdk-auth
\`\`\`

3. Push to the main branch to trigger deployment:
\`\`\`bash
git push origin main
\`\`\`

## API Endpoints

- `GET /` - Dashboard page
- `GET /api/stats` - JSON endpoint with visitor statistics
- `GET /health` - Health check endpoint
- `GET /test` - Test page for generating traffic

## Monitoring

### Application Insights

The application is integrated with Azure Application Insights for monitoring:
- Request tracking
- Performance metrics
- Failure monitoring
- Custom events

Access Application Insights from the Azure Portal to view detailed analytics.

### Database

Visitor data is stored in a SQLite database (`visitors.db`) with the following schema:

\`\`\`sql
CREATE TABLE visitors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ip_address TEXT,
    user_agent TEXT,
    path TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);
\`\`\`

## Configuration

### Environment Variables

- `PORT`: Application port (default: 5000)

### Terraform Variables

- `location`: Azure region (default: "East US")
- `environment`: Environment name (default: "production")
- `app_name`: Application name (default: "visitor-monitor")

## Security Considerations

- IP addresses are stored for analytics purposes
- Consider implementing GDPR compliance measures
- Add authentication for production deployments
- Use Azure Key Vault for sensitive configuration
- Enable HTTPS only in production

## Performance

- The application uses SQLite for simplicity
- For high-traffic scenarios, consider migrating to Azure SQL Database
- Implement caching for statistics queries
- Use Azure CDN for static assets

## License

MIT License - feel free to use this project for your own purposes.
