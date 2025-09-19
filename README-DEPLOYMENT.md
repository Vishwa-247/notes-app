# 🚀 Notes App - Complete AWS Deployment Guide

## 📋 Quick Start Checklist

### ✅ Prerequisites Setup
1. **AWS Account** with admin access
2. **AWS CLI v2** installed and configured
3. **SAM CLI** installed
4. **Git** installed
5. **Node.js 18+** and **npm** installed

### ⚡ One-Command Deployment
```bash
# Clone and navigate to project
git clone <your-repo-url>
cd 3-Tier-Notes-App-main

# Setup AWS environment (interactive)
chmod +x setup-aws-env.sh
./setup-aws-env.sh

# Deploy everything
chmod +x deploy.sh
./deploy.sh dev your-email@domain.com
```

---

## 🔧 Detailed Setup Instructions

### Step 1: Install Prerequisites

#### AWS CLI v2
```bash
# Windows (PowerShell as Administrator)
msiexec.exe /i https://awscli.amazonaws.com/AWSCLIV2.msi

# macOS
brew install awscli

# Linux
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install

# Verify
aws --version
```

#### SAM CLI
```bash
# Windows (PowerShell)
# Download and install from: https://github.com/aws/aws-sam-cli/releases/latest

# macOS
brew install aws-sam-cli

# Linux/pip
pip install aws-sam-cli

# Verify
sam --version
```

### Step 2: Configure AWS Credentials

#### Option A: AWS CLI Configuration
```bash
aws configure
# AWS Access Key ID: [Your Key]
# AWS Secret Access Key: [Your Secret]
# Default region: us-east-1
# Default output format: json
```

#### Option B: Environment Variables
```bash
# Windows PowerShell
$env:AWS_ACCESS_KEY_ID="your-access-key"
$env:AWS_SECRET_ACCESS_KEY="your-secret-key"
$env:AWS_DEFAULT_REGION="us-east-1"

# Linux/macOS
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_DEFAULT_REGION="us-east-1"
```

#### Verify Connection
```bash
# Test AWS connection
aws sts get-caller-identity

# Expected output shows your Account ID and User ARN
```

### Step 3: Project Setup

#### Clone and Configure
```bash
# Clone repository
git clone <your-repo-url>
cd 3-Tier-Notes-App-main

# Copy environment template
cp env.template .env

# Edit .env file with your details
# AWS_ACCOUNT_ID=your-12-digit-account-id
# AWS_DEFAULT_REGION=us-east-1
# NOTIFICATION_EMAIL=your-email@domain.com
```

#### Run Environment Setup (Interactive)
```bash
# Make executable
chmod +x setup-aws-env.sh

# Run setup (guides you through configuration)
./setup-aws-env.sh
```

### Step 4: Deploy Application

#### Automated Deployment
```bash
# Make deployment script executable
chmod +x deploy.sh

# Deploy to development environment
./deploy.sh dev your-email@domain.com

# Deploy to production
./deploy.sh prod your-email@domain.com
```

#### Manual Deployment Steps
```bash
# 1. Deploy CI/CD Infrastructure
aws cloudformation deploy \
    --template-file backend/infra/cicd-pipeline.yaml \
    --stack-name notes-app-cicd \
    --parameter-overrides \
        ApplicationName=notes-app \
        NotificationEmail=your-email@domain.com \
    --capabilities CAPABILITY_IAM \
    --region us-east-1

# 2. Get SAM artifacts bucket
export SAM_BUCKET=$(aws cloudformation describe-stacks \
    --stack-name notes-app-cicd \
    --query 'Stacks[0].Outputs[?OutputKey==`SAMArtifactsBucketName`].OutputValue' \
    --output text)

# 3. Build and deploy application
cd backend
sam build --use-container
sam package --s3-bucket $SAM_BUCKET --output-template-file packaged.yaml
sam deploy \
    --template-file packaged.yaml \
    --stack-name notes-app-dev \
    --parameter-overrides Stage=dev \
    --capabilities CAPABILITY_IAM CAPABILITY_AUTO_EXPAND \
    --no-fail-on-empty-changeset

# 4. Get API URL
export API_URL=$(aws cloudformation describe-stacks \
    --stack-name notes-app-dev \
    --query 'Stacks[0].Outputs[?OutputKey==`ApiUrl`].OutputValue' \
    --output text)
```

---

## 🧪 Testing Your Deployment

### API Testing
```bash
# Get your API URL from deployment output or:
API_URL=$(aws cloudformation describe-stacks \
    --stack-name notes-app-dev \
    --query 'Stacks[0].Outputs[?OutputKey==`ApiUrl`].OutputValue' \
    --output text)

# Test API health
curl -X GET "$API_URL/api/notes"

# Create a test note
curl -X POST "$API_URL/api/notes" \
    -H "Content-Type: application/json" \
    -d '{\"title\":\"Test Note\",\"body\":\"This is a test note\"}'

# List all notes
curl -X GET "$API_URL/api/notes"
```

### Frontend Testing
```bash
# Navigate to frontend
cd src

# Install dependencies
npm install

# Update API URL in frontend configuration
# Edit src/lib/api.ts to point to your deployed API

# Start development server
npm run dev
```

---

## 📊 Monitoring and Management

### CloudWatch Dashboard
Access your monitoring dashboard:
```bash
# Get dashboard URL
aws cloudformation describe-stacks \
    --stack-name notes-app-dev \
    --query 'Stacks[0].Outputs[?OutputKey==`DashboardUrl`].OutputValue' \
    --output text
```

### View Lambda Logs
```bash
# Tail Lambda function logs
aws logs tail /aws/lambda/dev-notes-handler --follow

# View API Gateway logs
aws logs tail /aws/apigateway/dev-notes-api --follow
```

### Pipeline Management
```bash
# View pipeline status
aws codepipeline get-pipeline-state --name notes-app-pipeline

# View pipeline history
aws codepipeline list-pipeline-executions --pipeline-name notes-app-pipeline
```

---

## 🔄 CI/CD Workflow

### Pipeline Trigger Flow
```
1. Push code to CodeCommit repository
2. CodePipeline automatically triggers
3. CodeBuild runs tests and builds application
4. CodeDeploy performs canary deployment (10% → 100%)
5. CloudWatch monitors and gates promotion
6. Notifications sent on success/failure
```

### Working with CodeCommit
```bash
# Get repository clone URL
REPO_URL=$(aws cloudformation describe-stacks \
    --stack-name notes-app-cicd \
    --query 'Stacks[0].Outputs[?OutputKey==`CodeCommitRepositoryCloneUrl`].OutputValue' \
    --output text)

# Clone the repository
git clone $REPO_URL notes-app-source

# Add your code and push
cd notes-app-source
# ... add your files ...
git add .
git commit -m "Initial commit"
git push origin main
```

---

## 🛠️ Troubleshooting

### Common Issues and Solutions

#### 1. AWS CLI Not Configured
```bash
# Error: Unable to locate credentials
# Solution:
aws configure
```

#### 2. Insufficient Permissions
```bash
# Error: AccessDenied
# Solution: Ensure IAM user has required policies
aws iam list-attached-user-policies --user-name your-username
```

#### 3. Region Mismatch
```bash
# Error: Stack does not exist
# Solution: Verify correct region
aws configure get region
aws configure set region us-east-1
```

#### 4. Stack Already Exists
```bash
# Error: Stack already exists
# Solution: Delete existing stack or use different name
aws cloudformation delete-stack --stack-name existing-stack-name
```

#### 5. Lambda Cold Start Issues
```bash
# Error: High latency on first request
# Solution: This is normal for serverless. Consider provisioned concurrency for production
```

### Debug Commands
```bash
# Check stack events
aws cloudformation describe-stack-events --stack-name notes-app-dev

# Check Lambda function
aws lambda get-function --function-name dev-notes-handler

# Check API Gateway
aws apigateway get-rest-apis

# View recent logs
aws logs describe-log-groups --log-group-name-prefix "/aws/lambda/dev-notes"
```

---

## 💰 Cost Management

### Estimated Costs (Monthly)
- **Development Environment**: $5-10
- **Production Environment**: $20-50
- **Cost breakdown**:
  - Lambda: $0.20 per 1M requests
  - API Gateway: $3.50 per 1M requests
  - DynamoDB: $0.25 per 25 RCU/WCU
  - S3: $0.023 per GB
  - CodeBuild: $0.005 per build minute

### Cost Optimization
```bash
# Set up billing alerts
aws budgets create-budget --account-id YOUR_ACCOUNT_ID --budget file://budget.json

# Monitor costs
aws ce get-cost-and-usage --time-period Start=2024-01-01,End=2024-01-31 --granularity MONTHLY
```

---

## 🔐 Security Best Practices

### IAM Security
- Use least privilege access
- Rotate access keys regularly
- Enable MFA on root account
- Use IAM roles for applications

### Application Security
- API Gateway has CORS enabled
- Lambda functions run with minimal permissions
- S3 buckets have public access blocked
- CloudTrail logging enabled

### Monitoring Security
```bash
# Enable CloudTrail
aws cloudtrail create-trail --name notes-app-trail --s3-bucket-name your-cloudtrail-bucket

# View security events
aws logs filter-log-events --log-group-name CloudTrail/SecurityEvents
```

---

## 📚 Additional Resources

### AWS Documentation
- [AWS CLI User Guide](https://docs.aws.amazon.com/cli/latest/userguide/)
- [SAM Developer Guide](https://docs.aws.amazon.com/serverless-application-model/)
- [CodePipeline User Guide](https://docs.aws.amazon.com/codepipeline/)

### Project Files Reference
- `📄 AWS-SETUP-GUIDE.md` - Detailed AWS account setup
- `📄 backend/template.yaml` - SAM application template
- `📄 backend/infra/cicd-pipeline.yaml` - CI/CD infrastructure
- `📄 backend/buildspec.yml` - CodeBuild configuration
- `📄 backend/Jenkinsfile` - Jenkins pipeline
- `📄 backend/openapi.yaml` - API specification
- `📄 deploy.sh` - Automated deployment script
- `📄 setup-aws-env.sh` - Environment setup script

### Support
- Check `deployment-summary.txt` for your specific deployment details
- Review CloudFormation stack events for deployment issues
- Monitor CloudWatch logs for application issues

---

## 🎯 Success Criteria

Your deployment is successful when:
- ✅ All CloudFormation stacks are `CREATE_COMPLETE`
- ✅ API endpoints return 200 responses
- ✅ Lambda functions execute without errors
- ✅ CloudWatch dashboard shows metrics
- ✅ CI/CD pipeline runs successfully
- ✅ Frontend can connect to backend API

**Ready to deploy? Run `./deploy.sh dev your-email@domain.com` and watch the magic happen! 🚀**
