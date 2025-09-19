# 🚀 AWS Account Setup Guide for Notes App - Group 2

## Prerequisites Checklist ✅

Before starting, ensure you have:

### 1. AWS Account Requirements
- [ ] **Active AWS Account** with billing enabled
- [ ] **Administrative IAM permissions** (or root account access)
- [ ] **AWS CLI v2** installed locally
- [ ] **SAM CLI** installed
- [ ] **Git** installed
- [ ] **Node.js 18+** and **npm** installed

### 2. AWS Services Access Required
- [ ] **CodeCommit** - Source code repository
- [ ] **CodeArtifact** - Package management
- [ ] **CodeBuild** - Build service
- [ ] **CodePipeline** - CI/CD orchestration
- [ ] **CodeDeploy** - Deployment service
- [ ] **Lambda** - Serverless compute
- [ ] **API Gateway** - REST API
- [ ] **DynamoDB** - NoSQL database
- [ ] **S3** - File storage
- [ ] **CloudFormation** - Infrastructure as Code
- [ ] **CloudWatch** - Monitoring and logging
- [ ] **SNS** - Notifications

---

## 🔧 Step 1: Install Required Tools

### Install AWS CLI v2
```bash
# Windows (PowerShell)
msiexec.exe /i https://awscli.amazonaws.com/AWSCLIV2.msi

# macOS
curl "https://awscli.amazonaws.com/AWSCLIV2.pkg" -o "AWSCLIV2.pkg"
sudo installer -pkg AWSCLIV2.pkg -target /

# Linux
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install

# Verify installation
aws --version
```

### Install SAM CLI
```bash
# Windows (PowerShell)
$webclient = New-Object System.Net.WebClient
$webclient.DownloadFile("https://github.com/aws/aws-sam-cli/releases/latest/download/AWS_SAM_CLI_64_PY3.msi","$env:USERPROFILE\AWS_SAM_CLI_64_PY3.msi")
Start-Process msiexec.exe -Wait -ArgumentList '/I $env:USERPROFILE\AWS_SAM_CLI_64_PY3.msi /quiet'

# macOS
brew install aws-sam-cli

# Linux
pip install aws-sam-cli

# Verify installation
sam --version
```

---

## 🔐 Step 2: Configure AWS Credentials

### Option A: Using AWS CLI (Recommended)
```bash
# Configure AWS credentials
aws configure

# You'll be prompted for:
# AWS Access Key ID: [Your Access Key]
# AWS Secret Access Key: [Your Secret Key]
# Default region name: us-east-1
# Default output format: json
```

### Option B: Using Environment Variables
```bash
# Set environment variables (Windows PowerShell)
$env:AWS_ACCESS_KEY_ID="your-access-key-here"
$env:AWS_SECRET_ACCESS_KEY="your-secret-key-here"
$env:AWS_DEFAULT_REGION="us-east-1"

# Set environment variables (Linux/macOS)
export AWS_ACCESS_KEY_ID="your-access-key-here"
export AWS_SECRET_ACCESS_KEY="your-secret-key-here"
export AWS_DEFAULT_REGION="us-east-1"
```

### Verify AWS Connection
```bash
# Test AWS connection
aws sts get-caller-identity

# Expected output:
# {
#     "UserId": "AIDACKCEVSQ6C2EXAMPLE",
#     "Account": "123456789012",
#     "Arn": "arn:aws:iam::123456789012:user/your-username"
# }
```

---

## 🏗️ Step 3: Create IAM User (If not using root)

### Create IAM User with Required Permissions
```bash
# Create IAM user
aws iam create-user --user-name notes-app-deployer

# Attach required policies
aws iam attach-user-policy --user-name notes-app-deployer --policy-arn arn:aws:iam::aws:policy/PowerUserAccess
aws iam attach-user-policy --user-name notes-app-deployer --policy-arn arn:aws:iam::aws:policy/IAMFullAccess

# Create access keys
aws iam create-access-key --user-name notes-app-deployer
```

### Custom IAM Policy (More Restrictive)
```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "codecommit:*",
                "codeartifact:*",
                "codebuild:*",
                "codepipeline:*",
                "codedeploy:*",
                "lambda:*",
                "apigateway:*",
                "dynamodb:*",
                "s3:*",
                "cloudformation:*",
                "cloudwatch:*",
                "logs:*",
                "sns:*",
                "iam:CreateRole",
                "iam:AttachRolePolicy",
                "iam:DetachRolePolicy",
                "iam:DeleteRole",
                "iam:PassRole",
                "iam:GetRole",
                "iam:ListRolePolicies",
                "iam:ListAttachedRolePolicies",
                "sts:GetCallerIdentity"
            ],
            "Resource": "*"
        }
    ]
}
```

---

## 🌍 Step 4: Set Up AWS Region and Account Variables

### Create Environment Configuration
```bash
# Get your AWS Account ID
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "Your AWS Account ID: $AWS_ACCOUNT_ID"

# Set preferred region
AWS_REGION="us-east-1"
echo "AWS Region: $AWS_REGION"

# Create .env file for local development
cat > .env << EOF
AWS_ACCOUNT_ID=$AWS_ACCOUNT_ID
AWS_DEFAULT_REGION=$AWS_REGION
NOTES_APP_ENVIRONMENT=dev
NOTIFICATION_EMAIL=your-email@domain.com
EOF
```

---

## 🚀 Step 5: Deploy the Application

### Quick Deployment (Automated)
```bash
# Navigate to project directory
cd /path/to/3-Tier-Notes-App-main

# Make deployment script executable
chmod +x deploy.sh

# Deploy with your email for notifications
./deploy.sh dev your-email@domain.com
```

### Manual Deployment (Step by Step)
```bash
# Step 1: Deploy CI/CD Infrastructure
cd backend
aws cloudformation deploy \
    --template-file infra/cicd-pipeline.yaml \
    --stack-name notes-app-cicd \
    --parameter-overrides \
        ApplicationName=notes-app \
        NotificationEmail=your-email@domain.com \
    --capabilities CAPABILITY_IAM \
    --region us-east-1

# Step 2: Get S3 bucket for SAM artifacts
SAM_BUCKET=$(aws cloudformation describe-stacks \
    --stack-name notes-app-cicd \
    --query 'Stacks[0].Outputs[?OutputKey==`SAMArtifactsBucketName`].OutputValue' \
    --output text)

# Step 3: Build and deploy application
sam build --use-container
sam package --s3-bucket $SAM_BUCKET --output-template-file packaged.yaml
sam deploy \
    --template-file packaged.yaml \
    --stack-name notes-app-dev \
    --parameter-overrides Stage=dev \
    --capabilities CAPABILITY_IAM CAPABILITY_AUTO_EXPAND \
    --no-fail-on-empty-changeset
```

---

## 📋 Step 6: Verification and Testing

### Verify Deployment
```bash
# Check CI/CD stack
aws cloudformation describe-stacks --stack-name notes-app-cicd

# Check application stack
aws cloudformation describe-stacks --stack-name notes-app-dev

# Get API endpoint
API_URL=$(aws cloudformation describe-stacks \
    --stack-name notes-app-dev \
    --query 'Stacks[0].Outputs[?OutputKey==`ApiUrl`].OutputValue' \
    --output text)

echo "API URL: $API_URL"
```

### Test API Endpoints
```bash
# Test API health
curl -X GET "$API_URL/api/notes"

# Create a test note
curl -X POST "$API_URL/api/notes" \
    -H "Content-Type: application/json" \
    -d '{"title":"Test Note","body":"This is a test note"}'
```

---

## 🔧 Troubleshooting Common Issues

### Issue 1: AWS CLI Not Configured
```bash
# Error: Unable to locate credentials
aws configure
# Enter your credentials when prompted
```

### Issue 2: Insufficient Permissions
```bash
# Error: AccessDenied
# Solution: Ensure your IAM user has required permissions
aws iam list-attached-user-policies --user-name your-username
```

### Issue 3: Region Mismatch
```bash
# Error: Stack does not exist
# Solution: Ensure you're using the correct region
aws configure set region us-east-1
```

### Issue 4: S3 Bucket Already Exists
```bash
# Error: Bucket already exists
# Solution: Use a unique bucket name or delete existing bucket
aws s3 rb s3://conflicting-bucket-name --force
```

---

## 📊 Monitoring and Logs

### View CloudFormation Events
```bash
# Monitor stack creation/updates
aws cloudformation describe-stack-events --stack-name notes-app-cicd
aws cloudformation describe-stack-events --stack-name notes-app-dev
```

### View Lambda Logs
```bash
# View function logs
aws logs tail /aws/lambda/dev-notes-handler --follow

# View API Gateway logs
aws logs tail /aws/apigateway/dev-notes-api --follow
```

### CloudWatch Dashboard
Access your dashboard at:
```
https://console.aws.amazon.com/cloudwatch/home?region=us-east-1#dashboards:name=dev-notes-app-dashboard
```

---

## 💰 Cost Considerations

### Estimated Monthly Costs (Development)
- **Lambda**: ~$0.20 (1M requests)
- **API Gateway**: ~$3.50 (1M requests)
- **DynamoDB**: ~$0.25 (25 RCU/WCU)
- **S3**: ~$0.50 (5GB storage)
- **CodeBuild**: ~$0.005 per build minute
- **Other services**: ~$1.00

**Total estimated**: ~$5-10/month for development

### Cost Optimization Tips
- Use S3 lifecycle policies for artifact cleanup
- Set up billing alerts
- Use Lambda provisioned concurrency only for production
- Monitor CloudWatch dashboard for unused resources

---

## 🚨 Security Best Practices

1. **Never commit AWS credentials to Git**
2. **Use IAM roles for EC2/Lambda instead of access keys**
3. **Enable CloudTrail for audit logging**
4. **Set up billing alerts**
5. **Use least privilege IAM policies**
6. **Enable MFA on root account**
7. **Regularly rotate access keys**

---

## 📞 Support and Resources

### AWS Documentation
- [AWS CLI User Guide](https://docs.aws.amazon.com/cli/latest/userguide/)
- [SAM Developer Guide](https://docs.aws.amazon.com/serverless-application-model/)
- [CodePipeline User Guide](https://docs.aws.amazon.com/codepipeline/)

### Troubleshooting Resources
- [AWS CLI Troubleshooting](https://docs.aws.amazon.com/cli/latest/userguide/cli-chap-troubleshooting.html)
- [SAM Troubleshooting](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/serverless-sam-cli-troubleshooting.html)

When you provide your AWS details, I'll help you customize this setup guide specifically for your account configuration.
