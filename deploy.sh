#!/bin/bash

# Notes App Deployment Script for Group 2 - Enhanced with AWS Account Verification
# Deploys CI/CD infrastructure and application with complete validation

set -e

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

print_header() {
    echo -e "${BLUE}\\n=== $1 ===${NC}"
}

# Configuration
APP_NAME="notes-app"
REGION="${AWS_DEFAULT_REGION:-us-east-1}"
ENVIRONMENT="${1:-dev}"
NOTIFICATION_EMAIL="${2:-${NOTIFICATION_EMAIL:-admin@example.com}}"

print_header "Notes App Group 2 Deployment"
print_info "Environment: $ENVIRONMENT"
print_info "Region: $REGION"
print_info "Notification Email: $NOTIFICATION_EMAIL"
print_info "App Name: $APP_NAME"

# Load environment variables if .env file exists
if [ -f ".env" ]; then
    print_info "Loading environment variables from .env file..."
    export $(grep -v '^#' .env | xargs)
    # Update variables from .env
    REGION="${AWS_DEFAULT_REGION:-$REGION}"
    NOTIFICATION_EMAIL="${NOTIFICATION_EMAIL:-$NOTIFICATION_EMAIL}"
fi

# Enhanced prerequisite checks
check_prerequisites() {
    print_header "Checking Prerequisites"
    
    # Check AWS CLI
    if ! command -v aws >/dev/null 2>&1; then
        print_error "AWS CLI is required but not installed."
        print_info "Install from: https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html"
        exit 1
    fi
    print_status "AWS CLI found: $(aws --version)"
    
    # Check SAM CLI
    if ! command -v sam >/dev/null 2>&1; then
        print_error "SAM CLI is required but not installed."
        print_info "Install from: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/serverless-sam-cli-install.html"
        exit 1
    fi
    print_status "SAM CLI found: $(sam --version)"
    
    # Check Git
    if ! command -v git >/dev/null 2>&1; then
        print_warning "Git not found. CodeCommit integration may not work properly."
    else
        print_status "Git found: $(git --version | head -1)"
    fi
}

# Verify AWS credentials and permissions
verify_aws_connection() {
    print_header "Verifying AWS Connection"
    
    # Check AWS credentials
    if ! aws sts get-caller-identity >/dev/null 2>&1; then
        print_error "AWS credentials not configured or invalid."
        print_info "Run 'aws configure' to set up your credentials."
        print_info "Or run './setup-aws-env.sh' for guided setup."
        exit 1
    fi
    
    # Get AWS account info
    AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
    AWS_USER_ARN=$(aws sts get-caller-identity --query Arn --output text)
    
    print_status "AWS credentials validated"
    print_info "Account ID: $AWS_ACCOUNT_ID"
    print_info "User/Role: $AWS_USER_ARN"
    
    export AWS_ACCOUNT_ID
}

# Validate email format
validate_email() {
    if [[ ! "$NOTIFICATION_EMAIL" =~ ^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$ ]]; then
        print_error "Invalid email format: $NOTIFICATION_EMAIL"
        print_info "Please provide a valid email address."
        exit 1
    fi
    print_status "Email format validated: $NOTIFICATION_EMAIL"
}

# Deploy CI/CD Infrastructure
deploy_cicd_infrastructure() {
    print_header "Deploying CI/CD Infrastructure"
    
    aws cloudformation deploy \
        --template-file backend/infra/cicd-pipeline.yaml \
        --stack-name "$APP_NAME-cicd" \
        --parameter-overrides \
            ApplicationName="$APP_NAME" \
            NotificationEmail="$NOTIFICATION_EMAIL" \
        --capabilities CAPABILITY_IAM \
        --region "$REGION"
    
    print_status "CI/CD infrastructure deployed successfully"
}

# Get CI/CD outputs
get_cicd_outputs() {
    print_header "Getting CI/CD Infrastructure Outputs"
    
    CODECOMMIT_REPO=$(aws cloudformation describe-stacks \
        --stack-name "$APP_NAME-cicd" \
        --query 'Stacks[0].Outputs[?OutputKey==`CodeCommitRepositoryCloneUrl`].OutputValue' \
        --output text --region "$REGION")

    SAM_BUCKET=$(aws cloudformation describe-stacks \
        --stack-name "$APP_NAME-cicd" \
        --query 'Stacks[0].Outputs[?OutputKey==`SAMArtifactsBucketName`].OutputValue' \
        --output text --region "$REGION")

    print_status "CodeCommit Repository: $CODECOMMIT_REPO"
    print_status "SAM Artifacts Bucket: $SAM_BUCKET"
    
    export SAM_BUCKET
    export CODECOMMIT_REPO
}

# Deploy Application Stack
deploy_application() {
    print_header "Deploying Application Stack"
    
    cd backend
    
    # Build and package
    print_info "Building SAM application..."
    sam build --use-container
    
    print_info "Packaging SAM application..."
    sam package --s3-bucket "$SAM_BUCKET" --output-template-file packaged.yaml
    
    # Deploy application
    print_info "Deploying application stack..."
    sam deploy \
        --template-file packaged.yaml \
        --stack-name "$APP_NAME-$ENVIRONMENT" \
        --parameter-overrides \
            Stage="$ENVIRONMENT" \
        --capabilities CAPABILITY_IAM CAPABILITY_AUTO_EXPAND \
        --no-fail-on-empty-changeset \
        --region "$REGION"
    
    cd ..
    
    print_status "Application deployed successfully"
}

# Get application outputs
get_application_outputs() {
    print_header "Getting Application Outputs"
    
    API_URL=$(aws cloudformation describe-stacks \
        --stack-name "$APP_NAME-$ENVIRONMENT" \
        --query 'Stacks[0].Outputs[?OutputKey==`ApiUrl`].OutputValue' \
        --output text --region "$REGION")

    DASHBOARD_URL=$(aws cloudformation describe-stacks \
        --stack-name "$APP_NAME-$ENVIRONMENT" \
        --query 'Stacks[0].Outputs[?OutputKey==`DashboardUrl`].OutputValue' \
        --output text --region "$REGION")

    print_status "API URL: $API_URL"
    print_status "Dashboard URL: $DASHBOARD_URL"
    
    export API_URL
    export DASHBOARD_URL
}

# Test deployment
test_deployment() {
    print_header "Testing Deployment"
    
    if [ -n "$API_URL" ]; then
        print_info "Testing API health..."
        
        # Test GET /api/notes
        if curl -s -f "$API_URL/api/notes" >/dev/null; then
            print_status "API health check: PASSED"
        else
            print_warning "API health check: FAILED (might be normal for new deployment)"
        fi
        
        # Test CORS
        if curl -s -f -H "Origin: http://localhost:3000" -H "Access-Control-Request-Method: GET" -X OPTIONS "$API_URL/api/notes" >/dev/null; then
            print_status "CORS check: PASSED"
        else
            print_warning "CORS check: FAILED"
        fi
    fi
}

# Generate summary
generate_summary() {
    print_header "Deployment Summary"
    
    cat > deployment-summary.txt << EOF
# Notes App Deployment Summary
Generated: $(date)
Environment: $ENVIRONMENT
AWS Account: $AWS_ACCOUNT_ID
AWS Region: $REGION

## Deployed Resources
- CI/CD Stack: $APP_NAME-cicd
- Application Stack: $APP_NAME-$ENVIRONMENT

## Access URLs
- API Endpoint: $API_URL
- CloudWatch Dashboard: $DASHBOARD_URL
- CodeCommit Repository: $CODECOMMIT_REPO

## Next Steps
1. Clone the repository:
   git clone $CODECOMMIT_REPO

2. Test the API:
   curl $API_URL/api/notes

3. Monitor in CloudWatch:
   Open: $DASHBOARD_URL

4. View pipeline:
   https://console.aws.amazon.com/codesuite/codepipeline/pipelines/$APP_NAME-pipeline/view

5. Test the frontend:
   cd to frontend directory and run: npm run dev
EOF

    print_status "Deployment summary saved to: deployment-summary.txt"
}

# Cleanup on error
cleanup_on_error() {
    print_error "Deployment failed! Check the error messages above."
    print_info "To clean up partial deployments:"
    echo "  aws cloudformation delete-stack --stack-name $APP_NAME-$ENVIRONMENT --region $REGION"
    echo "  aws cloudformation delete-stack --stack-name $APP_NAME-cicd --region $REGION"
}

# Main execution
main() {
    # Set up error handling
    trap cleanup_on_error ERR
    
    # Run all checks and deployments
    check_prerequisites
    verify_aws_connection
    validate_email
    
    deploy_cicd_infrastructure
    get_cicd_outputs
    
    deploy_application
    get_application_outputs
    
    test_deployment
    generate_summary
    
    print_header "✨ Deployment Complete!"
    echo ""
    print_info "🎉 Your Notes App is now deployed and ready to use!"
    echo ""
    print_info "Quick Start:"
    echo "  1. API URL: $API_URL"
    echo "  2. Test API: curl $API_URL/api/notes"
    echo "  3. View logs: aws logs tail /aws/lambda/$ENVIRONMENT-notes-handler --follow"
    echo "  4. Monitor: $DASHBOARD_URL"
    echo ""
    print_info "For detailed information, see: deployment-summary.txt"
    echo ""
}

# Run main function
main "$@"
