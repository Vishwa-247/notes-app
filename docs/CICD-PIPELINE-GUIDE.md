# AWS DevOps CI/CD Pipeline Guide

This guide explains how to use the complete AWS DevOps CI/CD pipeline for the Notes Application, including CodeCommit, CodeArtifact, CodeBuild, CodeDeploy, and CodePipeline with canary deployments.

## 🏗️ Architecture Overview

The CI/CD pipeline implements the following AWS services:

```
📝 Code → 🔄 CodeCommit → 🏗️ CodeBuild → 🧪 Tests → 🚀 CodeDeploy → 📊 Monitoring
```

### Components:

1. **AWS CodeCommit** - Source code repository
2. **AWS CodeArtifact** - Package management (npm/pip packages)
3. **AWS CodeBuild** - Build and test automation
4. **AWS CodeDeploy** - Canary deployments (10% → 100%)
5. **AWS CodePipeline** - Orchestration and workflow
6. **CloudWatch** - Monitoring and alarms
7. **Lambda** - Serverless backend functions
8. **API Gateway** - REST API endpoints
9. **DynamoDB** - Database storage
10. **S3** - File storage and static hosting

## 🚀 Quick Start

### 1. Deploy the CI/CD Infrastructure

```bash
# Navigate to the project directory
cd 3-Tier-Notes-App-main

# Run the deployment script
python scripts/deploy-cicd-pipeline.py --region us-east-1

# Or with specific AWS profile
python scripts/deploy-cicd-pipeline.py --region us-east-1 --profile your-profile
```

### 2. Push Code to CodeCommit

```bash
# Get the CodeCommit repository URL from the deployment output
git remote add aws https://git-codecommit.us-east-1.amazonaws.com/v1/repos/notes-app-repo

# Configure AWS CodeCommit credentials
aws codecommit put-repository-triggers-test --repository-name notes-app-repo

# Push code to trigger the pipeline
git push aws main
```

### 3. Monitor the Pipeline

Visit the AWS CodePipeline console to monitor the deployment:
- **Console URL**: https://console.aws.amazon.com/codesuite/codepipeline/
- **Pipeline Name**: `notes-app-pipeline`

## 📋 Pipeline Stages

### Stage 1: Source
- **Trigger**: Code push to CodeCommit main branch
- **Action**: Downloads source code
- **Duration**: ~30 seconds

### Stage 2: Build
- **Actions**: 
  - Install dependencies (npm/pip)
  - Run linting (ESLint, flake8)
  - Execute unit tests
  - Build application packages
- **Duration**: ~3-5 minutes

### Stage 3: Test
- **Unit Tests**: Backend (pytest) and Frontend (Jest)
- **Integration Tests**: API endpoint testing
- **Coverage Reports**: Generated and stored
- **Duration**: ~2-3 minutes

### Stage 4: Deploy Staging
- **Environment**: Staging environment
- **Method**: CloudFormation deployment
- **Testing**: Automated smoke tests
- **Duration**: ~5-10 minutes

### Stage 5: Manual Approval
- **Action**: Human approval required
- **Review**: Staging environment validation
- **Timeout**: 7 days (configurable)

### Stage 6: Deploy Production
- **Method**: Canary deployment (10% → 100%)
- **Monitoring**: CloudWatch alarms
- **Rollback**: Automatic on alarm triggers
- **Duration**: ~15-20 minutes

## 🎯 Canary Deployment Details

### Configuration
- **Strategy**: `CodeDeployDefault.Lambda10PercentEvery5Minutes`
- **Initial Traffic**: 10% of requests to new version
- **Increment**: Every 5 minutes
- **Full Deployment**: Complete in ~50 minutes
- **Rollback**: Automatic if any alarm triggers

### Monitoring Metrics
The pipeline monitors these critical metrics:

1. **Lambda Error Rate**
   - Threshold: >10 errors in 5 minutes
   - Action: Automatic rollback

2. **Lambda Duration**
   - Threshold: >10 seconds average
   - Action: Automatic rollback

3. **Lambda Throttles**
   - Threshold: >5 throttles in 5 minutes
   - Action: Automatic rollback

4. **API Gateway 4XX Errors**
   - Threshold: >20 errors in 5 minutes
   - Action: Notification

5. **API Gateway 5XX Errors**
   - Threshold: >5 errors in 5 minutes
   - Action: Automatic rollback

## 📦 Package Management with CodeArtifact

### Setup npm Registry
```bash
# Get authentication token
aws codeartifact get-authorization-token \
  --domain notes-app-domain \
  --query authorizationToken \
  --output text

# Configure npm
npm config set registry https://notes-app-domain-123456789012.d.codeartifact.us-east-1.amazonaws.com/npm/notes-app-packages/
npm config set //notes-app-domain-123456789012.d.codeartifact.us-east-1.amazonaws.com/npm/notes-app-packages/:_authToken=TOKEN
```

### Setup pip Registry
```bash
# Configure pip
pip config set global.index-url https://aws:TOKEN@notes-app-domain-123456789012.d.codeartifact.us-east-1.amazonaws.com/pypi/python-packages/simple/
```

## 🔧 Build Configuration

### Backend Build (Python/Lambda)
Located in `backend/` directory:

```yaml
# buildspec.yml for backend
version: 0.2
phases:
  install:
    runtime-versions:
      python: 3.9
    commands:
      - pip install --upgrade pip
      - pip install pytest pytest-cov boto3 moto
      - pip install aws-sam-cli
  
  pre_build:
    commands:
      - cd backend
      - pip install -r requirements.txt
      - python -m flake8 src_backend/ --count --select=E9,F63,F7,F82
  
  build:
    commands:
      - python -m pytest tests/ -v --cov=src_backend --cov-report=xml
      - sam build --template-file template-simple.yaml
  
  post_build:
    commands:
      - sam package --s3-bucket $ARTIFACTS_BUCKET --output-template-file packaged-template.yaml
```

### Frontend Build (React/TypeScript)
Located in root directory:

```yaml
# buildspec.yml for frontend
version: 0.2
phases:
  install:
    runtime-versions:
      nodejs: 18
    commands:
      - npm install -g npm@latest
  
  pre_build:
    commands:
      - npm ci
      - npm run lint
      - npm run test -- --coverage --watchAll=false
  
  build:
    commands:
      - npm run build
```

## 🧪 Testing Strategy

### Unit Tests
- **Backend**: pytest with moto for AWS service mocking
- **Frontend**: Jest with React Testing Library
- **Coverage**: Minimum 80% code coverage required

### Integration Tests
- **API Testing**: Full API endpoint testing
- **Database**: DynamoDB integration testing
- **S3**: File upload/download testing
- **Authentication**: End-to-end auth testing

### Load Testing
- **Performance**: Response time under 2 seconds
- **Scalability**: Handle 1000 concurrent requests
- **Stress Testing**: Gradual load increase testing

## 📊 Monitoring and Alerting

### CloudWatch Dashboards
Access pre-configured dashboards:
1. **Pipeline Dashboard**: Build/deployment metrics
2. **Application Dashboard**: Lambda/API Gateway metrics
3. **Infrastructure Dashboard**: DynamoDB/S3 metrics

### SNS Notifications
Set up notifications for:
- **Pipeline Failures**: Build/test failures
- **Deployment Issues**: Canary deployment problems
- **Performance Alerts**: High latency/error rates

### CloudWatch Logs
Monitor logs from:
- **Lambda Functions**: `/aws/lambda/NotesHandler`
- **CodeBuild**: `/aws/codebuild/notes-app-build`
- **API Gateway**: API request/response logs

## 🔄 Workflow Examples

### Normal Development Flow
1. Developer pushes code to main branch
2. Pipeline automatically triggers
3. Code builds and tests pass
4. Staging deployment succeeds
5. Manual approval granted
6. Canary deployment starts (10%)
7. Metrics look healthy
8. Gradually increases to 100%
9. Deployment complete

### Rollback Scenario
1. Canary deployment starts (10%)
2. Error rate alarm triggers
3. Automatic rollback initiated
4. Traffic routes to previous version
5. Development team notified
6. Issues investigated and fixed
7. New deployment initiated

### Hotfix Process
1. Create hotfix branch
2. Make minimal changes
3. Push to CodeCommit
4. Fast-track approval process
5. Deploy with reduced canary time
6. Monitor closely for issues

## 🛠️ Troubleshooting

### Common Issues

#### Build Failures
```bash
# Check CodeBuild logs
aws logs get-log-events \
  --log-group-name /aws/codebuild/notes-app-build \
  --log-stream-name latest
```

#### Test Failures
```bash
# Check test reports in CodeBuild
aws codebuild batch-get-reports \
  --report-arns arn:aws:codebuild:region:account:report-group/report-group-name:report-id
```

#### Deployment Issues
```bash
# Check CloudFormation events
aws cloudformation describe-stack-events \
  --stack-name notes-app-production
```

#### Lambda Errors
```bash
# Check Lambda logs
aws logs get-log-events \
  --log-group-name /aws/lambda/NotesHandler \
  --log-stream-name latest
```

### Debug Commands

```bash
# Get pipeline execution details
aws codepipeline get-pipeline-execution \
  --pipeline-name notes-app-pipeline \
  --pipeline-execution-id execution-id

# Check CodeDeploy deployment
aws deploy get-deployment \
  --deployment-id deployment-id

# Monitor CloudWatch alarms
aws cloudwatch describe-alarms \
  --alarm-names notes-app-lambda-error-rate
```

## 🔐 Security Best Practices

### IAM Roles
- **Principle of Least Privilege**: Minimal required permissions
- **Service Roles**: Separate roles for each AWS service
- **Cross-Account Access**: If deploying to multiple accounts

### CodeCommit Security
- **Branch Protection**: Protect main branch
- **Pull Request Reviews**: Require code reviews
- **Commit Signing**: Sign commits for integrity

### Secrets Management
- **AWS Secrets Manager**: Store database credentials
- **Parameter Store**: Store configuration values
- **Environment Variables**: Use for non-sensitive config

## 📈 Performance Optimization

### Build Optimization
- **Caching**: Cache dependencies between builds
- **Parallel Builds**: Run tests in parallel
- **Incremental Builds**: Only build changed components

### Deployment Optimization
- **Lambda Layers**: Share common dependencies
- **VPC Configuration**: Optimize networking
- **Reserved Concurrency**: Prevent throttling

## 📚 Additional Resources

### AWS Documentation
- [AWS CodePipeline User Guide](https://docs.aws.amazon.com/codepipeline/)
- [AWS CodeDeploy User Guide](https://docs.aws.amazon.com/codedeploy/)
- [AWS Lambda Developer Guide](https://docs.aws.amazon.com/lambda/)

### Best Practices
- [AWS Well-Architected Framework](https://aws.amazon.com/architecture/well-architected/)
- [AWS Security Best Practices](https://aws.amazon.com/security/security-learning/)
- [Serverless Application Lens](https://docs.aws.amazon.com/wellarchitected/latest/serverless-applications-lens/)

## 🆘 Support

### Getting Help
1. **AWS Support**: Use AWS Support cases for infrastructure issues
2. **Documentation**: Check this guide and AWS docs
3. **CloudWatch Insights**: Use for log analysis
4. **AWS Forums**: Community support

### Useful Commands Reference

```bash
# Pipeline management
aws codepipeline start-pipeline-execution --name notes-app-pipeline
aws codepipeline stop-pipeline-execution --pipeline-name notes-app-pipeline --pipeline-execution-id id
aws codepipeline get-pipeline-state --name notes-app-pipeline

# Deployment management
aws deploy stop-deployment --deployment-id id --auto-rollback-enabled
aws deploy create-deployment --application-name notes-app --deployment-group-name production

# Monitoring
aws cloudwatch get-metric-statistics --namespace AWS/Lambda --metric-name Errors
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/
```

---

**🎉 Congratulations!** You now have a complete AWS DevOps CI/CD pipeline with canary deployments, comprehensive monitoring, and automated testing. This pipeline will help you deploy code safely and efficiently while maintaining high application reliability.
