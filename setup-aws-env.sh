#!/bin/bash

# AWS Environment Configuration Script for Notes App
# This script sets up environment variables and validates AWS connection

set -e

echo "🚀 Notes App - AWS Environment Setup"
echo "====================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

# Check if AWS CLI is installed
check_aws_cli() {
    if ! command -v aws &> /dev/null; then
        print_error "AWS CLI is not installed. Please install it first."
        print_info "Installation guide: https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html"
        exit 1
    fi
    print_status "AWS CLI is installed: $(aws --version)"
}

# Check if SAM CLI is installed
check_sam_cli() {
    if ! command -v sam &> /dev/null; then
        print_error "SAM CLI is not installed. Please install it first."
        print_info "Installation guide: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/serverless-sam-cli-install.html"
        exit 1
    fi
    print_status "SAM CLI is installed: $(sam --version)"
}

# Check AWS credentials
check_aws_credentials() {
    if ! aws sts get-caller-identity &> /dev/null; then
        print_error "AWS credentials not configured or invalid."
        print_info "Run 'aws configure' to set up your credentials."
        exit 1
    fi
    
    # Get account info
    AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
    AWS_USER_ARN=$(aws sts get-caller-identity --query Arn --output text)
    
    print_status "AWS credentials configured successfully"
    print_info "Account ID: $AWS_ACCOUNT_ID"
    print_info "User/Role: $AWS_USER_ARN"
    
    # Export for use in other scripts
    export AWS_ACCOUNT_ID
}

# Set AWS region
set_aws_region() {
    if [ -z "$AWS_DEFAULT_REGION" ]; then
        AWS_DEFAULT_REGION="us-east-1"
        print_warning "No AWS region set, defaulting to $AWS_DEFAULT_REGION"
    fi
    
    print_status "AWS Region: $AWS_DEFAULT_REGION"
    export AWS_DEFAULT_REGION
}

# Prompt for notification email
get_notification_email() {
    if [ -z "$NOTIFICATION_EMAIL" ]; then
        echo ""
        read -p "Enter your notification email: " NOTIFICATION_EMAIL
        
        # Basic email validation
        if [[ ! "$NOTIFICATION_EMAIL" =~ ^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$ ]]; then
            print_error "Invalid email format. Please try again."
            get_notification_email
            return
        fi
    fi
    
    print_status "Notification email: $NOTIFICATION_EMAIL"
    export NOTIFICATION_EMAIL
}

# Create .env file
create_env_file() {
    print_info "Creating environment configuration file..."
    
    cat > .env << EOF
# AWS Account Configuration
AWS_ACCOUNT_ID=$AWS_ACCOUNT_ID
AWS_DEFAULT_REGION=$AWS_DEFAULT_REGION

# Application Configuration
NOTES_APP_NAME=notes-app
NOTES_APP_ENVIRONMENT=dev
NOTIFICATION_EMAIL=$NOTIFICATION_EMAIL

# CodeArtifact Configuration
CODEARTIFACT_DOMAIN=notes-app-domain
CODEARTIFACT_REPOSITORY=notes-app-pypi

# Stack Names
CICD_STACK_NAME=notes-app-cicd
APP_STACK_NAME=notes-app-dev

# Generated at: $(date)
EOF
    
    print_status "Environment file created: .env"
}

# Create PowerShell environment script for Windows
create_powershell_env() {
    print_info "Creating PowerShell environment script..."
    
    cat > set-env.ps1 << 'EOF'
# Notes App - PowerShell Environment Setup
Write-Host "Setting up Notes App environment variables..." -ForegroundColor Green

# Load .env file if it exists
if (Test-Path ".env") {
    Get-Content ".env" | ForEach-Object {
        if ($_ -match "^([^#].*?)=(.*)$") {
            $name = $matches[1].Trim()
            $value = $matches[2].Trim()
            [Environment]::SetEnvironmentVariable($name, $value, "Process")
            Write-Host "Set $name = $value" -ForegroundColor Blue
        }
    }
    Write-Host "Environment variables loaded from .env file" -ForegroundColor Green
} else {
    Write-Host "No .env file found. Please run setup-aws-env.sh first." -ForegroundColor Red
    exit 1
}

# Verify AWS connection
try {
    $identity = aws sts get-caller-identity | ConvertFrom-Json
    Write-Host "AWS Account: $($identity.Account)" -ForegroundColor Green
    Write-Host "AWS User: $($identity.Arn)" -ForegroundColor Green
} catch {
    Write-Host "Failed to verify AWS connection. Please check your credentials." -ForegroundColor Red
    exit 1
}

Write-Host "Environment setup complete!" -ForegroundColor Green
EOF
    
    print_status "PowerShell environment script created: set-env.ps1"
}

# Test AWS permissions
test_aws_permissions() {
    print_info "Testing AWS permissions..."
    
    # Test S3 access
    if aws s3 ls &> /dev/null; then
        print_status "S3 access: OK"
    else
        print_warning "S3 access: Limited or no access"
    fi
    
    # Test Lambda access
    if aws lambda list-functions --max-items 1 &> /dev/null; then
        print_status "Lambda access: OK"
    else
        print_warning "Lambda access: Limited or no access"
    fi
    
    # Test CloudFormation access
    if aws cloudformation list-stacks --max-items 1 &> /dev/null; then
        print_status "CloudFormation access: OK"
    else
        print_warning "CloudFormation access: Limited or no access"
    fi
    
    # Test CodeCommit access
    if aws codecommit list-repositories &> /dev/null; then
        print_status "CodeCommit access: OK"
    else
        print_warning "CodeCommit access: Limited or no access"
    fi
}

# Generate deployment commands
generate_deployment_commands() {
    print_info "Generating deployment commands..."
    
    cat > deploy-commands.txt << EOF
# Notes App Deployment Commands
# Generated at: $(date)

# 1. Deploy CI/CD Infrastructure
aws cloudformation deploy \\
    --template-file backend/infra/cicd-pipeline.yaml \\
    --stack-name notes-app-cicd \\
    --parameter-overrides \\
        ApplicationName=notes-app \\
        NotificationEmail=$NOTIFICATION_EMAIL \\
    --capabilities CAPABILITY_IAM \\
    --region $AWS_DEFAULT_REGION

# 2. Get SAM artifacts bucket
export SAM_BUCKET=\$(aws cloudformation describe-stacks \\
    --stack-name notes-app-cicd \\
    --query 'Stacks[0].Outputs[?OutputKey==\`SAMArtifactsBucketName\`].OutputValue' \\
    --output text)

# 3. Build and deploy application
cd backend
sam build --use-container
sam package --s3-bucket \$SAM_BUCKET --output-template-file packaged.yaml
sam deploy \\
    --template-file packaged.yaml \\
    --stack-name notes-app-dev \\
    --parameter-overrides Stage=dev \\
    --capabilities CAPABILITY_IAM CAPABILITY_AUTO_EXPAND \\
    --no-fail-on-empty-changeset

# 4. Get API URL
export API_URL=\$(aws cloudformation describe-stacks \\
    --stack-name notes-app-dev \\
    --query 'Stacks[0].Outputs[?OutputKey==\`ApiUrl\`].OutputValue' \\
    --output text)

echo "API URL: \$API_URL"
EOF
    
    print_status "Deployment commands saved to: deploy-commands.txt"
}

# Main execution
main() {
    echo ""
    print_info "Starting AWS environment setup..."
    
    # Check prerequisites
    check_aws_cli
    check_sam_cli
    
    # Configure AWS
    check_aws_credentials
    set_aws_region
    get_notification_email
    
    # Create configuration files
    create_env_file
    create_powershell_env
    
    # Test permissions
    test_aws_permissions
    
    # Generate deployment commands
    generate_deployment_commands
    
    echo ""
    print_status "✨ AWS environment setup complete!"
    echo ""
    print_info "Next steps:"
    echo "  1. Review the generated .env file"
    echo "  2. Run the deployment script: ./deploy.sh dev"
    echo "  3. Or follow commands in: deploy-commands.txt"
    echo ""
    print_info "For Windows PowerShell users:"
    echo "  Run: .\\set-env.ps1 to load environment variables"
    echo ""
}

# Run main function
main "$@"
